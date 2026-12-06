"""Replays tutorial chapter 9 from chapter 8's step folder, in the chapter's order.

Every snippet the chapter shows is applied here as an edit, every command the
chapter runs is run here, and its output is saved to OUT/NN-name.txt, with the
work folder's path written as /path/to/plus_out and the home folder as ~.
Each stage's source files are kept in OUT/snapshots/, for the chapter check.

Every run of the game moves and clicks a virtual mouse and presses keys, with
drive.rs from this folder copied into the game for that run. The row of
buttons makes the page taller again, so the window is 560 by 760 points, and
pictures are 1120 by 1520 pixels.

Cargo works offline and uses the step folder's Cargo.lock, so nothing is
downloaded. The build folder target/tutorial-replay is shared with the other
replays, so Bevy compiles once.

With --write-step, the reader's finished project is copied to
steps/09-buttons-and-keys. Without it, the reader's files must equal that folder's.

Usage: python3 -I replay_09.py REPO OUT [--write-step]
"""
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

REPO = pathlib.Path(sys.argv[1])
OUT = pathlib.Path(sys.argv[2])
WRITE_STEP = "--write-step" in sys.argv
WORK = OUT / "plus_out"
STEP = REPO / "tutorial/steps/09-buttons-and-keys"
TARGET = REPO / "target/tutorial-replay"
DRIVE_RS = pathlib.Path(__file__).resolve().parent / "drive.rs"
shutil.rmtree(OUT, ignore_errors=True)
# shutil.copy gives every file a new timestamp. The build folder is shared, so a
# file that kept its old one could look older than another chapter's build of
# the same crate, and Cargo would run that build instead of this chapter's code.
shutil.copytree(REPO / "tutorial/steps/08-show-the-state", WORK, ignore=shutil.ignore_patterns("target"),
                copy_function=shutil.copy)
TARGET.mkdir(exist_ok=True)
os.symlink(TARGET, WORK / "target")
subprocess.run(["git", "init", "-q"], cwd=WORK, check=True)
SRC = WORK / "game/src"
SESSION = WORK / "core/src/session.rs"
MAIN, GAME, PAGE, KEYS, HINT, BUTTONS, CONTROLS = (
    SRC / f"{name}.rs" for name in ["main", "game", "page", "keys", "hint", "buttons", "controls"])
ENV = dict(os.environ, CARGO_NET_OFFLINE="true")
runs = 0


def save(name, text):
    global runs
    runs += 1
    text = re.sub(r"\x1b\[[0-9;]*m", "", text)  # Bevy colours its log lines
    text = text.replace(str(WORK), "/path/to/plus_out").replace(str(pathlib.Path.home()), "~")
    (OUT / f"{runs:02d}-{name}.txt").write_text(text)


def edit(path, anchor, new, before=False):
    text = path.read_text()
    assert text.count(anchor) == 1, f"anchor not unique in {path.name}: {anchor!r}"
    path.write_text(text.replace(anchor, new + anchor if before else anchor + new))


def replace(path, old, new):
    text = path.read_text()
    assert text.count(old) == 1, f"not unique in {path.name}: {old!r}"
    path.write_text(text.replace(old, new))


def run(name, *command):
    start = time.monotonic()
    done = subprocess.run(command, cwd=WORK, capture_output=True, text=True, env=ENV)
    save(name, done.stdout + done.stderr + f"\n[replay: exit {done.returncode}, {time.monotonic() - start:.1f} s]\n")
    return done.returncode


def snapshot(name):
    """Keeps a copy of every source file as it stands, for the chapter check."""
    folder = OUT / "snapshots" / name
    folder.mkdir(parents=True)
    for path in SRC.glob("*.rs"):
        shutil.copy(path, folder / path.name)
    shutil.copy(SESSION, folder / "session.rs")


def formatted():
    """Every snippet is written the way `cargo fmt` would write it."""
    done = subprocess.run(["cargo", "fmt", "--check"], cwd=WORK, capture_output=True, text=True, env=ENV)
    assert done.returncode == 0, done.stdout


