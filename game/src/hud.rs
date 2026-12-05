//! The readouts around the board: the panel above it (which board, par,
//! taps left and the tap meter) and the status line under it ("OUT OF TAPS",
//! "BOARD CLEARED"). All painted from `Game`.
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
    Par,
    /// "TAPS LEFT", or "LAST TAP" while one is left.
    TapsLabel,
    TapsLeft,
    /// Beside the meter: "+2 SPARE", "HINT USED", both or neither.
    Note,
}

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

fn last_tap(session: &Session) -> bool {
    session.status() == Status::Playing && session.remaining() == 1
}

/// What the readout says for this session.
fn readout(readout: Readout, session: &Session) -> String {
    let puzzle = session.puzzle();
    match readout {
        Readout::Tier => format!("BOARD · {}", Tier::for_board(puzzle.number).name()),
        Readout::Number => puzzle.number.to_string(),
        Readout::Par => puzzle.par().to_string(),
        Readout::TapsLabel if last_tap(session) => "LAST TAP".to_string(),
        Readout::TapsLabel => "TAPS LEFT".to_string(),
        Readout::TapsLeft => session.remaining().to_string(),
        Readout::Note => {
            let mut notes = Vec::new();
            let spare = puzzle.allowance - puzzle.par();
            if spare > 0 {
                notes.push(format!("+{spare} SPARE"));
            }
            if session.hints_used() > 0 {
                notes.push("HINT USED".to_string());
            }
            notes.join(" · ")
        }
    }
}

/// The colour of the readout. The taps cell turns coral for the last tap.
fn ink(readout: Readout, session: &Session) -> Color {
    match readout {
        Readout::TapsLabel | Readout::TapsLeft if last_tap(session) => theme::CORAL,
        Readout::Tier | Readout::TapsLabel | Readout::Note => theme::DIM,
        Readout::Number | Readout::Par | Readout::TapsLeft => theme::CREAM,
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
    // One panel, styled like the board under it. Its three cells are the
    // thirds of the page, so each fact sits under a button of the top bar.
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
                        (
                            Readout::Tier,
                            theme::label("", theme::SMALL, theme::DIM, &fonts),
                            // The longest, BOARD · LEGEND 10, is a few pixels
                            // wider than a third. It spills into the gap
                            // instead of breaking onto a second line.
                            TextLayout::no_wrap(),
                        ),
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
                Node {
                    align_items: AlignItems::Center,
                    column_gap: px(12),
                    // One line of note, so the strip keeps its height
                    // when the note is gone.
                    min_height: px(20),
                    ..default()
                },
                children![
                    (
                        Meter,
                        Node {
                            column_gap: px(5),
                            ..default()
                        },
                    ),
                    (
                        Readout::Note,
                        theme::label("", theme::SMALL, theme::DIM, &fonts)
                    ),
                ],
            ),
        ],
    ));
    commands.spawn((
        StatusLine,
        theme::label("", 20.0, theme::DIM, &fonts),
        // A fixed height, so the page does not jump when the line fills or empties.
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

fn paint_readouts(
    game: Res<Game>,
    mut texts: Query<(&Readout, &mut Text, &mut TextColor, &mut Node)>,
) {
    let session = game.session();
    for (kind, mut text, mut color, mut node) in &mut texts {
        text.0 = readout(*kind, session);
        color.0 = ink(*kind, session);
        if let Readout::Note = kind {
            // Gone, not just empty, so the gap beside it goes too and the
            // pips stay centred.
            node.display = if text.0.is_empty() {
                Display::None
            } else {
                Display::Flex
            };
        }
    }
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
    use crate::game::testing;
    use plus_out_core::Puzzle;

    fn board_one() -> Session {
        Session::new(Puzzle::generate(1, 0))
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
    fn the_note_names_spare_taps_and_a_used_hint() {
        assert_eq!(readout(Readout::Note, &board_one()), "", "board 1 is exact");

        let mut session = Session::new(Puzzle::generate(30, 0));
        let spare = session.puzzle().allowance - session.puzzle().par();
        assert_eq!(readout(Readout::Note, &session), format!("+{spare} SPARE"));
        session.request_hint();
        assert_eq!(
            readout(Readout::Note, &session),
            format!("+{spare} SPARE · HINT USED")
        );
    }

    #[test]
    fn the_taps_cell_turns_coral_for_the_last_tap() {
        let mut session = board_one();
        assert_eq!(readout(Readout::TapsLabel, &session), "TAPS LEFT");
        assert_eq!(ink(Readout::TapsLeft, &session), theme::CREAM);

        let solution = session.puzzle().solution.clone();
        for &tap in &solution[..solution.len() - 1] {
            session.tap(tap);
        }
        assert_eq!(session.remaining(), 1);
        assert_eq!(readout(Readout::TapsLabel, &session), "LAST TAP");
        assert_eq!(ink(Readout::TapsLabel, &session), theme::CORAL);
        assert_eq!(ink(Readout::TapsLeft, &session), theme::CORAL);

        session.tap(*solution.last().unwrap());
        assert_eq!(
            readout(Readout::TapsLabel, &session),
            "TAPS LEFT",
            "a cleared board has no last tap"
        );
    }

    #[test]
    fn status_is_empty_while_playing() {
        assert_eq!(status(&board_one()).0, "");
    }

    #[test]
    fn status_says_out_of_taps_after_failing() {
        let game = testing::after(&testing::failing_taps());
        assert_eq!(game.session().status(), Status::Failed);
        assert_eq!(status(game.session()), ("OUT OF TAPS", theme::CORAL));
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
