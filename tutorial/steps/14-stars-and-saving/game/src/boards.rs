//! The boards screen: the fifteen boards of one tier, and buttons to turn
//! to the other tiers. Everything it shows comes from `Game`.

use bevy::prelude::*;
use plus_out_core::{BOARDS_PER_TIER, Tier};

use crate::buttons::{self, Activate, Disabled, Look};
use crate::game::{Action, Game};
use crate::page::{self, Area, Page};
use crate::screens::{GoTo, Screen};
use crate::theme::{self, Fonts};

/// One board on the sheet.
#[derive(Component)]
struct BoardCell {
    number: u32,
}

/// The tier the sheet shows. Set to the tier of the board on the table
/// each time the screen opens.
#[derive(Resource, Default)]
struct Shown {
    tier: u32,
}

/// A button that turns the sheet to the tier before (-1) or after (+1).
#[derive(Component)]
struct Turn(i32);

/// The node that holds the fifteen cells.
#[derive(Component)]
struct Cells;

/// The line above the cells that names the tier.
#[derive(Component)]
struct Heading;

/// How a cell looks, and what a click on it does.
#[derive(Clone, Copy, Debug, PartialEq)]
enum CellState {
    /// On the table right now. A click only closes the screen.
    Current,
    Cleared,
    /// The next board to clear.
    Open,
    /// Not open yet.
    Closed,
}

fn cell_state(number: u32, game: &Game) -> CellState {
    if number == game.session().puzzle().number {
        CellState::Current
    } else if !game.allows(Action::Play(number)) {
        CellState::Closed
    } else if game.book().best_for(number).is_some() {
        CellState::Cleared
    } else {
        CellState::Open
    }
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

/// Spawns the sheet, with no cells yet. `fill` writes the heading and
/// spawns the cells.
fn open(mut commands: Commands, game: Res<Game>, mut shown: ResMut<Shown>, fonts: Res<Fonts>) {
    shown.tier = Tier::for_board(game.session().puzzle().number).index;
    commands.spawn((
        DespawnOnExit(Screen::Boards),
        Node {
            position_type: PositionType::Absolute,
            width: percent(100),
            height: percent(100),
            justify_content: JustifyContent::Center,
            align_items: AlignItems::Center,
            ..default()
        },
        BackgroundColor(theme::NAVY),
        GlobalZIndex(10),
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
                        (
                            Heading,
                            theme::label("", theme::SMALL, theme::CREAM, &fonts)
                        ),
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

/// Writes the heading and spawns the cells of the shown tier anew, when the
/// game or the shown tier changed.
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

/// The game refuses to play the board that's already on the table. That
/// cell has a `GoTo`, which closes the screen instead.
fn click_cell(click: On<Activate>, cells: Query<&BoardCell>, mut commands: Commands) {
    let Ok(cell) = cells.get(click.event_target()) else {
        return;
    };
    commands.trigger(Action::Play(cell.number));
}

/// Turns the sheet, from the first tier up to the one with the next board
/// to clear.
fn click_turn(click: On<Activate>, turns: Query<&Turn>, game: Res<Game>, mut shown: ResMut<Shown>) {
    let Ok(turn) = turns.get(click.event_target()) else {
        return;
    };
    let last = Tier::for_board(game.book().frontier()).index;
    shown.tier = shown.tier.saturating_add_signed(turn.0).min(last);
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::game::testing::cleared_up_to;

    #[test]
    fn after_clearing_board_one() {
        let game = cleared_up_to(1, 3);
        assert_eq!(cell_state(1, &game), CellState::Current);
        assert_eq!(cell_state(2, &game), CellState::Open);
        assert_eq!(cell_state(3, &game), CellState::Closed);
        assert_eq!(heading(Tier { index: 0 }, &game), "TIDE · STARS 3 / 45");
    }

    #[test]
    fn a_locked_tier_says_what_opens_it() {
        let game = cleared_up_to(15, 1);
        assert_eq!(cell_state(14, &game), CellState::Cleared);
        assert_eq!(cell_state(16, &game), CellState::Closed);
        assert_eq!(
            heading(Tier { index: 1 }, &game),
            "DEEP · OPENS WITH 15 MORE STARS"
        );
    }
}