def play(name, script):
    """Runs the game with `cargo run`, as the reader does, with the virtual mouse
    and keyboard following `script` (see drive.rs). Saves what the game printed.
    A `shot NAME` step saves OUT/NAME.png."""
    kept = MAIN.read_text()
    shutil.copy(DRIVE_RS, SRC / "drive.rs")
    MAIN.write_text(kept.replace("use bevy::prelude::*;\n", "use bevy::prelude::*;\n\nmod drive;\n", 1)
                    .replace("        .add_systems(Startup, spawn_camera)\n",
                             "        .add_plugins(drive::plugin)\n        .add_systems(Startup, spawn_camera)\n"))
    try:
        assert subprocess.run(["cargo", "build", "-q"], cwd=WORK, env=ENV).returncode == 0
        env = dict(ENV, DRIVE=script, SHOT_DIR=str(OUT.resolve()), WINDOW="560x760")
        done = subprocess.run(["cargo", "run"], cwd=WORK, env=env, capture_output=True, text=True, timeout=120)
        save(name, done.stdout + done.stderr + f"\n[replay: exit {done.returncode}]\n")
    finally:
        MAIN.write_text(kept)
        (SRC / "drive.rs").unlink()


# Where tile 0's middle is in the 560 by 760 window. The page is centred, so
# the board moves up by half a row when the row of buttons joins the page.
TOP_WITHOUT_BUTTONS = 254
TOP = 225
# The middle of the row of buttons, and of each button. Three buttons share
# the board's width in thirds, two in halves, and one fills it.
BUTTONS_Y = 693
THIRDS = [128, 280, 432]
HALVES = [166, 394]
OFF = "520 740"


def at(index, top):
    """The middle of a tile, as `x y`."""
    row, column = divmod(index, 5)
    return f"{112 + 84 * column} {top + 84 * row}"


def click(start, index, top):
    """Script steps that move to a tile at time `start` and click it."""
    return f"{start} move {at(index, top)}, {start + 0.3} press, {start + 0.5} release"


def push(start, x):
    """Script steps that move to a button at time `start` and click it."""
    return f"{start} move {x} {BUTTONS_Y}, {start + 0.3} press, {start + 0.5} release"


# Can it undo?
CAN_UNDO = """    /// True when `undo` would take back a tap.
    pub fn can_undo(&self) -> bool {
        !self.history.is_empty() && self.status() != Status::Won
    }

"""
CAN_UNDO_TEST = """
    #[test]
    fn undo_is_possible_only_when_it_would_work() {
        let mut session = Session::new(small_puzzle());
        assert!(!session.can_undo());
        session.tap(0);
        assert!(session.can_undo());
        session.tap(12);
        session.tap(24);
        assert!(!session.can_undo());
    }
"""

