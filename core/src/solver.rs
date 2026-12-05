use crate::board::{Board, CELL_COUNT, SIZE};

/// A shortest list of taps that clears `start`, in cell index order, or
/// `None` if no list of taps clears it. Tap order never matters.
///
/// Trying 1024 top rows is exact. Once rows 0 to r are settled, the only
/// tap that still touches row r is the one directly below it in row r + 1,
/// and it adds exactly 1, which can always be undone mod 4. So the taps on
/// the top row (4^5 = 1024 choices) force every tap below, and a choice works
/// exactly when the last row ends up clear. Trying all of them finds every
/// solution, so the cheapest one is the true minimum.
pub fn minimum_solution(start: &Board) -> Option<Vec<usize>> {
    let mut best: Option<[u8; CELL_COUNT]> = None;
    let mut best_sum = usize::MAX;

    for top in 0..(1 << (2 * SIZE)) {
        let mut taps = [0u8; CELL_COUNT];
        let mut rest = top;
        for tap in taps[..SIZE].iter_mut() {
            *tap = (rest & 3) as u8;
            rest >>= 2;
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
    for (cell, count) in best.iter().enumerate() {
        for _ in 0..*count {
            solution.push(cell);
        }
    }
    Some(solution)
}

/// The value of cell (row, column) from the start board and every tap except
/// the one in the row below.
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

    /// True if some multiset of at most `limit` taps clears the board.
    /// Brute force, only here to check the solver.
    fn can_clear(board: &Board, limit: usize, first: usize) -> bool {
        if board.is_clear() {
            return true;
        }
        if limit == 0 {
            return false;
        }
        for i in first..CELL_COUNT {
            let mut next = *board;
            next.tap(i);
            if can_clear(&next, limit - 1, i) {
                return true;
            }
        }
        false
    }

    #[test]
    fn solver_matches_brute_force_on_small_boards() {
        // For boards built from k taps, the solver's minimum m is at most k,
        // a brute-force search clears within m taps, and none within m - 1.
        let mut rng = SplitMix64::new(11);
        for k in 1..=3 {
            for _ in 0..40 {
                let mut cells: Vec<usize> = (0..CELL_COUNT).collect();
                rng.shuffle(&mut cells);
                let mut b = Board::new();
                for &t in &cells[..k] {
                    b.untap(t);
                }
                if b.is_clear() {
                    continue;
                }
                let m = minimum_solution(&b).unwrap().len();
                assert!(m <= k);
                assert!(can_clear(&b, m, 0));
                assert!(!can_clear(&b, m - 1, 0));
            }
        }
    }

    #[test]
    fn solver_solutions_clear_and_unsolvable_boards_return_none() {
        let mut rng = SplitMix64::new(3);
        let mut solvable = 0;
        let mut unsolvable = 0;
        for _ in 0..300 {
            let mut cells = [0; CELL_COUNT];
            for cell in cells.iter_mut() {
                *cell = rng.below(4) as u8;
            }
            let b = Board::from_cells(cells).unwrap();
            match minimum_solution(&b) {
                Some(solution) => {
                    solvable += 1;
                    let mut c = b;
                    for t in solution {
                        c.tap(t);
                    }
                    assert!(c.is_clear());
                }
                None => unsolvable += 1,
            }
        }
        // The 5x5 mod-4 system is singular, so both kinds must turn up.
        assert!(solvable > 0 && unsolvable > 0);
    }

    #[test]
    fn clear_board_needs_no_taps() {
        assert_eq!(minimum_solution(&Board::new()), Some(Vec::new()));
    }
}
