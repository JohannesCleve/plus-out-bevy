//! What the game says around the board, all painted from `Game`.

use bevy::prelude::*;
use plus_out_core::{Session, Status};

use crate::game::Game;
use crate::page::{self, Area, Page};
use crate::theme::{self, Fonts};

/// A text that shows one fact about the session.
#[derive(Component, Clone, Copy)]
enum Readout {
    /// The board's number.
    Number,
    Par,
    /// "TAPS LEFT", or "LAST TAP" while one is left.
    TapsLabel,
    TapsLeft,
}

/// Holds the pips. Its children are made anew after every change.
#[derive(Component)]
struct Meter;

/// Marks the status line under the board.
#[derive(Component)]
struct StatusLine;

/// One tap of the allowance, as the meter draws it.
#[derive(Debug, PartialEq)]
enum Pip {
    /// Already used.
    Spent,
    /// Still to use, and within par: filled lime.
    Par,
    /// Still to use, beyond par: a lime ring.
    Spare,
}

/// The pips for a session, the first tap on the left.
fn pips(session: &Session) -> Vec<Pip> {
    let allowance = session.puzzle().allowance;
    let par = session.puzzle().par();
    let used = allowance - session.remaining();
    let mut pips = Vec::new();
    for position in 0..allowance {
        if position < used {
            pips.push(Pip::Spent);
        } else if position < par {
            pips.push(Pip::Par);
        } else {
            pips.push(Pip::Spare);
        }
    }
    pips
}

/// True while the game is on and exactly one tap is left.
fn last_tap(session: &Session) -> bool {
    session.status() == Status::Playing && session.remaining() == 1
}

/// What the readout says for this session.
fn readout(readout: Readout, session: &Session) -> String {
    let puzzle = session.puzzle();
    match readout {
        Readout::Number => puzzle.number.to_string(),
        Readout::Par => puzzle.par().to_string(),
        Readout::TapsLabel if last_tap(session) => "LAST TAP".to_string(),
        Readout::TapsLabel => "TAPS LEFT".to_string(),
        Readout::TapsLeft => session.remaining().to_string(),
    }
}

/// The colour of the readout. The taps cell turns coral for the last tap.
fn ink(readout: Readout, session: &Session) -> Color {
    match readout {
        Readout::TapsLabel | Readout::TapsLeft if last_tap(session) => theme::CORAL,
        Readout::TapsLabel => theme::DIM,
        Readout::Number | Readout::Par | Readout::TapsLeft => theme::CREAM,
    }
}

/// What the status line says, and in which colour. Nothing while playing.
fn status(session: &Session) -> (&'static str, Color) {
    match session.status() {
        Status::Playing => ("", theme::DIM),
        Status::Failed => ("OUT OF TAPS", theme::CORAL),
        Status::Won => ("BOARD CLEARED", theme::LIME),
    }
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, spawn_hud).add_systems(
        Update,
        (paint_readouts, paint_meter, paint_status).run_if(resource_changed::<Game>),
    );
}

fn spawn_hud(mut commands: Commands, page: Single<Entity, With<Page>>, fonts: Res<Fonts>) {
    commands.spawn((
        Node {
            width: percent(100),
            flex_direction: FlexDirection::Column,
            align_items: AlignItems::Center,
            row_gap: px(12),
            padding: UiRect::vertical(px(14)),
            border_radius: BorderRadius::all(px(24)),
            ..page::area(Area::Stats)
        },
        BackgroundColor(theme::NAVY_RAISED),
        ChildOf(*page),
        children![
            (
                Node {
                    display: Display::Grid,
                    grid_template_columns: RepeatedGridTrack::px(3, page::THIRD),
                    column_gap: px(page::BUTTON_GAP),
                    ..default()
                },
                children![
                    stat(
                        theme::label("BOARD", theme::SMALL, theme::DIM, &fonts),
                        (Readout::Number, value(&fonts)),
                    ),
                    stat(
                        theme::label("PAR", theme::SMALL, theme::DIM, &fonts),
                        (Readout::Par, value(&fonts)),
                    ),
                    stat(
                        (
                            Readout::TapsLabel,
                            theme::label("", theme::SMALL, theme::DIM, &fonts)
                        ),
                        (Readout::TapsLeft, value(&fonts)),
                    ),
                ],
            ),
            (
                Meter,
                Node {
                    column_gap: px(5),
                    ..default()
                },
            ),
        ],
    ));
    commands.spawn((
        StatusLine,
        theme::label("", 20.0, theme::DIM, &fonts),
        // A fixed height, so the page doesn't jump when the line fills or empties.
        Node {
            min_height: px(28),
            ..page::area(Area::Status)
        },
        ChildOf(*page),
    ));
}

