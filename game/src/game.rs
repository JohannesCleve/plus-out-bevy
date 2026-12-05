//! The game on the table. Owns the rules session and is the only module
//! that can change it.
//!
//! Everyone else:
//!   - reads state from `Res<Game>`, in systems that run when
//!     `resource_changed::<Game>` is true.
//!
//! Hides:
//!   - how a seed makes a puzzle.

use bevy::prelude::*;
use plus_out_core::{Puzzle, Session};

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
}

pub fn plugin(app: &mut App) {
    app.init_resource::<Game>();
}
