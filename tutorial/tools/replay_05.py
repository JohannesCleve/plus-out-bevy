"""Replays tutorial chapter 5 from chapter 4's step folder, in the chapter's order.

Every snippet the chapter shows is applied here as an edit, every command the
chapter runs is run here, and its output is saved to OUT/NN-name.txt, with the
work folder's path written as /path/to/plus_out. The game is run for a few
seconds at a time, so windows open and close on the screen while it replays.

Cargo works offline, and Bevy is added with the game's Cargo.lock, so nothing
is downloaded and the versions are the ones the game was built with. The build
folder is kept in the repo's target/tutorial-replay between runs, linked in as
the work folder's target/, so Bevy compiles once. Delete that folder to time a
first build.

With --write-step, the reader's finished project is copied to
steps/05-a-window. Without it, the reader's files must equal that folder's.

Usage: python3 -I replay_05.py REPO OUT [--write-step]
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
STEP = REPO / "tutorial/steps/05-a-window"
TARGET = REPO / "target/tutorial-replay"  # shared with later replays
shutil.rmtree(OUT, ignore_errors=True)
# shutil.copy gives every file a new timestamp. The build folder is shared, so a
# file that kept its old one could look older than another chapter's build of
# the same crate, and Cargo would run that build instead of this chapter's code.
shutil.copytree(REPO / "tutorial/steps/04-a-playing-session", WORK, ignore=shutil.ignore_patterns("target"),
                copy_function=shutil.copy)
TARGET.mkdir(exist_ok=True)
os.symlink(TARGET, WORK / "target")
subprocess.run(["git", "init", "-q"], cwd=WORK, check=True)
ROOT, GAME, MAIN = WORK / "Cargo.toml", WORK / "game/Cargo.toml", WORK / "game/src/main.rs"
ENV = dict(os.environ, CARGO_NET_OFFLINE="true")
# The reader ended chapter 4 with cargo test, which built the rules crate, so
# their first cargo run compiles only the new game crate.
subprocess.run(["cargo", "test", "-q"], cwd=WORK, check=True, capture_output=True, env=ENV)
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


def play(name, seconds=8):
    """Runs the built game for a while, then stops it, and saves what it printed."""
    game = subprocess.Popen([WORK / "target/debug/plus_out"], cwd=WORK, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, env=ENV)
    time.sleep(seconds)
    game.send_signal(signal.SIGINT)
    try:
        output, _ = game.communicate(timeout=10)
    except subprocess.TimeoutExpired:
        game.kill()
        output, _ = game.communicate()
    save(name, output + f"\n[replay: exit {game.returncode}]\n")


BEVY = 'bevy = { version = "0.20.1", default-features = false, features = ["2d", "ui"] }\n'
PROFILES = """
[profile.dev]
opt-level = 1

[profile.dev.package."*"]
opt-level = 3
"""
MAIN_FIRST = """use bevy::prelude::*;

fn main() {
    App::new().add_plugins(DefaultPlugins).run();
}
"""
MAIN_FINAL = """use bevy::prelude::*;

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
        .insert_resource(ClearColor(Color::srgb_u8(0x0B, 0x15, 0x30)))
        .add_systems(Startup, spawn_camera)
        .run();
}

/// One camera draws everything the game shows.
fn spawn_camera(mut commands: Commands) {
    commands.spawn(Camera2d);
}
"""
QUIT_SYSTEM = """
/// Ends the game when Escape is pressed.
fn quit_on_escape(keys: Res<ButtonInput<KeyCode>>, mut exit: MessageWriter<AppExit>) {
    if keys.just_pressed(KeyCode::Escape) {
        exit.write(AppExit::Success);
    }
}
"""
FRAMES_IMPORT = "use bevy::diagnostic::FrameCount;\n"
FRAMES_SYSTEM = """
/// Reports every 60th frame.
fn report_frames(frames: Res<FrameCount>) {
    if frames.0.is_multiple_of(60) {
        info!("frame {}", frames.0);
    }
}
"""

# A crate for the game.
run("new-game", "cargo", "new", "game", "--name", "plus_out")
run("run-hello", "cargo", "run")

# Add Bevy.
edit(GAME, "[dependencies]\n", BEVY)
ROOT.write_text(ROOT.read_text() + PROFILES)
shutil.copy(REPO / "Cargo.lock", WORK / "Cargo.lock")  # the versions the game was built with
run("build-bevy", "cargo", "build")
MAIN.write_text(MAIN.read_text())  # a newer file time, so cargo rebuilds the game crate alone
run("rebuild", "cargo", "build")

# Open the window.
MAIN.write_text(MAIN_FIRST)
run("build-first-window", "cargo", "build")
play("play-first-window")

# Make it Plus Out.
MAIN.write_text(MAIN_FINAL)
run("build-window", "cargo", "build")
play("play-window")
replace(MAIN, "fn spawn_camera(mut commands: Commands)", "fn spawn_camera(commands: Commands)")
run("build-no-mut", "cargo", "build")
replace(MAIN, "fn spawn_camera(commands: Commands)", "fn spawn_camera(mut commands: Commands)")

# Tidy up.
run("fmt-check", "cargo", "fmt", "--check")
run("clippy", "cargo", "clippy")
run("test", "cargo", "test")

if WRITE_STEP:
    shutil.rmtree(STEP, ignore_errors=True)
    shutil.copytree(WORK, STEP, ignore=shutil.ignore_patterns("target", ".git"), symlinks=True)
    print("wrote", STEP)
for name in ["Cargo.toml", "Cargo.lock", "game/Cargo.toml", "game/src/main.rs", "core/src/session.rs"]:
    print(name, "matches the step folder:", (WORK / name).read_text() == (STEP / name).read_text())

# Make it yours, both answers, then put the file back.
kept = MAIN.read_text()
replace(MAIN, "        .add_systems(Startup, spawn_camera)\n",
        "        .add_systems(Startup, spawn_camera)\n        .add_systems(Update, quit_on_escape)\n")
MAIN.write_text(MAIN.read_text() + QUIT_SYSTEM)
run("challenge-quit-clippy", "cargo", "clippy")
MAIN.write_text(kept)
replace(MAIN, "use bevy::prelude::*;\n", FRAMES_IMPORT + "use bevy::prelude::*;\n")
replace(MAIN, "        .add_systems(Startup, spawn_camera)\n",
        "        .add_systems(Startup, spawn_camera)\n        .add_systems(Update, report_frames)\n")
MAIN.write_text(MAIN.read_text() + FRAMES_SYSTEM)
run("challenge-frames-clippy", "cargo", "clippy")
run("challenge-frames-build", "cargo", "build")
play("challenge-frames-play", seconds=5)
MAIN.write_text(kept)
