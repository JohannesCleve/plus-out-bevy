"""Replays tutorial chapter 2 from chapter 1's step folder, in the chapter's order.

Every snippet the chapter shows is applied here as an edit, every command the
chapter runs is run here, and its output is saved to OUT/NN-name.txt. At the
end the reader's board.rs must equal steps/02-the-board's.

Usage: python3 -I replay_02.py REPO OUT
"""
import pathlib
import shutil
import subprocess
import sys

REPO = pathlib.Path(sys.argv[1])
OUT = pathlib.Path(sys.argv[2])
WORK = OUT / "plus_out"
shutil.rmtree(OUT, ignore_errors=True)
shutil.copytree(REPO / "tutorial/steps/01-set-up", WORK, ignore=shutil.ignore_patterns("target"))
BOARD = WORK / "core/src/board.rs"
LIB = WORK / "core/src/lib.rs"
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


STRUCT = """
/// A 5x5 board of values 0 to 3. Cell index is `row * 5 + column`.
pub struct Board {
    cells: [u8; CELL_COUNT],
}
"""
NEW = """
impl Board {
    /// A clear board, where every cell is 0.
    pub fn new() -> Board {
        Board {
            cells: [0; CELL_COUNT],
        }
    }
}
"""
CELL = """
    pub fn cell(&self, index: usize) -> u8 {
        self.cells[index]
    }
"""
TEST_NEW = """
    #[test]
    fn a_new_board_is_clear() {
        let board = Board::new();
        for index in 0..CELL_COUNT {
            assert_eq!(board.cell(index), 0);
        }
    }
"""
GROUP = """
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
"""
TEST_GROUP = """
    #[test]
    fn group_sizes_and_edges() {
        assert_eq!(Board::group(0), vec![0, 1, 5]);
        assert_eq!(Board::group(24), vec![19, 23, 24]);
        assert_eq!(Board::group(2), vec![1, 2, 3, 7]);
        assert_eq!(Board::group(14), vec![9, 13, 14, 19]);
        assert_eq!(Board::group(12), vec![7, 11, 12, 13, 17]);
    }
"""
TAP = """
    /// Adds 1 (mod 4) to the plus-shaped group.
    pub fn tap(&mut self, index: usize) {
        for i in Board::group(index) {
            self.cells[i] = (self.cells[i] + 1) % MODULUS;
        }
    }
"""
COUNTS = """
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
"""
TEST_TAPS = """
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
"""
TEST_FOUR = """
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
"""
DEFAULT = """
impl Default for Board {
    fn default() -> Board {
        Board::new()
    }
}
"""
TESTS_END = "\n#[cfg(test)]\nmod tests {"
LAST_TEST_BODY = "        assert_eq!((3 + 1) % MODULUS, 0);\n    }\n"

edit(BOARD, "pub const MODULUS: u8 = 4;\n", STRUCT)
edit(BOARD, "    cells: [u8; CELL_COUNT],\n}\n", NEW)
replace(BOARD, "            cells: [0; CELL_COUNT],\n        }\n", "            cells: [0; CELL_COUNT],\n        };\n")
run("build-semicolon", "cargo", "build")
replace(BOARD, "            cells: [0; CELL_COUNT],\n        };\n", "            cells: [0; CELL_COUNT],\n        }\n")
replace(LIB, "pub use board::{CELL_COUNT, MODULUS, SIZE};", "pub use board::{Board, CELL_COUNT, MODULUS, SIZE};")
run("test-after-new", "cargo", "test")
edit(BOARD, "            cells: [0; CELL_COUNT],\n        }\n    }\n", CELL)
edit(BOARD, LAST_TEST_BODY, TEST_NEW)
run("test-cell", "cargo", "test")
replace(BOARD, "for index in 0..CELL_COUNT {", "for index in 0..=CELL_COUNT {")
run("test-out-of-bounds", "cargo", "test")
replace(BOARD, "for index in 0..=CELL_COUNT {", "for index in 0..CELL_COUNT {")
edit(BOARD, "            cells: [0; CELL_COUNT],\n        }\n    }\n", GROUP)
edit(BOARD, "            assert_eq!(board.cell(index), 0);\n        }\n    }\n", TEST_GROUP)
run("test-group", "cargo", "test")
replace(BOARD, "        if row > 0 {\n            group.push(index - SIZE);\n        }\n", "        group.push(index - SIZE);\n")
run("test-no-top-check", "cargo", "test")
replace(BOARD, "        group.push(index - SIZE);\n        if column > 0", "        if row > 0 {\n            group.push(index - SIZE);\n        }\n        if column > 0")
edit(BOARD, "        self.cells[index]\n    }\n", TAP)
edit(BOARD, "        self.cells[index]\n    }\n", COUNTS)
replace(BOARD, "            assert_eq!(board.cell(index), 0);\n        }\n    }\n",
        "            assert_eq!(board.cell(index), 0);\n        }\n        assert!(board.is_clear());\n    }\n")
edit(BOARD, "        assert_eq!(Board::group(12), vec![7, 11, 12, 13, 17]);\n    }\n", TEST_TAPS)
run("test-taps", "cargo", "test")
edit(BOARD, "        assert_eq!(seen, vec![1, 2, 3, 0, 1]);\n    }\n", TEST_FOUR)
run("test-four-taps-no-derive", "cargo", "test")
replace(BOARD, "\npub struct Board {", "\n#[derive(Debug, PartialEq)]\npub struct Board {")
run("test-four-taps-no-copy", "cargo", "test")
replace(BOARD, "#[derive(Debug, PartialEq)]", "#[derive(Clone, Copy, Debug, PartialEq)]")
run("test-four-taps", "cargo", "test")
run("clippy-default", "cargo", "clippy")
edit(BOARD, TESTS_END, DEFAULT, before=True)
run("clippy-clean", "cargo", "clippy")
run("fmt-check", "cargo", "fmt", "--check")

final = BOARD.read_text()
expected = (REPO / "tutorial/steps/02-the-board/core/src/board.rs").read_text()
lib_ok = LIB.read_text() == (REPO / "tutorial/steps/02-the-board/core/src/lib.rs").read_text()
print("board.rs matches the step folder:", final == expected)
print("lib.rs matches the step folder:", lib_ok)

CHALLENGE_SIDE_BY_SIDE = """#[test]
fn two_taps_side_by_side() {
    let mut board = Board::new();
    board.tap(12);
    board.tap(13);
    assert_eq!(board.cell(12), 2);
    assert_eq!(board.cell(13), 2);
    assert_eq!(board.non_zero_count(), 8);
}
"""
CHALLENGE_PLUS_OF_3S = """#[test]
fn one_tap_clears_a_plus_of_3s() {
    let mut board = Board::new();
    for _ in 0..3 {
        board.tap(12);
    }
    assert_eq!(board.non_zero_count(), 5);
    assert_eq!(board.cell(12), 3);
    board.tap(12);
    assert!(board.is_clear());
}
"""
add_test(BOARD, CHALLENGE_SIDE_BY_SIDE)
add_test(BOARD, CHALLENGE_PLUS_OF_3S)
run("challenge-tests", "cargo", "test")
BOARD.write_text(final)
