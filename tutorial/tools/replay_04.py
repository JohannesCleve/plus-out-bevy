"""Replays tutorial chapter 4 from chapter 3's step folder, in the chapter's order.

Every snippet the chapter shows is applied here as an edit, every command the
chapter runs is run here, and its output is saved to OUT/NN-name.txt. With
--write-step, the reader's finished project is copied to steps/04-a-playing-session.
Without it, the reader's files must equal that folder's.

Usage: python3 -I replay_04.py REPO OUT [--write-step]
"""
import pathlib
import shutil
import subprocess
import sys

REPO = pathlib.Path(sys.argv[1])
OUT = pathlib.Path(sys.argv[2])
WRITE_STEP = "--write-step" in sys.argv
WORK = OUT / "plus_out"
STEP = REPO / "tutorial/steps/04-a-playing-session"
shutil.rmtree(OUT, ignore_errors=True)
shutil.copytree(REPO / "tutorial/steps/03-the-puzzles", WORK, ignore=shutil.ignore_patterns("target"))
SRC = WORK / "core/src"
LIB, PUZZLE, SESSION = SRC / "lib.rs", SRC / "puzzle.rs", SRC / "session.rs"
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
    return done.returncode


SESSION_TOP = """use crate::board::{Board, CELL_COUNT};
use crate::puzzle::Puzzle;

/// Where an attempt at a puzzle stands.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Status {
    Playing,
    Won,
    Failed,
}

/// One attempt at a puzzle: the puzzle, the taps made so far, and the board
/// they lead to.
#[derive(Clone, Debug, PartialEq)]
pub struct Session {
    puzzle: Puzzle,
    history: Vec<usize>,
    board: Board,
}
"""
SESSION_NEW = """
impl Session {
    pub fn new(puzzle: Puzzle) -> Session {
        let board = puzzle.start;
        Session {
            puzzle,
            history: Vec::new(),
            board,
        }
    }

    pub fn puzzle(&self) -> &Puzzle {
        &self.puzzle
    }

    pub fn board(&self) -> &Board {
        &self.board
    }
}
"""
SESSION_PLAY = """
    /// Taps left. `tap` refuses a tap once this reaches 0, so the
    /// subtraction never goes below zero.
    pub fn remaining(&self) -> usize {
        self.puzzle.allowance - self.history.len()
    }

    /// A win is checked first, so clearing the board on the last tap wins.
    pub fn status(&self) -> Status {
        if self.board.is_clear() {
            Status::Won
        } else if self.remaining() == 0 {
            Status::Failed
        } else {
            Status::Playing
        }
    }

    /// Taps a cell. Returns false, and changes nothing, unless the game is
    /// still being played and `index` is a cell on the board.
    pub fn tap(&mut self, index: usize) -> bool {
        if self.status() != Status::Playing || index >= CELL_COUNT {
            return false;
        }
        self.board.tap(index);
        self.history.push(index);
        true
    }
"""
SESSION_TESTS = """
#[cfg(test)]
mod tests {
    use super::*;

    fn board_from_untaps(taps: &[usize]) -> Board {
        let mut board = Board::new();
        for &tap in taps {
            board.untap(tap);
        }
        board
    }

    /// Cleared by tapping 0, 12 and 24, with exactly 3 taps allowed.
    fn small_puzzle() -> Puzzle {
        Puzzle {
            number: 1,
            start: board_from_untaps(&[0, 12, 24]),
            solution: vec![0, 12, 24],
            allowance: 3,
        }
    }

    #[test]
    fn clearing_on_the_last_tap_wins() {
        let mut session = Session::new(small_puzzle());
        session.tap(0);
        session.tap(12);
        assert_eq!(session.status(), Status::Playing);
        assert_eq!(session.remaining(), 1);
        assert!(session.tap(24));
        assert_eq!(session.status(), Status::Won);
        assert_eq!(session.remaining(), 0);
    }

    #[test]
    fn running_out_of_taps_fails_and_stops_the_taps() {
        let mut session = Session::new(small_puzzle());
        for cell in [1, 2, 3] {
            session.tap(cell);
        }
        assert_eq!(session.status(), Status::Failed);
        assert!(!session.tap(0));
        assert_eq!(session.history.len(), 3);
    }

    #[test]
    fn a_tap_outside_the_board_is_refused() {
        let mut session = Session::new(small_puzzle());
        assert!(!session.tap(CELL_COUNT));
        assert!(session.history.is_empty());
        assert_eq!(session.remaining(), 3);
    }
}
"""
STATUS_WIN_FIRST = """        if self.board.is_clear() {
            Status::Won
        } else if self.remaining() == 0 {
            Status::Failed
        } else {"""
