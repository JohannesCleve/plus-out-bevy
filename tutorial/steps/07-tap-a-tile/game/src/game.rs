//! The game on the table. Holds the rules session, and is the only module
//! that can change it.

use bevy::prelude::*;
use plus_out_core::{MINIMUM_TAP_COUNT, Puzzle, Session};

/// A request to change the game.
#[derive(Event, Clone, Copy)]
pub enum Action {
    /// Tap the cell with this index (row * 5 + column).
    Tap(usize),
}

/// All rules state of the running game. Its field is private, so no other
/// module can change it.
#[derive(Resource)]
pub struct Game {
    session: Session,
}

impl Default for Game {
    /// Board 1 from seed 0, so every reader of the tutorial sees the same board.
    fn default() -> Game {
        Game {
            session: Session::new(Puzzle::generate_with_tap_count(1, MINIMUM_TAP_COUNT, 0)),
        }
    }
}

impl Game {
    pub fn session(&self) -> &Session {
        &self.session
    }
}

pub fn plugin(app: &mut App) {
    app.init_resource::<Game>().add_observer(apply);
}

/// Carries out a request. The only code that changes the session.
fn apply(action: On<Action>, mut game: ResMut<Game>) {
    match *action {
        Action::Tap(index) => {
            game.session.tap(index);
        }
    }
}
