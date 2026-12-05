//! The row of buttons under the board, their keyboard shortcuts, and the
//! "are you sure" dialog.
//!
//! Which button shows is derived from `Game` by one pure function, `shown`.
//! There is no Playing/Won/Failed state to switch: after a failed board, Undo
//! simply makes `shown` answer differently on the next paint.
//!
//! A key and a click take the same road: both end in `press(control, ..)`.
//!
//! Hides: which control shows when, when a request needs a confirmation,
//! which key does what.

use bevy::prelude::*;
use plus_out_core::Status;

use crate::buttons::{self, Activate, Disabled, Look};
use crate::game::{Action, Game};
use crate::page::{self, Area, Page};
use crate::screens::{GoTo, Screen};
use crate::theme::{self, Fonts};

/// One button of the row. All are spawned once; `shown` decides which are visible.
#[derive(Component, Clone, Copy, Debug, PartialEq, Eq)]
enum Control {
    Undo,
    Hint,
    Restart,
    /// Restart, offered after failing. Never asks first.
    Retry,
    /// Restart, offered after a win with fewer than three stars. Never asks first.
    TryAgain,
    Next,
    /// Shown in place of `Next` while the next tier is locked. Opens the boards screen.
    Boards,
}

/// `None`: hidden. `Some(false)`: visible but greyed out. `Some(true)`: usable.
///
/// This function decides only which controls are on the page. Whether a
/// visible control is live is the game's answer, `game.allows(..)`, so the
/// rule for that exists once.
fn shown(control: Control, game: &Game) -> Option<bool> {
    let session = game.session();
    let status = session.status();
    let perfect = session.stars().map(|stars| stars.count()) == Some(3);
    let visible = match control {
        Control::Undo => status != Status::Won,
        Control::Hint => status == Status::Playing,
        Control::Restart => status == Status::Playing,
        Control::Retry => status == Status::Failed,
        Control::TryAgain => status == Status::Won && !perfect,
        Control::Next => status == Status::Won && game.locked_tier().is_none(),
        Control::Boards => status == Status::Won && game.locked_tier().is_some(),
    };
    if !visible {
        return None;
    }
    let Some(action) = action(control) else {
        // Changing the screen is always allowed.
        return Some(true);
    };
    Some(game.allows(action))
}

/// What a control asks the game to do. `Boards` asks nothing: it carries a `GoTo`.
fn action(control: Control) -> Option<Action> {
    match control {
        Control::Undo => Some(Action::Undo),
        Control::Hint => Some(Action::Hint),
        Control::Restart | Control::Retry | Control::TryAgain => Some(Action::Restart),
        Control::Next => Some(Action::NextBoard),
        Control::Boards => None,
    }
}

/// The question to put to the player before `control` does its work, if one is needed.
/// Takes the control, not the action: `Restart` asks, `Retry` and `TryAgain` never do.
fn question(control: Control, game: &Game) -> Option<&'static str> {
    match control {
        Control::Hint if game.session().hints_used() == 0 => {
            Some("A hint costs the par star on this board.")
        }
        Control::Restart => Some("Start this board again?"),
        Control::Undo | Control::Hint | Control::Retry | Control::TryAgain => None,
        Control::Next | Control::Boards => None,
    }
}

/// The open confirmation. At most one exists. It covers the window, so the
/// board cannot be tapped behind it.
#[derive(Component)]
struct Dialog {
    /// What "yes" will do.
    action: Action,
}

#[derive(Component, Clone, Copy)]
enum Answer {
    Yes,
    No,
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, spawn_controls)
        .add_systems(Update, paint_controls.run_if(resource_changed::<Game>))
        .add_systems(Update, keys.run_if(in_state(Screen::Playing)))
        .add_observer(click_control)
        .add_observer(click_answer);
}

