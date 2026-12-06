use crate::board::{Board, CELL_COUNT};
use crate::rng::SplitMix64;
use crate::solver::minimum_solution;

/// No puzzle can be cleared in fewer taps than this.
pub const MINIMUM_TAP_COUNT: usize = 3;

/// How many boards to try before settling for the best one so far.
const ATTEMPTS: usize = 2000;

/// One board to play. It holds where the board starts, a shortest way to
/// clear it, and how many taps the player gets.
#[derive(Clone, Debug, PartialEq)]
pub struct Puzzle {
    pub number: u32,
    pub start: Board,
    /// Taps that clear `start`, as few as possible.
    pub solution: Vec<usize>,
    pub allowance: usize,
}

impl Puzzle {
    /// Builds board `number` from `seed` by tapping `tap_count` cells
    /// backwards on a clear board. The solver then finds the fewest taps
    /// that clear it, which may be fewer than `tap_count`.
    pub fn generate_with_tap_count(number: u32, tap_count: usize, seed: u64) -> Puzzle {
        let mut rng = SplitMix64::new(seed ^ (number as u64).wrapping_mul(0xD6E8_FEB8_6659_FD93));
        let tap_count = tap_count.max(1);
        let mut fallback: Option<Puzzle> = None;
        let mut fallback_minimum = 0;

        for _ in 0..ATTEMPTS {
            let mut taps: Vec<usize> = (0..CELL_COUNT).collect();
            rng.shuffle(&mut taps);
            taps.truncate(tap_count);

            let mut board = Board::new();
            for tap in taps {
                board.untap(tap);
            }
            if board.is_clear() || board.non_zero_count() < (2 * tap_count).min(8) {
                continue;
            }

            let solution =
                minimum_solution(&board).expect("taps built this board, so taps clear it");
            let minimum = solution.len();
            let puzzle = Puzzle {
                number,
                start: board,
                solution,
                allowance: minimum + slack_for_minimum(minimum),
            };

            if minimum >= MINIMUM_TAP_COUNT.max(tap_count - 1) {
                return puzzle;
            }
            if minimum > fallback_minimum {
                fallback_minimum = minimum;
                fallback = Some(puzzle);
            }
        }

        match fallback {
            Some(puzzle) => puzzle,
            None => Puzzle::generate_with_tap_count(number, tap_count, seed.wrapping_add(1)),
        }
    }

    /// Replays the stored solution from the start board.
    pub fn solution_clears_board(&self) -> bool {
        let mut board = self.start;
        for &tap in &self.solution {
            board.tap(tap);
        }
        board.is_clear()
    }

    /// The tap count that earns the par star: the length of the stored
    /// solution, which is the fewest taps that clear the board.
    pub fn par(&self) -> usize {
        self.solution.len()
    }
}

/// Extra taps on top of the fewest possible. Boards that need 4 taps or
/// fewer get none. Longer ones get a little room, because nobody finds the
/// shortest way through a 10-tap board by eye.
pub fn slack_for_minimum(minimum: usize) -> usize {
    if minimum <= 4 { 0 } else { (minimum - 2) / 3 }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_same_seed_builds_the_same_puzzle() {
        let a = Puzzle::generate_with_tap_count(8, 6, 1234);
        let b = Puzzle::generate_with_tap_count(8, 6, 1234);
        let c = Puzzle::generate_with_tap_count(8, 6, 1235);
        assert_eq!(a, b);
        assert_ne!(a, c);
    }

    #[test]
    fn every_puzzle_can_be_cleared_within_its_allowance() {
        let mut rng = SplitMix64::new(99);
        for number in 1..=60 {
            let tap_count = 3 + (number as usize % 8);
            let puzzle = Puzzle::generate_with_tap_count(number, tap_count, rng.next_u64());
            assert!(puzzle.solution_clears_board());
            let minimum = minimum_solution(&puzzle.start).unwrap().len();
            assert_eq!(puzzle.solution.len(), minimum);
            assert!(minimum >= MINIMUM_TAP_COUNT);
            assert!(minimum <= tap_count);
            assert_eq!(puzzle.allowance, minimum + slack_for_minimum(minimum));
        }
    }

    #[test]
    fn slack_is_exact_for_small_boards_and_grows_gently() {
        let expected = [0, 0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4];
        for (i, slack) in expected.into_iter().enumerate() {
            assert_eq!(slack_for_minimum(i + 1), slack);
        }
    }
}
