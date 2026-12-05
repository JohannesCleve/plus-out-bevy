//! The boards screen: one tier at a time, fifteen cells, a pager.
//!
//! It is drawn over the board. It is spawned on `OnEnter(Screen::Boards)`
//! and removed by `DespawnOnExit`, so the board underneath is never rebuilt.
//!
//! Everything a cell shows comes from `Game`. A cell asks for its board with
//! `Action::Play(number)`, and `screens.rs` closes the screen when the game
//! answers with `Dealt`. Whether a board may be played is the game's answer,
//! `game.allows(..)`, not something worked out here.
//!
//! Hides: which cells are open, the pager, the layout of the sheet.

use bevy::prelude::*;
use plus_out_core::{BOARDS_PER_TIER, Tier};

use crate::buttons::{self, Activate, Disabled, Look};
use crate::game::{Action, Game};
use crate::page::{self, Area, Page};
use crate::screens::{GoTo, Screen};
use crate::theme::{self, Fonts};

/// One board in the grid. Public, so another module can add to a cell when
/// it appears.
#[derive(Component)]
pub struct BoardCell {
    pub number: u32,
}

/// The tier the sheet is showing. Set to the tier of the board on the table
/// each time the screen opens.
#[derive(Resource, Default)]
struct Shown {
    tier: u32,
}

/// A pager button: -1 or +1.
#[derive(Component)]
struct Turn(i32);

/// The node whose children are the fifteen cells.
#[derive(Component)]
struct Cells;

/// The heading that names the tier and counts its stars.
#[derive(Component)]
struct Heading;

/// How a cell is drawn and whether it can be pressed.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum CellState {
    /// On the table right now. Pressing it only closes the screen.
    Current,
    Cleared,
    /// The frontier board, playable.
    Open,
    /// Beyond the frontier, or the frontier behind a locked tier.
    Closed,
}

fn cell_state(number: u32, game: &Game) -> CellState {
    if number == game.session().puzzle().number {
        return CellState::Current;
    }
    if !game.allows(Action::Play(number)) {
        return CellState::Closed;
    }
    if game.book().best_for(number).is_some() {
        return CellState::Cleared;
    }
    CellState::Open
}

/// "TIDE · STARS 12 / 45", or what it takes to open a locked tier.
fn heading(tier: Tier, game: &Game) -> String {
    let book = game.book();
    if !book.is_unlocked(tier) {
        let needed = book.stars_needed_to_unlock(tier);
        return format!("{} · OPENS WITH {needed} MORE STARS", tier.name());
    }
    let most = BOARDS_PER_TIER * 3;
    format!("{} · STARS {} / {most}", tier.name(), book.stars_in(tier))
}

pub fn plugin(app: &mut App) {
    app.init_resource::<Shown>()
        .add_systems(Startup, spawn_open_button)
        .add_systems(OnEnter(Screen::Boards), open)
        .add_systems(Update, fill.run_if(in_state(Screen::Boards)))
        .add_observer(click_cell)
        .add_observer(click_turn);
}

/// The way in: a button at the left of the top bar.
fn spawn_open_button(mut commands: Commands, page: Single<Entity, With<Page>>, fonts: Res<Fonts>) {
    commands.spawn((
        page::third(Area::TopBar, JustifySelf::Start),
        ChildOf(*page),
        children![(
            GoTo(Screen::Boards),
            buttons::pill("BOARDS", Look::Quiet, &fonts)
        )],
    ));
}