# Four new actions.
GAME_B = """//! The game on the table. Holds the rules session, and is the only module
//! that can change it.

use bevy::prelude::*;
use plus_out_core::{Hint, MINIMUM_TAP_COUNT, Puzzle, Session, Status};

/// A request to change the game.
#[derive(Event, Clone, Copy)]
pub enum Action {
    /// Tap the cell with this index (row * 5 + column).
    Tap(usize),
    /// Take back the last tap.
    Undo,
    /// Ask which cell to tap next. Costs the par star.
    Hint,
    /// Take back every tap.
    Restart,
    /// After a win, put the next board on the table.
    NextBoard,
}

/// All rules state of the running game. Its fields are private, so no other
/// module can change them.
#[derive(Resource)]
pub struct Game {
    session: Session,
    /// The answer to the last hint request, until the board changes.
    hint: Option<Hint>,
}

impl Default for Game {
    /// Board 1 from seed 0, so every reader of the tutorial sees the same board.
    fn default() -> Game {
        Game {
            session: Session::new(board(1)),
            hint: None,
        }
    }
}

/// Board `number` from seed 0. Every board is built from as few taps as board 1.
fn board(number: u32) -> Puzzle {
    Puzzle::generate_with_tap_count(number, MINIMUM_TAP_COUNT, 0)
}

impl Game {
    pub fn session(&self) -> &Session {
        &self.session
    }

    pub fn hint(&self) -> Option<Hint> {
        self.hint
    }

    /// Whether `action` would change the game right now.
    pub fn allows(&self, action: Action) -> bool {
        let status = self.session.status();
        match action {
            Action::Tap(_) => status == Status::Playing,
            // A restart takes back every tap, so it works whenever undo does.
            Action::Undo | Action::Restart => self.session.can_undo(),
            Action::Hint => status == Status::Playing && self.hint.is_none(),
            Action::NextBoard => status == Status::Won,
        }
    }

    /// Carries out `action`. Every change clears the hint, and a hint
    /// request then sets a new one.
    fn change(&mut self, action: Action) {
        self.hint = None;
        match action {
            Action::Tap(index) => {
                self.session.tap(index);
            }
            Action::Undo => {
                self.session.undo();
            }
            Action::Hint => self.hint = self.session.request_hint(),
            Action::Restart => self.session.restart(),
            Action::NextBoard => {
                let next = self.session.puzzle().number + 1;
                self.session = Session::new(board(next));
            }
        }
    }
}

pub fn plugin(app: &mut App) {
    app.init_resource::<Game>().add_observer(apply);
}

/// Carries out a request, if the game allows it. The only code that changes
/// the game.
fn apply(action: On<Action>, mut game: ResMut<Game>) {
    // `allows` only reads, so asking doesn't mark `Game` as changed. A
    // refused request changes nothing, and nothing gets painted again.
    if game.allows(*action) {
        game.change(*action);
    }
}
"""
TAP_BRACES = """            Action::Tap(index) => {
                self.session.tap(index);
            }
"""
TAP_BARE = """            Action::Tap(index) => self.session.tap(index),
"""

# Keys.
KEYS_D = """//! The keyboard. Turns a key into an action.

use bevy::prelude::*;

use crate::game::Action;

pub fn plugin(app: &mut App) {
    app.add_systems(Update, press_key);
}

/// U or Z undoes, H asks for a hint, R restarts and N moves on to the next
/// board. `apply` refuses whatever the game doesn't allow right now.
fn press_key(keys: Res<ButtonInput<KeyCode>>, mut commands: Commands) {
    let action = if keys.any_just_pressed([KeyCode::KeyU, KeyCode::KeyZ]) {
        Action::Undo
    } else if keys.just_pressed(KeyCode::KeyH) {
        Action::Hint
    } else if keys.just_pressed(KeyCode::KeyR) {
        Action::Restart
    } else if keys.just_pressed(KeyCode::KeyN) {
        Action::NextBoard
    } else {
        return;
    };
    commands.trigger(action);
}
"""
MOD_KEYS = "mod keys;\n"
PLUGIN_HUD = "        .add_plugins(hud::plugin)\n"
PLUGIN_KEYS = "        .add_plugins(keys::plugin)\n"

