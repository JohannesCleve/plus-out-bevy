//! The game on the table. Holds the rules session, and is the only module
//! that can change it.

use bevy::prelude::*;
use plus_out_core::{Hint, MINIMUM_TAP_COUNT, Puzzle, Session, Status};

/// A request to change the game.
#[derive(Event, Clone, Copy)]
pub enum Action {
    /// Tap the cell with this index (row * 5 + column).
    Tap(usize),
    /// Take back the last tap.
    Undo,
    /// Ask which cell to tap next. Costs the par star.
    Hint,
    /// Take back every tap.
    Restart,
    /// After a win, put the next board on the table.
    NextBoard,
}

/// All rules state of the running game. Its fields are private, so no other
/// module can change them.
#[derive(Resource)]
pub struct Game {
    session: Session,
    /// The answer to the last hint request, until the board changes.
    hint: Option<Hint>,
}

impl Default for Game {
    /// Board 1 from seed 0, so every reader of the tutorial sees the same board.
    fn default() -> Game {
        Game {
            session: Session::new(board(1)),
            hint: None,
        }
    }
}

/// Board `number` from seed 0. Every board is built from as few taps as board 1.
fn board(number: u32) -> Puzzle {
    Puzzle::generate_with_tap_count(number, MINIMUM_TAP_COUNT, 0)
}

impl Game {
    pub fn session(&self) -> &Session {
        &self.session
    }

    pub fn hint(&self) -> Option<Hint> {
        self.hint
    }

    /// Whether `action` would change the game right now.
    pub fn allows(&self, action: Action) -> bool {
        let status = self.session.status();
        match action {
            Action::Tap(_) => status == Status::Playing,
            // A restart takes back every tap, so it works whenever undo does.
            Action::Undo | Action::Restart => self.session.can_undo(),
            Action::Hint => status == Status::Playing && self.hint.is_none(),
            Action::NextBoard => status == Status::Won,
        }
    }

    /// Carries out `action`. Every change clears the hint, and a hint
    /// request then sets a new one.
    fn change(&mut self, action: Action) {
        self.hint = None;
        match action {
            Action::Tap(index) => {
                self.session.tap(index);
            }
            Action::Undo => {
                self.session.undo();
            }
            Action::Hint => self.hint = self.session.request_hint(),
            Action::Restart => self.session.restart(),
            Action::NextBoard => {
                let next = self.session.puzzle().number + 1;
                self.session = Session::new(board(next));
            }
        }
    }
}

pub fn plugin(app: &mut App) {
    app.init_resource::<Game>().add_observer(apply);
}

/// Carries out a request, if the game allows it. The only code that changes
/// the game.
fn apply(action: On<Action>, mut game: ResMut<Game>) {
    // `allows` only reads, so asking doesn't mark `Game` as changed. A
    // refused request changes nothing, and nothing gets painted again.
    if game.allows(*action) {
        game.change(*action);
    }
}

#[cfg(test)]
pub mod testing {
    use super::*;

    /// The game after `actions`, each sent to `apply` as a click would.
    pub fn after(actions: &[Action]) -> Game {
        let mut world = World::new();
        world.init_resource::<Game>();
        world.add_observer(apply);
        for &action in actions {
            world.trigger(action);
        }
        world.remove_resource::<Game>().unwrap()
    }
}

#[cfg(test)]
mod tests {
    use super::testing::after;
    use super::*;

    #[test]
    fn a_tap_clears_the_hint() {
        assert!(after(&[Action::Hint]).hint().is_some());
        assert_eq!(after(&[Action::Hint, Action::Tap(4)]).hint(), None);
    }

    #[test]
    fn next_board_waits_for_a_win() {
        let game = after(&[Action::NextBoard]);
        assert_eq!(game.session().puzzle().number, 1);
        let game = after(&[
            Action::Tap(4),
            Action::Tap(9),
            Action::Tap(19),
            Action::NextBoard,
        ]);
        assert_eq!(game.session().puzzle().number, 2);
    }
}
