"""Replays tutorial chapter 7 from chapter 6's step folder, in the chapter's order.

Every snippet the chapter shows is applied here as an edit, every command the
chapter runs is run here, and its output is saved to OUT/NN-name.txt, with the
work folder's path written as /path/to/plus_out. Each stage's source files are
kept in OUT/snapshots/, for the chapter check.

The chapter is about the mouse, so every run of the game moves and clicks a
virtual mouse, with drive.rs from this folder copied into the game for that run.
The real mouse can't reach the window. Pictures are saved to OUT/NAME.png
(560 by 560 points, so 1120 by 1120 pixels on a high-density screen).

Cargo works offline and uses the step folder's Cargo.lock, so nothing is
downloaded. The build folder target/tutorial-replay is shared with the other
replays, so Bevy compiles once.

With --write-step, the reader's finished project is copied to
steps/07-tap-a-tile. Without it, the reader's files must equal that folder's.

Usage: python3 -I replay_07.py REPO OUT [--write-step]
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
STEP = REPO / "tutorial/steps/07-tap-a-tile"
TARGET = REPO / "target/tutorial-replay"
DRIVE_RS = pathlib.Path(__file__).resolve().parent / "drive.rs"
shutil.rmtree(OUT, ignore_errors=True)
# shutil.copy gives every file a new timestamp. The build folder is shared, so a
# file that kept its old one could look older than another chapter's build of
# the same crate, and Cargo would run that build instead of this chapter's code.
shutil.copytree(REPO / "tutorial/steps/06-draw-the-board", WORK, ignore=shutil.ignore_patterns("target"),
                copy_function=shutil.copy)
TARGET.mkdir(exist_ok=True)
os.symlink(TARGET, WORK / "target")
subprocess.run(["git", "init", "-q"], cwd=WORK, check=True)
SRC = WORK / "game/src"
MAIN, GAME, THEME, BOARD, INPUT = (SRC / f"{name}.rs" for name in ["main", "game", "theme", "board", "input"])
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
        env = dict(ENV, DRIVE=script, SHOT_DIR=str(OUT.resolve()))
        done = subprocess.run(["cargo", "run"], cwd=WORK, env=env, capture_output=True, text=True, timeout=120)
        save(name, done.stdout + done.stderr + f"\n[replay: exit {done.returncode}]\n")
    finally:
        MAIN.write_text(kept)
        (SRC / "drive.rs").unlink()


def at(index):
    """The middle of a tile in the 560 by 560 window, as `x y`."""
    row, column = divmod(index, 5)
    return f"{112 + 84 * column} {112 + 84 * row}"


def click(start, index):
    """Script steps that move to a tile at time `start` and click it."""
    return f"{start} move {at(index)}, {start + 0.3} press, {start + 0.5} release"


# Which tile was clicked?
TILE_PRIVATE = """#[derive(Component)]
struct Tile {
    index: usize,
}
"""
TILE_PUB = """/// One cell of the board. `index` is row * 5 + column, the index the rules use.
#[derive(Component)]
pub struct Tile {
    pub index: usize,
}
"""
INPUT_A = """//! The mouse on the board. Turns a click on a tile into a tap.

use bevy::prelude::*;

use crate::board::Tile;

pub fn plugin(app: &mut App) {
    app.add_observer(click_tile);
}

/// Runs for every click, anywhere, and acts only on a click on a tile.
fn click_tile(click: On<PointerClick>, tiles: Query<&Tile>) {
    if click.button != PointerButton::Primary {
        return;
    }
    let Ok(tile) = tiles.get(click.event_target()) else {
        return;
    };
    info!("clicked tile {}", tile.index);
}
"""
MOD_INPUT = "mod input;\n"
PLUGINS_OLD = "        .add_plugins((page::plugin, game::plugin, board::plugin))\n"
PLUGINS_NEW = "        .add_plugins((page::plugin, game::plugin, board::plugin, input::plugin))\n"
CLICK_SIGNATURE_A = "fn click_tile(click: On<PointerClick>, tiles: Query<&Tile>) {\n"
EVERY_TARGET = """    info!("click on {}", click.event_target());
"""
IGNORE_ANCHOR = "                TextColor(theme::NAVY),\n"
IGNORE = """                Pickable::IGNORE,
"""

# Taps change the board.
ACTION = """
/// A request to change the game.
#[derive(Event, Clone, Copy)]
pub enum Action {
    /// Tap the cell with this index (row * 5 + column).
    Tap(usize),
}
"""
PLUGIN_GAME_OLD = """pub fn plugin(app: &mut App) {
    app.init_resource::<Game>();
}
"""
PLUGIN_GAME_NEW = """pub fn plugin(app: &mut App) {
    app.init_resource::<Game>().add_observer(apply);
}

