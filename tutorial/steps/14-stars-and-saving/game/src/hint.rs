//! How a hint shows: a lime ring around the tile to tap, and a note under
//! the board. `Game` keeps the hint, so this module only paints it.

use bevy::prelude::*;
use plus_out_core::Hint;

use crate::board::Tile;
use crate::game::Game;
use crate::page::{self, Area, Page};
use crate::theme::{self, Fonts};

/// The ring around the hinted tile.
#[derive(Component)]
pub struct HintRing;

/// The note under the board that says what the hint means.
#[derive(Component)]
struct Note;

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, spawn_note)
        .add_systems(Update, show_hint.run_if(resource_changed::<Game>));
}

/// The note shares its row with the status line. Only one of the two ever
/// has words, because a hint exists only while the board is being played.
fn spawn_note(mut commands: Commands, page: Single<Entity, With<Page>>, fonts: Res<Fonts>) {
    commands.spawn((
        Note,
        theme::label("", theme::SMALL, theme::DIM, &fonts),
        page::area(Area::Status),
        ChildOf(*page),
    ));
}

fn show_hint(
    game: Res<Game>,
    tiles: Query<(Entity, &Tile)>,
    rings: Query<Entity, With<HintRing>>,
    mut note: Single<&mut Text, With<Note>>,
    mut commands: Commands,
) {
    let (target, words) = match game.hint() {
        Some(Hint::Tap(index)) => (Some(index), "Tap the ringed tile. Par star lost."),
        Some(Hint::OffTrack) => (None, "Too far off course for a hint. Undo a few taps."),
        None => (None, ""),
    };
    note.0 = words.to_string();
    for ring in &rings {
        commands.entity(ring).despawn();
    }
    for (entity, tile) in &tiles {
        if Some(tile.index) == target {
            commands.entity(entity).with_child((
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
    }
}
