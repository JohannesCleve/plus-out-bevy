//! The readouts around the board: which board, taps left, the tap meter and
//! the status line ("OUT OF TAPS", "BOARD CLEARED"). All painted from `Game`.
//!
//! Win and fail are not screens. The status line reads
//! `game.session().status()`, which the rules crate keeps.
//!
//! Hides: the pip maths and every word on the page that is not on a button.

use bevy::prelude::*;
use plus_out_core::{Session, Status, Tier};

use crate::game::Game;
use crate::page::{self, Area, Page};
use crate::theme::{self, Fonts};

/// The meter is hidden for an allowance above this, where pips would not fit.
const MAX_PIPS: usize = 24;

/// A text that shows one fact about the session.
#[derive(Component, Clone, Copy)]
enum Readout {
    /// "BOARD · TIDE"
    Tier,
    /// The board number.
    Number,
    TapsLeft,
    /// "PAR 7", "PAR 7 · HINT USED", with "+2 SPARE" when there is slack.
    MeterCaption,
}

/// The "LAST TAP" capsule. Shown while playing with one tap left.
#[derive(Component)]
struct LastTap;

/// Parent of the pips. Its children are rebuilt on every change.
#[derive(Component)]
struct Meter;

#[derive(Component)]
struct StatusLine;

/// One tap of the allowance, as drawn in the meter.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Pip {
    /// Already used.
    Spent,
    /// Still available and inside par: filled lime.
    Par,
    /// Still available beyond par: hollow.
    Spare,
}

/// The pips for a session, first tap on the left. Empty when the allowance
/// is over `MAX_PIPS`, which hides the meter.
fn pips(session: &Session) -> Vec<Pip> {
    let allowance = session.puzzle().allowance;
    if allowance > MAX_PIPS {
        return Vec::new();
    }
    let par = session.puzzle().par();
    let used = session.history().len();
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

/// What the readout says for this session.
fn readout(readout: Readout, session: &Session) -> String {
    let puzzle = session.puzzle();
    match readout {
        Readout::Tier => format!("BOARD · {}", Tier::for_board(puzzle.number).name()),
        Readout::Number => puzzle.number.to_string(),
        Readout::TapsLeft => session.remaining().to_string(),
        Readout::MeterCaption => {
            let mut caption = format!("PAR {}", puzzle.par());
            if session.hints_used() > 0 {
                caption.push_str(" · HINT USED");
            }
            let spare = puzzle.allowance - puzzle.par();
            if spare > 0 {
                caption.push_str(&format!("   +{spare} SPARE"));
            }
            caption
        }
    }
}

/// The status line: empty while playing.
fn status(session: &Session) -> (&'static str, Color) {
    match session.status() {
        Status::Playing => ("", theme::DIM),
        Status::Failed => ("OUT OF TAPS", theme::CORAL),
        Status::Won => {
            let perfect = session.stars().map(|stars| stars.count()) == Some(3);
            if perfect {
                ("PERFECT CLEAR", theme::LIME)
            } else {
                ("BOARD CLEARED", theme::LIME)
            }
        }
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
            justify_content: JustifyContent::SpaceBetween,
            align_items: AlignItems::Center,
            ..page::area(Area::Stats)
        },
        ChildOf(*page),
        children![
            (
                Node {
                    flex_direction: FlexDirection::Column,
                    ..default()
                },
                children![
                    (Readout::Tier, theme::label("", 13.0, theme::DIM, &fonts)),
                    (
                        Readout::Number,
                        theme::label("", 34.0, theme::CREAM, &fonts)
                    ),
                ],
            ),
            (
                LastTap,
                Node {
                    display: Display::None,
                    padding: UiRect::axes(px(12), px(6)),
                    border_radius: BorderRadius::all(px(14)),
                    ..default()
                },
                BackgroundColor(theme::CORAL),
                children![theme::label("LAST TAP", 13.0, theme::NAVY, &fonts)],
            ),
            (
                Node {
                    flex_direction: FlexDirection::Column,
                    align_items: AlignItems::End,
                    ..default()
                },
                children![
                    theme::label("TAPS LEFT", 13.0, theme::DIM, &fonts),
                    (
                        Readout::TapsLeft,
                        theme::label("", 34.0, theme::CREAM, &fonts)
                    ),
                ],
            ),
        ],
    ));
    commands.spawn((
        Node {
            flex_direction: FlexDirection::Column,
            align_items: AlignItems::Center,
            row_gap: px(6),
            ..page::area(Area::Meter)
        },
        ChildOf(*page),
        children![
            (
                Meter,
                Node {
                    column_gap: px(5),
                    ..default()
                },
            ),
            (
                Readout::MeterCaption,
                theme::label("", 13.0, theme::DIM, &fonts)
            ),
        ],
    ));
    commands.spawn((
        StatusLine,
        theme::label("", 20.0, theme::DIM, &fonts),
        // A fixed height, so the page does not jump when the line fills or empties.
        Node {
            min_height: px(44),
            ..page::area(Area::Status)
        },
        ChildOf(*page),
    ));
}

