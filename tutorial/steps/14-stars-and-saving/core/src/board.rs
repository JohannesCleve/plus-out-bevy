use serde::{Deserialize, Serialize};

pub const SIZE: usize = 5;
pub const CELL_COUNT: usize = SIZE * SIZE;
pub const MODULUS: u8 = 4;

/// A 5x5 board of values 0 to 3. Cell index is `row * 5 + column`.
#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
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

    /// A tap backwards. Subtracts 1 (mod 4) from the plus-shaped group.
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

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_board_has_25_cells() {
        assert_eq!(CELL_COUNT, 25);
    }

    #[test]
    fn a_value_wraps_from_3_back_to_0() {
        assert_eq!((3 + 1) % MODULUS, 0);
    }

    #[test]
    fn a_new_board_is_clear() {
        let board = Board::new();
        for index in 0..CELL_COUNT {
            assert_eq!(board.cell(index), 0);
        }
        assert!(board.is_clear());
    }

    #[test]
    fn group_sizes_and_edges() {
        assert_eq!(Board::group(0), vec![0, 1, 5]);
        assert_eq!(Board::group(24), vec![19, 23, 24]);
        assert_eq!(Board::group(2), vec![1, 2, 3, 7]);
        assert_eq!(Board::group(14), vec![9, 13, 14, 19]);
        assert_eq!(Board::group(12), vec![7, 11, 12, 13, 17]);
    }

    #[test]
    fn corner_tap_changes_only_three_cells() {
        let mut board = Board::new();
        board.tap(0);
        assert_eq!(board.non_zero_count(), 3);
        assert_eq!(board.cell(0), 1);
        assert_eq!(board.cell(1), 1);
        assert_eq!(board.cell(5), 1);
    }

    #[test]
    fn right_edge_does_not_wrap() {
        let mut board = Board::new();
        board.tap(9);
        assert_eq!(board.non_zero_count(), 4);
        assert_eq!(board.cell(10), 0);
    }

    #[test]
    fn a_cell_counts_1_2_3_then_0() {
        let mut board = Board::new();
        let mut seen = Vec::new();
        for _ in 0..5 {
            board.tap(12);
            seen.push(board.cell(12));
        }
        assert_eq!(seen, vec![1, 2, 3, 0, 1]);
    }

    #[test]
    fn tapping_four_times_restores_board() {
        let mut start = Board::new();
        for index in [0, 7, 12, 12, 18, 24] {
            start.tap(index);
        }
        for index in 0..CELL_COUNT {
            let mut board = start;
            for _ in 0..4 {
                board.tap(index);
            }
            assert_eq!(board, start);
        }
    }

    #[test]
    fn untap_turns_a_clear_plus_into_3s() {
        let mut board = Board::new();
        board.untap(12);
        for index in Board::group(12) {
            assert_eq!(board.cell(index), 3);
        }
        assert_eq!(board.non_zero_count(), 5);
    }

    #[test]
    fn untap_undoes_tap() {
        let mut start = Board::new();
        for index in [3, 12, 12, 20] {
            start.tap(index);
        }
        for index in 0..CELL_COUNT {
            let mut board = start;
            board.tap(index);
            board.untap(index);
            assert_eq!(board, start);
        }
    }
}
