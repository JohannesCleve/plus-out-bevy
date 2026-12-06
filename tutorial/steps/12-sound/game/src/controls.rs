//! The row of buttons under the board. Which buttons show is worked out
//! from `Game` by one pure function, `shown`.

use bevy::prelude::*;
use plus_out_core::Status;

use crate::buttons::{Activate, Disabled, Look, pill};
use crate::game::{Action, Game};
use crate::page::{self, Area, Page};
use crate::theme::Fonts;

/// One button of the row. All are spawned once, and `shown` decides which
/// are on the page.
#[derive(Component, Clone, Copy)]
enum Control {
    Undo,
    Hint,
    Restart,
    /// Restart, offered after a lost board.
    Retry,
    Next,
}

/// What a control asks the game to do.
fn action(control: Control) -> Action {
    match control {
        Control::Undo => Action::Undo,
        Control::Hint => Action::Hint,
        Control::Restart | Control::Retry => Action::Restart,
        Control::Next => Action::NextBoard,
    }
}

/// `None`: not on the page. `Some(false)`: on the page, but greyed out.
/// `Some(true)`: ready to press.
fn shown(control: Control, game: &Game) -> Option<bool> {
    let status = game.session().status();
    let visible = match control {
        Control::Undo => status != Status::Won,
        Control::Hint | Control::Restart => status == Status::Playing,
        Control::Retry => status == Status::Failed,
        Control::Next => status == Status::Won,
    };
    if visible {
        Some(game.allows(action(control)))
    } else {
        None
    }
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, spawn_controls)
        .add_systems(Update, paint_controls.run_if(resource_changed::<Game>))
        .add_observer(click_control);
}

fn spawn_controls(mut commands: Commands, page: Single<Entity, With<Page>>, fonts: Res<Fonts>) {
    commands.spawn((
        Node {
            display: Display::Grid,
            width: percent(100),
            // One equal column for each button on the page. A hidden button
            // takes no column, so two buttons share the row in halves.
            grid_auto_flow: GridAutoFlow::Column,
            grid_auto_columns: vec![GridTrack::fr(1.0)],
            column_gap: px(page::BUTTON_GAP),
            ..page::area(Area::Controls)
        },
        ChildOf(*page),
        children![
            (Control::Undo, pill("UNDO", Look::Quiet, &fonts)),
            (Control::Hint, pill("HINT", Look::Quiet, &fonts)),
            (Control::Restart, pill("RESTART", Look::Quiet, &fonts)),
            (Control::Retry, pill("RETRY", Look::Primary, &fonts)),
            (Control::Next, pill("NEXT BOARD", Look::Primary, &fonts)),
        ],
    ));
}

/// Shows, hides and greys out the buttons.
fn paint_controls(
    game: Res<Game>,
    mut controls: Query<(Entity, &Control, &mut Node)>,
    mut commands: Commands,
) {
    for (entity, control, mut node) in &mut controls {
        match shown(*control, &game) {
            None => node.display = Display::None,
            Some(ready) => {
                node.display = Display::Flex;
                if ready {
                    commands.entity(entity).remove::<Disabled>();
                } else {
                    commands.entity(entity).insert(Disabled);
                }
            }
        }
    }
}

fn click_control(click: On<Activate>, controls: Query<&Control>, mut commands: Commands) {
    let Ok(control) = controls.get(click.event_target()) else {
        return;
    };
    commands.trigger(action(*control));
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::game::testing::after;

    const ALL: [Control; 5] = [
        Control::Undo,
        Control::Hint,
        Control::Restart,
        Control::Retry,
        Control::Next,
    ];

    /// How each control in `ALL` shows, in the same order.
    fn shown_all(game: &Game) -> [Option<bool>; 5] {
        ALL.map(|control| shown(control, game))
    }

    #[test]
    fn a_new_board_offers_a_hint() {
        let game = after(&[]);
        assert_eq!(
            shown_all(&game),
            [Some(false), Some(true), Some(false), None, None]
        );
    }

    #[test]
    fn a_hint_greys_itself_out() {
        let game = after(&[Action::Tap(4), Action::Hint]);
        assert_eq!(
            shown_all(&game),
            [Some(true), Some(false), Some(true), None, None]
        );
    }

    #[test]
    fn a_lost_board_offers_undo_and_retry() {
        let game = after(&[Action::Tap(0), Action::Tap(0), Action::Tap(0)]);
        assert_eq!(shown_all(&game), [Some(true), None, None, Some(true), None]);
    }

    #[test]
    fn a_won_board_offers_only_the_next_board() {
        let game = after(&[Action::Tap(4), Action::Tap(9), Action::Tap(19)]);
        assert_eq!(shown_all(&game), [None, None, None, None, Some(true)]);
    }
}