# The hint on the board.
HINT_E = """//! How a hint shows: a lime ring around the tile to tap, and a note under
//! the board. `Game` keeps the hint, so this module only paints it.

use bevy::prelude::*;
use plus_out_core::Hint;

use crate::board::Tile;
use crate::game::Game;
use crate::page::{self, Area, Page};
use crate::theme::{self, Fonts};

/// The ring around the hinted tile.
#[derive(Component)]
struct HintRing;

/// The note under the board that says what the hint means.
#[derive(Component)]
struct Note;

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, spawn_note)
        .add_systems(Update, show_hint.run_if(resource_changed::<Game>));
}

/// The note shares its row with the status line. Only one of the two ever
/// has words, because a hint exists only while the board is being played.
fn spawn_note(mut commands: Commands, page: Single<Entity, With<Page>>, fonts: Res<Fonts>) {
    commands.spawn((
        Note,
        theme::label("", theme::SMALL, theme::DIM, &fonts),
        page::area(Area::Status),
        ChildOf(*page),
    ));
}

fn show_hint(
    game: Res<Game>,
    tiles: Query<(Entity, &Tile)>,
    rings: Query<Entity, With<HintRing>>,
    mut note: Single<&mut Text, With<Note>>,
    mut commands: Commands,
) {
    let (target, words) = match game.hint() {
        Some(Hint::Tap(index)) => (Some(index), "Tap the ringed tile. Par star lost."),
        Some(Hint::OffTrack) => (None, "Too far off course for a hint. Undo a few taps."),
        None => (None, ""),
    };
    note.0 = words.to_string();
    for ring in &rings {
        commands.entity(ring).despawn();
    }
    for (entity, tile) in &tiles {
        if Some(tile.index) == target {
            commands.entity(entity).with_child((
                HintRing,
                Pickable::IGNORE,
                Node {
                    position_type: PositionType::Absolute,
                    width: percent(100),
                    height: percent(100),
                    border: UiRect::all(px(5)),
                    border_radius: BorderRadius::all(px(16)),
                    ..default()
                },
                BorderColor::all(theme::LIME),
            ));
        }
    }
}
"""
MOD_HINT = "mod hint;\n"
PLUGIN_KEYS_HINT = "        .add_plugins((keys::plugin, hint::plugin))\n"
GRID_ROW = "        grid_row: GridPlacement::start(area as i16 + 1),\n"
GRID_COLUMN = """        // One column for every node, so two nodes in one row lie on top of
        // each other, instead of making the grid grow a second column.
        grid_column: GridPlacement::start(1),
"""

# What a button is.
BUTTONS_F = """//! What a button is and how it looks. The only module that knows Bevy's
//! button widget: the others spawn a `pill` and observe `Activate`.

use bevy::picking::hover::Hovered;
use bevy::prelude::*;
use bevy::ui::Pressed;
use bevy::ui_widgets::Button;

use crate::theme::{self, Fonts};

/// Triggered on a button when it's clicked.
pub use bevy::ui_widgets::Activate;

/// On a button, greys it out and stops it from activating.
pub use bevy::ui::InteractionDisabled as Disabled;

/// The two looks a button can have.
#[derive(Component, Clone, Copy)]
pub enum Look {
    /// Filled lime: the one thing to do next.
    Primary,
    /// Only an outline: everything else.
    Quiet,
}

/// A rounded button with a word on it.
pub fn pill(word: &str, look: Look, fonts: &Fonts) -> impl Bundle {
    (
        Button,
        Hovered::default(),
        look,
        Node {
            padding: UiRect::axes(px(20), px(10)),
            border: UiRect::all(px(2)),
            border_radius: BorderRadius::all(px(22)),
            justify_content: JustifyContent::Center,
            ..default()
        },
        children![theme::label(word, theme::SMALL, theme::CREAM, fonts)],
    )
}

/// The fill, the border and the word's colour of a pill.
fn colours(look: Look, hovered: bool, pressed: bool, disabled: bool) -> (Color, Color, Color) {
    match look {
        _ if disabled => (Color::NONE, theme::NAVY_RAISED, theme::NAVY_LINE),
        Look::Primary if pressed => (theme::LIME.darker(0.15), theme::LIME, theme::NAVY),
        Look::Primary if hovered => (theme::LIME.lighter(0.1), theme::LIME, theme::NAVY),
        Look::Primary => (theme::LIME, theme::LIME, theme::NAVY),
        Look::Quiet if pressed => (theme::NAVY_LINE, theme::NAVY_LINE, theme::CREAM),
        Look::Quiet if hovered => (theme::NAVY_RAISED, theme::NAVY_LINE, theme::CREAM),
        Look::Quiet => (Color::NONE, theme::NAVY_LINE, theme::CREAM),
    }
}

pub fn plugin(app: &mut App) {
    app.add_systems(Update, paint_pills);
}

/// Paints every pill on every frame, as Bevy's own button example does.
/// For a handful of buttons that costs next to nothing.
fn paint_pills(
    pills: Query<(Entity, &Look, &Hovered, Has<Pressed>, &Children)>,
    disabled: Query<(), With<Disabled>>,
    mut faces: Query<(&mut BackgroundColor, &mut BorderColor)>,
    mut words: Query<&mut TextColor>,
) {
    for (pill, look, hovered, pressed, children) in &pills {
        let (fill, border, ink) = colours(*look, hovered.get(), pressed, disabled.contains(pill));
        if let Ok((mut face, mut edge)) = faces.get_mut(pill) {
            face.0 = fill;
            edge.set_all(border);
        }
        for child in children.iter() {
            if let Ok(mut color) = words.get_mut(child) {
                color.0 = ink;
            }
        }
    }
}
"""
MOD_BUTTONS = "mod buttons;\n"
PLUGIN_BUTTONS = "        .add_plugins(buttons::plugin)\n"
USE_BUTTON = "use bevy::ui_widgets::Button;\n"

