"""Replays tutorial chapter 3 from chapter 2's step folder, in the chapter's order.

Every snippet the chapter shows is applied here as an edit, every command the
chapter runs is run here, and its output is saved to OUT/NN-name.txt. At the
end the reader's files must equal steps/03-the-puzzles'.

Usage: python3 -I replay_03.py REPO OUT
"""
import pathlib
import shutil
import subprocess
import sys

REPO = pathlib.Path(sys.argv[1])
OUT = pathlib.Path(sys.argv[2])
WORK = OUT / "plus_out"
shutil.rmtree(OUT, ignore_errors=True)
shutil.copytree(REPO / "tutorial/steps/02-the-board", WORK, ignore=shutil.ignore_patterns("target"))
SRC = WORK / "core/src"
BOARD, LIB = SRC / "board.rs", SRC / "lib.rs"
RNG, SOLVER, PUZZLE = SRC / "rng.rs", SRC / "solver.rs", SRC / "puzzle.rs"
runs = 0


def edit(path, anchor, new, before=False):
    text = path.read_text()
    assert text.count(anchor) == 1, f"anchor not unique in {path.name}: {anchor!r}"
    path.write_text(text.replace(anchor, new + anchor if before else anchor + new))


def replace(path, old, new):
    text = path.read_text()
    assert text.count(old) == 1, f"not unique in {path.name}: {old!r}"
    path.write_text(text.replace(old, new))


def run(name, *command):
    global runs
    runs += 1
    done = subprocess.run(command, cwd=WORK, capture_output=True, text=True)
    (OUT / f"{runs:02d}-{name}.txt").write_text(done.stdout + done.stderr)
    snapshot = OUT / "snapshots" / f"{runs:02d}-{name}"
    snapshot.mkdir(parents=True)
    for source in (WORK / "core/src").glob("*.rs"):
        shutil.copy(source, snapshot / source.name)
    return done.returncode


def add_test(path, test):
    """Puts a test, written as the chapter shows it, at the end of the file's tests module."""
    text = path.read_text()
    assert text.endswith("    }\n}\n"), path.name
    indented = "".join("    " + line if line.strip() else line for line in test.splitlines(True))
    path.write_text(text[: -len("}\n")] + "\n" + indented + "}\n")


UNTAP = """
    /// A tap backwards. Subtracts 1 (mod 4) from the plus-shaped group.
    pub fn untap(&mut self, index: usize) {
        for i in Board::group(index) {
            self.cells[i] = (self.cells[i] + MODULUS - 1) % MODULUS;
        }
    }
"""
UNTAP_TESTS = """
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
"""
RNG_FIRST = """/// A small random number generator that always gives the same numbers for
/// the same seed, so a puzzle can be built again from its seed.
pub struct SplitMix64 {
    state: u64,
}

impl SplitMix64 {
    pub fn new(seed: u64) -> SplitMix64 {
        SplitMix64 { state: seed }
    }

    /// The next number, anywhere from 0 to `u64::MAX`.
    pub fn next_u64(&mut self) -> u64 {
        self.state = self.state.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.state;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn same_seed_gives_the_same_numbers() {
        let mut a = SplitMix64::new(42);
        let mut b = SplitMix64::new(42);
        for _ in 0..100 {
            assert_eq!(a.next_u64(), b.next_u64());
        }
    }

    #[test]
    fn matches_the_published_numbers() {
        let mut rng = SplitMix64::new(0);
        assert_eq!(rng.next_u64(), 0xE220_A839_7B1D_CDAF);
        assert_eq!(rng.next_u64(), 0x6E78_9E6A_A1B9_65F4);
    }
}
"""
LIB_RNG = """mod board;
mod rng;

pub use board::{Board, CELL_COUNT, MODULUS, SIZE};
pub use rng::SplitMix64;
"""
BELOW_NAIVE = """
    /// A number from 0 up to, but not including, `bound`.
    pub fn below(&mut self, bound: usize) -> usize {
        self.next_u64() % bound
    }
"""
BELOW = """
    /// A number from 0 up to, but not including, `bound`.
    pub fn below(&mut self, bound: usize) -> usize {
        (self.next_u64() % bound as u64) as usize
    }

    /// Puts `items` in a random order.
    pub fn shuffle(&mut self, items: &mut [usize]) {
        for i in (1..items.len()).rev() {
            let j = self.below(i + 1);
            items.swap(i, j);
        }
    }
"""
RNG_TESTS = """
    #[test]
    fn below_stays_under_the_bound() {
        let mut rng = SplitMix64::new(1);
        for bound in 1..30 {
            for _ in 0..50 {
                assert!(rng.below(bound) < bound);
            }
        }
    }

    #[test]
    fn shuffle_keeps_every_item() {
        let mut rng = SplitMix64::new(2);
        let mut items: Vec<usize> = (0..25).collect();
        rng.shuffle(&mut items);
        assert_ne!(items, (0..25).collect::<Vec<usize>>());
        items.sort();
        assert_eq!(items, (0..25).collect::<Vec<usize>>());
    }
"""
SOLVER_MAIN = """use crate::board::{Board, CELL_COUNT, SIZE};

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
"""
SOLVER_PARTIAL = """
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
"""
SOLVER_TESTS = """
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
"""
PUZZLE_STRUCT = """use crate::board::{Board, CELL_COUNT};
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
"""
PUZZLE_SLACK = """
/// Extra taps on top of the fewest possible. Boards that need 4 taps or
/// fewer get none. Longer ones get a little room, because nobody finds the
/// shortest way through a 10-tap board by eye.
pub fn slack_for_minimum(minimum: usize) -> usize {
    if minimum <= 4 { 0 } else { (minimum - 2) / 3 }
}
"""
PUZZLE_IMPL = """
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
}
"""
PUZZLE_TESTS = """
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
"""
LIB_FINAL = """mod board;
mod puzzle;
mod rng;
mod solver;

pub use board::{Board, CELL_COUNT, MODULUS, SIZE};
pub use puzzle::{MINIMUM_TAP_COUNT, Puzzle, slack_for_minimum};
pub use rng::SplitMix64;
pub use solver::minimum_solution;
"""
TAP_END = "            self.cells[i] = (self.cells[i] + 1) % MODULUS;\n        }\n    }\n"
LAST_TEST_END = "            assert_eq!(board, start);\n        }\n    }\n"
LIB_BODY = "mod board;\n\npub use board::{Board, CELL_COUNT, MODULUS, SIZE};\n"