STATUS_FAIL_FIRST = """        if self.remaining() == 0 {
            Status::Failed
        } else if self.board.is_clear() {
            Status::Won
        } else {"""
UNDO_FIELD = "    undos_used: usize,\n"
UNDO_METHODS = """
    /// Takes back the last tap. Returns false, and counts nothing, when
    /// there's no tap to take back or the board is already won.
    pub fn undo(&mut self) -> bool {
        if self.status() == Status::Won {
            return false;
        }
        let Some(last) = self.history.pop() else {
            return false;
        };
        self.board.untap(last);
        self.undos_used += 1;
        true
    }

    /// Back to the start of the puzzle with every tap, as a new attempt.
    pub fn restart(&mut self) {
        self.history.clear();
        self.board = self.puzzle.start;
        self.undos_used = 0;
    }
"""
UNDO_TESTS = """
    #[test]
    fn undo_takes_back_the_last_tap() {
        let mut session = Session::new(small_puzzle());
        let start = *session.board();
        session.tap(7);
        let after_one = *session.board();
        session.tap(13);
        assert!(session.undo());
        assert_eq!(*session.board(), after_one);
        assert_eq!(session.remaining(), 2);
        assert!(session.undo());
        assert_eq!(*session.board(), start);
        assert!(!session.undo());
        assert_eq!(session.undos_used, 2);
    }

    #[test]
    fn undo_after_a_loss_plays_on() {
        let mut session = Session::new(small_puzzle());
        for cell in [1, 2, 3] {
            session.tap(cell);
        }
        assert!(session.undo());
        assert_eq!(session.status(), Status::Playing);
        assert_eq!(session.remaining(), 1);
    }

    #[test]
    fn a_won_board_stays_won() {
        let mut session = Session::new(small_puzzle());
        for cell in [0, 12, 24] {
            session.tap(cell);
        }
        assert!(!session.undo());
        assert_eq!(session.status(), Status::Won);
    }

    #[test]
    fn restart_begins_a_new_attempt() {
        let mut session = Session::new(small_puzzle());
        session.tap(5);
        session.undo();
        session.tap(6);
        session.restart();
        assert_eq!(*session.board(), session.puzzle().start);
        assert_eq!(session.remaining(), 3);
        assert_eq!(session.undos_used, 0);
    }
"""
HINT_ENUM = """
/// What a hint shows.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Hint {
    /// The next tap of a shortest way to clear the board.
    Tap(usize),
    /// No clear can be reached in the taps left. Undo first.
    OffTrack,
}
"""
HINT_METHOD = """
    /// Shows the next tap of a shortest way to clear the board from here.
    /// Only a hint that names a cell counts. Returns `None` once the game
    /// is over.
    pub fn request_hint(&mut self) -> Option<Hint> {
        if self.status() != Status::Playing {
            return None;
        }
        match minimum_solution(&self.board) {
            Some(solution) if solution.len() <= self.remaining() => {
                self.hints_used += 1;
                Some(Hint::Tap(solution[0]))
            }
            _ => Some(Hint::OffTrack),
        }
    }
"""
HINT_TESTS = """
    #[test]
    fn following_the_hints_clears_the_board() {
        let mut session = Session::new(small_puzzle());
        while session.status() == Status::Playing {
            let Some(Hint::Tap(cell)) = session.request_hint() else {
                panic!("no tap to hint at while playing");
            };
            session.tap(cell);
        }
        assert_eq!(session.status(), Status::Won);
        assert_eq!(session.hints_used, 3);
        assert_eq!(session.request_hint(), None);
    }

    #[test]
    fn an_off_track_hint_is_free() {
        let mut session = Session::new(small_puzzle());
        session.tap(1);
        assert_eq!(session.request_hint(), Some(Hint::OffTrack));
        assert_eq!(session.hints_used, 0);
    }
"""
PAR = """
    /// The tap count that earns the par star: the length of the stored
    /// solution, which is the fewest taps that clear the board.
    pub fn par(&self) -> usize {
        self.solution.len()
    }
"""
STARS_STRUCT = """
/// The stars a cleared board earns. Holding a `Stars` at all means the board
/// was cleared within its allowance, which is the first star.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Stars {
    /// Cleared without an undo.
    pub no_undo: bool,
    /// Cleared in the fewest taps, without a hint.
    pub par: bool,
}

impl Stars {
    /// From 1 to 3.
    pub fn count(&self) -> usize {
        let mut count = 1;
        if self.no_undo {
            count += 1;
        }
        if self.par {
            count += 1;
        }
        count
    }
}
"""
STARS_METHOD = """
    /// The stars this attempt earned, or `None` until the board is cleared.
    pub fn stars(&self) -> Option<Stars> {
        if self.status() != Status::Won {
            return None;
        }
        Some(Stars {
            no_undo: self.undos_used == 0,
            par: self.hints_used == 0 && self.history.len() <= self.puzzle.par(),
        })
    }
"""
STAR_TESTS = """
    /// The same board as `small_puzzle`, with 7 taps allowed.
    fn roomy_puzzle() -> Puzzle {
        Puzzle {
            allowance: 7,
            ..small_puzzle()
        }
    }

    #[test]
    fn a_clean_clear_in_the_fewest_taps_earns_three_stars() {
        let mut session = Session::new(roomy_puzzle());
        session.tap(0);
        session.tap(12);
        assert_eq!(session.stars(), None);
        session.tap(24);
        let stars = session.stars().unwrap();
        assert!(stars.no_undo && stars.par);
        assert_eq!(stars.count(), 3);
    }

    #[test]
    fn extra_taps_lose_only_the_par_star() {
        let mut session = Session::new(roomy_puzzle());
        for cell in [20, 20, 20, 20, 0, 12, 24] {
            session.tap(cell);
        }
        let expected = Stars {
            no_undo: true,
            par: false,
        };
        assert_eq!(session.stars(), Some(expected));
    }

    #[test]
    fn an_undo_loses_only_the_no_undo_star() {
        let mut session = Session::new(roomy_puzzle());
        session.tap(5);
        session.undo();
        for cell in [0, 12, 24] {
            session.tap(cell);
        }
        let expected = Stars {
            no_undo: false,
            par: true,
        };
        assert_eq!(session.stars(), Some(expected));
    }
"""
LIB_FINAL = """mod board;
mod puzzle;
mod rng;
mod session;
mod solver;

pub use board::{Board, CELL_COUNT, MODULUS, SIZE};
pub use puzzle::{MINIMUM_TAP_COUNT, Puzzle, slack_for_minimum};
pub use rng::SplitMix64;
pub use session::{Hint, Session, Stars, Status};
pub use solver::minimum_solution;
"""
CHALLENGE_HINTS = """
    #[test]
    fn following_the_hints_earns_two_stars() {
        let mut session = Session::new(roomy_puzzle());
        while let Some(Hint::Tap(cell)) = session.request_hint() {
            session.tap(cell);
        }
        let expected = Stars {
            no_undo: true,
            par: false,
        };
        assert_eq!(session.stars(), Some(expected));
    }
"""
CHALLENGE_CAN_UNDO = """
    /// True when `undo` would take back a tap.
    pub fn can_undo(&self) -> bool {
        !self.history.is_empty() && self.status() != Status::Won
    }
"""
CHALLENGE_CAN_UNDO_TEST = """
    #[test]
    fn undo_is_possible_only_when_it_would_work() {
        let mut session = Session::new(small_puzzle());
        assert!(!session.can_undo());
        session.tap(0);
        assert!(session.can_undo());
        session.tap(12);
        session.tap(24);
        assert!(!session.can_undo());
    }
"""
BOARD_GETTER_END = "    pub fn board(&self) -> &Board {\n        &self.board\n    }\n"
TAP_END = "        self.history.push(index);\n        true\n    }\n"
RESTART_END = "        self.undos_used = 0;\n"
HINT_END = "            _ => Some(Hint::OffTrack),\n        }\n    }\n"
STATUS_END = "    Failed,\n}\n"
OFF_TRACK_END = "    Tap(usize),\n    /// No clear can be reached in the taps left. Undo first.\n    OffTrack,\n}\n"
TESTS_END = "\n    }\n}\n"
SOLUTION_CLEARS_END = "            board.tap(tap);\n        }\n        board.is_clear()\n    }\n"


