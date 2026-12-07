"""Replays tutorial chapter 15 from chapter 14's step folder, in the chapter's order.

Every snippet the chapter shows is applied here as an edit, every command the
chapter runs is run here, and its output is saved to OUT/NN-name.txt, with the
work folder's path written as /path/to/plus_out and the home folder as ~.
Each stage's source files are kept in OUT/snapshots/, for the chapter check.

This chapter builds the game for the browser, so it needs two tools besides
the Rust toolchain: wasm-bindgen 0.2.130, the version of the wasm-bindgen crate
in Cargo.lock, and wasm-opt from Binaryen. The replay finds them on the PATH,
or in the repo's .tools/bin and .tools/npm/node_modules/.bin. It never opens a
browser. It serves the built folder for a moment and fetches the page and the
game from that server, to check that it serves them.

The browser builds are slow: about 5 minutes for wasm-release, and a few more
for wasm-opt.

Cargo works offline and uses the step folder's Cargo.lock, so nothing is
downloaded. The build folder target/tutorial-replay is shared with the other
replays, so Bevy compiles once for each target.

With --write-step, the reader's finished project is copied to
steps/15-in-the-browser, without the built folder game/web/dist. Without it,
the reader's files must equal that folder's.

Usage: python3 -I replay_15.py REPO OUT [--write-step]
"""
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time
import urllib.request

REPO = pathlib.Path(sys.argv[1])
OUT = pathlib.Path(sys.argv[2])
WRITE_STEP = "--write-step" in sys.argv
WORK = OUT / "plus_out"
STEP = REPO / "tutorial/steps/15-in-the-browser"
TARGET = REPO / "target/tutorial-replay"
shutil.rmtree(OUT, ignore_errors=True)
# shutil.copy gives every file a new timestamp. The build folder is shared, so a
# file that kept its old one could look older than another chapter's build of
# the same crate, and Cargo would run that build instead of this chapter's code.
shutil.copytree(REPO / "tutorial/steps/14-stars-and-saving", WORK, ignore=shutil.ignore_patterns("target"),
                copy_function=shutil.copy)
TARGET.mkdir(exist_ok=True)
os.symlink(TARGET, WORK / "target")
subprocess.run(["git", "init", "-q"], cwd=WORK, check=True)
SRC = WORK / "game/src"
MAIN, STORAGE = SRC / "main.rs", SRC / "storage.rs"
NATIVE, WEB = SRC / "storage/native.rs", SRC / "storage/web.rs"
PAGE, SCRIPT, DIST = WORK / "game/web/index.html", WORK / "game/build-web.sh", WORK / "game/web/dist"
TOOLS = [REPO / ".tools/bin", REPO / ".tools/npm/node_modules/.bin"]
ENV = dict(os.environ, CARGO_NET_OFFLINE="true",
           PATH=os.pathsep.join([os.environ["PATH"]] + [str(folder) for folder in TOOLS]))
for tool in ["wasm-bindgen", "wasm-opt"]:
    assert shutil.which(tool, path=ENV["PATH"]), f"{tool} is neither on the PATH nor in .tools"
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
    for path in SRC.rglob("*.rs"):
        shutil.copy(path, folder / str(path.relative_to(SRC)).replace("/", "-"))
    for path in [PAGE, SCRIPT]:
        if path.exists():
            shutil.copy(path, folder / path.name)


def formatted():
    """Every snippet is written the way `cargo fmt` would write it."""
    done = subprocess.run(["cargo", "fmt", "--check"], cwd=WORK, capture_output=True, text=True, env=ENV)
    assert done.returncode == 0, done.stdout


TOOLCHAIN = """[toolchain]
channel = "1.100.1"
targets = ["wasm32-unknown-unknown"]
components = ["rustfmt", "clippy"]
"""

