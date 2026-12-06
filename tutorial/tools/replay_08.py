"""Replays tutorial chapter 8 from chapter 7's step folder, in the chapter's order.

Every snippet the chapter shows is applied here as an edit, every command the
chapter runs is run here, and its output is saved to OUT/NN-name.txt, with the
work folder's path written as /path/to/plus_out and the home folder as ~.
Each stage's source files are kept in OUT/snapshots/, for the chapter check.

Every run of the game moves and clicks a virtual mouse, with drive.rs from this
folder copied into the game for that run. The page is taller than the board
now, so the window is 560 by 680 points, and pictures are 1120 by 1360 pixels.

Cargo works offline and uses the step folder's Cargo.lock, so nothing is
downloaded. The build folder target/tutorial-replay is shared with the other
replays, so Bevy compiles once.

With --write-step, the reader's finished project is copied to
steps/08-show-the-state. Without it, the reader's files must equal that folder's.

Usage: python3 -I replay_08.py REPO OUT [--write-step]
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
STEP = REPO / "tutorial/steps/08-show-the-state"
TARGET = REPO / "target/tutorial-replay"
DRIVE_RS = pathlib.Path(__file__).resolve().parent / "drive.rs"
shutil.rmtree(OUT, ignore_errors=True)
# shutil.copy gives every file a new timestamp. The build folder is shared, so a
# file that kept its old one could look older than another chapter's build of
# the same crate, and Cargo would run that build instead of this chapter's code.
shutil.copytree(REPO / "tutorial/steps/07-tap-a-tile", WORK, ignore=shutil.ignore_patterns("target"),
                copy_function=shutil.copy)
TARGET.mkdir(exist_ok=True)
os.symlink(TARGET, WORK / "target")
subprocess.run(["git", "init", "-q"], cwd=WORK, check=True)
SRC = WORK / "game/src"
MAIN, GAME, THEME, PAGE, BOARD, HUD = (SRC / f"{name}.rs" for name in ["main", "game", "theme", "page", "board", "hud"])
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


def formatted():
    """Every snippet is written the way `cargo fmt` would write it."""
    done = subprocess.run(["cargo", "fmt", "--check"], cwd=WORK, capture_output=True, text=True, env=ENV)
    assert done.returncode == 0, done.stdout


def play(name, script):
    """Runs the game with `cargo run`, as the reader does, with the virtual mouse
    following `script` (see drive.rs). Saves what the game printed. A `shot NAME`
    step saves OUT/NAME.png."""
    kept = MAIN.read_text()
    shutil.copy(DRIVE_RS, SRC / "drive.rs")
    MAIN.write_text(kept.replace("use bevy::prelude::*;\n", "use bevy::prelude::*;\n\nmod drive;\n", 1)
                    .replace("        .add_systems(Startup, spawn_camera)\n",
                             "        .add_plugins(drive::plugin)\n        .add_systems(Startup, spawn_camera)\n"))
    try:
        assert subprocess.run(["cargo", "build", "-q"], cwd=WORK, env=ENV).returncode == 0
        env = dict(ENV, DRIVE=script, SHOT_DIR=str(OUT.resolve()), WINDOW="560x680")
        done = subprocess.run(["cargo", "run"], cwd=WORK, env=env, capture_output=True, text=True, timeout=120)
        save(name, done.stdout + done.stderr + f"\n[replay: exit {done.returncode}]\n")
    finally:
        MAIN.write_text(kept)
        (SRC / "drive.rs").unlink()


# Where tile 0's middle is in the 560 by 680 window. The page is centred, so
# the board moves down when rows above it grow.
TOP_WITHOUT_PANEL = 158
# With the status row above the board: its 28 points and one row gap of 14.
TOP_SWAPPED = TOP_WITHOUT_PANEL + 28 + 14
TOP_WITH_PANEL = 214
OFF = "520 660"


def at(index, top):
    """The middle of a tile, as `x y`."""
    row, column = divmod(index, 5)
    return f"{112 + 84 * column} {top + 84 * row}"


def click(start, index, top):
    """Script steps that move to a tile at time `start` and click it."""
    return f"{start} move {at(index, top)}, {start + 0.3} press, {start + 0.5} release"


# The font gets a home.
THEME_DOC_OLD = "//! The game's colours, in one place.\n"
THEME_DOC_NEW = "//! The game's colours and font, and the one way to make a piece of text.\n"
FONTS = """
/// The font every text uses.
#[derive(Resource)]
pub struct Fonts {
    rounded: Handle<Font>,
}

