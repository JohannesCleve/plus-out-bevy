use std::collections::BTreeMap;

use serde::{Deserialize, Serialize};

use crate::error::LoadError;
use crate::puzzle::Puzzle;
use crate::session::{Session, Stars};
use crate::tier::{BOARDS_PER_TIER, Tier};

/// Stars from the previous tier needed to open a tier. That is two per board
/// on average, or two thirds of the tier's stars.
pub const STARS_TO_UNLOCK: usize = BOARDS_PER_TIER as usize * 2;

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct BoardRecord {
    pub puzzle: Puzzle,
    /// Every star earned on this board across all attempts.
    pub best: Stars,
}

/// Cleared boards and their best stars. Stores the puzzle itself so a board
/// can be replayed exactly, whatever later happens to the generator.
///
/// Saved as a list of records. Loading rejects two records for one board.
#[derive(Clone, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(try_from = "Vec<BoardRecord>", into = "Vec<BoardRecord>")]
pub struct ProgressBook {
    records: BTreeMap<u32, BoardRecord>,
}

impl TryFrom<Vec<BoardRecord>> for ProgressBook {
    type Error = LoadError;

    fn try_from(list: Vec<BoardRecord>) -> Result<ProgressBook, LoadError> {
        let mut records = BTreeMap::new();
        for record in list {
            let number = record.puzzle.number;
            if records.insert(number, record).is_some() {
                return Err(LoadError::DuplicateRecord);
            }
        }
        Ok(ProgressBook { records })
    }
}

impl From<ProgressBook> for Vec<BoardRecord> {
    fn from(book: ProgressBook) -> Vec<BoardRecord> {
        book.records.into_values().collect()
    }
}

/// One board on the Boards screen.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct BoardSlot {
    pub number: u32,
    /// `None` if the board has not been cleared.
    pub stars: Option<Stars>,
}

/// One tier's worth of boards for the Boards screen.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct TierSummary {
    pub tier: Tier,
    pub slots: Vec<BoardSlot>,
}

impl TierSummary {
    pub fn cleared(&self) -> usize {
        let mut cleared = 0;
        for slot in &self.slots {
            if slot.stars.is_some() {
                cleared += 1;
            }
        }
        cleared
    }

    pub fn stars(&self) -> usize {
        let mut total = 0;
        for slot in &self.slots {
            if let Some(stars) = slot.stars {
                total += stars.count();
            }
        }
        total
    }

    pub fn max_stars(&self) -> usize {
        self.slots.len() * 3
    }
}

impl ProgressBook {
    pub fn new() -> ProgressBook {
        ProgressBook {
            records: BTreeMap::new(),
        }
    }

    /// Records keyed and sorted by board number.
    pub fn records(&self) -> &BTreeMap<u32, BoardRecord> {
        &self.records
    }

    pub fn total_stars(&self) -> usize {
        let mut total = 0;
        for record in self.records.values() {
            total += record.best.count();
        }
        total
    }

    /// The next board to clear, which is the highest cleared board plus 1.
    pub fn frontier(&self) -> u32 {
        match self.records.last_key_value() {
            Some((number, _)) => number + 1,
            None => 1,
        }
    }

    pub fn record_for(&self, number: u32) -> Option<&BoardRecord> {
        self.records.get(&number)
    }

    /// The best stars on board `number`, or `None` if it was never cleared.
    pub fn best_for(&self, number: u32) -> Option<Stars> {
        self.record_for(number).map(|record| record.best)
    }

    /// Adds a cleared attempt. Returns true if it earned a star not already
    /// held for that board. Recording the same attempt twice changes nothing,
    /// and a best is never lowered.
    pub fn record(&mut self, session: &Session) -> bool {
        let Some(earned) = session.stars() else {
            return false;
        };
        let number = session.puzzle().number;
        if let Some(existing) = self.records.get_mut(&number) {
            let merged = existing.best.union(earned);
            let improved = merged != existing.best;
            existing.best = merged;
            return improved;
        }
        let record = BoardRecord {
            puzzle: session.puzzle().clone(),
            best: earned,
        };
        self.records.insert(number, record);
        true
    }

    /// Tiers from the first up to the one holding the frontier board, newest
    /// first.
    pub fn tier_summaries(&self) -> Vec<TierSummary> {
        let last = Tier::for_board(self.frontier()).index;
        let mut summaries = Vec::new();
        for index in (0..=last).rev() {
            let tier = Tier { index };
            let mut slots = Vec::new();
            for number in tier.boards() {
                slots.push(BoardSlot {
                    number,
                    stars: self.best_for(number),
                });
            }
            summaries.push(TierSummary { tier, slots });
        }
        summaries
    }

