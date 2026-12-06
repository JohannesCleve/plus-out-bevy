"""Replays tutorial chapter 6 from chapter 5's step folder, in the chapter's order.

Every snippet the chapter shows is applied here as an edit, every command the
chapter runs is run here, and its output is saved to OUT/NN-name.txt, with the
work folder's path written as /path/to/plus_out. The game runs for a few
seconds at a time, so windows open and close on the screen while it replays.
Each stage's source files are kept in OUT/snapshots/, for the chapter
check. After each stage a native screenshot of the window is saved to OUT/NAME.png
(560 by 560 points, so 1120 by 1120 pixels on a high-density screen).

Cargo works offline and uses the step folder's Cargo.lock, so nothing is
downloaded. The font comes from the game's own assets folder, where a reader
would download it instead. The build folder target/tutorial-replay is shared with
the other replays, so Bevy compiles once.

With --write-step, the reader's finished project is copied to
steps/06-draw-the-board. Without it, the reader's files must equal that folder's.

Usage: python3 -I replay_06.py REPO OUT [--write-step]
"""
import os
import pathlib
import re
import shutil
import signal
import subprocess
import sys
import time

REPO = pathlib.Path(sys.argv[1])
OUT = pathlib.Path(sys.argv[2])
WRITE_STEP = "--write-step" in sys.argv
WORK = OUT / "plus_out"
STEP = REPO / "tutorial/steps/06-draw-the-board"
TARGET = REPO / "target/tutorial-replay"
SHOT_RS = pathlib.Path(__file__).resolve().parent / "shot.rs"
shutil.rmtree(OUT, ignore_errors=True)
# shutil.copy gives every file a new timestamp. The build folder is shared, so a
# file that kept its old one could look older than another chapter's build of
# the same crate, and Cargo would run that build instead of this chapter's code.
shutil.copytree(REPO / "tutorial/steps/05-a-window", WORK, ignore=shutil.ignore_patterns("target"),
                copy_function=shutil.copy)
TARGET.mkdir(exist_ok=True)
os.symlink(TARGET, WORK / "target")
subprocess.run(["git", "init", "-q"], cwd=WORK, check=True)
GAME_TOML = WORK / "game/Cargo.toml"
SRC = WORK / "game/src"
MAIN, GAME, THEME, PAGE, BOARD = (SRC / f"{name}.rs" for name in ["main", "game", "theme", "page", "board"])
FONTS = WORK / "game/assets/fonts"
ENV = dict(os.environ, CARGO_NET_OFFLINE="true")
runs = 0


def save(name, text):
    global runs
    runs += 1
    text = re.sub(r"\x1b\[[0-9;]*m", "", text)  # Bevy colours its log lines
    (OUT / f"{runs:02d}-{name}.txt").write_text(text.replace(str(WORK), "/path/to/plus_out"))


def edit(path, anchor, new, before=False):
    text = path.read_text()
    assert text.count(anchor) == 1, f"anchor not unique in {path.name}: {anchor!r}"
    path.write_text(text.replace(anchor, new + anchor if before else anchor + new))


def replace(path, old, new):
    text = path.read_text()
    assert text.count(old) == 1, f"not unique in {path.name}: {old!r}"
    path.write_text(text.replace(old, new))


def run(name, *command, env=ENV):
    start = time.monotonic()
    done = subprocess.run(command, cwd=WORK, capture_output=True, text=True, env=env)
    save(name, done.stdout + done.stderr + f"\n[replay: exit {done.returncode}, {time.monotonic() - start:.1f} s]\n")
    return done.returncode


def snapshot(name):
    """Keeps a copy of every source file as it stands, for the chapter check."""
    folder = OUT / "snapshots" / name
    for path in SRC.glob("*.rs"):
        (folder / path.name).parent.mkdir(parents=True, exist_ok=True)
        (folder / path.name).write_text(path.read_text())