impl FromWorld for Fonts {
    fn from_world(world: &mut World) -> Fonts {
        Fonts {
            rounded: world
                .resource::<AssetServer>()
                .load("fonts/Fredoka-Variable.ttf"),
        }
    }
}

/// A piece of text in the game's font. The pointer passes through it, so a
/// text on a tile never takes the hover or the click from the tile.
pub fn label(text: &str, size: f32, color: Color, fonts: &Fonts) -> impl Bundle {
    (
        Text::new(text),
        TextFont {
            font: fonts.rounded.clone().into(),
            font_size: FontSize::Px(size),
            weight: FontWeight::BOLD,
            ..default()
        },
        TextColor(color),
        Pickable::IGNORE,
    )
}

pub fn plugin(app: &mut App) {
    // While the app is being built, so every `Startup` system finds it.
    app.init_resource::<Fonts>();
}
"""
PLUGINS_OLD = "        .add_plugins((page::plugin, game::plugin, board::plugin, input::plugin))\n"
PLUGINS_A = """        .add_plugins((theme::plugin, page::plugin, game::plugin, board::plugin))
        .add_plugins(input::plugin)
"""
PLUGINS_NO_THEME = """        .add_plugins((page::plugin, game::plugin, board::plugin))
        .add_plugins(input::plugin)