# The row of buttons.
AREA_OLD = """pub enum Area {
    Stats,
    Board,
    Status,
}
"""
AREA_NEW = """pub enum Area {
    Stats,
    Board,
    Status,
    Controls,
}
"""
CONTROLS_G = """//! The row of buttons under the board. Which buttons show is worked out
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
"""
MOD_CONTROLS = "mod controls;\n"
PLUGIN_BUTTONS_CONTROLS = "        .add_plugins((buttons::plugin, controls::plugin))\n"

# Test the buttons.
GAME_TESTS = """
#[cfg(test)]
pub mod testing {
    use super::*;

    /// The game after `actions`, each sent to `apply` as a click would.
    pub fn after(actions: &[Action]) -> Game {
        let mut world = World::new();
        world.init_resource::<Game>();
        world.add_observer(apply);
        for &action in actions {
            world.trigger(action);
        }
        world.remove_resource::<Game>().unwrap()
    }
}

#[cfg(test)]
mod tests {
    use super::testing::after;
    use super::*;

    #[test]
    fn a_tap_clears_the_hint() {
        assert!(after(&[Action::Hint]).hint().is_some());
        assert_eq!(after(&[Action::Hint, Action::Tap(4)]).hint(), None);
    }

    #[test]
    fn next_board_waits_for_a_win() {
        let game = after(&[Action::NextBoard]);
        assert_eq!(game.session().puzzle().number, 1);
        let game = after(&[
            Action::Tap(4),
            Action::Tap(9),
            Action::Tap(19),
            Action::NextBoard,
        ]);
        assert_eq!(game.session().puzzle().number, 2);
    }
}
"""
CONTROLS_TESTS = """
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
"""

# Make it yours: TRY AGAIN.
RETRY_DOC = """    /// Restart, offered after a lost board.
    Retry,
"""
TRY_AGAIN_VARIANT = """    /// Restart, offered after a win that missed a star.
    TryAgain,
"""
ACTION_OLD = """        Control::Restart | Control::Retry => Action::Restart,
"""
ACTION_NEW = """        Control::Restart | Control::Retry | Control::TryAgain => Action::Restart,
"""
SHOWN_NEXT = """        Control::Next => status == Status::Won,
"""
SHOWN_TRY_AGAIN = """        Control::TryAgain => game.session().stars().is_some_and(|s| s.count() < 3),
"""
SPAWN_NEXT = """            (Control::Next, pill("NEXT BOARD", Look::Primary, &fonts)),
"""
SPAWN_TRY_AGAIN = """            (Control::TryAgain, pill("TRY AGAIN", Look::Quiet, &fonts)),
"""
ALLOWS_OLD = """            // A restart takes back every tap, so it works whenever undo does.
            Action::Undo | Action::Restart => self.session.can_undo(),
"""
ALLOWS_NEW = """            Action::Undo => self.session.can_undo(),
            // A restart takes back every tap, and tries a won board again.
            Action::Restart => self.session.can_undo() || status == Status::Won,
"""