def append_tests(snippet):
    text = SESSION.read_text()
    assert text.endswith(TESTS_END)
    SESSION.write_text(text[: -len("}\n")] + snippet + "}\n")


# A session.
SESSION.write_text(SESSION_TOP + SESSION_NEW)
replace(LIB, "mod rng;\nmod solver;\n", "mod rng;\nmod session;\nmod solver;\n")
replace(LIB, "pub use rng::SplitMix64;\n", "pub use rng::SplitMix64;\npub use session::{Session, Status};\n")
run("build-session", "cargo", "build")
edit(SESSION, BOARD_GETTER_END, SESSION_PLAY)
SESSION.write_text(SESSION.read_text() + SESSION_TESTS)
run("test-session", "cargo", "test")
replace(SESSION, STATUS_WIN_FIRST, STATUS_FAIL_FIRST)
run("test-fail-first", "cargo", "test")
replace(SESSION, STATUS_FAIL_FIRST, STATUS_WIN_FIRST)

# Undo and restart.
edit(SESSION, "    history: Vec<usize>,\n", UNDO_FIELD)
run("build-missing-field", "cargo", "build")
edit(SESSION, "            history: Vec::new(),\n", "            undos_used: 0,\n")
edit(SESSION, TAP_END, UNDO_METHODS)
append_tests(UNDO_TESTS)
run("test-undo", "cargo", "test")

