//! The one page of the game: a column of named rows, scaled to fit the window.
//!
//! A module that wants to show something spawns its own node into a row:
//!
//!     commands.spawn((page::area(Area::Board), ChildOf(*page), ..));
//!
//! with `page: Single<Entity, With<Page>>`. The page never lists its
//! children, so a new row's content arrives without editing this file.
//!
//! Hides: the grid tracks, the design size, the button widths and the
//! window-fit maths.

use bevy::prelude::*;
use bevy::window::PrimaryWindow;

/// The size the page is designed at, in UI pixels. `fit_page` scales it.
/// As wide as the board, so every row lines up with the board's edges.
pub const WIDTH: f32 = 444.0;
const HEIGHT: f32 = 730.0;
/// Room kept free on every side of the page, so no button touches the
/// window's edge.
const MARGIN: f32 = 20.0;

/// The space between two buttons side by side.
pub const BUTTON_GAP: f32 = 12.0;
/// The width of one of three buttons side by side across the page.
pub const THIRD: f32 = (WIDTH - 2.0 * BUTTON_GAP) / 3.0;

/// Marks the page root. There is exactly one, alive for the whole run.
#[derive(Component)]
pub struct Page;

/// The rows of the page, top to bottom. The order here is the order on screen.
///
/// The single list of rows in the crate. A new row is one new line here,
/// in place, and nothing else changes.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Area {
    TopBar,
    Stats,
    Meter,
    Board,
    Status,
    Controls,
}

/// The layout for a node that sits in `area`, centred in its row.
/// Use struct update to change the rest:
/// `Node { padding: UiRect::all(px(16)), ..page::area(Area::Board) }`.
pub fn area(area: Area) -> Node {
    Node {
        // Grid lines count from 1.
        grid_row: GridPlacement::start(area as i16 + 1),
        // A fixed column too, so two nodes in one row overlap instead of
        // making the grid grow a second column.
        grid_column: GridPlacement::start(1),
        justify_self: JustifySelf::Center,
        ..default()
    }
}

/// A slot one third of the page wide, at one `side` of its row. The node
/// put in it fills it, so a button there lines up with the buttons under
/// the board.
pub fn third(area: Area, side: JustifySelf) -> Node {
    Node {
        display: Display::Grid,
        grid_template_columns: RepeatedGridTrack::px(1, THIRD),
        justify_self: side,
        ..self::area(area)
    }
}

pub fn plugin(app: &mut App) {
    // PreStartup, so that every module's `Startup` system finds the page.
    app.add_systems(PreStartup, spawn_page)
        .add_systems(Update, fit_page);
}

fn spawn_page(mut commands: Commands) {
    // No `grid_template_rows`: each child's `grid_row` makes its row, sized to content.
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

/// Shrinks or grows the whole UI so the designed page fits the window.
fn fit_page(window: Single<&Window, With<PrimaryWindow>>, mut scale: ResMut<UiScale>) {
    let fit =
        (window.width() / (WIDTH + 2.0 * MARGIN)).min(window.height() / (HEIGHT + 2.0 * MARGIN));
    // A minimised window can report a size of zero.
    if fit <= 0.0 {
        return;
    }
    // Writing only on a change keeps the UI layout from being redone every frame.
    if scale.0 != fit {
        scale.0 = fit;
    }
}