# Tap backwards.
edit(BOARD, TAP_END, UNTAP)
edit(BOARD, LAST_TEST_END, UNTAP_TESTS)
run("test-untap", "cargo", "test")
replace(BOARD, "(self.cells[i] + MODULUS - 1) % MODULUS", "(self.cells[i] - 1) % MODULUS")
run("test-untap-subtract", "cargo", "test")
replace(BOARD, "(self.cells[i] - 1) % MODULUS", "(self.cells[i] + MODULUS - 1) % MODULUS")

# Random numbers you can repeat.
RNG.write_text(RNG_FIRST)
replace(LIB, LIB_BODY, LIB_RNG)
run("test-rng", "cargo", "test")
edit(RNG, "        z ^ (z >> 31)\n    }\n", BELOW_NAIVE)
run("build-below-naive", "cargo", "build")
replace(RNG, BELOW_NAIVE, BELOW)
edit(RNG, "        assert_eq!(rng.next_u64(), 0x6E78_9E6A_A1B9_65F4);\n    }\n", RNG_TESTS)
run("test-shuffle", "cargo", "test")
replace(RNG, "self.state.wrapping_add(0x9E37_79B9_7F4A_7C15)", "self.state + 0x9E37_79B9_7F4A_7C15")
run("test-rng-plus", "cargo", "test")
replace(RNG, "self.state + 0x9E37_79B9_7F4A_7C15", "self.state.wrapping_add(0x9E37_79B9_7F4A_7C15)")

# The fewest taps.
SOLVER.write_text(SOLVER_MAIN + SOLVER_PARTIAL + SOLVER_TESTS)
replace(LIB, "mod rng;\n", "mod rng;\nmod solver;\n")
replace(LIB, "pub use rng::SplitMix64;\n", "pub use rng::SplitMix64;\npub use solver::minimum_solution;\n")
run("test-solver", "cargo", "test")

# A puzzle.
PUZZLE.write_text(PUZZLE_STRUCT + PUZZLE_IMPL + PUZZLE_SLACK + PUZZLE_TESTS)
replace(LIB, "mod board;\nmod rng;\n", "mod board;\nmod puzzle;\nmod rng;\n")
replace(LIB, "pub use rng::SplitMix64;\n", "pub use puzzle::{MINIMUM_TAP_COUNT, Puzzle, slack_for_minimum};\npub use rng::SplitMix64;\n")
assert LIB.read_text().endswith(LIB_FINAL), LIB.read_text()
run("test-puzzle", "cargo", "test")
run("clippy", "cargo", "clippy")
run("fmt-check", "cargo", "fmt", "--check")

step = REPO / "tutorial/steps/03-the-puzzles/core/src"
for name in ["board.rs", "lib.rs", "rng.rs", "solver.rs", "puzzle.rs"]:
    print(name, "matches the step folder:", (SRC / name).read_text() == (step / name).read_text())

# Make it yours, answer 1, then put the file back.
CHALLENGE_TWO_TAPS = """#[test]
fn two_taps_on_one_cell() {
    let mut board = Board::new();
    board.untap(12);
    board.untap(12);
    assert_eq!(minimum_solution(&board), Some(vec![12, 12]));
}
"""
kept = SOLVER.read_text()
add_test(SOLVER, CHALLENGE_TWO_TAPS)
run("challenge-two-taps", "cargo", "test", "two_taps_on_one_cell")
SOLVER.write_text(kept)

# Make it yours, answer 2, then put the file back.
kept = PUZZLE.read_text()
replace(PUZZLE, "mod tests {\n    use super::*;\n", "mod tests {\n    use super::*;\n    use crate::board::SIZE;\n")
edit(PUZZLE, "            assert_eq!(slack_for_minimum(i + 1), slack);\n        }\n    }\n", """
    #[test]
    fn print_a_puzzle() {
        let puzzle = Puzzle::generate_with_tap_count(1, 3, 7);
        for row in 0..SIZE {
            for column in 0..SIZE {
                print!("{} ", puzzle.start.cell(row * SIZE + column));
            }
            println!();
        }
        println!("solution {:?}, allowance {}", puzzle.solution, puzzle.allowance);
    }
""")
run("challenge-print", "cargo", "test", "print_a_puzzle", "--", "--nocapture")
PUZZLE.write_text(kept)