# Hints.
edit(SESSION, STATUS_END, HINT_ENUM)
edit(SESSION, "use crate::puzzle::Puzzle;\n", "use crate::solver::minimum_solution;\n")
edit(SESSION, UNDO_FIELD, "    hints_used: usize,\n")
edit(SESSION, "            undos_used: 0,\n", "            hints_used: 0,\n")
edit(SESSION, RESTART_END, "        self.hints_used = 0;\n")
edit(SESSION, RESTART_END + "        self.hints_used = 0;\n    }\n", HINT_METHOD)
replace(LIB, "pub use session::{Session, Status};\n", "pub use session::{Hint, Session, Status};\n")
append_tests(HINT_TESTS)
run("test-hint", "cargo", "test")
replace(SESSION, "            _ => Some(Hint::OffTrack),\n", "")
run("build-no-wildcard", "cargo", "build")
edit(SESSION, "                Some(Hint::Tap(solution[0]))\n            }\n", "            _ => Some(Hint::OffTrack),\n")

# Stars.
edit(PUZZLE, SOLUTION_CLEARS_END, PAR)
edit(SESSION, OFF_TRACK_END, STARS_STRUCT)
edit(SESSION, HINT_END, STARS_METHOD)
replace(LIB, "pub use session::{Hint, Session, Status};\n", "pub use session::{Hint, Session, Stars, Status};\n")
assert LIB.read_text().endswith(LIB_FINAL), LIB.read_text()
append_tests(STAR_TESTS)
run("test-stars", "cargo", "test")
run("clippy", "cargo", "clippy")
run("fmt-check", "cargo", "fmt", "--check")

if WRITE_STEP:
    shutil.rmtree(STEP, ignore_errors=True)
    shutil.copytree(WORK, STEP, ignore=shutil.ignore_patterns("target"))
    print("wrote", STEP)
for name in ["board.rs", "lib.rs", "rng.rs", "solver.rs", "puzzle.rs", "session.rs"]:
    print(name, "matches the step folder:", (SRC / name).read_text() == (STEP / "core/src" / name).read_text())

# Make it yours, both answers, then put the file back.
kept = SESSION.read_text()
append_tests(CHALLENGE_HINTS)
run("challenge-hints", "cargo", "test", "following_the_hints")
SESSION.write_text(kept)
edit(SESSION, TAP_END, CHALLENGE_CAN_UNDO)
append_tests(CHALLENGE_CAN_UNDO_TEST)
run("challenge-can-undo", "cargo", "test", "undo_is_possible")
run("challenge-clippy", "cargo", "clippy")
SESSION.write_text(kept)