    /// Best stars earned in a tier, out of `BOARDS_PER_TIER * 3`.
    pub fn stars_in(&self, tier: Tier) -> usize {
        let mut total = 0;
        for (_, record) in self.records.range(tier.boards()) {
            total += record.best.count();
        }
        total
    }

    /// The first tier is always open. Any other opens with `STARS_TO_UNLOCK`
    /// stars in the tier before it, and stays open once a board in it has
    /// been cleared, so progress made before the gate existed is never
    /// locked away.
    pub fn is_unlocked(&self, tier: Tier) -> bool {
        if tier.index == 0 {
            return true;
        }
        if self.records.range(tier.boards()).next().is_some() {
            return true;
        }
        self.stars_in(previous(tier)) >= STARS_TO_UNLOCK
    }

    /// Stars still to earn in the previous tier to open `tier`, or 0 when it
    /// is open.
    pub fn stars_needed_to_unlock(&self, tier: Tier) -> usize {
        if self.is_unlocked(tier) {
            0
        } else {
            STARS_TO_UNLOCK - self.stars_in(previous(tier))
        }
    }

    /// The tier the frontier board is in, if that tier is still locked.
    pub fn locked_frontier_tier(&self) -> Option<Tier> {
        let tier = Tier::for_board(self.frontier());
        if self.is_unlocked(tier) {
            None
        } else {
            Some(tier)
        }
    }
}