fn spawn_controls(mut commands: Commands, page: Single<Entity, With<Page>>, fonts: Res<Fonts>) {
    commands.spawn((
        Node {
            display: Display::Grid,
            width: percent(100),
            // One equal column per button that shows. A hidden button
            // takes no column, so two buttons share the row in halves.
            grid_auto_flow: GridAutoFlow::Column,
            grid_auto_columns: vec![GridTrack::fr(1.0)],
            column_gap: px(page::BUTTON_GAP),
            ..page::area(Area::Controls)
        },
        ChildOf(*page),
        children![
            (Control::Undo, buttons::pill("UNDO", Look::Quiet, &fonts)),
            (Control::Hint, buttons::pill("HINT", Look::Quiet, &fonts)),
            (
                Control::Restart,
                buttons::pill("RESTART", Look::Quiet, &fonts)
            ),
            (
                Control::Retry,
                buttons::pill("RETRY", Look::Primary, &fonts)
            ),
            (
                Control::TryAgain,
                buttons::pill("TRY AGAIN", Look::Quiet, &fonts)
            ),
            (
                Control::Next,
                buttons::pill("NEXT BOARD", Look::Primary, &fonts)
            ),
            (
                Control::Boards,
                GoTo(Screen::Boards),
                buttons::pill("BOARDS", Look::Primary, &fonts)
            ),
        ],
    ));
}

/// Shows, hides and greys the controls. Idempotent.
fn paint_controls(
    game: Res<Game>,
    mut controls: Query<(Entity, &Control, &mut Node)>,
    mut commands: Commands,
) {
    for (entity, control, mut node) in &mut controls {
        match shown(*control, &game) {
            None => node.display = Display::None,
            Some(live) => {
                node.display = Display::Flex;
                if live {
                    commands.entity(entity).remove::<Disabled>();
                } else {
                    commands.entity(entity).insert(Disabled);
                }
            }
        }
    }
}

/// The one road for a control, whether clicked or typed.
fn press(control: Control, game: &Game, fonts: &Fonts, commands: &mut Commands) {
    if shown(control, game) != Some(true) {
        return;
    }
    let Some(action) = action(control) else {
        return;
    };
    let Some(words) = question(control, game) else {
        commands.trigger(action);
        return;
    };
    commands.spawn((
        Dialog { action },
        // Leaving for the boards screen with B closes the question unanswered.
        DespawnOnExit(Screen::Playing),
        Node {
            position_type: PositionType::Absolute,
            width: percent(100),
            height: percent(100),
            justify_content: JustifyContent::Center,
            align_items: AlignItems::Center,
            ..default()
        },
        BackgroundColor(theme::NAVY.with_alpha(0.85)),
        GlobalZIndex(20),
        children![(
            Node {
                flex_direction: FlexDirection::Column,
                align_items: AlignItems::Center,
                row_gap: px(20),
                padding: UiRect::all(px(28)),
                border_radius: BorderRadius::all(px(28)),
                ..default()
            },
            BackgroundColor(theme::NAVY_RAISED),
            children![
                theme::label(words, 18.0, theme::CREAM, fonts),
                (
                    Node {
                        display: Display::Grid,
                        grid_template_columns: RepeatedGridTrack::px(2, page::THIRD),
                        column_gap: px(page::BUTTON_GAP),
                        ..default()
                    },
                    children![
                        (Answer::Yes, buttons::pill("YES", Look::Primary, fonts)),
                        (Answer::No, buttons::pill("NO", Look::Quiet, fonts)),
                    ],
                ),
            ],
        )],
    ));
}

fn click_control(
    click: On<Activate>,
    controls: Query<&Control>,
    game: Res<Game>,
    fonts: Res<Fonts>,
    mut commands: Commands,
) {
    let Ok(control) = controls.get(click.entity) else {
        return;
    };
    press(*control, &game, &fonts, &mut commands);
}

/// U or Z undo, H hint, R restart (whichever of the three restarts is on
/// offer). While a dialog is open: Enter yes, Escape no.
/// N or Enter next board, when no dialog is open.
fn keys(
    keys: Res<ButtonInput<KeyCode>>,
    game: Res<Game>,
    dialogs: Query<(Entity, &Dialog)>,
    fonts: Res<Fonts>,
    mut commands: Commands,
) {
    if let Ok((entity, dialog)) = dialogs.single() {
        if keys.just_pressed(KeyCode::Enter) {
            commands.trigger(dialog.action);
            commands.entity(entity).despawn();
        } else if keys.just_pressed(KeyCode::Escape) {
            commands.entity(entity).despawn();
        }
        return;
    }
    let control = if keys.any_just_pressed([KeyCode::KeyU, KeyCode::KeyZ]) {
        Control::Undo
    } else if keys.just_pressed(KeyCode::KeyH) {
        Control::Hint
    } else if keys.just_pressed(KeyCode::KeyR) {
        let restarts = [Control::Restart, Control::Retry, Control::TryAgain];
        let Some(restart) = restarts
            .into_iter()
            .find(|&restart| shown(restart, &game).is_some())
        else {
            return;
        };
        restart
    } else if keys.any_just_pressed([KeyCode::KeyN, KeyCode::Enter]) {
        Control::Next
    } else {
        return;
    };
    press(control, &game, &fonts, &mut commands);
}