def formatted():
    """Every snippet is written the way `cargo fmt` would write it."""
    done = subprocess.run(["cargo", "fmt", "--check"], cwd=WORK, capture_output=True, text=True, env=ENV)
    assert done.returncode == 0, done.stdout


def play(name, seconds=8):
    """Starts the game with `cargo run`, as the reader does, stops it, and saves what it printed."""
    game = subprocess.Popen(["cargo", "run"], cwd=WORK, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, env=ENV)
    time.sleep(seconds)
    game.send_signal(signal.SIGINT)
    try:
        output, _ = game.communicate(timeout=10)
    except subprocess.TimeoutExpired:
        game.kill()
        output, _ = game.communicate()
    save(name, output + f"\n[replay: exit {game.returncode}]\n")


def shoot(name):
    """Saves a native screenshot of the game as it stands to OUT/name.png, then puts main.rs back."""
    kept = MAIN.read_text()
    shutil.copy(SHOT_RS, SRC / "shot.rs")
    MAIN.write_text(kept.replace("use bevy::prelude::*;\n", "use bevy::prelude::*;\n\nmod shot;\n", 1)
                    .replace("        .add_systems(Startup, spawn_camera)\n",
                             "        .add_plugins(shot::plugin)\n        .add_systems(Startup, spawn_camera)\n"))
    try:
        assert subprocess.run(["cargo", "build", "-q"], cwd=WORK, env=ENV).returncode == 0
        path = (OUT / f"{name}.png").resolve()
        subprocess.run(["cargo", "run", "-q"], cwd=WORK, env=dict(ENV, SHOT_PATH=str(path)),
                       capture_output=True, timeout=60)
        assert path.exists(), f"no screenshot at {path}"
    finally:
        MAIN.write_text(kept)
        (SRC / "shot.rs").unlink()


CORE_DEPENDENCY = 'plus_out_core = { path = "../core" }\n'
GAME_RS = """//! The game on the table. Holds the rules session, and is the only module
//! that can change it.

use bevy::prelude::*;
use plus_out_core::{MINIMUM_TAP_COUNT, Puzzle, Session};

/// All rules state of the running game. Its field is private, so no other
/// module can change it.
#[derive(Resource)]
pub struct Game {
    session: Session,
}

impl Default for Game {
    /// Board 1 from seed 0, so every reader of the tutorial sees the same board.
    fn default() -> Game {
        Game {
            session: Session::new(Puzzle::generate_with_tap_count(1, MINIMUM_TAP_COUNT, 0)),
        }
    }
}

impl Game {
    pub fn session(&self) -> &Session {
        &self.session
    }
}

pub fn plugin(app: &mut App) {
    app.init_resource::<Game>();
}
"""
MOD_GAME = "mod game;\n"
ADD_GAME = "        .add_plugins(game::plugin)\n"

