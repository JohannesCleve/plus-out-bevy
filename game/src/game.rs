//! The game on the table. Owns the rules session and is the only module
//! that can change it.
//!
//! Everyone else:
//!   - asks for a change with `commands.trigger(Action::..)`,
//!   - reads state from `Res<Game>`, in systems that run when
//!     `resource_changed::<Game>` is true.
//!
//! Hides:
//!   - how a seed makes a puzzle.

use bevy::prelude::*;
use plus_out_core::{Puzzle, Session};

/// A request to change the game. The whole write interface of this module.
#[derive(Event, Clone, Copy, Debug, PartialEq, Eq)]
pub enum Action {
    /// Tap the cell with this index (row * 5 + column).
    Tap(usize),
}

/// All rules state of the running game. Its fields are private, so no
/// other module can change it.
#[derive(Resource)]
pub struct Game {
    session: Session,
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
        }
    }

    pub fn session(&self) -> &Session {
        &self.session
    }

    // Private from here. `apply` is the only caller.

    fn tap(&mut self, index: usize) {
        self.session.tap(index);
    }
}

/// The single writer. Every change to `Game` in the whole crate happens here.
fn apply(action: On<Action>, mut game: ResMut<Game>) {
    match *action {
        Action::Tap(index) => game.tap(index),
    }
}

pub fn plugin(app: &mut App) {
    app.init_resource::<Game>().add_observer(apply);
}