# Can it undo?
edit(SESSION, "    /// Takes back the last tap. Returns false, and counts nothing, when\n", CAN_UNDO, before=True)
text = SESSION.read_text()
assert text.endswith("    }\n}\n")
SESSION.write_text(text[:-2] + CAN_UNDO_TEST + "}\n")
formatted()
run("test-can-undo", "cargo", "test", "undo_is_possible")
snapshot("a-can-undo")

# Four new actions.
GAME.write_text(GAME_B)
formatted()
run("build-actions", "cargo", "build")
snapshot("b-actions")
replace(GAME, TAP_BRACES, TAP_BARE)
run("build-bare-tap", "cargo", "build")
replace(GAME, TAP_BARE, TAP_BRACES)

# Keys.
KEYS.write_text(KEYS_D)
edit(MAIN, "mod input;\n", MOD_KEYS)
edit(MAIN, PLUGIN_HUD, PLUGIN_KEYS)
formatted()
run("build-keys", "cargo", "build")
snapshot("c-keys")
T = TOP_WITHOUT_BUTTONS
play("play-keys", f"{click(2, 0, T)}, 2.8 move {OFF}, 3.3 shot x-keys-tapped, 3.6 key KeyU, 4.2 shot x-keys-undone, "
     f"{click(4.5, 4, T)}, {click(5.2, 9, T)}, {click(5.9, 19, T)}, 6.7 move {OFF}, 7.2 shot x-keys-won, "
     f"7.6 key KeyN, 8.3 shot 09-board-two, {click(8.7, 0, T)}, {click(9.4, 0, T)}, {click(10.1, 0, T)}, "
     f"10.9 move {OFF}, 11.3 key KeyN, 11.9 shot x-keys-lost, 12.3 key KeyR, 12.9 shot x-keys-restarted, 13.3 quit")

# The hint on the board.
HINT.write_text(HINT_E)
edit(MAIN, "mod game;\n", MOD_HINT)
replace(MAIN, PLUGIN_KEYS, PLUGIN_KEYS_HINT)
formatted()
run("build-hint", "cargo", "build")
snapshot("d-hint")
play("play-squeezed", "2.5 key KeyH, 3.5 shot 09-squeezed, 4 quit")
edit(PAGE, GRID_ROW, GRID_COLUMN)
formatted()
run("build-column", "cargo", "build")
snapshot("e-column")
play("play-ring", f"2.5 key KeyH, 3.3 shot x-ring, {click(3.6, 4, T)}, 4.4 move {OFF}, 5 shot x-ring-gone, "
     "5.5 key KeyH, 6.2 shot x-ring-again, 6.6 quit")

# What a button is.
BUTTONS.write_text(BUTTONS_F)
edit(MAIN, "mod board;\n", MOD_BUTTONS)
edit(MAIN, PLUGIN_KEYS_HINT, PLUGIN_BUTTONS)
formatted()
run("build-buttons", "cargo", "build")
snapshot("f-buttons")
replace(BUTTONS, USE_BUTTON, "")
run("build-old-button", "cargo", "build")
edit(BUTTONS, "use bevy::ui::Pressed;\n", USE_BUTTON)

