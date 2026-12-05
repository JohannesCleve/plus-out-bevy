use serde::{Deserialize, Serialize};

use crate::error::LoadError;

pub const SIZE: usize = 5;
pub const CELL_COUNT: usize = SIZE * SIZE;
pub const MODULUS: u8 = 4;

/// A 5x5 board of values 0 to 3. Cell index is `row * 5 + column`.
///
/// Saved as a plain list of 25 numbers. Loading checks the length and the
/// values, so a `Board` always holds a legal position.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[serde(try_from = "Vec<u8>", into = "Vec<u8>")]
pub struct Board {
    cells: [u8; CELL_COUNT],
}

impl Board {
    /// A clear board, where every cell is 0.
    pub fn new() -> Board {
        Board {
            cells: [0; CELL_COUNT],
        }
    }

    /// Returns `None` if any value is above 3.
    pub fn from_cells(cells: [u8; CELL_COUNT]) -> Option<Board> {
        for value in cells {
            if value >= MODULUS {
                return None;
            }
        }
        Some(Board { cells })
    }

    /// The cells touched by a tap at `index`. That is the cell itself plus
    /// its orthogonal neighbours, in index order. Edges do not wrap.
    pub fn group(index: usize) -> Vec<usize> {
        let row = index / SIZE;
        let column = index % SIZE;
        let mut group = Vec::new();
        if row > 0 {
            group.push(index - SIZE);
        }
        if column > 0 {
            group.push(index - 1);
        }
        group.push(index);
        if column < SIZE - 1 {
            group.push(index + 1);
        }
        if row < SIZE - 1 {
            group.push(index + SIZE);
        }
        group
    }

    pub fn cell(&self, index: usize) -> u8 {
        self.cells[index]
    }

    pub fn cells(&self) -> [u8; CELL_COUNT] {
        self.cells
    }

    pub fn is_clear(&self) -> bool {
        self.non_zero_count() == 0
    }

    pub fn non_zero_count(&self) -> usize {
        let mut count = 0;
        for value in self.cells {
            if value != 0 {
                count += 1;
            }
        }
        count
    }

    /// Adds 1 (mod 4) to the plus-shaped group.
    pub fn tap(&mut self, index: usize) {
        for i in Board::group(index) {
            self.cells[i] = (self.cells[i] + 1) % MODULUS;
        }
    }

    /// The inverse of `tap`. Subtracts 1 (mod 4) from the plus-shaped group.
    pub fn untap(&mut self, index: usize) {
        for i in Board::group(index) {
            self.cells[i] = (self.cells[i] + MODULUS - 1) % MODULUS;
        }
    }
}

impl Default for Board {
    fn default() -> Board {
        Board::new()
    }
}

impl TryFrom<Vec<u8>> for Board {
    type Error = LoadError;

    fn try_from(raw: Vec<u8>) -> Result<Board, LoadError> {
        let cells: [u8; CELL_COUNT] = match raw.try_into() {
            Ok(cells) => cells,
            Err(_) => return Err(LoadError::InvalidBoard),
        };
        Board::from_cells(cells).ok_or(LoadError::InvalidBoard)
    }
}

impl From<Board> for Vec<u8> {
    fn from(board: Board) -> Vec<u8> {
        board.cells.to_vec()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::rng::SplitMix64;

    fn random_board(rng: &mut SplitMix64) -> Board {
        let mut cells = [0; CELL_COUNT];
        for cell in cells.iter_mut() {
            *cell = rng.below(4) as u8;
        }
        Board::from_cells(cells).unwrap()
    }

    #[test]
    fn group_sizes_and_edges() {
        assert_eq!(Board::group(0), vec![0, 1, 5]);
        assert_eq!(Board::group(4), vec![3, 4, 9]);
        assert_eq!(Board::group(20), vec![15, 20, 21]);
        assert_eq!(Board::group(24), vec![19, 23, 24]);
        assert_eq!(Board::group(2), vec![1, 2, 3, 7]);
        assert_eq!(Board::group(10), vec![5, 10, 11, 15]);
        assert_eq!(Board::group(14), vec![9, 13, 14, 19]);
        assert_eq!(Board::group(12), vec![7, 11, 12, 13, 17]);
        for i in [6, 7, 8, 11, 13, 16, 17, 18] {
            assert_eq!(Board::group(i).len(), 5);
        }
    }

    #[test]
    fn corner_tap_changes_only_three_cells() {
        let mut b = Board::new();
        b.tap(0);
        assert_eq!(b.non_zero_count(), 3);
        assert!(b.cell(0) == 1 && b.cell(1) == 1 && b.cell(5) == 1);
        assert!(b.cell(4) == 0 && b.cell(20) == 0);
    }

    #[test]
    fn right_edge_does_not_wrap() {
        let mut b = Board::new();
        b.tap(9);
        assert!(b.cell(9) == 1 && b.cell(4) == 1 && b.cell(14) == 1 && b.cell(8) == 1);
        assert!(b.cell(5) == 0 && b.cell(10) == 0);
        assert_eq!(b.non_zero_count(), 4);
    }

    #[test]
    fn modular_cycle_and_active_zeros() {
        let mut b = Board::new();
        let mut seen = Vec::new();
        for _ in 0..5 {
            b.tap(12);
            seen.push(b.cell(12));
        }
        assert_eq!(seen, vec![1, 2, 3, 0, 1]);

        let mut c = Board::new();
        for _ in 0..4 {
            c.tap(12);
        }
        assert!(c.is_clear());
        c.tap(11);
        assert!(c.cell(11) == 1 && c.cell(12) == 1);
    }

    #[test]
    fn tapping_four_times_restores_board() {
        let mut rng = SplitMix64::new(7);
        for _ in 0..200 {
            let start = random_board(&mut rng);
            for cell in 0..CELL_COUNT {
                let mut b = start;
                for _ in 0..4 {
                    b.tap(cell);
                }
                assert_eq!(b, start);
            }
        }
    }

    #[test]
    fn untap_is_exact_inverse() {
        let mut cells = [0; CELL_COUNT];
        for (i, cell) in cells.iter_mut().enumerate() {
            *cell = (i % 4) as u8;
        }
        let mut b = Board::from_cells(cells).unwrap();
        let original = b;
        for cell in [0, 4, 12, 24, 7] {
            b.tap(cell);
            b.untap(cell);
        }
        assert_eq!(b, original);
    }

    #[test]
    fn forward_scramble_is_not_undone_by_forward_taps() {
        // Why generation uses inverse taps: scrambling with N forward taps and
        // replaying the same N forward taps adds 2 to every touched cell.
        let mut b = Board::new();
        for cell in [12, 6] {
            b.tap(cell);
        }
        for cell in [12, 6] {
            b.tap(cell);
        }
        assert!(!b.is_clear());
    }

    #[test]
    fn invalid_boards_are_rejected() {
        assert_eq!(Board::from_cells([4; CELL_COUNT]), None);
        assert!(serde_json::from_str::<Board>(&format!("{:?}", vec![0; 24])).is_err());
        assert!(serde_json::from_str::<Board>(&format!("{:?}", vec![4; 25])).is_err());
    }

    #[test]
    fn board_round_trips_as_a_plain_list() {
        let mut b = Board::new();
        b.untap(0);
        let json = serde_json::to_string(&b).unwrap();
        assert!(json.starts_with("[3,3,0,0,0,3,"));
        assert_eq!(serde_json::from_str::<Board>(&json).unwrap(), b);
    }
}
