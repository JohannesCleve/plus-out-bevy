//! The rules of Plus Out. The board is 5x5 and holds values 0 to 3. A tap
//! adds 1 (mod 4) to a cell and its orthogonal neighbours. The goal is to
//! clear the board within a tap allowance.

mod board;
mod error;
mod progress;
mod puzzle;
mod rng;
mod session;
mod solver;
mod tier;

pub use board::{Board, CELL_COUNT, MODULUS, SIZE};
pub use error::LoadError;
pub use progress::{BoardRecord, BoardSlot, ProgressBook, STARS_TO_UNLOCK, TierSummary};
pub use puzzle::{
    MAXIMUM_TAP_COUNT, MINIMUM_TAP_COUNT, Puzzle, repeat_taps_for_board, slack_for_minimum,
    tap_count_for_board,
};
pub use rng::SplitMix64;
pub use session::{Hint, Session, Stars, Status, TapOutcome};
pub use solver::minimum_solution;
pub use tier::{BOARDS_PER_TIER, Tier};