# The row of buttons.
replace(PAGE, AREA_OLD, AREA_NEW)
CONTROLS.write_text(CONTROLS_G)
edit(MAIN, "mod buttons;\n", MOD_CONTROLS)
replace(MAIN, PLUGIN_BUTTONS, PLUGIN_BUTTONS_CONTROLS)
formatted()
run("build-controls", "cargo", "build")
snapshot("g-controls")
T = TOP
play("play-controls", f"3 shot 09-buttons, {click(3.4, 4, T)}, {push(4.1, THIRDS[1])}, 4.9 move {OFF}, "
     f"5.6 shot 09-hint, {push(6, THIRDS[2])}, {click(6.8, 0, T)}, {click(7.5, 0, T)}, {click(8.2, 0, T)}, "
     f"9 move {OFF}, 9.6 shot 09-lost, {push(10, HALVES[1])}, 10.8 move {OFF}, 11.4 shot x-retried, "
     f"{click(11.8, 4, T)}, {click(12.5, 9, T)}, {click(13.2, 19, T)}, 14 move {OFF}, 14.6 shot 09-won, "
     f"{push(15, 280)}, 15.8 move {OFF}, 16.4 shot x-next, 16.8 quit")

# Test the buttons.
GAME.write_text(GAME.read_text() + GAME_TESTS)
CONTROLS.write_text(CONTROLS.read_text() + CONTROLS_TESTS)
formatted()
run("test-controls", "cargo", "test")
snapshot("h-tests")

# Tidy up.
run("fmt-check", "cargo", "fmt", "--check")
run("clippy", "cargo", "clippy")
run("test", "cargo", "test")

FILES = ["Cargo.toml", "Cargo.lock", "core/src/session.rs", "game/Cargo.toml", "game/src/main.rs",
         "game/src/game.rs", "game/src/theme.rs", "game/src/page.rs", "game/src/board.rs", "game/src/input.rs",
         "game/src/hud.rs", "game/src/keys.rs", "game/src/hint.rs", "game/src/buttons.rs", "game/src/controls.rs",
         "game/assets/fonts/Fredoka-Variable.ttf", "game/assets/fonts/OFL.txt"]
if WRITE_STEP:
    shutil.rmtree(STEP, ignore_errors=True)
    shutil.copytree(WORK, STEP, ignore=shutil.ignore_patterns("target", ".git"), symlinks=True)
    print("wrote", STEP)
for name in FILES:
    print(name, "matches the step folder:", (WORK / name).read_bytes() == (STEP / name).read_bytes())

# Make it yours, both answers, then put the files back.
play("play-off-course", f"{click(2, 0, T)}, 2.8 move {OFF}, 3.2 key KeyH, 3.9 shot x-off-course, 4.3 key KeyU, "
     "4.9 shot x-off-course-undone, 5.3 quit")
kept_game, kept_controls = GAME.read_text(), CONTROLS.read_text()
edit(CONTROLS, RETRY_DOC, TRY_AGAIN_VARIANT)
run("challenge-try-again-variant", "cargo", "build")
replace(CONTROLS, ACTION_OLD, ACTION_NEW)
edit(CONTROLS, SHOWN_NEXT, SHOWN_TRY_AGAIN, before=True)
edit(CONTROLS, SPAWN_NEXT, SPAWN_TRY_AGAIN, before=True)
formatted()
run("challenge-try-again-grey-build", "cargo", "build")
TWO_STARS = (f"{click(2, 4, T)}, 2.8 move {OFF}, 3.2 key KeyU, {click(3.6, 4, T)}, {click(4.3, 9, T)}, "
             f"{click(5, 19, T)}, 5.8 move {OFF}")
play("play-try-again-grey", f"{TWO_STARS}, 6.4 shot x-try-again-grey, 6.8 quit")
replace(GAME, ALLOWS_OLD, ALLOWS_NEW)
formatted()
run("challenge-try-again-build", "cargo", "build")
run("challenge-try-again-test", "cargo", "test")
run("challenge-try-again-clippy", "cargo", "clippy")
play("play-try-again", f"{TWO_STARS}, 6.4 shot 09-try-again, {push(6.8, HALVES[0])}, 7.6 move {OFF}, "
     "8.2 shot x-tried-again, 8.6 quit")
GAME.write_text(kept_game)
CONTROLS.write_text(kept_controls)
