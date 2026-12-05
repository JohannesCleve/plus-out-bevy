use std::fmt;

/// Why a saved value was rejected while loading.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum LoadError {
    /// The board does not have 25 cells, or a cell is above 3.
    InvalidBoard,
    /// The board number is 0, the allowance is outside 1 to 99, or the
    /// solution names a cell that does not exist.
    InvalidPuzzle,
    /// The tap history cannot be replayed on the puzzle.
    InvalidHistory,
    /// The progress book holds two records for the same board.
    DuplicateRecord,
}

impl fmt::Display for LoadError {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        let message = match self {
            LoadError::InvalidBoard => "invalid board",
            LoadError::InvalidPuzzle => "invalid puzzle",
            LoadError::InvalidHistory => "invalid history",
            LoadError::DuplicateRecord => "duplicate board record",
        };
        write!(f, "{message}")
    }
}

impl std::error::Error for LoadError {}