/// Carries out a request. The only code that changes the session.
fn apply(action: On<Action>, mut game: ResMut<Game>) {
    match *action {
        Action::Tap(index) => {
            game.session.tap(index);
        }
    }
}
"""
USE_ACTION = "use crate::game::Action;\n"
CLICK_A = """fn click_tile(click: On<PointerClick>, tiles: Query<&Tile>) {
    if click.button != PointerButton::Primary {
        return;
    }
    let Ok(tile) = tiles.get(click.event_target()) else {
        return;
    };
    info!("clicked tile {}", tile.index);
}
"""
CLICK_B = """fn click_tile(click: On<PointerClick>, tiles: Query<&Tile>, mut commands: Commands) {
    if click.button != PointerButton::Primary {
        return;
    }
    let Ok(tile) = tiles.get(click.event_target()) else {
        return;
    };
    commands.trigger(Action::Tap(tile.index));
}
"""

# Outline the plus.
NAVY_LINE = "pub const NAVY_LINE: Color = Color::srgb_u8(0x3D, 0x4F, 0x7F);\n"
OUTLINE = """            Outline::new(px(3), px(3), Color::NONE),
"""
USE_A = """use bevy::prelude::*;

use crate::board::Tile;
use crate::game::Action;
"""
USE_C = """use bevy::prelude::*;
use plus_out_core::{Board, Status};

use crate::board::Tile;
use crate::game::{Action, Game};
use crate::theme;
"""
POINTER_C = """
/// Where the pointer is, in cells.
#[derive(Resource, Default)]
struct Pointer {
    /// The cell under the pointer.
    over: Option<usize>,
}
"""
PLUGIN_A = """pub fn plugin(app: &mut App) {
    app.add_observer(click_tile);
}
"""
PLUGIN_C = """pub fn plugin(app: &mut App) {
    app.init_resource::<Pointer>()
        .add_observer(click_tile)
        .add_observer(over_tile)
        .add_observer(out_tile)
        .add_systems(Update, outline_plus);
}
"""
OVER_OUT = """
fn over_tile(over: On<PointerOver>, tiles: Query<&Tile>, mut pointer: ResMut<Pointer>) {
    let Ok(tile) = tiles.get(over.event_target()) else {
        return;
    };
    pointer.over = Some(tile.index);
}

fn out_tile(out: On<PointerOut>, tiles: Query<&Tile>, mut pointer: ResMut<Pointer>) {
    if tiles.contains(out.event_target()) {
        pointer.over = None;
    }
}
"""
OUTLINE_C = """
/// Outlines the cells that a tap on the tile under the pointer would change.
fn outline_plus(pointer: Res<Pointer>, game: Res<Game>, mut tiles: Query<(&Tile, &mut Outline)>) {
    if !pointer.is_changed() && !game.is_changed() {
        return;
    }
    let plus = match pointer.over {
        Some(index) if game.session().status() == Status::Playing => Board::group(index),
        _ => Vec::new(),
    };
    for (tile, mut outline) in &mut tiles {
        outline.color = if plus.contains(&tile.index) {
            theme::NAVY_LINE
        } else {
            Color::NONE
        };
    }
}
"""

# Press and release.
LIME = "pub const LIME: Color = Color::srgb_u8(0xC6, 0xFF, 0x2E);\n"
DOWN = """    /// The cell the button went down on, while the button is held.
    down: Option<usize>,
