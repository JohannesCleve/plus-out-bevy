use serde::{Deserialize, Serialize};

use crate::board::{Board, CELL_COUNT};
use crate::error::LoadError;
use crate::rng::SplitMix64;
use crate::solver::minimum_solution;
use crate::tier::{BOARDS_PER_TIER, Tier};

pub const MINIMUM_TAP_COUNT: usize = 3;
pub const MAXIMUM_TAP_COUNT: usize = 15;

/// Target taps on the first board of each named tier.
const TIER_START: [usize; 10] = [3, 4, 6, 7, 8, 9, 10, 11, 12, 13];
/// Target taps on the last board of each named tier.
const TIER_END: [usize; 10] = [5, 7, 8, 9, 10, 11, 12, 13, 14, 15];
/// Legend tiers, after the named ones, mix the hardest lengths. There is one
/// entry per board of a tier.
const LEGEND_PATTERN: [usize; 15] = [13, 14, 12, 15, 13, 14, 15, 12, 14, 15, 13, 12, 15, 14, 15];

/// How many generation attempts to make before settling for the best one.
const ATTEMPTS: usize = 2000;

/// One board to play. It holds where the board starts, a shortest way to
/// clear it, and how many taps the player gets.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(try_from = "PuzzleSave")]
pub struct Puzzle {
    pub number: u32,
    pub start: Board,
    /// Forward taps that clear `start`.
    pub solution: Vec<usize>,
    pub allowance: usize,
}

/// A puzzle as it arrives from a save, before its ranges are checked.
#[derive(Deserialize)]
struct PuzzleSave {
    number: u32,
    start: Board,
    solution: Vec<usize>,
    allowance: usize,
}

impl TryFrom<PuzzleSave> for Puzzle {
    type Error = LoadError;

    fn try_from(save: PuzzleSave) -> Result<Puzzle, LoadError> {
        if save.number < 1 || save.allowance < 1 || save.allowance > 99 {
            return Err(LoadError::InvalidPuzzle);
        }
        for &cell in &save.solution {
            if cell >= CELL_COUNT {
                return Err(LoadError::InvalidPuzzle);
            }
        }
        Ok(Puzzle {
            number: save.number,
            start: save.start,
            solution: save.solution,
            allowance: save.allowance,
        })
    }
}

impl Puzzle {
    /// The tap count that earns the par star. It is the length of the stored
    /// solution, which for generated puzzles is the true minimum.
    pub fn par(&self) -> usize {
        self.solution.len()
    }

    /// Replays the stored solution from the start board.
    pub fn solution_clears_board(&self) -> bool {
        let mut board = self.start;
        for &tap in &self.solution {
            board.tap(tap);
        }
        board.is_clear()
    }

    /// Builds board `number` from `seed`, with the tap count and repeat taps
    /// that the difficulty ramp sets for that board.
    pub fn generate(number: u32, seed: u64) -> Puzzle {
        Puzzle::generate_with_tap_count(
            number,
            tap_count_for_board(number),
            repeat_taps_for_board(number),
            seed,
        )
    }