/// One cell of the panel: a small label over a large value.
fn stat(label: impl Bundle, value: impl Bundle) -> impl Bundle {
    (
        Node {
            flex_direction: FlexDirection::Column,
            align_items: AlignItems::Center,
            ..default()
        },
        children![label, value],
    )
}

fn value(fonts: &Fonts) -> impl Bundle {
    theme::label("", 34.0, theme::CREAM, fonts)
}

fn paint_readouts(game: Res<Game>, mut texts: Query<(&Readout, &mut Text, &mut TextColor)>) {
    let session = game.session();
    for (kind, mut text, mut color) in &mut texts {
        text.0 = readout(*kind, session);
        color.0 = ink(*kind, session);
    }
}

/// Makes the pips anew. There are only a few, so that's simpler than
/// keeping track of which ones changed.
fn paint_meter(game: Res<Game>, meter: Single<Entity, With<Meter>>, mut commands: Commands) {
    commands.entity(*meter).despawn_related::<Children>();
    for pip in pips(game.session()) {
        let (fill, border) = match pip {
            Pip::Spent => (theme::NAVY_RAISED, theme::NAVY_LINE),
            Pip::Par => (theme::LIME, theme::LIME),
            Pip::Spare => (Color::NONE, theme::LIME),
        };
        commands.entity(*meter).with_child((
            Node {
                width: px(12),
                height: px(12),
                border: UiRect::all(px(2)),
                border_radius: BorderRadius::all(px(6)),
                ..default()
            },
            BackgroundColor(fill),
            BorderColor::all(border),
        ));
    }
}

fn paint_status(game: Res<Game>, line: Single<(&mut Text, &mut TextColor), With<StatusLine>>) {
    let (words, color) = status(game.session());
    let (mut text, mut text_color) = line.into_inner();
    text.0 = words.to_string();
    text_color.0 = color;
}

#[cfg(test)]
mod tests {
    use super::*;
    use plus_out_core::{MINIMUM_TAP_COUNT, Puzzle};

    /// Board 1 from seed 0, the board the game starts with.
    fn board_one() -> Session {
        Session::new(Puzzle::generate_with_tap_count(1, MINIMUM_TAP_COUNT, 0))
    }

    #[test]
    fn a_new_board_has_all_its_taps() {
        let session = board_one();
        assert_eq!(readout(Readout::TapsLeft, &session), "3");
        assert_eq!(pips(&session), vec![Pip::Par, Pip::Par, Pip::Par]);
        assert_eq!(status(&session).0, "");
    }

    #[test]
    fn pips_are_spent_from_the_left() {
        let mut session = board_one();
        session.tap(0);
        assert_eq!(pips(&session), vec![Pip::Spent, Pip::Par, Pip::Par]);
    }

    #[test]
    fn the_taps_cell_turns_coral_for_the_last_tap() {
        let mut session = board_one();
        session.tap(0);
        session.tap(0);
        assert_eq!(readout(Readout::TapsLabel, &session), "LAST TAP");
        assert_eq!(ink(Readout::TapsLeft, &session), theme::CORAL);
    }

    #[test]
    fn the_status_line_says_how_it_ended() {
        let mut lost = board_one();
        for _ in 0..3 {
            lost.tap(0);
        }
        assert_eq!(status(&lost), ("OUT OF TAPS", theme::CORAL));

        let mut won = board_one();
        for tap in won.puzzle().solution.clone() {
            won.tap(tap);
        }
        assert_eq!(status(&won), ("BOARD CLEARED", theme::LIME));
    }
}