"""
BOARD_USE_THEME_OLD = "use crate::theme;\n"
BOARD_USE_THEME_NEW = "use crate::theme::{self, Fonts};\n"
SPAWN_OLD = """fn spawn_board(
    mut commands: Commands,
    page: Single<Entity, With<Page>>,
    asset_server: Res<AssetServer>,
) {
    let font: Handle<Font> = asset_server.load("fonts/Fredoka-Variable.ttf");
"""
SPAWN_NEW = """fn spawn_board(mut commands: Commands, page: Single<Entity, With<Page>>, fonts: Res<Fonts>) {
"""
DIGIT_OLD = """            children![(
                Digit { index },
                Text::new(""),
                TextFont {
                    font: font.clone().into(),
                    font_size: FontSize::Px(40.0),
                    weight: FontWeight::BOLD,
                    ..default()
                },
                TextColor(theme::NAVY),
                Pickable::IGNORE,
            )],
"""
DIGIT_NEW = """            children![(Digit { index }, theme::label("", 40.0, theme::NAVY, &fonts))],
"""

# Rows on the page.
DIM = "pub const DIM: Color = Color::srgb_u8(0xB0, 0xBC, 0xDD);\n"
PAGE_B = """//! The one page of the game: a column of rows. Each module spawns its own
//! node into the row it belongs in.

use bevy::prelude::*;

/// As wide as the board, so every row lines up with the board's edges.
pub const WIDTH: f32 = 444.0;

/// Marks the page. There is exactly one, alive for the whole run.
#[derive(Component)]
pub struct Page;

/// The rows of the page, top to bottom. The order here is the order on screen.
pub enum Area {
    Stats,
    Board,
    Status,
}

/// The layout for a node that sits in `area`, centred in its row.
pub fn area(area: Area) -> Node {
    Node {
        // Grid lines count from 1.
        grid_row: GridPlacement::start(area as i16 + 1),
        justify_self: JustifySelf::Center,
        ..default()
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
"""
BOARD_USE_PAGE_OLD = "use crate::page::Page;\n"
BOARD_USE_PAGE_NEW = "use crate::page::{self, Area, Page};\n"
BOARD_NODE_OLD = """                border_radius: BorderRadius::all(px(28)),
                ..default()
"""
BOARD_NODE_NEW = """                border_radius: BorderRadius::all(px(28)),
                ..page::area(Area::Board)
"""
HUD_B = """//! What the game says around the board, all painted from `Game`.

use bevy::prelude::*;
use plus_out_core::{Session, Status};

use crate::game::Game;
use crate::page::{self, Area, Page};
use crate::theme::{self, Fonts};

/// Marks the status line under the board.
#[derive(Component)]
struct StatusLine;

/// What the status line says, and in which colour. Nothing while playing.
fn status(session: &Session) -> (&'static str, Color) {
    match session.status() {
        Status::Playing => ("", theme::DIM),
        Status::Failed => ("OUT OF TAPS", theme::CORAL),
        Status::Won => ("BOARD CLEARED", theme::LIME),
    }
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, spawn_hud)
        .add_systems(Update, paint_status.run_if(resource_changed::<Game>));
}

fn spawn_hud(mut commands: Commands, page: Single<Entity, With<Page>>, fonts: Res<Fonts>) {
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

fn paint_status(game: Res<Game>, line: Single<(&mut Text, &mut TextColor), With<StatusLine>>) {
    let (words, color) = status(game.session());
    let (mut text, mut text_color) = line.into_inner();
    text.0 = words.to_string();
    text_color.0 = color;
}
"""
MOD_HUD = "mod hud;\n"
PLUGIN_HUD = "        .add_plugins(hud::plugin)\n"
ROWS = "    Stats,\n    Board,\n    Status,\n"
ROWS_SWAPPED = "    Stats,\n    Status,\n    Board,\n"

# The panel above the board.
SMALL = """
/// The size of small print, such as the labels over the numbers.
pub const SMALL: f32 = 16.0;
"""
THIRDS = """/// The space between two buttons side by side.
pub const BUTTON_GAP: f32 = 12.0;
/// The width of one of three buttons side by side across the page.
pub const THIRD: f32 = (WIDTH - 2.0 * BUTTON_GAP) / 3.0;
"""
TYPES = """/// A text that shows one fact about the session.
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

"""
PIP_C = """
/// One tap of the allowance, as the meter draws it.
enum Pip {
    /// Already used.
    Spent,
    /// Still to use, and within par: filled lime.
    Par,
    /// Still to use, beyond par: a lime ring.
    Spare,
}
"""
FACTS = """/// The pips for a session, the first tap on the left.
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

"""
PLUGIN_B = """pub fn plugin(app: &mut App) {
    app.add_systems(Startup, spawn_hud)
        .add_systems(Update, paint_status.run_if(resource_changed::<Game>));
}
"""
PLUGIN_C = """pub fn plugin(app: &mut App) {
    app.add_systems(Startup, spawn_hud).add_systems(
        Update,
        (paint_readouts, paint_meter, paint_status).run_if(resource_changed::<Game>),
    );
}
"""
SPAWN_HUD_OPEN = "fn spawn_hud(mut commands: Commands, page: Single<Entity, With<Page>>, fonts: Res<Fonts>) {\n"
PANEL = """    commands.spawn((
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
"""
PAINTERS = """/// One cell of the panel: a small label over a large value.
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

"""

# Test what the panel says.
PIP_DERIVE_ANCHOR = "/// One tap of the allowance, as the meter draws it.\n"
PIP_DERIVE = "#[derive(Debug, PartialEq)]\n"
TESTS = """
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
"""

# Make it yours.
BOARD_ONE = "            session: Session::new(Puzzle::generate_with_tap_count(1, MINIMUM_TAP_COUNT, 0)),\n"
BOARD_EIGHT = "            session: Session::new(Puzzle::generate_with_tap_count(1, 8, 0)),\n"
GAME_USE_OLD = "use plus_out_core::{MINIMUM_TAP_COUNT, Puzzle, Session};\n"
GAME_USE_EIGHT = "use plus_out_core::{Puzzle, Session};\n"
WON_OLD = """        Status::Won => ("BOARD CLEARED", theme::LIME),
"""
WON_PERFECT = """        Status::Won => match session.stars() {
            Some(stars) if stars.count() == 3 => ("PERFECT CLEAR", theme::LIME),
            _ => ("BOARD CLEARED", theme::LIME),
        },
"""
TEST_WON_OLD = """        assert_eq!(status(&won), ("BOARD CLEARED", theme::LIME));
"""
TEST_WON_PERFECT = """        assert_eq!(status(&won), ("PERFECT CLEAR", theme::LIME));
"""

# The font gets a home.
replace(THEME, THEME_DOC_OLD, THEME_DOC_NEW)
THEME.write_text(THEME.read_text() + FONTS)
replace(MAIN, PLUGINS_OLD, PLUGINS_A)
replace(BOARD, BOARD_USE_THEME_OLD, BOARD_USE_THEME_NEW)
replace(BOARD, SPAWN_OLD, SPAWN_NEW)
replace(BOARD, DIGIT_OLD, DIGIT_NEW)
formatted()
run("build-fonts", "cargo", "build")
snapshot("a-fonts")
play("play-fonts", "3 shot x-fonts, 3.5 quit")

# What if the resource is missing?
replace(MAIN, PLUGINS_A, PLUGINS_NO_THEME)
play("play-no-theme", "3 quit")
replace(MAIN, PLUGINS_NO_THEME, PLUGINS_A)

# Rows on the page.
edit(THEME, "pub const LIME: Color = Color::srgb_u8(0xC6, 0xFF, 0x2E);\n", DIM)
PAGE.write_text(PAGE_B)
replace(BOARD, BOARD_USE_PAGE_OLD, BOARD_USE_PAGE_NEW)
replace(BOARD, BOARD_NODE_OLD, BOARD_NODE_NEW)
formatted()
run("build-rows", "cargo", "build")
HUD.write_text(HUD_B)
edit(MAIN, "mod game;\n", MOD_HUD)
edit(MAIN, "        .add_plugins(input::plugin)\n", PLUGIN_HUD)
formatted()
run("build-status", "cargo", "build")
snapshot("b-status")
T = TOP_WITHOUT_PANEL
play("play-cleared", f"{click(2, 4, T)}, {click(3, 9, T)}, {click(4, 19, T)}, 4.8 move {OFF}, 5.5 shot 08-cleared, "
     "6 quit")
play("play-out-of-taps", f"{click(2, 0, T)}, {click(3, 0, T)}, {click(4, 0, T)}, 4.8 move {OFF}, "
     "5.5 shot x-out-of-taps, 6 quit")

# Which row comes first?
replace(PAGE, ROWS, ROWS_SWAPPED)
S = TOP_SWAPPED
play("play-swapped", f"{click(2, 4, S)}, {click(3, 9, S)}, {click(4, 19, S)}, 4.8 move {OFF}, 5.5 shot x-swapped, "
     "6 quit")
replace(PAGE, ROWS_SWAPPED, ROWS)

# The panel above the board.
edit(THEME, DIM, SMALL)
edit(PAGE, "pub const WIDTH: f32 = 444.0;\n", THIRDS)
edit(HUD, "/// Marks the status line under the board.\n", TYPES, before=True)
edit(HUD, "struct StatusLine;\n", PIP_C)
edit(HUD, "/// What the status line says, and in which colour. Nothing while playing.\n", FACTS, before=True)
replace(HUD, PLUGIN_B, PLUGIN_C)
edit(HUD, SPAWN_HUD_OPEN, PANEL)
edit(HUD, "fn paint_status(", PAINTERS, before=True)
formatted()
run("build-panel", "cargo", "build")
snapshot("c-panel")
T = TOP_WITH_PANEL
play("play-panel", f"3 shot 08-panel, {click(3.5, 4, T)}, {click(4.5, 9, T)}, 5.3 move {OFF}, 6 shot 08-last-tap, "
     f"{click(6.5, 19, T)}, 7.3 move {OFF}, 8 shot x-panel-cleared, 8.5 quit")
play("play-panel-out", f"{click(2, 0, T)}, {click(3, 0, T)}, {click(4, 0, T)}, 4.8 move {OFF}, "
     "5.5 shot x-panel-out, 6 quit")

# Test what the panel says.
edit(HUD, PIP_DERIVE_ANCHOR, PIP_DERIVE, before=False)
HUD.write_text(HUD.read_text() + TESTS)
formatted()
run("test-panel", "cargo", "test")
snapshot("d-tests")

# Tidy up.
run("fmt-check", "cargo", "fmt", "--check")
run("clippy", "cargo", "clippy")
run("test", "cargo", "test")

FILES = ["Cargo.toml", "Cargo.lock", "game/Cargo.toml", "game/src/main.rs", "game/src/game.rs",
         "game/src/theme.rs", "game/src/page.rs", "game/src/board.rs", "game/src/input.rs", "game/src/hud.rs",
         "game/assets/fonts/Fredoka-Variable.ttf", "game/assets/fonts/OFL.txt"]
if WRITE_STEP:
    shutil.rmtree(STEP, ignore_errors=True)
    shutil.copytree(WORK, STEP, ignore=shutil.ignore_patterns("target", ".git"), symlinks=True)
    print("wrote", STEP)
for name in FILES:
    print(name, "matches the step folder:", (WORK / name).read_bytes() == (STEP / name).read_bytes())

# Make it yours, both answers, then put the files back.
kept_game, kept_hud = GAME.read_text(), HUD.read_text()
replace(GAME, BOARD_ONE, BOARD_EIGHT)
run("challenge-spare-warns", "cargo", "build")
replace(GAME, GAME_USE_OLD, GAME_USE_EIGHT)
run("challenge-spare-build", "cargo", "build")
run("challenge-spare-test", "cargo", "test")
play("play-spare", "3 shot 08-spare, 3.5 quit")
GAME.write_text(kept_game)
replace(HUD, WON_OLD, WON_PERFECT)
run("challenge-perfect-test-fails", "cargo", "test")
replace(HUD, TEST_WON_OLD, TEST_WON_PERFECT)
run("challenge-perfect-test", "cargo", "test")
run("challenge-perfect-clippy", "cargo", "clippy")
play("play-perfect", f"{click(2, 4, T)}, {click(3, 9, T)}, {click(4, 19, T)}, 4.8 move {OFF}, 5.5 shot x-perfect, "
     "6 quit")
HUD.write_text(kept_hud)