fn paint_readouts(
    game: Res<Game>,
    mut texts: Query<(&Readout, &mut Text)>,
    mut last_tap: Single<&mut Node, With<LastTap>>,
) {
    let session = game.session();
    for (kind, mut text) in &mut texts {
        text.0 = readout(*kind, session);
    }
    let last = session.status() == Status::Playing && session.remaining() == 1;
    last_tap.display = if last { Display::Flex } else { Display::None };
}

/// Rebuilding at most `MAX_PIPS` small nodes per change keeps this free of bookkeeping.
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

fn paint_status(game: Res<Game>, mut line: Single<(&mut Text, &mut TextColor), With<StatusLine>>) {
    let (words, color) = status(game.session());
    let (text, text_color) = &mut *line;
    text.0 = words.to_string();
    text_color.0 = color;
}

#[cfg(test)]
mod tests {
    use super::*;
    use plus_out_core::Puzzle;

    fn board_one() -> Session {
        Session::new(Puzzle::generate(1, 0))
    }

    /// Taps that never clear the board, until the allowance runs out.
    fn fail(session: &mut Session) {
        while session.status() == Status::Playing {
            for index in 0..plus_out_core::CELL_COUNT {
                let mut trial = session.clone();
                trial.tap(index);
                if trial.status() != Status::Won {
                    session.tap(index);
                    break;
                }
            }
        }
    }

    #[test]
    fn pips_split_a_fresh_allowance_into_par_and_spare() {
        // Boards up to 4 taps are exact. The last board of tier 2 has slack.
        let session = Session::new(Puzzle::generate(30, 0));
        let par = session.puzzle().par();
        let allowance = session.puzzle().allowance;
        assert!(allowance > par, "board 30 should have spare taps");
        let pips = pips(&session);
        assert_eq!(pips.len(), allowance);
        assert!(pips[..par].iter().all(|&pip| pip == Pip::Par));
        assert!(pips[par..].iter().all(|&pip| pip == Pip::Spare));
    }

    #[test]
    fn pips_spend_from_the_left() {
        let mut session = board_one();
        let par = session.puzzle().par();
        let first = session.puzzle().solution[0];
        session.tap(first);
        let pips = pips(&session);
        assert_eq!(pips[0], Pip::Spent);
        assert_eq!(pips[1], Pip::Par);
        assert_eq!(pips.iter().filter(|&&pip| pip == Pip::Par).count(), par - 1);
    }

    #[test]
    fn status_is_empty_while_playing() {
        assert_eq!(status(&board_one()).0, "");
    }

    #[test]
    fn status_says_out_of_taps_after_failing() {
        let mut session = board_one();
        fail(&mut session);
        assert_eq!(session.status(), Status::Failed);
        assert_eq!(status(&session), ("OUT OF TAPS", theme::CORAL));
    }

    #[test]
    fn status_tells_a_perfect_clear_from_a_plain_one() {
        let mut perfect = board_one();
        for tap in perfect.puzzle().solution.clone() {
            perfect.tap(tap);
        }
        assert_eq!(status(&perfect), ("PERFECT CLEAR", theme::LIME));

        let mut plain = board_one();
        plain.tap(0);
        plain.undo();
        for tap in plain.puzzle().solution.clone() {
            plain.tap(tap);
        }
        assert_eq!(plain.status(), Status::Won);
        assert_eq!(status(&plain), ("BOARD CLEARED", theme::LIME));
    }
}