    /// Builds a puzzle by choosing `tap_count` solution taps and applying
    /// their inverse (minus 1 mod 4) to a clear board, so those forward taps
    /// clear it. The exact solver then finds the board's true minimum.
    ///
    /// Boards whose minimum falls well below the target (shortcuts) are
    /// rejected. The stored solution is a minimum one and the allowance is
    /// that minimum plus slack, so the stored solution always fits.
    ///
    /// With `repeats` above 0, that many extra taps land on cells already
    /// chosen (at most three per cell), and boards whose shortest solution
    /// taps some cell more than once are preferred.
    ///
    /// A `tap_count` of 0 is treated as 1, because no board can be built
    /// from zero taps.
    pub fn generate_with_tap_count(
        number: u32,
        tap_count: usize,
        repeats: usize,
        seed: u64,
    ) -> Puzzle {
        let mut rng = SplitMix64::new(seed ^ (number as u64).wrapping_mul(0xD6E8_FEB8_6659_FD93));
        let tap_count = tap_count.max(1);
        let repeats = repeats.min(tap_count - 1);
        let mut fallback: Option<Puzzle> = None;

        for _ in 0..ATTEMPTS {
            let mut taps: Vec<usize> = (0..CELL_COUNT).collect();
            rng.shuffle(&mut taps);
            taps.truncate(tap_count - repeats);

            for _ in 0..repeats {
                let mut candidates = Vec::new();
                for &cell in &taps {
                    if count_of(&taps, cell) < 3 {
                        candidates.push(cell);
                    }
                }
                match rng.pick(&candidates) {
                    Some(cell) => taps.push(cell),
                    None => break,
                }
            }

            let mut board = Board::new();
            for &tap in &taps {
                board.untap(tap);
            }
            if board.is_clear() || board.non_zero_count() < (2 * tap_count).min(8) {
                continue;
            }
            let Some(solution) = minimum_solution(&board) else {
                continue;
            };

            let minimum = solution.len();
            let puzzle = Puzzle {
                number,
                start: board,
                allowance: minimum + slack_for_minimum(minimum),
                solution,
            };
            let uses_repeat = has_repeat(&puzzle.solution);

            let fallback_len = match &fallback {
                Some(best) => best.solution.len(),
                None => 0,
            };
            if minimum > fallback_len {
                fallback = Some(puzzle.clone());
            }
            let long_enough = minimum >= MINIMUM_TAP_COUNT.max(tap_count - 1);
            if long_enough && (repeats == 0 || uses_repeat) {
                return puzzle;
            }
        }

        match fallback {
            Some(puzzle) => puzzle,
            None => {
                Puzzle::generate_with_tap_count(number, tap_count, repeats, seed.wrapping_add(1))
            }
        }
    }
}

/// The target tap count for board `number`, a sawtooth through the tiers.
/// Each tier starts a little easier than the previous one ended, climbs over
/// its boards, and its last board is the hardest of the tier.
pub fn tap_count_for_board(number: u32) -> usize {
    let tier = (number.saturating_sub(1) / BOARDS_PER_TIER) as usize;
    let step = (number.saturating_sub(1) % BOARDS_PER_TIER) as usize;
    let per_tier = BOARDS_PER_TIER as usize;
    if tier >= TIER_START.len() {
        return LEGEND_PATTERN[step % LEGEND_PATTERN.len()];
    }
    let low = TIER_START[tier];
    let high = TIER_END[tier];
    if step == per_tier - 1 {
        return high;
    }
    let climb = (high - low) as f64 * step as f64 / (per_tier - 2) as f64;
    low + climb.round() as usize
}

/// Extra taps placed on cells already in the solution, so some cells need two
/// or three taps. This skill arrives in tier 5.
pub fn repeat_taps_for_board(number: u32) -> usize {
    match Tier::for_board(number).index {
        0..=3 => 0,
        4 | 5 => 1,
        6 | 7 => 2,
        _ => 3,
    }
}

/// Extra taps granted on top of the true minimum. Boards needing 4 or fewer
/// taps are exact. Harder boards get a little room, since nobody finds an
/// optimal 10-tap solution by eye.
pub fn slack_for_minimum(minimum: usize) -> usize {
    if minimum <= 4 { 0 } else { (minimum - 2) / 3 }
}

fn count_of(taps: &[usize], cell: usize) -> usize {
    let mut count = 0;
    for &tap in taps {
        if tap == cell {
            count += 1;
        }
    }
    count
}

