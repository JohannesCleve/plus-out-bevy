use std::collections::BTreeMap;

use serde::{Deserialize, Serialize};

use crate::session::{Session, Stars};
use crate::tier::{BOARDS_PER_TIER, Tier};

/// Stars from the tier before that open a tier: two per board on average,
/// or two thirds of all the stars that tier holds.
pub const STARS_TO_UNLOCK: usize = BOARDS_PER_TIER as usize * 2;

/// Every cleared board, with the best stars it ever earned.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct ProgressBook {
    /// The best stars of each cleared board, by board number.
    best: BTreeMap<u32, Stars>,
}

impl ProgressBook {
    /// Writes a won session into the book. A board keeps every star it ever
    /// earned, so a worse attempt takes nothing away. A session that isn't
    /// won changes nothing.
    pub fn record(&mut self, session: &Session) {
        let Some(earned) = session.stars() else {
            return;
        };
        let number = session.puzzle().number;
        let best = match self.best.get(&number) {
            Some(old) => old.union(earned),
            None => earned,
        };
        self.best.insert(number, best);
    }

    /// The best stars of board `number`, or `None` if it was never cleared.
    pub fn best_for(&self, number: u32) -> Option<Stars> {
        self.best.get(&number).copied()
    }

    /// The first board that isn't cleared yet: the one after the highest
    /// cleared board.
    pub fn frontier(&self) -> u32 {
        match self.best.last_key_value() {
            Some((number, _)) => number + 1,
            None => 1,
        }
    }

    /// The best stars of every cleared board, added up.
    pub fn total_stars(&self) -> usize {
        let mut total = 0;
        for stars in self.best.values() {
            total += stars.count();
        }
        total
    }

    /// The best stars of all the boards in `tier`, added up.
    pub fn stars_in(&self, tier: Tier) -> usize {
        let mut total = 0;
        for (_, stars) in self.best.range(tier.boards()) {
            total += stars.count();
        }
        total
    }

    /// The first tier is always open. Every other tier opens once the tier
    /// before it holds `STARS_TO_UNLOCK` stars.
    pub fn is_unlocked(&self, tier: Tier) -> bool {
        tier.index == 0 || self.stars_in(previous(tier)) >= STARS_TO_UNLOCK
    }

    /// How many more stars the tier before `tier` needs, to open it.
    pub fn stars_needed_to_unlock(&self, tier: Tier) -> usize {
        if self.is_unlocked(tier) {
            0
        } else {
            STARS_TO_UNLOCK - self.stars_in(previous(tier))
        }
    }

    /// The tier of the frontier board, while that tier is still locked.
    pub fn locked_frontier_tier(&self) -> Option<Tier> {
        let tier = Tier::for_board(self.frontier());
        if self.is_unlocked(tier) {
            None
        } else {
            Some(tier)
        }
    }
}

/// The tier before `tier`. Never called for the first tier.
fn previous(tier: Tier) -> Tier {
    Tier {
        index: tier.index - 1,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::puzzle::Puzzle;

    /// Board `number`, cleared with its solution. A hint costs the par star,
    /// and an undo the no-undo star.
    fn won(number: u32, hint: bool, undo: bool) -> Session {
        let puzzle = Puzzle::generate(number, 0);
        let mut session = Session::new(puzzle.clone());
        if hint {
            session.request_hint();
        }
        if undo {
            session.tap(puzzle.solution[0]);
            session.undo();
        }
        for &index in &puzzle.solution {
            session.tap(index);
        }
        session
    }

    #[test]
    fn stars_from_two_attempts_add_up() {
        let mut book = ProgressBook::default();
        book.record(&won(1, true, false));
        book.record(&won(1, false, true));
        assert_eq!(book.best_for(1).unwrap().count(), 3);
        assert_eq!(book.best_for(2), None);
    }

    #[test]
    fn the_total_adds_up_the_best_stars_of_every_board() {
        let mut book = ProgressBook::default();
        assert_eq!(book.total_stars(), 0);
        book.record(&won(1, true, true));
        book.record(&won(16, false, true));
        assert_eq!(book.total_stars(), 1 + 2);
        book.record(&won(1, false, false));
        assert_eq!(book.total_stars(), 3 + 2);
    }

    #[test]
    fn the_frontier_is_after_the_highest_cleared_board() {
        let mut book = ProgressBook::default();
        assert_eq!(book.frontier(), 1);
        book.record(&won(1, false, false));
        book.record(&won(2, false, false));
        book.record(&Session::new(Puzzle::generate(3, 0)));
        assert_eq!(book.frontier(), 3);
    }

    #[test]
    fn the_second_tier_opens_with_thirty_stars() {
        let deep = Tier { index: 1 };
        let mut book = ProgressBook::default();
        for number in 1..=15 {
            book.record(&won(number, true, true));
        }
        assert_eq!(book.locked_frontier_tier(), Some(deep));
        assert_eq!(book.stars_needed_to_unlock(deep), 15);
        for number in 1..=15 {
            book.record(&won(number, true, false));
        }
        assert!(book.is_unlocked(deep));
        assert_eq!(book.locked_frontier_tier(), None);
    }
}