/// Spawns the empty sheet. `fill` writes the heading and the cells.
fn open(mut commands: Commands, game: Res<Game>, mut shown: ResMut<Shown>, fonts: Res<Fonts>) {
    shown.tier = Tier::for_board(game.session().puzzle().number).index;
    commands.spawn((
        DespawnOnExit(Screen::Boards),
        Node {
            position_type: PositionType::Absolute,
            width: percent(100),
            height: percent(100),
            flex_direction: FlexDirection::Column,
            justify_content: JustifyContent::Center,
            align_items: AlignItems::Center,
            ..default()
        },
        // Opaque. Through even a faint see-through layer, the bright tiles
        // show behind the cell numbers.
        BackgroundColor(theme::NAVY),
        GlobalZIndex(10),
        // As wide as the game page, so the buttons keep their places.
        // Every child stretches to that width.
        children![(
            Node {
                width: px(page::WIDTH),
                flex_direction: FlexDirection::Column,
                row_gap: px(24),
                ..default()
            },
            children![
                (
                    Node {
                        justify_content: JustifyContent::SpaceBetween,
                        align_items: AlignItems::Center,
                        ..default()
                    },
                    children![
                        (Turn(-1), buttons::pill("<", Look::Quiet, &fonts)),
                        (Heading, theme::label("", 16.0, theme::CREAM, &fonts)),
                        (Turn(1), buttons::pill(">", Look::Quiet, &fonts)),
                    ],
                ),
                (
                    Cells,
                    Node {
                        display: Display::Grid,
                        grid_template_columns: RepeatedGridTrack::fr(5, 1.0),
                        row_gap: px(page::BUTTON_GAP),
                        column_gap: px(page::BUTTON_GAP),
                        ..default()
                    },
                ),
                (
                    GoTo(Screen::Playing),
                    buttons::pill("CLOSE", Look::Quiet, &fonts)
                ),
            ],
        )],
    ));
}

/// Writes the heading and rebuilds the cells for the shown tier. Does its
/// work only when the game or the shown tier changed.
fn fill(
    game: Res<Game>,
    shown: Res<Shown>,
    cells: Single<Entity, With<Cells>>,
    mut heading_text: Single<&mut Text, With<Heading>>,
    fonts: Res<Fonts>,
    mut commands: Commands,
) {
    if !game.is_changed() && !shown.is_changed() {
        return;
    }
    let tier = Tier { index: shown.tier };
    heading_text.0 = heading(tier, &game);

    commands.entity(*cells).despawn_related::<Children>();
    for number in tier.boards() {
        let state = cell_state(number, &game);
        let look = match state {
            CellState::Current | CellState::Open => Look::Primary,
            CellState::Cleared | CellState::Closed => Look::Quiet,
        };
        let mut cell = commands.spawn((
            BoardCell { number },
            buttons::pill(&number.to_string(), look, &fonts),
            ChildOf(*cells),
        ));
        match state {
            CellState::Current => {
                cell.insert(GoTo(Screen::Playing));
            }
            CellState::Closed => {
                cell.insert(Disabled);
            }
            CellState::Cleared | CellState::Open => {}
        }
    }
}

/// The game refuses `Play` for the board already on the table. That cell
/// carries a `GoTo`, which closes the screen instead.
fn click_cell(click: On<Activate>, cells: Query<&BoardCell>, mut commands: Commands) {
    let Ok(cell) = cells.get(click.entity) else {
        return;
    };
    commands.trigger(Action::Play(cell.number));
}

/// Pages through the tiers, from the first up to the one holding the frontier.
fn click_turn(click: On<Activate>, turns: Query<&Turn>, game: Res<Game>, mut shown: ResMut<Shown>) {
    let Ok(turn) = turns.get(click.entity) else {
        return;
    };
    let last = Tier::for_board(game.book().frontier()).index;
    shown.tier = shown.tier.saturating_add_signed(turn.0).min(last);
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::game::testing;

    #[test]
    fn after_clearing_board_one() {
        let mut world = testing::table();
        testing::clear(&mut world, 3);
        let game = world.resource::<Game>();
        assert_eq!(cell_state(1, game), CellState::Current);
        assert_eq!(cell_state(2, game), CellState::Open);
        assert_eq!(cell_state(3, game), CellState::Closed);
        assert_eq!(heading(Tier { index: 0 }, game), "TIDE · STARS 3 / 45");
    }

    #[test]
    fn a_cleared_board_off_the_table_shows_as_cleared() {
        let mut world = testing::table();
        testing::clear(&mut world, 3);
        testing::send(&mut world, Action::NextBoard);
        let game = world.resource::<Game>();
        assert_eq!(cell_state(1, game), CellState::Cleared);
        assert_eq!(cell_state(2, game), CellState::Current);
        assert_eq!(cell_state(3, game), CellState::Closed);
    }

    #[test]
    fn the_frontier_behind_a_locked_tier_is_closed() {
        let mut world = testing::table();
        testing::clear_up_to(&mut world, 15, 1);
        let game = world.resource::<Game>();
        assert_eq!(cell_state(14, game), CellState::Cleared);
        assert_eq!(cell_state(16, game), CellState::Closed);
        assert_eq!(
            heading(Tier { index: 1 }, game),
            "DEEP · OPENS WITH 15 MORE STARS"
        );
    }
}