THEME_RS = """//! The game's colours, in one place.

use bevy::prelude::*;

pub const NAVY: Color = Color::srgb_u8(0x0B, 0x15, 0x30);
pub const NAVY_RAISED: Color = Color::srgb_u8(0x16, 0x24, 0x4A);
pub const CREAM: Color = Color::srgb_u8(0xF7, 0xEC, 0xD6);
"""
PAGE_RS = """//! The one page of the game. It fills the window, and everything the game
//! shows sits on it.

use bevy::prelude::*;

/// Marks the page. There is exactly one, alive for the whole run.
#[derive(Component)]
pub struct Page;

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
            justify_content: JustifyContent::Center,
            align_items: AlignItems::Center,
            ..default()
        },
    ));
}
"""
BOARD_NODE = """    let board = commands
        .spawn((
            Node {
                display: Display::Grid,
                grid_template_columns: RepeatedGridTrack::px(5, TILE),
                row_gap: px(GAP),
                column_gap: px(GAP),
                padding: UiRect::all(px(16)),
                border_radius: BorderRadius::all(px(28)),
                ..default()
            },
            BackgroundColor(theme::NAVY_RAISED),
            ChildOf(*page),
        ))
        .id();
"""
BOARD_B = """//! The 25 tiles of the board.

use bevy::prelude::*;
use plus_out_core::CELL_COUNT;

use crate::page::Page;
use crate::theme;

const TILE: f32 = 76.0;
const GAP: f32 = 8.0;

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, spawn_board);
}

fn spawn_board(mut commands: Commands, page: Single<Entity, With<Page>>) {
""" + BOARD_NODE + """    for _ in 0..CELL_COUNT {
        commands.spawn((
            Node {
                width: px(TILE),
                height: px(TILE),
                border_radius: BorderRadius::all(px(16)),
                ..default()
            },
            BackgroundColor(theme::CREAM),
            ChildOf(board),
        ));
    }
}
"""
MAIN_B = """use bevy::prelude::*;

mod board;
mod game;
mod page;
mod theme;

fn main() {
    App::new()
        .add_plugins(DefaultPlugins.set(WindowPlugin {
            primary_window: Some(Window {
                title: "Plus Out".into(),
                resolution: (960, 840).into(),
                ..default()
            }),
            ..default()
        }))
        .insert_resource(ClearColor(theme::NAVY))
        .add_plugins((page::plugin, game::plugin, board::plugin))
        .add_systems(Startup, spawn_camera)
        .run();
}

/// One camera draws everything the game shows.
fn spawn_camera(mut commands: Commands) {
    commands.spawn(Camera2d);
}
"""

DIGIT_TEXT_FONT_C = """                TextFont {
                    font_size: FontSize::Px(40.0),
                    ..default()
                },
"""
BOARD_C = """//! The 25 tiles of the board. Spawns them once, and paints them from `Game`.

use bevy::prelude::*;
use plus_out_core::CELL_COUNT;

use crate::game::Game;
use crate::page::Page;
use crate::theme;

const TILE: f32 = 76.0;
const GAP: f32 = 8.0;

/// The digit on a tile. Knows which cell it shows, but never stores the value.
#[derive(Component)]
struct Digit {
    index: usize,
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, spawn_board)
        .add_systems(Update, paint_tiles.run_if(resource_changed::<Game>));
}

fn spawn_board(mut commands: Commands, page: Single<Entity, With<Page>>) {
""" + BOARD_NODE + """    for index in 0..CELL_COUNT {
        commands.spawn((
            Node {
                width: px(TILE),
                height: px(TILE),
                border_radius: BorderRadius::all(px(16)),
                justify_content: JustifyContent::Center,
                align_items: AlignItems::Center,
                ..default()
            },
            BackgroundColor(theme::CREAM),
            ChildOf(board),
            children![(
                Digit { index },
                Text::new(""),
""" + DIGIT_TEXT_FONT_C + """                TextColor(theme::NAVY),
            )],
        ));
    }
}

/// Writes every cell's value on its tile. An empty cell shows no digit.
fn paint_tiles(game: Res<Game>, mut digits: Query<(&Digit, &mut Text)>) {
    let board = game.session().board();
    for (digit, mut text) in &mut digits {
        let value = board.cell(digit.index);
        text.0 = if value == 0 {
            String::new()
        } else {
            value.to_string()
        };
    }
}
"""

