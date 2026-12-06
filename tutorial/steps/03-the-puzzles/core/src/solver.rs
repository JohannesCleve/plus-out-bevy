use crate::board::{Board, CELL_COUNT, SIZE};

/// Every way to tap the top row: 4 choices for each of its 5 cells.
const TOP_ROWS: usize = 4 * 4 * 4 * 4 * 4;

/// A shortest list of taps that clears `start`, in cell index order, or
/// `None` if no list of taps clears it.
pub fn minimum_solution(start: &Board) -> Option<Vec<usize>> {
    let mut best: Option<[u8; CELL_COUNT]> = None;
    let mut best_sum = usize::MAX;

    for top in 0..TOP_ROWS {
        // How many times to tap each cell, 0 to 3.
        let mut taps = [0u8; CELL_COUNT];
        let mut rest = top;
        for tap in &mut taps[..SIZE] {
            *tap = (rest % 4) as u8;
            rest /= 4;
        }

        for row in 0..SIZE - 1 {
            for column in 0..SIZE {
                let value = partial(start, &taps, row, column);
                taps[(row + 1) * SIZE + column] = ((4 - value % 4) % 4) as u8;
            }
        }

        let mut last_row_clear = true;
        for column in 0..SIZE {
            if !partial(start, &taps, SIZE - 1, column).is_multiple_of(4) {
                last_row_clear = false;
            }
        }
        if !last_row_clear {
            continue;
        }

        let mut sum = 0;
        for count in taps {
            sum += count as usize;
        }
        if sum < best_sum {
            best_sum = sum;
            best = Some(taps);
        }
    }

    let best = best?;
    let mut solution = Vec::new();
    for (cell, count) in best.into_iter().enumerate() {
        for _ in 0..count {
            solution.push(cell);
        }
    }
    Some(solution)
}

/// The value of cell (row, column) after every tap except the one in the
/// row below.
fn partial(start: &Board, taps: &[u8; CELL_COUNT], row: usize, column: usize) -> u32 {
    let index = row * SIZE + column;
    let mut value = start.cell(index) as u32 + taps[index] as u32;
    if column > 0 {
        value += taps[index - 1] as u32;
    }
    if column < SIZE - 1 {
        value += taps[index + 1] as u32;
    }
    if row > 0 {
        value += taps[index - SIZE] as u32;
    }
    value
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::rng::SplitMix64;

    #[test]
    fn a_clear_board_needs_no_taps() {
        assert_eq!(minimum_solution(&Board::new()), Some(Vec::new()));
    }

    #[test]
    fn one_tap_backwards_needs_one_tap() {
        let mut board = Board::new();
        board.untap(12);
        assert_eq!(minimum_solution(&board), Some(vec![12]));
    }

    #[test]
    fn solutions_clear_the_board_and_are_never_longer_than_the_taps() {
        let mut rng = SplitMix64::new(7);
        for tap_count in 1..=10 {
            let mut cells: Vec<usize> = (0..CELL_COUNT).collect();
            rng.shuffle(&mut cells);
            cells.truncate(tap_count);
            let mut board = Board::new();
            for cell in cells {
                board.untap(cell);
            }
            let solution = minimum_solution(&board).unwrap();
            assert!(solution.len() <= tap_count);
            for cell in solution {
                board.tap(cell);
            }
            assert!(board.is_clear());
        }
    }
}