PAGE_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Plus Out</title>
  <style>
    html, body { margin: 0; height: 100%; background: #0b1530; overflow: hidden; }
    #stage { width: 100vw; height: 100vh; }
    canvas { display: block; outline: none; }
  </style>
</head>
<body>
  <div id="stage"><canvas id="bevy"></canvas></div>
  <script>
    // Browsers keep sound off until the player clicks or presses a key. The
    // game opens its sound at startup, before that. So keep every audio
    // context the page opens, and resume it on each click or key press.
    const audioContexts = [];
    const BrowserAudioContext = window.AudioContext;
    window.AudioContext = class extends BrowserAudioContext {
      constructor(...args) {
        super(...args);
        audioContexts.push(this);
      }
    };
    const resumeAudio = () => {
      for (const context of audioContexts) {
        if (context.state !== "running") context.resume();
      }
    };
    window.addEventListener("pointerdown", resumeAudio, true);
    window.addEventListener("keydown", resumeAudio, true);
  </script>
  <script type="module">
    import init from "./plus_out.js";

    try {
      await init();
    } catch (error) {
      // On the web, winit, the crate that gives Bevy its window, leaves the
      // game's `main` with this error on purpose, and the game runs on. Any
      // other error is a real one.
      if (!String(error).includes("Using exceptions for control flow")) throw error;
    }
  </script>
</body>
</html>
"""

WINDOW_OLD = """                resolution: (960, 840).into(),
                ..default()
"""
WINDOW_NEW = """                resolution: (960, 840).into(),
                canvas: Some("#bevy".into()),
                fit_canvas_to_parent: true,
                prevent_default_event_handling: false,
                ..default()
"""

BUILD_WEB = """#!/usr/bin/env bash
# Builds the game for the browser into game/web/dist.
#
#     game/build-web.sh                 a build to try out
#     game/build-web.sh wasm-release    a smaller build to publish
set -euo pipefail
cd "$(dirname "$0")/.."

profile="${1:-release}"
cargo build -p plus_out --profile "$profile" --target wasm32-unknown-unknown

rm -rf game/web/dist
wasm-bindgen --target web --no-typescript --out-dir game/web/dist --out-name plus_out \\
    "target/wasm32-unknown-unknown/$profile/plus_out.wasm"
cp game/web/index.html game/web/dist/
cp -R game/assets game/web/dist/assets
"""

USE_META = """use bevy::asset::AssetMetaCheck;
use bevy::prelude::*;
"""

PLUGINS_OLD = """        .add_plugins(DefaultPlugins.set(WindowPlugin {
            primary_window: Some(Window {
                title: "Plus Out".into(),
                resolution: (960, 840).into(),
                canvas: Some("#bevy".into()),
                fit_canvas_to_parent: true,
                prevent_default_event_handling: false,
                ..default()
            }),
            ..default()
        }))
"""
PLUGINS_NEW = """        .add_plugins(
            DefaultPlugins
                .set(WindowPlugin {
                    primary_window: Some(Window {
                        title: "Plus Out".into(),
                        resolution: (960, 840).into(),
                        canvas: Some("#bevy".into()),
                        fit_canvas_to_parent: true,
                        prevent_default_event_handling: false,
                        ..default()
                    }),
                    ..default()
                })
                .set(AssetPlugin {
                    meta_check: AssetMetaCheck::Never,
                    ..default()
                }),
        )
"""

WEB_DEPENDENCY = """
[target.'cfg(target_arch = "wasm32")'.dependencies]
web-sys = { version = "0.3.107", features = ["Window", "Storage"] }
"""

STORAGE_SWITCH = """//! Where the save text lives. On the desktop it's a file, and in the browser
//! it's the page's local storage. Both halves have a `load` and a `save`, and
//! the compiler keeps only the half for the target it builds for.

#[cfg(not(target_arch = "wasm32"))]
mod native;
#[cfg(not(target_arch = "wasm32"))]
pub use native::{load, save};

#[cfg(target_arch = "wasm32")]
mod web;
#[cfg(target_arch = "wasm32")]
pub use web::{load, save};
"""

NATIVE_DOC_OLD = "//! Where the save text lives: one file in the player's preferences folder.\n"
NATIVE_DOC_NEW = "//! The desktop half: one file in the player's preferences folder.\n"

WEB_RS = """//! The browser half: one key in the page's local storage.

use bevy::prelude::*;

/// The name the save goes under.
const KEY: &str = "plus_out.save";

/// The page's local storage, or `None` when the browser refuses it, as it
/// does when the player blocks the data of sites.
fn storage() -> Option<web_sys::Storage> {
    web_sys::window()?.local_storage().ok()?
}

/// The saved text, or `None` when there's no save.
pub fn load() -> Option<String> {
    storage()?.get_item(KEY).ok()?
}

/// Replaces the saved text.
pub fn save(text: &str) {
    let kept = storage().is_some_and(|storage| storage.set_item(KEY, text).is_ok());
    if !kept {
        warn_once!("the browser did not keep the save, so the game will not resume");
    }
}
"""

# The experiment: the browser half without its attribute.
CFG_WEB = """#[cfg(target_arch = "wasm32")]
mod web;
"""

PROFILE = """
[profile.wasm-release]
inherits = "release"
opt-level = "z"
lto = "fat"
codegen-units = 1
"""

OPT_ANCHOR = """cp game/web/index.html game/web/dist/
"""
OPT = """if [ "$profile" = wasm-release ]; then
    wasm-opt -Oz -o game/web/dist/plus_out_bg.wasm game/web/dist/plus_out_bg.wasm
fi
"""


# Make it yours: a loading line, and the size after every build.
LOADING_CSS = """    canvas { display: block; outline: none; }
    #loading {
      position: fixed; inset: 0; display: grid; place-items: center;
      color: #f7ecd6; font: 16px system-ui, sans-serif; pointer-events: none;
    }
