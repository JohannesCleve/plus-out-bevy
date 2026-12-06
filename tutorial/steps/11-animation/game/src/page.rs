//! The one page of the game: a column of rows. Each module spawns its own
//! node into the row it belongs in.

use bevy::prelude::*;

/// As wide as the board, so every row lines up with the board's edges.
pub const WIDTH: f32 = 444.0;
/// The space between two buttons side by side.
pub const BUTTON_GAP: f32 = 12.0;
/// The width of one of three buttons side by side across the page.
pub const THIRD: f32 = (WIDTH - 2.0 * BUTTON_GAP) / 3.0;

/// Marks the page. There is exactly one, alive for the whole run.
#[derive(Component)]
pub struct Page;

/// The rows of the page, top to bottom. The order here is the order on screen.
pub enum Area {
    TopBar,
    Stats,
    Board,
    Status,
    Controls,
}

/// The layout for a node that sits in `area`, centred in its row.
pub fn area(area: Area) -> Node {
    Node {
        // Grid lines count from 1.
        grid_row: GridPlacement::start(area as i16 + 1),
        // One column for every node, so two nodes in one row lie on top of
        // each other, instead of making the grid grow a second column.
        grid_column: GridPlacement::start(1),
        justify_self: JustifySelf::Center,
        ..default()
    }
}

/// A slot one third of the page wide, at one `side` of its row. A button in
/// it is as wide as each of the three buttons under the board.
pub fn third(area: Area, side: JustifySelf) -> Node {
    Node {
        display: Display::Grid,
        grid_template_columns: RepeatedGridTrack::px(1, THIRD),
        justify_self: side,
        ..self::area(area)
    }
}

pub fn plugin(app: &mut App) {
    // PreStartup, so that every `Startup` system finds the page.
    app.add_systems(PreStartup, spawn_page);
}

fn spawn_page(mut commands: Commands) {
    commands.spawn((
        Page,
        Node {
            width: percent(100),
            height: percent(100),
            display: Display::Grid,
            grid_template_columns: RepeatedGridTrack::px(1, WIDTH),
            justify_content: JustifyContent::Center,
            align_content: AlignContent::Center,
            row_gap: px(14),
            ..default()
        },
    ));
}