THEME_D = """pub const CORAL: Color = Color::srgb_u8(0xFF, 0x8D, 0x75);
pub const CORAL_DEEP: Color = Color::srgb_u8(0xD2, 0x38, 0x1F);
pub const INK_ON_DEEP: Color = Color::srgb_u8(0xFF, 0xF8, 0xEA);
"""
LOOK_D = """
/// One cell of the board. `index` is row * 5 + column, the index the rules use.
#[derive(Component)]
struct Tile {
    index: usize,
}

/// How a cell of a given value is drawn.
struct Look {
    face: Color,
    /// The raised lower edge, drawn as a hard shadow.
    edge: Color,
    ink: Color,
}

/// 0 is an empty socket, 1 cream, 2 coral, 3 deep coral.
fn look(value: u8) -> Look {
    match value {
        0 => Look {
            face: theme::NAVY,
            edge: Color::NONE,
            ink: theme::NAVY,
        },
        1 => Look {
            face: theme::CREAM,
            edge: lip(theme::CREAM),
            ink: theme::NAVY,
        },
        2 => Look {
            face: theme::CORAL,
            edge: lip(theme::CORAL),
            ink: theme::NAVY,
        },
        _ => Look {
            face: theme::CORAL_DEEP,
            edge: lip(theme::CORAL_DEEP),
            ink: theme::INK_ON_DEEP,
        },
    }
}

/// The lower lip of a raised tile: its face under 40% black.
fn lip(face: Color) -> Color {
    face.mix(&Color::BLACK, 0.4)
}
"""
DIGIT_STRUCT = """struct Digit {
    index: usize,
}
"""
LOOP_C_HEAD = """    for index in 0..CELL_COUNT {
        commands.spawn((
            Node {
                width: px(TILE),
                height: px(TILE),
                border_radius: BorderRadius::all(px(16)),
                justify_content: JustifyContent::Center,
                align_items: AlignItems::Center,
                ..default()
            },
            BackgroundColor(theme::CREAM),
            ChildOf(board),
"""
LOOP_D_HEAD = """    // The colours are left empty here. `paint_tiles` runs on the first
    // frame, because a resource that was just added counts as changed.
    for index in 0..CELL_COUNT {
        commands.spawn((
            Tile { index },
            Node {
                width: px(TILE),
                height: px(TILE),
                border_radius: BorderRadius::all(px(16)),
                justify_content: JustifyContent::Center,
                align_items: AlignItems::Center,
                ..default()
            },
            BackgroundColor(Color::NONE),
            BoxShadow::new(Color::NONE, px(0), px(6), px(0), px(0)),
            ChildOf(board),
"""
PAINT_C = BOARD_C[BOARD_C.index("/// Writes every cell's value"):]
PAINT_D = """/// Paints every tile from the rules: its face, its edge and its digit.
fn paint_tiles(
    game: Res<Game>,
    mut tiles: Query<(&Tile, &mut BackgroundColor, &mut BoxShadow)>,
    mut digits: Query<(&Digit, &mut Text, &mut TextColor)>,
) {
    let board = game.session().board();
    for (tile, mut face, mut shadow) in &mut tiles {
        let look = look(board.cell(tile.index));
        face.0 = look.face;
        if let Some(edge) = shadow.0.first_mut() {
            edge.color = look.edge;
        }
    }
    for (digit, mut text, mut color) in &mut digits {
        let value = board.cell(digit.index);
        text.0 = if value == 0 {
            String::new()
        } else {
            value.to_string()
        };
        color.0 = look(value).ink;
    }
}
"""

SPAWN_SIGNATURE_D = "fn spawn_board(mut commands: Commands, page: Single<Entity, With<Page>>) {\n"
SPAWN_SIGNATURE_E = """fn spawn_board(
    mut commands: Commands,
    page: Single<Entity, With<Page>>,
    asset_server: Res<AssetServer>,
) {
    let font: Handle<Font> = asset_server.load("fonts/Fredoka-Variable.ttf");
"""
DIGIT_TEXT_FONT_E = """                TextFont {
                    font: font.clone().into(),
                    font_size: FontSize::Px(40.0),
                    weight: FontWeight::BOLD,
                    ..default()
                },
"""

TAP_COUNT_LINE = "Puzzle::generate_with_tap_count(1, MINIMUM_TAP_COUNT, 0)"
TAP_COUNT_EIGHT = "Puzzle::generate_with_tap_count(1, 8, 0)"
TEXT_FROM_VALUE = """        text.0 = if value == 0 {
            String::new()
        } else {
            value.to_string()
        };
"""
TEXT_FROM_INDEX = "        text.0 = digit.index.to_string();\n"

