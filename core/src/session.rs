use serde::{Deserialize, Serialize};

use crate::board::{Board, CELL_COUNT};
use crate::error::LoadError;
use crate::puzzle::Puzzle;
use crate::solver::minimum_solution;

/// Stars earned on a cleared board. Holding a `Stars` at all means the board
/// was cleared within the allowance, which is the first star, so a board that
/// was not cleared has `Option<Stars>` set to `None`.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub struct Stars {
    /// Cleared without pressing Undo during the attempt.
    pub no_undo: bool,
    /// Cleared in the minimum number of taps, without a hint.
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

    /// Every star held by either value.
    pub fn union(self, other: Stars) -> Stars {
        Stars {
            no_undo: self.no_undo || other.no_undo,
            par: self.par || other.par,
        }
    }
}

/// What a hint reveals.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Hint {
    /// A cell worth tapping next on a shortest path to a clear.
    Tap(usize),
    /// No clear is reachable in the remaining taps from here. Undo first.
    OffTrack,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Status {
    Playing,
    Won,
    Failed,
}

/// What one tap did, for animating it.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct TapOutcome {
    pub index: usize,
    /// The tapped cell and its neighbours.
    pub affected: Vec<usize>,
    /// Cells that went from non-zero to zero on this tap.
    pub became_zero: Vec<usize>,
    pub status: Status,
}

/// One attempt at a puzzle. It holds the puzzle, the taps made so far, and
/// the board they produce. The board is always the result of replaying the
/// history, so undo and save and resume cannot drift out of step.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(try_from = "SessionSave", into = "SessionSave")]
pub struct Session {
    puzzle: Puzzle,
    history: Vec<usize>,
    undos_used: usize,
    hints_used: usize,
    board: Board,
}

/// What a save stores. The board is left out because the history rebuilds it.
#[derive(Serialize, Deserialize)]
struct SessionSave {
    puzzle: Puzzle,
    history: Vec<usize>,
    #[serde(default)]
    undos_used: usize,
    #[serde(default)]
    hints_used: usize,
}

impl TryFrom<SessionSave> for Session {
    type Error = LoadError;

    fn try_from(save: SessionSave) -> Result<Session, LoadError> {
        let mut session = Session::new(save.puzzle);
        for tap in save.history {
            if session.tap(tap).is_none() {
                return Err(LoadError::InvalidHistory);
            }
        }
        session.undos_used = save.undos_used;
        session.hints_used = save.hints_used;
        Ok(session)
    }
}

impl From<Session> for SessionSave {
    fn from(session: Session) -> SessionSave {
        SessionSave {
            puzzle: session.puzzle,
            history: session.history,
            undos_used: session.undos_used,
            hints_used: session.hints_used,
        }
    }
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

    pub fn history(&self) -> &[usize] {
        &self.history
    }

    pub fn board(&self) -> &Board {
        &self.board
    }

    /// Undos pressed during this attempt. Restart begins a new attempt.
    pub fn undos_used(&self) -> usize {
        self.undos_used
    }

    /// Hints revealed during this attempt. Any hint forfeits the par star.
    pub fn hints_used(&self) -> usize {
        self.hints_used
    }

    /// Stars for this attempt, or `None` until the board is cleared.
    pub fn stars(&self) -> Option<Stars> {
        if self.status() != Status::Won {
            return None;
        }
        Some(Stars {
            no_undo: self.undos_used == 0,
            par: self.hints_used == 0 && self.history.len() <= self.puzzle.par(),
        })
    }

    /// Taps left. A tap is refused once this reaches 0, so the subtraction
    /// cannot go below zero.
    pub fn remaining(&self) -> usize {
        self.puzzle.allowance - self.history.len()
    }

    /// Victory is checked before failure, so clearing on the last tap wins.
    pub fn status(&self) -> Status {
        if self.board.is_clear() {
            Status::Won
        } else if self.remaining() == 0 {
            Status::Failed
        } else {
            Status::Playing
        }
    }

    pub fn can_undo(&self) -> bool {
        !self.history.is_empty() && self.status() != Status::Won
    }

    /// Returns `None`, and changes nothing, unless the game is still being
    /// played and `index` is a cell on the board.
    pub fn tap(&mut self, index: usize) -> Option<TapOutcome> {
        if self.status() != Status::Playing || index >= CELL_COUNT {
            return None;
        }
        self.board.tap(index);
        self.history.push(index);

        let affected = Board::group(index);
        let mut became_zero = Vec::new();
        for &cell in &affected {
            // A tap adds 1, so a cell that is 0 now was 3 before.
            if self.board.cell(cell) == 0 {
                became_zero.push(cell);
            }
        }
        Some(TapOutcome {
            index,
            affected,
            became_zero,
            status: self.status(),
        })
    }

