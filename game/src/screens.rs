//! Which screen is in front, and every way to change it.
//!
//! This is the "screen states" module: `NextState` is written here and
//! nowhere else. Other modules use the state only to say when their things
//! exist (`OnEnter(Screen::Boards)`, `DespawnOnExit(Screen::Boards)`) or when
//! their systems run (`in_state(Screen::Playing)`).
//!
//! There are two screens. Won, failed and a locked tier are not screens:
//! they are facts about the game (`game.session().status()`,
//! `game.locked_tier()`), and a second copy in a state could disagree with
//! the rules.
//!
//! Every transition:
//!   - Playing to Boards: a button with `GoTo(Screen::Boards)`, or the B key.
//!   - Boards to Playing: a button with `GoTo(Screen::Playing)`, B, Escape,
//!     or a board being dealt (`Dealt`).
//!
//! Hides: `NextState` and how the state is set up.

use bevy::prelude::*;

use crate::buttons::Activate;
use crate::game::Dealt;

#[derive(States, Debug, Clone, Copy, Default, PartialEq, Eq, Hash)]
pub enum Screen {
    /// The board. Its entities are spawned once and live for the whole run.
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
        .add_systems(Update, keys);
}

// Every write below is `set_if_different`. A plain `set` to the screen that
// is already in front still runs `OnExit` and `OnEnter`, which would despawn
// everything marked `DespawnOnExit` for no reason. `Dealt` arrives while
// `Playing` is in front every time NEXT BOARD is pressed.

fn go_to(click: On<Activate>, buttons: Query<&GoTo>, mut next: ResMut<NextState<Screen>>) {
    let Ok(go_to) = buttons.get(click.entity) else {
        return;
    };
    next.set_if_different(go_to.0);
}

/// Choosing a board on the boards screen closes it.
fn play_after_deal(_dealt: On<Dealt>, mut next: ResMut<NextState<Screen>>) {
    next.set_if_different(Screen::Playing);
}

/// B goes back and forth between the two screens. Escape closes the boards screen.
fn keys(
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
