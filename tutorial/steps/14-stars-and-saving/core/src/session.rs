use serde::{Deserialize, Serialize};

use crate::board::{Board, CELL_COUNT};
use crate::puzzle::Puzzle;
use crate::solver::minimum_solution;

/// Where an attempt at a puzzle stands.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Status {
    Playing,
    Won,
    Failed,
}

/// What a hint shows.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Hint {
    /// The next tap of a shortest way to clear the board.
    Tap(usize),
    /// No clear can be reached in the taps left. Undo first.
    OffTrack,
}

/// The stars a cleared board earns. Holding a `Stars` at all means the board
/// was cleared within its allowance, which is the first star.
#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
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

    /// Every star that either `self` or `other` holds.
    pub fn union(self, other: Stars) -> Stars {
        Stars {
            no_undo: self.no_undo || other.no_undo,
            par: self.par || other.par,
        }
    }
}

/// One attempt at a puzzle: the puzzle, the taps made so far, and the board
/// they lead to.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Session {
    puzzle: Puzzle,
    history: Vec<usize>,
    undos_used: usize,
    hints_used: usize,
    board: Board,
}

impl Session {
    pub fn new(puzzle: Puzzle) -> Session {
        let board = puzzle.start;
        Session {
            puzzle,
            history: Vec::new(),
            undos_used: 0,
            hints_used: 0,
            board,
        }
    }

    pub fn puzzle(&self) -> &Puzzle {
        &self.puzzle
    }

    pub fn board(&self) -> &Board {
        &self.board
    }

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

    /// True when `undo` would take back a tap.
    pub fn can_undo(&self) -> bool {
        !self.history.is_empty() && self.status() != Status::Won
    }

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
        self.hints_used = 0;
    }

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
}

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
}
