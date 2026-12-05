//! The pointer on the board. Turns a click on a tile into `Action::Tap`, and
//! outlines the plus that a tap on the hovered tile would change.
//!
//! This is the "pointer input" module: every `Pointer*` event type appears
//! here and nowhere else. Other modules that care where the pointer is read
//! `Res<Pointer>`, which speaks in cell indexes.
//!
//! Owns: `Pointer`, and the `Outline` component on tiles.

use bevy::prelude::*;
use plus_out_core::{Board, Status};

use crate::board::Tile;
use crate::game::{Action, Game};
use crate::theme;

/// Where the pointer is, in board terms.
///
/// Invariant: `down` is `Some` only between a press on a tile and the next
/// release anywhere.
#[derive(Resource, Default)]
pub struct Pointer {
    over: Option<usize>,
    down: Option<usize>,
}

impl Pointer {
    /// The cell under the pointer.
    pub fn over(&self) -> Option<usize> {
        self.over
    }

    /// The cell the primary button went down on and is still held for.
    pub fn down(&self) -> Option<usize> {
        self.down
    }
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

/// The start of the tap path. Bevy sends a click on release, and only when
/// press and release happened over the same entity.
fn click_tile(click: On<PointerClick>, tiles: Query<&Tile>, mut commands: Commands) {
    if click.button != PointerButton::Primary {
        return;
    }
    // Pointer events bubble up to the board and the page. Those are not tiles.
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
    let Ok(tile) = tiles.get(out.event_target()) else {
        return;
    };
    // `Over` for the new tile can arrive before `Out` for the old one.
    if pointer.over == Some(tile.index) {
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
    // Only a real change should wake `outline_plus`.
    if pointer.down.is_some() {
        pointer.down = None;
    }
}

/// Outlines the five (or fewer, at an edge) tiles a tap on the hovered tile
/// would change. Dim while hovering, bright while the button is down.
/// No outline unless the board can be tapped.
fn outline_plus(
    pointer: Res<Pointer>,
    game: Res<Game>,
    tiles: Query<(Entity, &Tile)>,
    mut commands: Commands,
) {
    if !pointer.is_changed() && !game.is_changed() {
        return;
    }
    let plus = match pointer.over() {
        Some(index) if game.session().status() == Status::Playing => Board::group(index),
        _ => Vec::new(),
    };
    let color = if pointer.down().is_some() && pointer.down() == pointer.over() {
        theme::LIME
    } else {
        theme::NAVY_LINE
    };
    for (entity, tile) in &tiles {
        if plus.contains(&tile.index) {
            commands.entity(entity).insert(Outline {
                width: px(3),
                offset: px(3),
                color,
            });
        } else {
            commands.entity(entity).remove::<Outline>();
        }
    }
}
