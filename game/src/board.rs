//! The 25 tiles. Spawns them once and repaints them from `Game`.
//!
//! Owns, on a tile: `BackgroundColor`, `BoxShadow`, and the digit's `Text`
//! and `TextColor`. Other modules may add to a tile but never write these.
//!
//! Hides: the tile bundle and the colour table.

use bevy::prelude::*;
use plus_out_core::CELL_COUNT;

use crate::game::Game;
use crate::page::{self, Area, Page};
use crate::theme::{self, Fonts};

pub const TILE: f32 = 76.0;
pub const GAP: f32 = 8.0;

/// One cell of the board. `index` is row * 5 + column, the index the rules use.
///
/// Invariant: every child of a `Tile` carries `Pickable::IGNORE`, so pointer
/// events on a tile always name the tile itself.
#[derive(Component)]
pub struct Tile {
    pub index: usize,
}

/// The digit on a tile. Knows which cell it shows; never stores the value.
#[derive(Component)]
struct Digit {
    index: usize,
}

/// How a cell of a given value is drawn.
struct Look {
    face: Color,
    /// The raised lower edge, drawn as a hard shadow.
    edge: Color,
    ink: Color,
}

/// 0 is an empty socket, 1 cream, 2 coral, 3 deep coral.
fn look(value: u8) -> Look {
    match value {
        0 => Look {
            face: theme::NAVY,
            edge: Color::NONE,
            ink: theme::NAVY,
        },
        1 => Look {
            face: theme::CREAM,
            edge: lip(theme::CREAM),
            ink: theme::NAVY,
        },
        2 => Look {
            face: theme::CORAL,
            edge: lip(theme::CORAL),
            ink: theme::NAVY,
        },
        _ => Look {
            face: theme::CORAL_DEEP,
            edge: lip(theme::CORAL_DEEP),
            ink: theme::INK_ON_DEEP,
        },
    }
}

/// The lower lip of a raised tile: its face under 40% black.
fn lip(face: Color) -> Color {
    face.mix(&Color::BLACK, 0.4)
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, spawn_board)
        .add_systems(Update, paint_tiles.run_if(resource_changed::<Game>));
}

fn spawn_board(mut commands: Commands, page: Single<Entity, With<Page>>, fonts: Res<Fonts>) {
    let board = commands
        .spawn((
            Node {
                display: Display::Grid,
                grid_template_columns: RepeatedGridTrack::px(5, TILE),
                row_gap: px(GAP),
                column_gap: px(GAP),
                padding: UiRect::all(px(16)),
                border_radius: BorderRadius::all(px(28)),
                ..page::area(Area::Board)
            },
            BackgroundColor(theme::NAVY_RAISED),
            ChildOf(*page),
        ))
        .id();
    // Colours are left empty here. `paint_tiles` runs on the first frame,
    // because a freshly inserted resource counts as changed.
    for index in 0..CELL_COUNT {
        commands.spawn((
            Tile { index },
            Node {
                width: px(TILE),
                height: px(TILE),
                border_radius: BorderRadius::all(px(16)),
                justify_content: JustifyContent::Center,
                align_items: AlignItems::Center,
                ..default()
            },
            BackgroundColor(Color::NONE),
            BoxShadow::new(Color::NONE, px(0), px(6), px(0), px(0)),
            ChildOf(board),
            children![(Digit { index }, theme::label("", 40.0, theme::NAVY, &fonts))],
        ));
    }
}

/// Draws every tile from the rules state. Idempotent.
fn paint_tiles(
    game: Res<Game>,
    mut tiles: Query<(&Tile, &mut BackgroundColor, &mut BoxShadow)>,
    mut digits: Query<(&Digit, &mut Text, &mut TextColor)>,
) {
    let board = game.session().board();
    for (tile, mut face, mut shadow) in &mut tiles {
        let look = look(board.cell(tile.index));
        face.0 = look.face;
        if let Some(edge) = shadow.0.first_mut() {
            edge.color = look.edge;
        }
    }
    for (digit, mut text, mut color) in &mut digits {
        let value = board.cell(digit.index);
        text.0 = if value == 0 {
            String::new()
        } else {
            value.to_string()
        };
        color.0 = look(value).ink;
    }
}