"""
PLUGIN_D = """pub fn plugin(app: &mut App) {
    app.init_resource::<Pointer>()
        .add_observer(click_tile)
        .add_observer(over_tile)
        .add_observer(out_tile)
        .add_observer(press_tile)
        .add_observer(release)
        .add_systems(Update, outline_plus);
}
"""
PRESS_RELEASE = """
fn press_tile(press: On<PointerPress>, tiles: Query<&Tile>, mut pointer: ResMut<Pointer>) {
    if press.button != PointerButton::Primary {
        return;
    }
    let Ok(tile) = tiles.get(press.event_target()) else {
        return;
    };
    pointer.down = Some(tile.index);
}

fn release(_release: On<PointerRelease>, mut pointer: ResMut<Pointer>) {
    if pointer.down.is_some() {
        pointer.down = None;
    }
}
"""
OUTLINE_D = """
/// Outlines the cells that a tap on the tile under the pointer would change:
/// dim while the pointer is over it, lime while the button is held on it.
fn outline_plus(pointer: Res<Pointer>, game: Res<Game>, mut tiles: Query<(&Tile, &mut Outline)>) {
    if !pointer.is_changed() && !game.is_changed() {
        return;
    }
    let plus = match pointer.over {
        Some(index) if game.session().status() == Status::Playing => Board::group(index),
        _ => Vec::new(),
    };
    let color = if pointer.down.is_some() && pointer.down == pointer.over {
        theme::LIME
    } else {
        theme::NAVY_LINE
    };
    for (tile, mut outline) in &mut tiles {
        outline.color = if plus.contains(&tile.index) {
            color
        } else {
            Color::NONE
        };
    }
}
"""

# Make it yours.
TAPS_LEFT = """        Action::Tap(index) => {
            game.session.tap(index);
            info!("taps left: {}", game.session.remaining());
        }
"""
TAP_ARM = """        Action::Tap(index) => {
            game.session.tap(index);
        }
