//! The rules of Plus Out. The board is 5x5 and holds values 0 to 3. A tap
//! adds 1 (mod 4) to a cell and its orthogonal neighbours. The goal is to
//! clear the board within a tap allowance.

mod board;
mod puzzle;
mod rng;
mod session;
mod solver;

pub use board::{Board, CELL_COUNT, MODULUS, SIZE};
pub use puzzle::{MINIMUM_TAP_COUNT, Puzzle, slack_for_minimum};
pub use rng::SplitMix64;
pub use session::{Hint, Session, Stars, Status};
pub use solver::minimum_solution;