/// True if some cell appears more than once.
fn has_repeat(taps: &[usize]) -> bool {
    for &tap in taps {
        if count_of(taps, tap) > 1 {
            return true;
        }
    }
    false
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::session::{Session, Status, TapOutcome};
    use serde_json::Value;

    #[test]
    fn stored_solution_clears_within_allowance_for_many_boards() {
        let mut rng = SplitMix64::new(99);
        for number in 1..=400 {
            let puzzle = Puzzle::generate(number, rng.next_u64());
            assert!(!puzzle.start.is_clear(), "board {number} starts clear");
            assert!(puzzle.solution.len() <= puzzle.allowance);
            let minimum = minimum_solution(&puzzle.start).unwrap().len();
            assert_eq!(puzzle.solution.len(), minimum);
            assert_eq!(puzzle.allowance, minimum + slack_for_minimum(minimum));
            assert!(minimum >= MINIMUM_TAP_COUNT);
            assert!(minimum <= tap_count_for_board(number));
            assert!(
                puzzle.solution_clears_board(),
                "board {number} solution fails"
            );

            let mut session = Session::new(puzzle.clone());
            let mut last: Option<TapOutcome> = None;
            for &tap in &puzzle.solution {
                last = session.tap(tap);
            }
            assert_eq!(session.status(), Status::Won);
            assert_eq!(last.unwrap().status, Status::Won);
        }
    }

    #[test]
    fn difficulty_is_a_sawtooth_through_the_tiers() {
        let per = BOARDS_PER_TIER;
        for tier in 0..10 {
            let first = tier * per + 1;
            let mut counts = Vec::new();
            for number in first..first + per {
                counts.push(tap_count_for_board(number));
            }
            for pair in counts.windows(2) {
                assert!(pair[0] <= pair[1], "tier {tier} climbs");
            }
            assert_eq!(counts[per as usize - 1], *counts.iter().max().unwrap());
            if tier > 0 {
                let previous_end = tap_count_for_board(first - 1);
                let previous_start = tap_count_for_board(first - per);
                assert!(counts[0] < previous_end && counts[0] > previous_start);
            }
        }
        let last_named = 10 * per;
        assert_eq!(tap_count_for_board(1), 3);
        assert_eq!(tap_count_for_board(last_named), 15);
        for number in last_named + 1..=last_named + 300 {
            assert!((12..=15).contains(&tap_count_for_board(number)));
        }
    }

    #[test]
    fn repeat_taps_start_in_tier_five() {
        let per = BOARDS_PER_TIER;
        let tier5 = 4 * per + 1;
        for number in 1..tier5 {
            assert_eq!(repeat_taps_for_board(number), 0);
        }
        assert_eq!(repeat_taps_for_board(tier5), 1);
        assert_eq!(repeat_taps_for_board(6 * per + 5), 2);
        assert_eq!(repeat_taps_for_board(9 * per + 5), 3);

        let mut rng = SplitMix64::new(5);
        let mut repeated = 0;
        let mut total = 0;
        for number in (tier5..=10 * per).step_by(9) {
            let p = Puzzle::generate(number, rng.next_u64());
            total += 1;
            if has_repeat(&p.solution) {
                repeated += 1;
            }
            for &cell in &p.solution {
                assert!(count_of(&p.solution, cell) <= 3);
            }
        }
        assert!(repeated * 10 >= total * 8, "{repeated} of {total} repeat");
    }

    #[test]
    fn slack_is_exact_for_small_boards_and_grows_gently() {
        let expected = [0, 0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4];
        for (i, &slack) in expected.iter().enumerate() {
            let minimum = i + 1;
            assert_eq!(slack_for_minimum(minimum), slack, "minimum {minimum}");
        }
    }

    #[test]
    fn difficulty_targets_are_met_across_the_ramp() {
        let mut rng = SplitMix64::new(21);
        let mut near = 0;
        let mut total = 0;
        for number in (1..=100).step_by(3) {
            for _ in 0..10 {
                let p = Puzzle::generate(number, rng.next_u64());
                let target = tap_count_for_board(number);
                total += 1;
                if p.solution.len() + 1 >= target {
                    near += 1;
                }
            }
        }
        assert_eq!(near, total);
    }

    #[test]
    fn deterministic_for_seed() {
        assert_eq!(Puzzle::generate(8, 1234), Puzzle::generate(8, 1234));
        assert_ne!(Puzzle::generate(8, 1234), Puzzle::generate(8, 1235));
    }

    #[test]
    fn explicit_tap_count_matches_the_board_ramp() {
        let a = Puzzle::generate(7, 42);
        let b = Puzzle::generate_with_tap_count(7, tap_count_for_board(7), 0, 42);
        assert_eq!(a, b);
    }

    #[test]
    fn a_zero_tap_count_still_builds_a_board() {
        let puzzle = Puzzle::generate_with_tap_count(1, 0, 0, 7);
        assert!(!puzzle.start.is_clear());
        assert!(puzzle.solution_clears_board());
    }

    #[test]
    fn corrupt_puzzle_saves_are_rejected() {
        let good = serde_json::to_value(Puzzle::generate(3, 1)).unwrap();
        assert!(serde_json::from_value::<Puzzle>(good.clone()).is_ok());
        for (key, bad) in [
            ("number", Value::from(0)),
            ("allowance", Value::from(0)),
            ("allowance", Value::from(100)),
            ("solution", Value::from(vec![25])),
        ] {
            let mut json = good.clone();
            json[key] = bad;
            assert!(serde_json::from_value::<Puzzle>(json).is_err(), "{key}");
        }
    }
}
