//! Which screen is in front, and every way to change it. `NextState` is
//! written here and nowhere else.

use bevy::prelude::*;

use crate::buttons::Activate;
use crate::game::Dealt;

/// The two screens of the game.
#[derive(States, Debug, Clone, Copy, Default, PartialEq, Eq, Hash)]
pub enum Screen {
    /// The board. Its entities are spawned once, and live for the whole run.
    #[default]
    Playing,
    /// The boards screen, drawn over the board.
    Boards,
}

/// Put this on a button to make it change the screen.
#[derive(Component, Clone, Copy)]
pub struct GoTo(pub Screen);

pub fn plugin(app: &mut App) {
    app.init_state::<Screen>()
        .add_observer(go_to)
        .add_observer(play_after_deal)
        .add_systems(Update, press_key);
}

fn go_to(click: On<Activate>, buttons: Query<&GoTo>, mut next: ResMut<NextState<Screen>>) {
    let Ok(go_to) = buttons.get(click.event_target()) else {
        return;
    };
    next.set_if_different(go_to.0);
}

/// A board chosen on the boards screen closes it.
fn play_after_deal(_dealt: On<Dealt>, mut next: ResMut<NextState<Screen>>) {
    next.set_if_different(Screen::Playing);
}

/// B goes back and forth between the two screens. Escape closes the boards
/// screen.
fn press_key(
    keys: Res<ButtonInput<KeyCode>>,
    screen: Res<State<Screen>>,
    mut next: ResMut<NextState<Screen>>,
) {
    match screen.get() {
        Screen::Playing => {
            if keys.just_pressed(KeyCode::KeyB) {
                next.set_if_different(Screen::Boards);
            }
        }
        Screen::Boards => {
            if keys.any_just_pressed([KeyCode::KeyB, KeyCode::Escape]) {
                next.set_if_different(Screen::Playing);
            }
        }
    }
}