# The rules come along.
edit(GAME_TOML, "[dependencies]\n" + GAME_TOML.read_text().split("[dependencies]\n")[1], CORE_DEPENDENCY)
GAME.write_text(GAME_RS)
edit(MAIN, "use bevy::prelude::*;\n\n", MOD_GAME + "\n")
edit(MAIN, "        .add_systems(Startup, spawn_camera)\n", ADD_GAME, before=True)
formatted()
run("build-game-resource", "cargo", "build")
snapshot("a-game-resource")

# A page and a board.
THEME.write_text(THEME_RS)
PAGE.write_text(PAGE_RS)
BOARD.write_text(BOARD_B)
MAIN.write_text(MAIN_B)
formatted()
run("build-plain-board", "cargo", "build")
snapshot("b-plain-board")
play("play-plain-board")
shoot("06-plain-board")
replace(PAGE, "app.add_systems(PreStartup, spawn_page);", "app.add_systems(Startup, spawn_page);")
run("build-page-in-startup", "cargo", "build")
play("play-page-in-startup")
shoot("x-page-in-startup")
replace(PAGE, "app.add_systems(Startup, spawn_page);", "app.add_systems(PreStartup, spawn_page);")

# Numbers from the rules.
BOARD.write_text(BOARD_C)
formatted()
run("build-numbers", "cargo", "build")
snapshot("c-numbers")
play("play-numbers")
shoot("06-numbers")

# The game's colours.
edit(THEME, "pub const CREAM: Color = Color::srgb_u8(0xF7, 0xEC, 0xD6);\n", THEME_D)
edit(BOARD, DIGIT_STRUCT, LOOK_D)
replace(BOARD, LOOP_C_HEAD, LOOP_D_HEAD)
replace(BOARD, PAINT_C, PAINT_D)
formatted()
run("build-colours", "cargo", "build")
snapshot("d-colours")
play("play-colours")
shoot("06-colours")

# The game's font.
FONTS.mkdir(parents=True)
for name in ["Fredoka-Variable.ttf", "OFL.txt"]:
    shutil.copy(REPO / "game/assets/fonts" / name, FONTS / name)
replace(BOARD, SPAWN_SIGNATURE_D, SPAWN_SIGNATURE_E)
replace(BOARD, DIGIT_TEXT_FONT_C, DIGIT_TEXT_FONT_E)
formatted()
run("build-font", "cargo", "build")
snapshot("e-font")
play("play-font")
shoot("06-board")
replace(BOARD, '"fonts/Fredoka-Variable.ttf"', '"fonts/Fredoka.ttf"')
run("build-missing-font", "cargo", "build")
play("play-missing-font")
shoot("x-missing-font")
replace(BOARD, '"fonts/Fredoka.ttf"', '"fonts/Fredoka-Variable.ttf"')

# Tidy up.
run("fmt-check", "cargo", "fmt", "--check")
run("clippy", "cargo", "clippy")
run("test", "cargo", "test")

FILES = ["Cargo.toml", "Cargo.lock", "game/Cargo.toml", "game/src/main.rs", "game/src/game.rs",
         "game/src/theme.rs", "game/src/page.rs", "game/src/board.rs",
         "game/assets/fonts/Fredoka-Variable.ttf", "game/assets/fonts/OFL.txt"]
if WRITE_STEP:
    shutil.rmtree(STEP, ignore_errors=True)
    shutil.copytree(WORK, STEP, ignore=shutil.ignore_patterns("target", ".git"), symlinks=True)
    print("wrote", STEP)
for name in FILES:
    print(name, "matches the step folder:", (WORK / name).read_bytes() == (STEP / name).read_bytes())

# Make it yours, both answers, then put the files back.
kept_game, kept_board = GAME.read_text(), BOARD.read_text()
replace(GAME, TAP_COUNT_LINE, TAP_COUNT_EIGHT)
run("challenge-eight-clippy", "cargo", "clippy")
shoot("06-eight-taps")
GAME.write_text(kept_game)
replace(BOARD, TEXT_FROM_VALUE, TEXT_FROM_INDEX)
run("challenge-index-clippy", "cargo", "clippy")
shoot("06-indexes")
BOARD.write_text(kept_board)