"""
WIDE_ANCHOR = """    for (tile, mut outline) in &mut tiles {
"""
WIDE = """        outline.width = if pointer.over == Some(tile.index) {
            px(5)
        } else {
            px(3)
        };
"""

# Which tile was clicked?
replace(BOARD, TILE_PRIVATE, TILE_PUB.split("\n", 1)[1])
assert TILE_PUB in BOARD.read_text()
INPUT.write_text(INPUT_A)
edit(MAIN, "mod game;\n", MOD_INPUT)
replace(MAIN, PLUGINS_OLD, PLUGINS_NEW)
formatted()
run("build-click-log", "cargo", "build")
snapshot("a-click-log")
play("play-click-log", f"{click(2, 9)}, {click(3, 0)}, {click(4, 12)}, 5.5 quit")

# Who else hears the click?
edit(INPUT, CLICK_SIGNATURE_A, EVERY_TARGET)
play("play-every-target", f"{click(2, 9)}, 3.5 quit")
replace(INPUT, CLICK_SIGNATURE_A + EVERY_TARGET, CLICK_SIGNATURE_A)

# A press at the edge of tile 9, let go over its digit. Then the digit ignores the pointer.
EDGE = "2 move 418 196, 2.3 press, 2.5 move 448 196, 2.8 release, 4 quit"
play("play-edge-without-ignore", EDGE)
edit(BOARD, IGNORE_ANCHOR, IGNORE)
formatted()
run("build-ignore", "cargo", "build")
play("play-edge-with-ignore", EDGE)
snapshot("b-ignore")

# Taps change the board.
edit(GAME, "use plus_out_core::{MINIMUM_TAP_COUNT, Puzzle, Session};\n", ACTION)
replace(GAME, PLUGIN_GAME_OLD, PLUGIN_GAME_NEW)
edit(INPUT, "use crate::board::Tile;\n", USE_ACTION)
replace(INPUT, CLICK_A, CLICK_B)
formatted()
run("build-taps", "cargo", "build")
snapshot("c-taps")
play("play-one-tap", f"{click(2, 9)}, 2.8 move 520 520, 3.5 shot 07-one-tap, 4.5 quit")
play("play-clear", f"{click(2, 4)}, {click(3, 9)}, {click(4, 19)}, 4.8 move 520 520, 5.5 shot x-cleared, "
     f"{click(6, 12)}, 6.8 move 520 520, 7.5 shot x-cleared-then-clicked, 8.5 quit")

# Outline the plus.
edit(THEME, "pub const NAVY_RAISED: Color = Color::srgb_u8(0x16, 0x24, 0x4A);\n", NAVY_LINE)
edit(BOARD, "            BoxShadow::new(Color::NONE, px(0), px(6), px(0), px(0)),\n", OUTLINE)
replace(INPUT, USE_A, USE_C)
edit(INPUT, USE_C, POINTER_C)
replace(INPUT, PLUGIN_A, PLUGIN_C)
INPUT.write_text(INPUT.read_text() + OVER_OUT + OUTLINE_C)
formatted()
run("build-outline", "cargo", "build")
snapshot("d-outline")
play("play-hover", f"2 move {at(13)}, 3 shot 07-hover, 3.5 move {at(14)}, 4.5 shot x-hover-14, "
     f"5 move 520 520, 6 shot x-hover-off, 6.5 quit")
play("play-hover-after-clear", f"{click(2, 4)}, {click(3, 9)}, {click(4, 19)}, 5 move {at(13)}, "
     f"6 shot x-hover-after-clear, 6.5 quit")

# Press and release.
edit(THEME, "pub const INK_ON_DEEP: Color = Color::srgb_u8(0xFF, 0xF8, 0xEA);\n", LIME)
edit(INPUT, "    over: Option<usize>,\n", DOWN)
replace(INPUT, PLUGIN_C, PLUGIN_D)
replace(INPUT, OUTLINE_C, PRESS_RELEASE + OUTLINE_D)
formatted()
run("build-press", "cargo", "build")
snapshot("e-press")
play("play-press", f"2 move {at(13)}, 3 press, 4 shot 07-press, 4.5 move {at(8)}, 5.5 shot x-slid-off, "
     f"6 release, 6.5 move 520 520, 7.5 shot x-released-off, 8 quit")
play("play-hover-after-fail", f"{click(2, 0)}, {click(3, 0)}, {click(4, 0)}, 5 move {at(13)}, "
     f"6 shot x-hover-after-fail, {click(6.5, 13)}, 7.5 shot x-clicked-after-fail, 8 quit")

# Tidy up.
run("fmt-check", "cargo", "fmt", "--check")
run("clippy", "cargo", "clippy")
run("test", "cargo", "test")

FILES = ["Cargo.toml", "Cargo.lock", "game/Cargo.toml", "game/src/main.rs", "game/src/game.rs",
         "game/src/theme.rs", "game/src/page.rs", "game/src/board.rs", "game/src/input.rs",
         "game/assets/fonts/Fredoka-Variable.ttf", "game/assets/fonts/OFL.txt"]
if WRITE_STEP:
    shutil.rmtree(STEP, ignore_errors=True)
    shutil.copytree(WORK, STEP, ignore=shutil.ignore_patterns("target", ".git"), symlinks=True)
    print("wrote", STEP)
for name in FILES:
    print(name, "matches the step folder:", (WORK / name).read_bytes() == (STEP / name).read_bytes())

# Make it yours, both answers, then put the files back.
kept_game, kept_input = GAME.read_text(), INPUT.read_text()
replace(GAME, TAP_ARM, TAPS_LEFT)
run("challenge-taps-left-clippy", "cargo", "clippy")
play("play-taps-left", ", ".join(click(2 + 0.7 * n, 0) for n in range(7)) + ", 8 quit")
GAME.write_text(kept_game)
edit(INPUT, WIDE_ANCHOR, WIDE)
run("challenge-wide-clippy", "cargo", "clippy")
play("play-wide", f"2 move {at(13)}, 2.5 press, 3.5 shot 07-wide-centre, 4 quit")
INPUT.write_text(kept_input)
