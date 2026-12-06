//! The keyboard. Turns a key into an action.

use bevy::prelude::*;

use crate::game::Action;
use crate::screens::Screen;

pub fn plugin(app: &mut App) {
    app.add_systems(Update, press_key.run_if(in_state(Screen::Playing)));
}

/// U or Z undoes, H asks for a hint, R restarts and N moves on to the next
/// board. `apply` refuses whatever the game doesn't allow right now.
fn press_key(keys: Res<ButtonInput<KeyCode>>, mut commands: Commands) {
    let action = if keys.any_just_pressed([KeyCode::KeyU, KeyCode::KeyZ]) {
        Action::Undo
    } else if keys.just_pressed(KeyCode::KeyH) {
        Action::Hint
    } else if keys.just_pressed(KeyCode::KeyR) {
        Action::Restart
    } else if keys.just_pressed(KeyCode::KeyN) {
        Action::NextBoard
    } else {
        return;
    };
    commands.trigger(action);
}