"""
LOADING_DIV = """  <div id="stage"><canvas id="bevy"></canvas></div>
  <div id="loading">Loading</div>
"""
FINALLY_OLD = """      if (!String(error).includes("Using exceptions for control flow")) throw error;
    }
"""
FINALLY_NEW = """      if (!String(error).includes("Using exceptions for control flow")) throw error;
    } finally {
      document.getElementById("loading").remove();
    }
"""
SIZE = """du -h game/web/dist/plus_out_bg.wasm
"""


def serve(name):
    """Serves the built folder as the chapter does, fetches the page, the game
    and an asset from it, as a browser would, and saves what the server printed."""
    command = ["python3", "-m", "http.server", "--bind", "127.0.0.1", "--directory", "game/web/dist"]
    server = subprocess.Popen(command, cwd=WORK, env=dict(ENV, PYTHONUNBUFFERED="1"),
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen("http://127.0.0.1:8000/", timeout=1).read()
                break
            except OSError:
                time.sleep(0.2)
        for path, kind in [("/", "text/html"), ("/plus_out.js", "text/javascript"),
                           ("/plus_out_bg.wasm", "application/wasm"),
                           ("/assets/fonts/Fredoka-Variable.ttf", "font/ttf")]:
            with urllib.request.urlopen("http://127.0.0.1:8000" + path, timeout=10) as response:
                assert response.status == 200, path
                assert response.headers["Content-Type"].startswith(kind), (path, response.headers["Content-Type"])
                body = response.read()
            assert body == (DIST / (path.strip("/") or "index.html")).read_bytes(), path
    finally:
        server.terminate()
        output, _ = server.communicate(timeout=10)
    save(name, output)


# A second target.
run("rustc-version", "rustc", "-vV")
run("targets", "rustup", "target", "list", "--installed")
(WORK / "rust-toolchain.toml").write_text(TOOLCHAIN)
run("build-wasm", "cargo", "build", "-p", "plus_out", "--release", "--target", "wasm32-unknown-unknown")
run("du-wasm", "du", "-h", "target/wasm32-unknown-unknown/release/plus_out.wasm")

# Glue for the browser.
run("tree-bindgen", "cargo", "tree", "-i", "wasm-bindgen", "--target", "wasm32-unknown-unknown", "--depth", "1")
run("bindgen-version", "wasm-bindgen", "--version")
run("bindgen", "wasm-bindgen", "--target", "web", "--no-typescript", "--out-dir", "game/web/dist",
    "--out-name", "plus_out", "target/wasm32-unknown-unknown/release/plus_out.wasm")
run("du-bindgen", "sh", "-c", "du -sh game/web/dist/*")

# A page for the game.
PAGE.write_text(PAGE_HTML)
replace(MAIN, WINDOW_OLD, WINDOW_NEW)
formatted()
snapshot("a-page")

# One script for the build.
SCRIPT.write_text(BUILD_WEB)
run("chmod", "chmod", "+x", "game/build-web.sh")
run("build-web", "game/build-web.sh")
run("du-dist", "sh", "-c", "du -sh game/web/dist/*")
serve("serve")

# Play in the browser: no more .meta requests.
replace(MAIN, "use bevy::prelude::*;\n", USE_META)
replace(MAIN, PLUGINS_OLD, PLUGINS_NEW)
formatted()
run("build-web-meta", "game/build-web.sh")
snapshot("b-meta")

# Saving in the browser.
GAME_TOML = WORK / "game/Cargo.toml"
GAME_TOML.write_text(GAME_TOML.read_text() + WEB_DEPENDENCY)
(SRC / "storage").mkdir()
STORAGE.rename(NATIVE)
replace(NATIVE, NATIVE_DOC_OLD, NATIVE_DOC_NEW)
STORAGE.write_text(STORAGE_SWITCH)
WEB.write_text(WEB_RS)
formatted()
locked = (WORK / "Cargo.lock").read_text()
run("test-storage", "cargo", "test", "storage")
# Cargo adds web-sys to the game's own entry in Cargo.lock, and changes nothing else.
assert (WORK / "Cargo.lock").read_text() == locked.replace(
    ' "serde",\n "serde_json",\n]', ' "serde",\n "serde_json",\n "web-sys",\n]', 1), "Cargo.lock changed more"
run("build-web-storage", "game/build-web.sh")
snapshot("c-storage")
# The experiment: the browser half without its attribute, then put back.
replace(STORAGE, CFG_WEB, "mod web;\n")
run("build-no-cfg", "cargo", "build")
replace(STORAGE, "mod web;\n", CFG_WEB)

# A smaller download.
CARGO_TOML = WORK / "Cargo.toml"
CARGO_TOML.write_text(CARGO_TOML.read_text() + PROFILE)
edit(SCRIPT, OPT_ANCHOR, OPT, before=True)
run("opt-version", "wasm-opt", "--version")
run("build-web-release", "game/build-web.sh", "wasm-release")
run("du-small", "sh", "-c", "du -sh game/web/dist/*")
run("du-wasm-release", "du", "-h", "target/wasm32-unknown-unknown/wasm-release/plus_out.wasm")
run("gzip-small", "sh", "-c", "gzip -9 --stdout game/web/dist/plus_out_bg.wasm | wc -c")
serve("serve-small")
snapshot("d-small")

# Tidy up.
run("gitignore", "sh", "-c", 'echo "game/web/dist/" >> .gitignore')
assert (WORK / ".gitignore").read_text() == "target/\ngame/web/dist/\n"
run("fmt-check", "cargo", "fmt", "--check")
run("clippy", "cargo", "clippy")
run("clippy-wasm", "cargo", "clippy", "-p", "plus_out", "--target", "wasm32-unknown-unknown")
run("test", "cargo", "test")

FILES = [".gitignore", "rust-toolchain.toml", "Cargo.toml", "Cargo.lock", "game/Cargo.toml", "game/src/main.rs",
         "game/src/storage.rs", "game/src/storage/native.rs", "game/src/storage/web.rs", "game/src/save.rs",
         "game/web/index.html", "game/build-web.sh", "core/Cargo.toml", "core/src/lib.rs"]
if WRITE_STEP:
    shutil.rmtree(STEP, ignore_errors=True)
    shutil.copytree(WORK, STEP, ignore=shutil.ignore_patterns("target", ".git", "dist"), symlinks=True)
    print("wrote", STEP)
for name in FILES:
    print(name, "matches the step folder:", (WORK / name).read_bytes() == (STEP / name).read_bytes())
assert not (STEP / "game/web/dist").exists(), "the built folder is not part of the step folder"
assert os.access(STEP / "game/build-web.sh", os.X_OK), "build-web.sh lost its permission to run"

# Make it yours, both answers, then put the files back.
kept_page, kept_script = PAGE.read_text(), SCRIPT.read_text()
replace(PAGE, "    canvas { display: block; outline: none; }\n", LOADING_CSS)
replace(PAGE, "  <div id=\"stage\"><canvas id=\"bevy\"></canvas></div>\n", LOADING_DIV)
replace(PAGE, FINALLY_OLD, FINALLY_NEW)
SCRIPT.write_text(SCRIPT.read_text() + SIZE)
run("challenge-size", "game/build-web.sh")
snapshot("e-challenges")
PAGE.write_text(kept_page)
SCRIPT.write_text(kept_script)
