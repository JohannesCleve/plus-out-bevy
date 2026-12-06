//! The mouse on the board. Turns a click on a tile into a tap.

use bevy::prelude::*;
use plus_out_core::{Board, Status};

use crate::board::Tile;
use crate::game::{Action, Game};
use crate::theme;

/// Where the pointer is, in cells.
#[derive(Resource, Default)]
struct Pointer {
    /// The cell under the pointer.
    over: Option<usize>,
    /// The cell the button went down on, while the button is held.
    down: Option<usize>,
}

pub fn plugin(app: &mut App) {
    app.init_resource::<Pointer>()
        .add_observer(click_tile)
        .add_observer(over_tile)
        .add_observer(out_tile)
        .add_observer(press_tile)
        .add_observer(release)
        .add_systems(Update, outline_plus);
}

/// Runs for every click, anywhere, and acts only on a click on a tile.
fn click_tile(click: On<PointerClick>, tiles: Query<&Tile>, mut commands: Commands) {
    if click.button != PointerButton::Primary {
        return;
    }
    let Ok(tile) = tiles.get(click.event_target()) else {
        return;
    };
    commands.trigger(Action::Tap(tile.index));
}

fn over_tile(over: On<PointerOver>, tiles: Query<&Tile>, mut pointer: ResMut<Pointer>) {
    let Ok(tile) = tiles.get(over.event_target()) else {
        return;
    };
    pointer.over = Some(tile.index);
}

fn out_tile(out: On<PointerOut>, tiles: Query<&Tile>, mut pointer: ResMut<Pointer>) {
    if tiles.contains(out.event_target()) {
        pointer.over = None;
    }
}

fn press_tile(press: On<PointerPress>, tiles: Query<&Tile>, mut pointer: ResMut<Pointer>) {
    if press.button != PointerButton::Primary {
        return;
    }
    let Ok(tile) = tiles.get(press.event_target()) else {
        return;
    };
    pointer.down = Some(tile.index);
}

fn release(_release: On<PointerRelease>, mut pointer: ResMut<Pointer>) {
    if pointer.down.is_some() {
        pointer.down = None;
    }
}

/// Outlines the cells that a tap on the tile under the pointer would change:
/// dim while the pointer is over it, lime while the button is held on it.
fn outline_plus(pointer: Res<Pointer>, game: Res<Game>, mut tiles: Query<(&Tile, &mut Outline)>) {
    if !pointer.is_changed() && !game.is_changed() {
        return;
    }
    let plus = match pointer.over {
        Some(index) if game.session().status() == Status::Playing => Board::group(index),
        _ => Vec::new(),
    };
    let color = if pointer.down.is_some() && pointer.down == pointer.over {
        theme::LIME
    } else {
        theme::NAVY_LINE
    };
    for (tile, mut outline) in &mut tiles {
        outline.color = if plus.contains(&tile.index) {
            color
        } else {
            Color::NONE
        };
    }
}