/// Only called for tiers after the first.
fn previous(tier: Tier) -> Tier {
    Tier {
        index: tier.index - 1,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::board::{Board, CELL_COUNT};

    const ALL_STARS: Stars = Stars {
        no_undo: true,
        par: true,
    };

    fn won(number: u32, taps: &[usize], extra: bool, undo: bool) -> Session {
        let mut start = Board::new();
        for &t in taps {
            start.untap(t);
        }
        let extra_taps = if extra { 4 } else { 0 };
        let mut s = Session::new(Puzzle {
            number,
            start,
            solution: taps.to_vec(),
            allowance: taps.len() + extra_taps,
        });
        if undo {
            s.tap(24);
            s.undo();
        }
        if extra {
            // Cancels out. Must come before the clearing tap, since taps stop
            // once the board is won.
            for _ in 0..4 {
                s.tap(24);
            }
        }
        for &t in taps {
            s.tap(t);
        }
        s
    }

    #[test]
    fn records_stars_and_totals() {
        let mut book = ProgressBook::new();
        assert!(book.frontier() == 1 && book.total_stars() == 0);
        let first = book.record(&won(1, &[12], false, false));
        let second = book.record(&won(2, &[12, 0], false, true));
        assert!(first && second);
        assert_eq!(book.total_stars(), 3 + 2);
        assert_eq!(book.frontier(), 3);
    }

    #[test]
    fn replays_merge_best_stars_and_never_lower_them() {
        let mut book = ProgressBook::new();
        book.record(&won(5, &[12, 0], false, true));
        let par_only = Stars {
            no_undo: false,
            par: true,
        };
        assert_eq!(book.best_for(5), Some(par_only));
        let gained = book.record(&won(5, &[12, 0], true, false));
        assert!(gained && book.best_for(5) == Some(ALL_STARS));
        let again = book.record(&won(5, &[12, 0], true, false));
        assert!(!again);
        assert_eq!(book.best_for(5), Some(ALL_STARS));
        assert_eq!(book.records().len(), 1);
    }

    #[test]
    fn uncleared_sessions_are_ignored() {
        let mut book = ProgressBook::new();
        let mut start = Board::new();
        start.untap(12);
        let s = Session::new(Puzzle {
            number: 1,
            start,
            solution: vec![12],
            allowance: 1,
        });
        assert!(!book.record(&s));
        assert!(book.records().is_empty());
    }

    #[test]
    fn stays_sorted_and_round_trips() {
        let mut book = ProgressBook::new();
        for n in [3, 1, 2] {
            book.record(&won(n, &[12], false, false));
        }
        let mut numbers = Vec::new();
        for record in book.records().values() {
            numbers.push(record.puzzle.number);
        }
        assert_eq!(numbers, vec![1, 2, 3]);
        assert_eq!(book.frontier(), 4);
        let json = serde_json::to_string(&book).unwrap();
        let restored: ProgressBook = serde_json::from_str(&json).unwrap();
        assert_eq!(restored, book);
    }

    #[test]
    fn duplicate_records_are_rejected() {
        let mut book = ProgressBook::new();
        book.record(&won(1, &[12], false, false));
        let mut json = serde_json::to_value(&book).unwrap();
        let record = json[0].clone();
        json.as_array_mut().unwrap().push(record);
        assert!(serde_json::from_value::<ProgressBook>(json).is_err());
    }

    #[test]
    fn replay_keeps_the_same_puzzle() {
        let mut book = ProgressBook::new();
        let session = won(7, &[6, 18], false, false);
        book.record(&session);
        assert_eq!(
            book.record_for(7).map(|r| &r.puzzle),
            Some(session.puzzle())
        );
    }

    #[test]
    fn groups_boards_by_tier_newest_first() {
        let mut book = ProgressBook::new();
        let per = BOARDS_PER_TIER;
        for n in 1..=per + 2 {
            let mut s = Session::new(Puzzle::generate(n, n as u64));
            if n == 5 {
                s.tap(0);
                s.undo();
            }
            for t in s.puzzle().solution.clone() {
                s.tap(t);
            }
            book.record(&s);
        }
        let summaries = book.tier_summaries();
        let indexes: Vec<u32> = summaries.iter().map(|s| s.tier.index).collect();
        assert_eq!(indexes, vec![1, 0]);
        let per = per as usize;
        assert_eq!(summaries[1].cleared(), per);
        assert_eq!(summaries[1].stars(), 3 * per - 1);
        assert_eq!(summaries[1].max_stars(), 3 * per);
        assert!(summaries[0].cleared() == 2 && summaries[0].slots.len() == per);
        assert_eq!(summaries[0].slots[2].stars, None);
        assert_eq!(summaries[0].slots[0].number, per as u32 + 1);
    }

    #[test]
    fn empty_book_shows_the_first_tier() {
        let summaries = ProgressBook::new().tier_summaries();
        assert!(summaries.len() == 1 && summaries[0].cleared() == 0);
    }

    /// Clears a generated board, earning exactly `stars` (1 to 3).
    fn clear(number: u32, stars: usize, book: &mut ProgressBook) {
        let puzzle = Puzzle::generate(number, number as u64);
        let mut spare = 0;
        while puzzle.solution.contains(&spare) {
            spare += 1;
        }
        assert!(spare < CELL_COUNT);

        let mut taps = puzzle.solution.clone();
        let mut session = if stars == 1 {
            // Four extra taps on one cell change nothing but cost the par
            // star. They go before the solution, since taps stop once won.
            let mut padded = vec![taps[0]; 4];
            padded.extend(taps);
            taps = padded;
            Session::new(Puzzle {
                allowance: puzzle.allowance + 4,
                ..puzzle.clone()
            })
        } else {
            Session::new(puzzle.clone())
        };
        if stars < 3 {
            // A wasted tap then undo costs the no-undo star.
            session.tap(spare);
            session.undo();
        }
        for tap in taps {
            session.tap(tap);
        }
        assert_eq!(session.stars().map(|s| s.count()), Some(stars));
        book.record(&session);
    }

    #[test]
    fn the_gate_opens_at_exactly_the_threshold() {
        let per = BOARDS_PER_TIER;
        let first = Tier::for_board(1);
        let next = Tier::for_board(per + 1);
        let mut book = ProgressBook::new();
        for n in 1..per {
            clear(n, 2, &mut book);
        }
        clear(per, 1, &mut book);
        assert_eq!(book.stars_in(first), STARS_TO_UNLOCK - 1);
        assert!(!book.is_unlocked(next));
        assert_eq!(book.stars_needed_to_unlock(next), 1);

        clear(per, 2, &mut book);
        assert_eq!(book.stars_in(first), STARS_TO_UNLOCK);
        assert!(book.is_unlocked(next));
    }

    #[test]
    fn first_tier_is_open_and_next_needs_two_stars_per_board() {
        let per = BOARDS_PER_TIER;
        assert_eq!(STARS_TO_UNLOCK, 2 * per as usize);
        let mut book = ProgressBook::new();
        assert!(book.is_unlocked(Tier::for_board(1)));
        for n in 1..=per {
            clear(n, 1, &mut book);
        }
        assert_eq!(book.stars_in(Tier::for_board(1)), per as usize);
        assert!(!book.is_unlocked(Tier::for_board(per + 1)));
        assert_eq!(
            book.stars_needed_to_unlock(Tier::for_board(per + 1)),
            per as usize
        );
        assert_eq!(book.locked_frontier_tier(), Some(Tier::for_board(per + 1)));
        for n in (1..=per).step_by(2) {
            clear(n, 3, &mut book);
        }
        assert!(book.stars_in(Tier::for_board(1)) >= 2 * per as usize);
        assert!(book.is_unlocked(Tier::for_board(per + 1)));
        assert_eq!(book.locked_frontier_tier(), None);
    }

    #[test]
    fn a_tier_with_cleared_boards_stays_open() {
        let per = BOARDS_PER_TIER;
        let mut book = ProgressBook::new();
        for n in 1..=per + 1 {
            clear(n, 1, &mut book);
        }
        assert!(book.is_unlocked(Tier::for_board(per + 1)));
        assert!(!book.is_unlocked(Tier::for_board(2 * per + 1)));
    }
}