    /// Reveals the next tap of a shortest solution from the current board.
    /// Counts as a hint only when it points at a cell. Returns `None` once
    /// the game is over.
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

    /// Takes back the last tap. Returns false, and counts nothing, when there
    /// is no tap to take back or the board is already won.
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

    /// Back to the start of the puzzle with the full allowance, as a new
    /// attempt.
    pub fn restart(&mut self) {
        self.history.clear();
        self.board = self.puzzle.start;
        self.undos_used = 0;
        self.hints_used = 0;
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::rng::SplitMix64;
    use serde_json::Value;

    const ALL_STARS: Stars = Stars {
        no_undo: true,
        par: true,
    };

    fn board_from_untaps(taps: &[usize]) -> Board {
        let mut b = Board::new();
        for &t in taps {
            b.untap(t);
        }
        b
    }

    /// Solved by taps 0, 12, 24 in any order, with an allowance of exactly 3.
    fn small_puzzle() -> Puzzle {
        Puzzle {
            number: 1,
            start: board_from_untaps(&[0, 12, 24]),
            solution: vec![0, 12, 24],
            allowance: 3,
        }
    }

    fn round_trip(session: &Session) -> Session {
        let json = serde_json::to_string(session).unwrap();
        serde_json::from_str(&json).unwrap()
    }

    #[test]
    fn win_on_final_allowed_tap_is_not_failure() {
        let mut s = Session::new(small_puzzle());
        s.tap(0);
        s.tap(12);
        assert!(s.status() == Status::Playing && s.remaining() == 1);
        let outcome = s.tap(24).unwrap();
        assert_eq!(outcome.status, Status::Won);
        assert!(s.status() == Status::Won && s.remaining() == 0);
    }

    #[test]
    fn failing_on_final_tap_and_retry_keeps_puzzle() {
        let puzzle = small_puzzle();
        let mut s = Session::new(puzzle.clone());
        s.tap(1);
        s.tap(2);
        s.tap(3);
        assert!(s.status() == Status::Failed && s.remaining() == 0);
        assert_eq!(s.tap(0), None);
        s.restart();
        assert!(*s.puzzle() == puzzle && *s.board() == puzzle.start);
        assert_eq!(s.remaining(), puzzle.allowance);
        assert!(s.history().is_empty() && s.status() == Status::Playing);
    }

    #[test]
    fn tap_outside_the_board_is_refused() {
        let mut s = Session::new(small_puzzle());
        assert_eq!(s.tap(CELL_COUNT), None);
        assert!(s.history().is_empty());
    }

    #[test]
    fn undo_restores_board_and_allowance() {
        let mut s = Session::new(small_puzzle());
        let start = *s.board();
        s.tap(7);
        let after_one = *s.board();
        s.tap(13);
        assert_eq!(s.remaining(), 1);
        assert!(s.undo() && *s.board() == after_one && s.remaining() == 2);
        assert!(s.undo() && *s.board() == start && s.remaining() == 3);
        assert!(!s.undo());
    }

    #[test]
    fn undo_out_of_failed_state_resumes_play() {
        let mut s = Session::new(small_puzzle());
        s.tap(1);
        s.tap(2);
        s.tap(3);
        assert_eq!(s.status(), Status::Failed);
        assert!(s.undo() && s.status() == Status::Playing && s.remaining() == 1);
    }

    #[test]
    fn no_undo_after_win() {
        let mut s = Session::new(small_puzzle());
        for t in [0, 12, 24] {
            s.tap(t);
        }
        let undone = s.undo();
        assert!(s.status() == Status::Won && !s.can_undo() && !undone);
    }

    #[test]
    fn became_zero_reported() {
        let puzzle = Puzzle {
            number: 1,
            start: board_from_untaps(&[12]),
            solution: vec![12],
            allowance: 1,
        };
        let mut s = Session::new(puzzle);
        let outcome = s.tap(12).unwrap();
        assert_eq!(outcome.became_zero, vec![7, 11, 12, 13, 17]);
        assert_eq!(outcome.status, Status::Won);
    }

    #[test]
    fn save_and_resume_exact_state() {
        let puzzle = Puzzle::generate(7, 42);
        let mut s = Session::new(puzzle.clone());
        s.tap(3);
        s.tap(14);
        s.tap(20);
        s.undo();
        s.tap(9);
        let restored = round_trip(&s);
        assert_eq!(restored, s);
        assert_eq!(restored.board(), s.board());
        assert_eq!(restored.remaining(), s.remaining());
        assert_eq!(restored.history(), s.history());
        let mut again = restored;
        let results = [again.undo(), again.undo(), again.undo(), again.undo()];
        assert_eq!(results, [true, true, true, false]);
        assert_eq!(*again.board(), puzzle.start);
    }

    #[test]
    fn save_stores_no_board() {
        let s = Session::new(small_puzzle());
        let json = serde_json::to_value(&s).unwrap();
        assert!(json.get("board").is_none());
        assert!(json.get("history").is_some());
    }

    #[test]
    fn corrupt_save_is_rejected() {
        let puzzle = Puzzle::generate(2, 1);
        let good = serde_json::to_value(Session::new(puzzle)).unwrap();

        let mut bad_tap = good.clone();
        bad_tap["history"] = Value::from(vec![99]);
        assert!(serde_json::from_value::<Session>(bad_tap).is_err());

        let mut too_long = good.clone();
        too_long["history"] = Value::from(vec![0; 50]);
        assert!(serde_json::from_value::<Session>(too_long).is_err());

        assert!(serde_json::from_str::<Session>("{}").is_err());
    }

    #[test]
    fn negative_counts_are_rejected() {
        let good = serde_json::to_value(Session::new(small_puzzle())).unwrap();
        for key in ["undos_used", "hints_used"] {
            let mut bad = good.clone();
            bad[key] = Value::from(-1);
            assert!(serde_json::from_value::<Session>(bad).is_err(), "{key}");
        }
    }

    /// Cleared by taps 0, 12, 24 (par 3). Allowance 5 leaves room for extra taps.
    fn star_puzzle() -> Puzzle {
        Puzzle {
            number: 4,
            start: board_from_untaps(&[0, 12, 24]),
            solution: vec![0, 12, 24],
            allowance: 5,
        }
    }

    /// Cleared with par 3 but 7 taps. Four extra taps on a far cell cancel
    /// out (mod 4).
    fn cleared_with_extra_taps(undo: bool) -> Session {
        let mut s = Session::new(Puzzle {
            allowance: 9,
            ..star_puzzle()
        });
        if undo {
            s.tap(5);
            s.undo();
        }
        for t in [20, 20, 20, 20, 0, 12, 24] {
            s.tap(t);
        }
        s
    }

    #[test]
    fn three_stars_for_a_minimum_clean_clear() {
        let mut s = Session::new(star_puzzle());
        for t in [0, 12, 24] {
            s.tap(t);
        }
        assert_eq!(s.stars(), Some(ALL_STARS));
        assert_eq!(s.stars().unwrap().count(), 3);
    }

    #[test]
    fn extra_taps_lose_only_the_par() {
        let s = cleared_with_extra_taps(false);
        assert_eq!(s.status(), Status::Won);
        let expected = Stars {
            no_undo: true,
            par: false,
        };
        assert_eq!(s.stars(), Some(expected));
    }

    #[test]
    fn undo_loses_no_undo_but_keeps_par() {
        let mut s = Session::new(star_puzzle());
        s.tap(5);
        s.undo();
        for t in [0, 12, 24] {
            s.tap(t);
        }
        assert_eq!(s.undos_used(), 1);
        let expected = Stars {
            no_undo: false,
            par: true,
        };
        assert_eq!(s.stars(), Some(expected));
    }

    #[test]
    fn undo_plus_extra_taps_is_one_star() {
        let s = cleared_with_extra_taps(true);
        assert_eq!(s.status(), Status::Won);
        let expected = Stars {
            no_undo: false,
            par: false,
        };
        assert_eq!(s.stars(), Some(expected));
        assert_eq!(s.stars().unwrap().count(), 1);
    }

    #[test]
    fn no_stars_until_cleared() {
        let mut s = Session::new(star_puzzle());
        assert_eq!(s.stars(), None);
        s.tap(1);
        assert_eq!(s.stars(), None);
    }

    #[test]
    fn restart_begins_a_clean_attempt() {
        let mut s = Session::new(star_puzzle());
        s.tap(5);
        s.undo();
        assert_eq!(s.undos_used(), 1);
        s.restart();
        assert_eq!(s.undos_used(), 0);
        for t in [0, 12, 24] {
            s.tap(t);
        }
        assert_eq!(s.stars(), Some(ALL_STARS));
    }

    #[test]
    fn failed_undo_does_not_count() {
        let mut s = Session::new(star_puzzle());
        assert!(!s.undo());
        assert_eq!(s.undos_used(), 0);
    }

    #[test]
    fn undo_count_survives_save_and_old_saves_still_load() {
        let mut s = Session::new(star_puzzle());
        s.tap(5);
        s.undo();
        s.tap(1);
        let restored = round_trip(&s);
        assert!(restored == s && restored.undos_used() == 1);

        let mut json = serde_json::to_value(&s).unwrap();
        json.as_object_mut().unwrap().remove("undos_used");
        let old: Session = serde_json::from_value(json).unwrap();
        assert!(old.undos_used() == 0 && old.history() == s.history());
    }

    #[test]
    fn playing_the_stored_solution_of_generated_boards_earns_three_stars() {
        let mut rng = SplitMix64::new(8);
        for number in 1..=60 {
            let mut s = Session::new(Puzzle::generate(number, rng.next_u64()));
            for t in s.puzzle().solution.clone() {
                s.tap(t);
            }
            assert_eq!(s.stars(), Some(ALL_STARS), "board {number}");
        }
    }

    #[test]
    fn following_hints_clears_within_par_but_loses_the_par() {
        let mut rng = SplitMix64::new(12);
        for number in [1, 4, 9, 14] {
            let mut s = Session::new(Puzzle::generate(number, rng.next_u64()));
            let mut taps = 0;
            while s.status() == Status::Playing && taps < 40 {
                let Some(Hint::Tap(cell)) = s.request_hint() else {
                    panic!("no hint on board {number}");
                };
                s.tap(cell);
                taps += 1;
            }
            assert!(
                s.status() == Status::Won && taps == s.puzzle().par(),
                "board {number}"
            );
            assert_eq!(s.hints_used(), taps);
            let expected = Stars {
                no_undo: true,
                par: false,
            };
            assert_eq!(s.stars(), Some(expected));
        }
    }

    #[test]
    fn off_track_boards_get_no_tap_and_no_penalty() {
        let start = board_from_untaps(&[12]);
        let mut s = Session::new(Puzzle {
            number: 1,
            start,
            solution: vec![12],
            allowance: 1,
        });
        s.tap(0);
        assert_eq!(s.status(), Status::Failed);
        assert_eq!(s.request_hint(), None);

        let mut t = Session::new(Puzzle {
            number: 1,
            start,
            solution: vec![12],
            allowance: 2,
        });
        t.tap(0);
        assert_eq!(t.status(), Status::Playing);
        // One tap left. If the board needs more than that, the hint says so.
        let hint = t.request_hint();
        if let Some(Hint::Tap(cell)) = hint {
            t.tap(cell);
            assert_eq!(t.status(), Status::Won);
        } else {
            assert!(hint == Some(Hint::OffTrack) && t.hints_used() == 0);
        }
    }

    #[test]
    fn off_track_hint_is_free() {
        let start = board_from_untaps(&[12]);
        let mut t = Session::new(Puzzle {
            number: 1,
            start,
            solution: vec![12],
            allowance: 2,
        });
        t.tap(0);
        assert_eq!(t.request_hint(), Some(Hint::OffTrack));
        assert_eq!(t.hints_used(), 0);
    }

    #[test]
    fn hints_persist_and_reset_on_restart() {
        let mut s = Session::new(Puzzle::generate(5, 99));
        s.request_hint();
        assert_eq!(s.hints_used(), 1);
        let restored = round_trip(&s);
        assert!(restored == s && restored.hints_used() == 1);
        s.restart();
        assert_eq!(s.hints_used(), 0);

        let mut json = serde_json::to_value(&restored).unwrap();
        json.as_object_mut().unwrap().remove("hints_used");
        let old: Session = serde_json::from_value(json).unwrap();
        assert_eq!(old.hints_used(), 0);
    }

    #[test]
    fn no_hint_once_won() {
        let mut s = Session::new(Puzzle::generate(1, 3));
        for t in s.puzzle().solution.clone() {
            s.tap(t);
        }
        assert!(s.request_hint().is_none() && s.hints_used() == 0);
    }

    #[test]
    fn stars_union_keeps_every_star() {
        let undo_only = Stars {
            no_undo: true,
            par: false,
        };
        let par_only = Stars {
            no_undo: false,
            par: true,
        };
        assert_eq!(undo_only.union(par_only), ALL_STARS);
        assert_eq!(undo_only.union(undo_only), undo_only);
    }
}