fn click_answer(
    click: On<Activate>,
    answers: Query<&Answer>,
    dialogs: Query<(Entity, &Dialog)>,
    mut commands: Commands,
) {
    let Ok(answer) = answers.get(click.entity) else {
        return;
    };
    let Ok((entity, dialog)) = dialogs.single() else {
        return;
    };
    match answer {
        Answer::Yes => commands.trigger(dialog.action),
        Answer::No => {}
    }
    commands.entity(entity).despawn();
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::game::testing;

    const ALL: [Control; 7] = [
        Control::Undo,
        Control::Hint,
        Control::Restart,
        Control::Retry,
        Control::TryAgain,
        Control::Next,
        Control::Boards,
    ];

    fn shown_all(game: &Game) -> [Option<bool>; 7] {
        ALL.map(|control| shown(control, game))
    }

    fn questions_all(game: &Game) -> [Option<&'static str>; 7] {
        ALL.map(|control| question(control, game))
    }

    const HINT_QUESTION: Option<&str> = Some("A hint costs the par star on this board.");
    const RESTART_QUESTION: Option<&str> = Some("Start this board again?");

    #[test]
    fn a_fresh_board_shows_undo_and_restart_greyed() {
        let game = testing::after(&[]);
        assert_eq!(
            shown_all(&game),
            [Some(false), Some(true), Some(false), None, None, None, None]
        );
    }

    #[test]
    fn playing_shows_undo_hint_and_restart() {
        let game = testing::after(&[Action::Tap(0)]);
        assert_eq!(
            shown_all(&game),
            [Some(true), Some(true), Some(true), None, None, None, None]
        );
        assert_eq!(
            questions_all(&game),
            [
                None,
                HINT_QUESTION,
                RESTART_QUESTION,
                None,
                None,
                None,
                None
            ]
        );
    }

    #[test]
    fn a_used_hint_does_not_ask_again() {
        let game = testing::after(&[Action::Hint]);
        assert_eq!(question(Control::Hint, &game), None);
    }

    #[test]
    fn failing_shows_undo_and_retry() {
        let game = testing::after(&testing::failing_taps());
        assert_eq!(game.session().status(), Status::Failed);
        assert_eq!(
            shown_all(&game),
            [Some(true), None, None, Some(true), None, None, None]
        );
        assert_eq!(
            questions_all(&game),
            [
                None,
                HINT_QUESTION,
                RESTART_QUESTION,
                None,
                None,
                None,
                None
            ]
        );
    }

    #[test]
    fn a_perfect_win_offers_only_the_next_board() {
        let game = testing::after(&testing::winning_taps());
        assert_eq!(game.session().status(), Status::Won);
        assert_eq!(
            shown_all(&game),
            [None, None, None, None, None, Some(true), None]
        );
        assert_eq!(
            questions_all(&game),
            [
                None,
                HINT_QUESTION,
                RESTART_QUESTION,
                None,
                None,
                None,
                None
            ]
        );
    }

    #[test]
    fn a_win_with_an_undo_offers_try_again() {
        let mut actions = vec![Action::Tap(0), Action::Undo];
        actions.extend(testing::winning_taps());
        let game = testing::after(&actions);
        assert_eq!(game.session().status(), Status::Won);
        assert_eq!(
            shown_all(&game),
            [None, None, None, None, Some(true), Some(true), None]
        );
        assert_eq!(question(Control::TryAgain, &game), None);
    }

    #[test]
    fn a_win_before_a_locked_tier_offers_boards_instead_of_next() {
        let mut world = testing::table();
        testing::clear_up_to(&mut world, 15, 1);
        let game = world.resource::<Game>();
        assert_eq!(game.session().status(), Status::Won);
        assert!(game.locked_tier().is_some());
        assert_eq!(
            shown_all(game),
            [None, None, None, None, Some(true), None, Some(true)]
        );
    }
}
