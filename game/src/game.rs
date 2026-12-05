//! The game on the table. Owns the rules session and is the only module
//! that can change it.
//!
//! Everyone else:
//!   - asks for a change with `commands.trigger(Action::..)`,
//!   - asks `game.allows(action)` to know whether a button should be live,
//!   - reads state from `Res<Game>`, in systems that run when
//!     `resource_changed::<Game>` is true.
//!
//! Hides:
//!   - what the player may do right now,
//!   - how long a hint stays valid,
//!   - how a seed makes a puzzle.

use bevy::prelude::*;
use plus_out_core::{CELL_COUNT, Hint, Puzzle, Session, Status};

/// A request to change the game. The whole write interface of this module.
///
/// A request the game does not allow right now (a tap after the win, an
/// undo with no history) changes nothing. `Game::allows` says which those are.
#[derive(Event, Clone, Copy, Debug, PartialEq, Eq)]
pub enum Action {
    /// Tap the cell with this index (row * 5 + column).
    Tap(usize),
    Undo,
    Hint,
    /// Start the board on the table again. Also "retry" and "try again".
    Restart,
}

/// All rules state of the running game. Its fields are private, so no
/// other module can change it.
///
/// Invariant: `hint` is `Some` only while the session is being played, and
/// only for the exact position it was asked for.
#[derive(Resource)]
pub struct Game {
    session: Session,
    hint: Option<Hint>,
}

impl Default for Game {
    /// Seed 0, so every reader of the tutorial sees the same boards.
    fn default() -> Game {
        Game::new(0)
    }
}

impl Game {
    /// Board 1 on the table.
    pub fn new(seed: u64) -> Game {
        Game {
            session: Session::new(Puzzle::generate(1, seed)),
            hint: None,
        }
    }

    pub fn session(&self) -> &Session {
        &self.session
    }

    /// The hint to show right now, if any.
    pub fn hint(&self) -> Option<Hint> {
        self.hint
    }

    /// Whether `action` would change the game right now.
    ///
    /// The one statement of what the player may do. `apply` refuses whatever
    /// this refuses, and `controls.rs` greys its buttons out from the same
    /// answer, so a button can never offer what the game would turn down.
    pub fn allows(&self, action: Action) -> bool {
        let playing = self.session.status() == Status::Playing;
        match action {
            Action::Tap(index) => playing && index < CELL_COUNT,
            Action::Undo => self.session.can_undo(),
            Action::Hint => playing && !matches!(self.hint, Some(Hint::Tap(_))),
            Action::Restart => !self.session.history().is_empty(),
        }
    }

    // Private from here. `apply` is the only caller, and it has asked
    // `allows` first, so these do not check again.

    fn tap(&mut self, index: usize) {
        self.hint = None;
        self.session.tap(index);
    }

    fn undo(&mut self) {
        self.hint = None;
        self.session.undo();
    }

    /// `Hint::OffTrack` is kept too, so `hint.rs` can show the note.
    fn request_hint(&mut self) {
        self.hint = self.session.request_hint();
    }

    fn restart(&mut self) {
        self.hint = None;
        self.session.restart();
    }
}

/// The single writer. Every change to `Game` in the whole crate happens here.
fn apply(action: On<Action>, mut game: ResMut<Game>) {
    // Asking only reads `game`. Bevy marks a resource as changed when it is
    // borrowed mutably, so a refused request repaints nothing.
    if !game.allows(*action) {
        return;
    }
    match *action {
        Action::Tap(index) => game.tap(index),
        Action::Undo => game.undo(),
        Action::Hint => game.request_hint(),
        Action::Restart => game.restart(),
    }
}

pub fn plugin(app: &mut App) {
    app.init_resource::<Game>().add_observer(apply);
}

/// Plays requests through the real `apply`, the way the running game does.
#[cfg(test)]
pub mod testing {
    use super::*;

    /// A world with a fresh `Game` and the `apply` observer, and nothing else.
    pub fn table() -> World {
        let mut world = World::new();
        world.insert_resource(Game::default());
        world.add_observer(apply);
        world
    }

    /// The game after sending `actions` one by one.
    pub fn after(actions: &[Action]) -> Game {
        let mut world = table();
        for &action in actions {
            world.trigger(action);
        }
        world
            .remove_resource::<Game>()
            .expect("the table holds a game")
    }

    /// Taps that clear the board a fresh game starts on.
    pub fn winning_taps() -> Vec<Action> {
        let puzzle = Game::default().session().puzzle().clone();
        puzzle.solution.into_iter().map(Action::Tap).collect()
    }

    /// Taps that never clear that board, until the allowance runs out.
    pub fn failing_taps() -> Vec<Action> {
        let mut session = Game::default().session().clone();
        let mut taps = Vec::new();
        while session.status() == Status::Playing {
            let Some(index) = (0..CELL_COUNT).find(|&index| {
                let mut trial = session.clone();
                trial.tap(index);
                trial.status() != Status::Won
            }) else {
                break;
            };
            session.tap(index);
            taps.push(Action::Tap(index));
        }
        taps
    }
}

#[cfg(test)]
mod tests {
    use super::testing::{after, failing_taps, table, winning_taps};
    use super::*;

    #[test]
    fn refuses_a_tap_after_the_win() {
        let game = after(&winning_taps());
        assert_eq!(game.session().status(), Status::Won);
        assert!(!game.allows(Action::Tap(0)));
    }

    #[test]
    fn refuses_an_undo_on_a_fresh_board() {
        assert!(!Game::default().allows(Action::Undo));
    }

    #[test]
    fn refuses_an_undo_after_the_win() {
        let game = after(&winning_taps());
        assert!(!game.session().history().is_empty());
        assert!(!game.allows(Action::Undo));
    }

    #[test]
    fn accepts_an_undo_after_failing() {
        let game = after(&failing_taps());
        assert_eq!(game.session().status(), Status::Failed);
        assert!(game.allows(Action::Undo));
    }

    #[test]
    fn refuses_a_hint_while_a_tap_hint_is_showing() {
        let game = after(&[Action::Hint]);
        assert!(matches!(game.hint(), Some(Hint::Tap(_))));
        assert!(!game.allows(Action::Hint));
    }

    #[test]
    fn a_tap_clears_the_hint() {
        let hinted = after(&[Action::Hint]);
        let Some(Hint::Tap(index)) = hinted.hint() else {
            panic!("a fresh board has a hint to give");
        };
        let game = after(&[Action::Hint, Action::Tap(index)]);
        assert_eq!(game.session().history(), [index]);
        assert_eq!(game.hint(), None);
    }

    #[test]
    fn a_refused_request_leaves_the_game_untouched() {
        let mut world = table();
        for action in winning_taps() {
            world.trigger(action);
        }
        let before = world.resource::<Game>().session().clone();
        let changed = world.resource_ref::<Game>().last_changed();
        // A later tick, so a write below could not hide behind the last tap's.
        world.increment_change_tick();

        world.trigger(Action::Undo);
        world.trigger(Action::Tap(0));
        world.trigger(Action::Hint);

        assert_eq!(*world.resource::<Game>().session(), before);
        assert_eq!(world.resource::<Game>().hint(), None);
        assert_eq!(world.resource_ref::<Game>().last_changed(), changed);
    }
}
