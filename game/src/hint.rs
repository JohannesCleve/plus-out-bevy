//! How a hint is shown: a lime ring on the cell to tap, and a line of text.
//!
//! Asking for a hint is `Action::Hint` (sent by `controls.rs`). The answer is
//! state, `game.hint()`, so this module only paints. The ring goes away by
//! itself when `Game` clears the hint on the next tap, undo or restart.
//!
//! Owns: `HintRing` entities (children of tiles) and the note text.

use bevy::prelude::*;
use plus_out_core::Hint;

use crate::board::Tile;
use crate::game::Game;
use crate::page::{self, Area, Page};
use crate::theme::{self, Fonts};

/// The ring on the hinted tile.
#[derive(Component)]
pub struct HintRing;

#[derive(Component)]
struct Note;

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, spawn_note)
        .add_systems(Update, show_hint.run_if(resource_changed::<Game>));
}

/// The note shares its row with the status line of `hud.rs`. The two are
/// never non-empty together, because a hint exists only while playing.
fn spawn_note(mut commands: Commands, page: Single<Entity, With<Page>>, fonts: Res<Fonts>) {
    commands.spawn((
        Note,
        theme::label("", theme::SMALL, theme::DIM, &fonts),
        page::area(Area::Status),
        ChildOf(*page),
    ));
}

/// Idempotent: leaves a ring that is already on the right tile alone.
fn show_hint(
    game: Res<Game>,
    tiles: Query<(Entity, &Tile)>,
    rings: Query<(Entity, &ChildOf), With<HintRing>>,
    mut note: Single<&mut Text, With<Note>>,
    mut commands: Commands,
) {
    let (target, words) = match game.hint() {
        Some(Hint::Tap(index)) => (
            Some(index),
            "Tap the cell with the lime ring. Par star lost.",
        ),
        Some(Hint::OffTrack) => (
            None,
            "Too far off course for a hint. Undo a few taps first.",
        ),
        None => (None, ""),
    };
    note.0 = words.to_string();

    let target_tile = tiles
        .iter()
        .find(|(_, tile)| Some(tile.index) == target)
        .map(|(entity, _)| entity);
    let mut has_ring = false;
    for (ring, parent) in &rings {
        if Some(parent.parent()) == target_tile {
            has_ring = true;
        } else {
            commands.entity(ring).despawn();
        }
    }
    let Some(tile) = target_tile else {
        return;
    };
    if has_ring {
        return;
    }
    commands.entity(tile).with_child((
        HintRing,
        Pickable::IGNORE,
        Node {
            position_type: PositionType::Absolute,
            width: percent(100),
            height: percent(100),
            border: UiRect::all(px(5)),
            border_radius: BorderRadius::all(px(16)),
            ..default()
        },
        BorderColor::all(theme::LIME),
    ));
}
