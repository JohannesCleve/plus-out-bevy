//! The rules of Plus Out. The board is 5x5 and holds values 0 to 3. A tap
//! adds 1 (mod 4) to a cell and its orthogonal neighbours. The goal is to
//! clear the board within a tap allowance.

mod board;
mod progress;
mod puzzle;
mod rng;
mod session;
mod solver;
mod tier;

pub use board::{Board, CELL_COUNT, MODULUS, SIZE};
pub use progress::{ProgressBook, STARS_TO_UNLOCK};
pub use puzzle::{MINIMUM_TAP_COUNT, Puzzle, slack_for_minimum, tap_count_for_board};
pub use rng::SplitMix64;
pub use session::{Hint, Session, Stars, Status};
pub use solver::minimum_solution;
pub use tier::{BOARDS_PER_TIER, Tier};
