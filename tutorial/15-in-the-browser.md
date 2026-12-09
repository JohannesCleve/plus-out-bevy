---
title: In the browser
chapter: 15
part: Save and share
description: Build the game for the web and put it on a page anyone can open.
endsWith: A game you build for the browser with one script, that saves in the browser's own storage, and that fits in one small folder you can put on any web host
minutes: 55
rust: 1.100.1
bevy: 0.20.1
checked: 2026-12-09
step: steps/15-in-the-browser
---

# 15. In the browser

> ![Pip, happy](images/pip-happy.svg)
>
> **Pip:** Welcome back! Last time the game learned to remember you. Today it leaves your computer, and anyone with a link can play it.

Every build so far was for the computer in front of you. In this chapter Cargo builds the game a second time, for the browser. You add the browser as a new target and build the game as WebAssembly. A tool writes the JavaScript that starts it, and a page of your own holds it. One script does all of that in one go, and a small web server shows the game in your browser. Then the save learns to use the browser's own storage, and the download shrinks from 103 MB to 19 MB, small enough for any web host. This is the road the game takes:

![Six steps in two rows, joined by arrows. The first row: cargo build, for the target wasm32-unknown-unknown, then plus_out.wasm, the whole game as WebAssembly, then wasm-bindgen, which writes plus_out.js, which starts the game. An arrow leads down to the second row: wasm-opt, which makes the file smaller for a build to publish, then game/web/dist in a lime outline, holding your page, the assets and the two files, then a browser tab, which fetches the folder from a web server. The caption says that game/build-web.sh runs the first five steps, and that lime marks the folder you put on a web host.](images/15-road.svg)

**You will end with** a game you build for the browser with one script, that saves in the browser's own storage, and that fits in one small folder you can put on any web host.

## A second target

A processor runs machine code, and every kind of processor has its own. An operating system adds its own rules for how a program starts. Cargo asks Rust's compiler for code that fits your own computer, unless you tell it otherwise. Ask the compiler which computer that is:

```bash
rustc -vV
```

```text
rustc 1.100.1 (20ddd0171 2026-11-25)
...
host: aarch64-apple-darwin
...
```

The line `host` names the **target** the compiler builds for when you don't name one. A target's name is a triple: the processor, the vendor and the operating system. `aarch64-apple-darwin` is a 64-bit Arm processor in an Apple computer, running Darwin, the core of macOS. On a Windows PC you'd see `x86_64-pc-windows-msvc`.

A browser runs none of these. It runs **WebAssembly**, compact code for a machine that doesn't exist, which the browser turns into code for the processor it runs on. It runs beside the page's JavaScript, close to the speed of native code. Rust builds it for the target `wasm32-unknown-unknown`: 32-bit WebAssembly, no vendor, and no operating system at all.

Rustup installs the standard library for your own target only. Add the one for WebAssembly:

```bash
rustup target add wasm32-unknown-unknown
```

Rustup downloads it once. List the targets you have now:

```bash
rustup target list --installed
```

```text
aarch64-apple-darwin
wasm32-unknown-unknown
```

Your list starts with your own computer's target. Write the new one into `rust-toolchain.toml` too, so that rustup installs it with the toolchain for anyone who gets a copy of your project:

```toml
[toolchain]
channel = "1.100.1"
targets = ["wasm32-unknown-unknown"]
components = ["rustfmt", "clippy"]
```

Now build the game for it. `--target` picks the target, and `--release` the release profile, which optimizes everything:

```bash
cargo build -p plus_out --release --target wasm32-unknown-unknown
```

The first time, Cargo builds all of Bevy again, for the new target, so it takes a few minutes:

```text
...
   Compiling plus_out_core v0.1.0 (/path/to/plus_out/core)
   Compiling plus_out v0.1.0 (/path/to/plus_out/game)
    Finished `release` profile [optimized] target(s) in 3m 06s
```

The dev profile works too, but its build for the browser comes out at more than a gigabyte, most of it debug information, so every browser build in this chapter is a release build. Cargo keeps it in a folder of its own for the target:

```bash
du -h target/wasm32-unknown-unknown/release/plus_out.wasm
```

```text
 99M	target/wasm32-unknown-unknown/release/plus_out.wasm
```

`du` shows how much room a file takes, and `-h` writes it in megabytes. That one file is the whole game: the rules, Bevy, the renderer, the sound. It built without a single change to your code, because Bevy's crates are written for the browser too. Later in the chapter you'll find the one place where the game notices the difference.

## Glue for the browser

A browser can't start a `.wasm` file on its own. JavaScript fetches it, starts it, and hands it what it asks for: the canvas to draw on, the mouse and the keyboard, the clock. Bevy talks to the browser through a crate called **wasm-bindgen**. The wasm-bindgen tool reads the built game and writes the JavaScript to match.

The tool must have exactly the version of the crate, because the two sides have to agree on every detail. Ask Cargo which version your game uses:

```bash
cargo tree -i wasm-bindgen --target wasm32-unknown-unknown --depth 1
```

```text
wasm-bindgen v0.2.130
├── bevy_app v0.20.1
├── bevy_asset v0.20.1
...
├── wgpu v30.0.2
├── wgpu-hal v30.0.2
└── winit v0.30.13
```

- `cargo tree` prints the crates your project depends on, as a tree. `-i` turns it upside down: it starts at `wasm-bindgen` and lists the crates that use it. `--depth 1` stops after one level.
- `--target` matters here too. Bevy's crates only use wasm-bindgen when they build for the browser, so the tree for your own target has no `wasm-bindgen` in it at all.

Install the tool with the same version. `cargo install` builds a program from crates.io and puts it in `~/.cargo/bin`, and `--locked` builds it with the exact crate versions its authors tested:

```bash
cargo install wasm-bindgen-cli --version 0.2.130 --locked
```

It takes a minute or two. Then check it:

```bash
wasm-bindgen --version
```

```text
wasm-bindgen 0.2.130
```

> ![Pip, thinking](images/pip-thinking.svg)
>
> **Pip:** Think of wasm-bindgen as two interpreters with one phrasebook, the crate inside the game and the tool outside it. If their phrasebooks differ by a single page, they stop understanding each other.

Run it on the game:

```bash
wasm-bindgen --target web --no-typescript --out-dir game/web/dist --out-name plus_out target/wasm32-unknown-unknown/release/plus_out.wasm
```

- `--target web` writes JavaScript that a page loads as a module, with no other tools in between.
- `--no-typescript` leaves out the descriptions of the module for TypeScript, which this game doesn't use.
- `--out-dir` and `--out-name` say where the files go and what they're called.

It prints nothing when it works. See what it wrote:

```bash
du -sh game/web/dist/*
```

```text
116K	game/web/dist/plus_out.js
103M	game/web/dist/plus_out_bg.wasm
```

`du -s` gives one total for each name, which matters once the folder holds folders. `plus_out.js` is the glue: the JavaScript that fetches `plus_out_bg.wasm`, the game, and starts it. wasm-bindgen rewrote the game to fit the glue, and it came out a little bigger.

## A page for the game

The two files still need a page. Make a folder `game/web`, and in it a file `index.html`:

```html
<!doctype html>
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
```

- `<canvas id="bevy">` is where the game draws. A canvas is an element that a page draws on with code, here through WebGL2, the browser's way to the graphics card. Bevy's features `2d` and `ui` include WebGL2, so the game needs no new feature for it.
- The `#stage` around the canvas fills the browser's window. The style takes away the page's margin and scroll bars, and the outline a browser draws around a canvas you've clicked.
- The first script is for the sound. A browser plays no sound until the player clicks or presses a key on the page, so that no tab starts making noise on its own. Bevy opens its sound as the game starts, before any click, so the browser holds it back. The script swaps the browser's `AudioContext`, its way to play sound, for one that keeps every audio context in a list, and resumes them on each click and key press.
- The second script is a module. `import init from "./plus_out.js"` loads the glue, and `await init()` fetches the game and runs its `main`.
- On the web, `main` never comes back. winit, the crate that gives Bevy its window, leaves it with an error on purpose, and from then on the browser calls the game for every frame. The `catch` swallows that one error. Any other error is a real one, and `throw` passes it on to the console.

Now tell Bevy about the canvas. Open `main.rs`, and add three lines to the window, below `resolution`:

```rust
                resolution: (960, 840).into(),
                canvas: Some("#bevy".into()),
                fit_canvas_to_parent: true,
                prevent_default_event_handling: false,
                ..default()
```

- `canvas` names the canvas to draw on, as a CSS selector: `#bevy` is the element with the id `bevy`. Without it, Bevy adds a canvas of its own at the end of the page.
- `fit_canvas_to_parent` makes the canvas as big as `#stage`, and resizes it with the window.
- `prevent_default_event_handling` decides who gets the keys. With `true`, Bevy's default, the game keeps every key press from the browser, so F5 and Cmd+R no longer reload the page. With `false`, the browser's own keys work as usual.
- None of the three does anything on the desktop.

## One script for the build

Every change to the game now means four steps: build, run wasm-bindgen, copy the page and copy the assets. A script does them in one go. Make a file `game/build-web.sh`:

```sh
#!/usr/bin/env bash
# Builds the game for the browser into game/web/dist.
#
#     game/build-web.sh                 a build to try out
#     game/build-web.sh wasm-release    a smaller build to publish
set -euo pipefail
cd "$(dirname "$0")/.."

profile="${1:-release}"
cargo build -p plus_out --profile "$profile" --target wasm32-unknown-unknown

rm -rf game/web/dist
wasm-bindgen --target web --no-typescript --out-dir game/web/dist --out-name plus_out \
    "target/wasm32-unknown-unknown/$profile/plus_out.wasm"
cp game/web/index.html game/web/dist/
cp -R game/assets game/web/dist/assets
```

- The first line tells the system to run the file with bash. `set -euo pipefail` stops the script at the first command that fails, and at a variable that was never set.
- `cd "$(dirname "$0")/.."` moves to the project's folder, the one above the script's, so the script works from any folder.
- `profile="${1:-release}"` takes the profile from the first word after the script's name, or `release` without one. `cargo build --profile` builds with a profile by its name, and Cargo keeps the build of each profile in a folder of that name, apart from `dev`, whose folder is `debug`.
- `rm -rf game/web/dist` empties the folder first, so that nothing of an older build stays behind. The `\` at the end of a line carries the command on to the next one.
- `cp` copies the page into the folder, and `cp -R` the whole `assets` folder, because the game loads its assets from `assets/` beside the page.

On Windows, run the script in Git Bash, which comes with Git for Windows, or in WSL. Allow the file to run, and run it:

```bash
chmod +x game/build-web.sh
game/build-web.sh
```

```text
   Compiling plus_out v0.1.0 (/path/to/plus_out/game)
    Finished `release` profile [optimized] target(s) in 8.66s
```

Only the game itself compiles again, for its three new lines. The folder now holds everything a browser needs:

```bash
du -sh game/web/dist/*
```

```text
176K	game/web/dist/assets
4.0K	game/web/dist/index.html
116K	game/web/dist/plus_out.js
103M	game/web/dist/plus_out_bg.wasm
```

## Play in the browser

A browser fetches a page and its files from a web server, so the game needs one. Python comes with a small one. Most macOS and Linux systems have Python 3 already, and [python.org](https://www.python.org/downloads/) has it for Windows. Run it in a second terminal, so that you can keep building in the first:

```bash
python3 -m http.server --bind 127.0.0.1 --directory game/web/dist
```

```text
Serving HTTP on 127.0.0.1 port 8000 (http://127.0.0.1:8000/) ...
```

- `-m http.server` runs Python's web server, which serves the files of a folder. `--directory` names the folder.
- `--bind 127.0.0.1` makes it answer your own computer only. Without it, any computer on your network could open the game.
- It runs until you stop it with Ctrl+C. Leave it running.

Open `http://127.0.0.1:8000` in your browser. The game fills the window, and it plays as it does on the desktop.

> ![Pip, surprised](images/pip-surprised.svg)
>
> **Pip:** That's your game, in a browser tab! Not one line of the rules or of the game's systems changed to get it there.

Now look at the terminal where the server runs. It writes a line for every file the browser asks for. Next to `plus_out.js`, `plus_out_bg.wasm` and the three assets, there are three requests that fail with code 404, for `Fredoka-Variable.ttf.meta`, `star.png.meta` and `backdrop.wesl.meta`. Before Bevy loads an asset, it looks for a file of the same name with `.meta` on the end, which can hold settings for that asset. On the desktop, a missing file costs next to nothing. On the web, every look is a request to the server, and the browser's console shows each miss as an error. The game has no `.meta` files, so tell Bevy not to look. In `main.rs`, add a line at the top:

```rust
use bevy::asset::AssetMetaCheck;
use bevy::prelude::*;
```

Then add the asset plugin to the first `add_plugins`:

```rust
        .add_plugins(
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
```

- `AssetPlugin` is the plugin that loads assets, one of the `DefaultPlugins`. `.set` replaces it with one of your own, as it does for the window.
- `meta_check: AssetMetaCheck::Never` stops the lookups. `..default()` leaves everything else as it was.

Build again, and reload the page:

```bash
game/build-web.sh
```

```text
   Compiling plus_out v0.1.0 (/path/to/plus_out/game)
    Finished `release` profile [optimized] target(s) in 8.54s
```

The `.meta` requests are gone. One 404 is left, for `favicon.ico`: the browser asks every site for a little picture for its tab, and the game has none.

### Why not open index.html from the folder?

A page opened straight from a file has no web address of its own. For safety, most browsers don't let such a page load a module script, or fetch the files around it. Open `game/web/dist/index.html` from your file manager, and the page stays navy, while the console names the blocked script. A server gives the page an address, such as `http://127.0.0.1:8000`, and the files around it the same one.

## Saving in the browser

Open the browser's console. In most browsers, you right-click the page, choose Inspect, and pick the Console tab. Safari first needs Show features for web developers, in its Advanced settings. Bevy writes its log there, and among the lines is a warning you wrote yourself, in chapter 14: there is no preferences folder, so the game is not saved. Tap a tile and reload the page, and the game starts again from scratch.

A page has no folders. WebAssembly reaches the world outside it only through the browser, and there `preferences_dir` gives back `None`. Bevy's own source shows how:

```rust
/// Returns the path to the directory used for application settings. This version
/// always returns `None`.
#[cfg(not(any(target_os = "windows", target_os = "macos", target_os = "linux")))]
pub fn preferences_dir() -> Option<PathBuf> {
    None
}
```

`#[cfg(...)]` is an attribute that keeps the item under it only when its condition holds for the build. This `preferences_dir` is for every system that isn't Windows, macOS or Linux, and the browser is one of them. Three more versions, each under a `cfg` of its own, find the folder on those three, and each build compiles exactly one of the four. That's called **conditional compilation**.

The browser has its own place for a site's data, **localStorage**. It holds pairs of text, a key and its value, and keeps them across reloads and restarts of the browser. Each site has its own, by its origin: its scheme, host and port, such as `http://127.0.0.1:8000`. A save is text, so it fits.

Rust reaches the browser through **web-sys**, a crate with a Rust function for almost everything a browser offers, made from the browser's own descriptions. There are so many that each is behind a feature of its own. Open `game/Cargo.toml` and add this at the end:

```toml
[target.'cfg(target_arch = "wasm32")'.dependencies]
web-sys = { version = "0.3.107", features = ["Window", "Storage"] }
```

- `[target.'cfg(target_arch = "wasm32")'.dependencies]` is a table of dependencies for some targets only, with the same conditions as `#[cfg]`. On the desktop, Cargo doesn't build web-sys at all.
- `features` switches on `Window`, the browser's window with its `localStorage`, and `Storage`, the type of `localStorage` itself.
- Bevy already uses web-sys in the browser, so it's in `Cargo.lock` already. Cargo adds no new crate, only the game's own line for it.

Now split `storage.rs` into two halves, one for each target. Make a folder `game/src/storage`, and move `storage.rs` into it as `native.rs`:

```bash
mkdir game/src/storage
mv game/src/storage.rs game/src/storage/native.rs
```

Its first line speaks for the whole module, so change it:

```rust
//! The desktop half: one file in the player's preferences folder.
```

A file `storage.rs` beside a folder `storage` is the module itself, and the files in the folder are its children. Make a new `game/src/storage.rs`:

```rust
//! Where the save text lives. On the desktop it's a file, and in the browser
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
```

- `target_arch` is the target's kind of processor, and `"wasm32"` is WebAssembly's. `not(...)` turns a condition around.
- `mod native;` finds its code in `storage/native.rs`, and `mod web;` in `storage/web.rs`. Each line has its `cfg`, so each build has exactly one of the two.
- `pub use native::{load, save};` makes the half's two functions the module's own. `save.rs` still calls `storage::load` and `storage::save`, and never knows which half answered.

Then the browser's half. Make `game/src/storage/web.rs`:

```rust
//! The browser half: one key in the page's local storage.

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
```

- `web_sys::window()` gives the browser's window, or `None` when the code runs outside a page.
- `local_storage()` gives a `Result` with an `Option` in it. The `Result` fails when the browser refuses storage, as it does when the player blocks the data of sites. `.ok()?` turns the `Result` into an `Option`, and gives back `None` at once for an error. What's left is the `Option` inside, which `storage` gives back as it is.
- `get_item` reads the value under a key, with the same `Result` and `Option`, because a key may have no value yet. `set_item` writes a value.
- `is_some_and` is true only for a `Some` whose value passes the test, here a `set_item` that worked. A storage that's blocked or full gives `false`.
- `warn_once!` writes its warning the first time only. The game saves after every change, and one warning says enough.

![Four boxes. save.rs at the top calls storage::load and storage::save. An arrow leads down to storage.rs, in a lime outline, which keeps the half for the target it builds. Below it the line splits in two. On the left, storage/native.rs, under the attribute #[cfg(not(target_arch = "wasm32"))], keeps the save in a file in the preferences folder. On the right, storage/web.rs, in a lime outline, under #[cfg(target_arch = "wasm32")], keeps it under a key in the page's local storage. The caption says the desktop build compiles the left half and the browser build the right, and that lime marks what's new.](images/15-halves.svg)

The desktop's half moved, and its tests with it. Run them:

```bash
cargo test storage
```

```text
running 2 tests
test storage::native::tests::a_write_that_fails_leaves_the_old_save_as_it_was ... ok
test storage::native::tests::a_write_makes_the_folder_and_replaces_the_save_whole ... ok

test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 45 filtered out; finished in 0.00s
```

Their names now have `native` in them. Build for the browser:

```bash
game/build-web.sh
```

```text
...
   Compiling plus_out v0.1.0 (/path/to/plus_out/game)
    Finished `release` profile [optimized] target(s) in 2m 30s
```

This time Cargo builds web-sys again, because nothing had switched on `Storage` before, and then every crate that uses web-sys, so it takes a little longer. Reload the page and tap a tile. The warning is gone. Reload again, and your tap is still there.

> ![Pip, calm](images/pip-calm.svg)
>
> **Pip:** Your desktop save and your browser save never meet, so neither can spoil the other. The game you publish gets a third save of its own, under its new address.

To see the save, open the Application tab of the developer tools in Chrome and Edge, or the Storage tab in Firefox and Safari, and find Local Storage. Under `http://127.0.0.1:8000`, the key `plus_out.save` holds the same kind of JSON as `save.json` on the desktop.

> ![Pip, oops](images/pip-oops.svg)
>
> **Pip:** What if a half forgets its attribute? In `storage.rs`, delete the line `#[cfg(target_arch = "wasm32")]` above `mod web;`, and run `cargo build`.

```text
   Compiling plus_out v0.1.0 (/path/to/plus_out/game)
error[E0433]: cannot find module or crate `web_sys` in this scope
  --> game/src/storage/web.rs:11:5
   |
11 |     web_sys::window()?.local_storage().ok()?
   |     ^^^^^^^ use of unresolved module or unlinked crate `web_sys`
   |
   = help: if you wanted to use a crate named `web_sys`, use `cargo add web_sys` to add it to your `Cargo.toml`
...
error: could not compile `plus_out` (bin "plus_out") due to 2 previous errors
```

The desktop build now compiles `web.rs` too, and finds no `web_sys` there, because `Cargo.toml` adds web-sys for WebAssembly only. The help line guesses that the crate is missing from `Cargo.toml` altogether, which isn't the case here. Read a help line as a hint, and check it against what you know. Put the line back.

## A smaller download

Every player downloads all 103 MB of `plus_out_bg.wasm` before the game starts. Two steps make it smaller. The first is a profile that optimizes for size. Open the `Cargo.toml` in your project's folder, and add at the end:

```toml
[profile.wasm-release]
inherits = "release"
opt-level = "z"
lto = "fat"
codegen-units = 1
```

- `[profile.wasm-release]` makes a profile of your own, and `inherits = "release"` starts it from the release profile.
- `opt-level = "z"` asks for the smallest code, where `release` asks for the fastest.
- `lto = "fat"` turns on **link-time optimization**. The compiler optimizes all the crates together at the end, as one program, and drops every function that nothing calls.
- `codegen-units = 1` compiles each crate in one piece instead of many, which takes longer but leaves more to optimize.

The second step is wasm-opt, a tool that optimizes WebAssembly itself, after the compiler is done. It's part of Binaryen, a set of tools for WebAssembly. On macOS, install it with Homebrew:

```bash
brew install binaryen
```

On Linux, your package manager has a package `binaryen`, and [Binaryen's releases](https://github.com/WebAssembly/binaryen/releases) have it for every system. Check that it runs:

```bash
wasm-opt --version
```

```text
wasm-opt version 132 (version_132)
```

Yours may be a newer version. Open `build-web.sh`, and add these lines above the first `cp`:

```sh
if [ "$profile" = wasm-release ]; then
    wasm-opt -Oz -o game/web/dist/plus_out_bg.wasm game/web/dist/plus_out_bg.wasm
fi
```

- `-Oz` optimizes for size, and hard. `-o` writes the result over the file it read.
- Only a `wasm-release` build goes through wasm-opt, which takes minutes. A plain `game/build-web.sh` stays as quick as before.

Build with the new profile:

```bash
game/build-web.sh wasm-release
```

```text
...
   Compiling plus_out v0.1.0 (/path/to/plus_out/game)
    Finished `wasm-release` profile [optimized] target(s) in 3m 02s
```

A new profile means a new build of everything, and link-time optimization makes the last step slow, so give it a few minutes. wasm-opt adds a few more. Then look at the folder:

```bash
du -sh game/web/dist/*
```

```text
176K	game/web/dist/assets
4.0K	game/web/dist/index.html
116K	game/web/dist/plus_out.js
 19M	game/web/dist/plus_out_bg.wasm
```

The game is 19 MB now, where it was 103 MB. To see what each step did, look at the file Cargo built, before wasm-bindgen and wasm-opt:

```bash
du -h target/wasm32-unknown-unknown/wasm-release/plus_out.wasm
```

```text
 46M	target/wasm32-unknown-unknown/wasm-release/plus_out.wasm
```

The profile alone took Cargo's file from 99 MB to 46 MB, and wasm-opt took the rest of the way, to 19 MB. Most web hosts also compress files on the way to the player. `gzip` shows how far:

```bash
gzip -9 --stdout game/web/dist/plus_out_bg.wasm | wc -c
```

```text
 5833949
```

`--stdout` writes the compressed file to the screen instead of a file, and `wc -c` counts its bytes. That's about 5.6 MB, the size a player downloads from a host that compresses with gzip.

> ![Pip, proud](images/pip-proud.svg)
>
> **Pip:** From 103 MB down to 19, and a player downloads only about 6 of them. Same game, every star and every sound!

### Why is the game so big?

It's a whole game engine. A renderer for WebGL2, a text engine that lays out the font's letters, sound, picking, the ECS and all its systems come along, with the rules on top. Bevy's features decide which parts come in, so every feature the game doesn't use and leaves out, as chapter 5 does with `default-features = false`, keeps the file smaller.

## A page anyone can open

`game/web/dist` is all the game needs now: a page, two files and the assets. No program of yours runs on the server, so any **static web host** will do, a host that sends files exactly as they are. A few take a small site for free:

- [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) publishes a site from a repository on GitHub, up to 1 GB.
- [Cloudflare Pages](https://developers.cloudflare.com/pages/platform/limits/) publishes a folder you upload, of up to 20,000 files with none larger than 25 MiB. The `wasm-release` build fits, where the release build would not.
- [itch.io](https://itch.io/docs/creators/html5), the home of many small games, takes the folder as a ZIP file with `index.html` at its top, as an HTML5 game.

Build with `wasm-release`, upload the folder, and the host gives you an address to share. The finished game at https://pocketstarlabs.com/plus-out/play/ is built the same way. A good host sends `plus_out_bg.wasm` with the type `application/wasm`, as Python's server does. The glue then starts compiling the game while it's still downloading. With any other type it waits for the whole file, and warns about it in the console.

<details class="deeper">
<summary>Go deeper: more about cfg</summary>

You've met `#[cfg(test)]` since chapter 3: it keeps the tests out of every build but `cargo test`. Conditions combine with `all(...)`, `any(...)` and `not(...)`, as in Bevy's `preferences_dir`. Besides `target_arch` and `target_os`, there's `target_family`, which is `"wasm"` for every WebAssembly target, and `feature = "..."` for a crate's own features. The macro `cfg!(...)` gives the same answer as a `bool`, for code that compiles everywhere but behaves differently.

The Rust Reference lists every condition, in [Conditional compilation](https://doc.rust-lang.org/reference/conditional-compilation.html). [The wasm-bindgen Guide](https://wasm-bindgen.github.io/wasm-bindgen/) shows what more Rust and JavaScript can say to each other, and MDN's [WebAssembly](https://developer.mozilla.org/en-US/docs/WebAssembly) pages show how the browser runs it.

</details>

## Tidy up

Run the two tools again:

```bash
cargo fmt
cargo clippy
```

Neither should find anything to fix. Clippy checks the code that a build compiles, and so far that's the desktop's. Check the browser's half too:

```bash
cargo clippy -p plus_out --target wasm32-unknown-unknown
```

```text
...
    Checking plus_out v0.1.0 (/path/to/plus_out/game)
    Finished `dev` profile [optimized + debuginfo] target(s) in 42.95s
```

The first time, Clippy goes through Bevy for the new target, which takes a minute or two. The built folder is quick to make again, so keep it out of git. Add a line to `.gitignore`:

```bash
echo "game/web/dist/" >> .gitignore
```

`cargo test` still gives the game's 47 tests first, and the rules' 42 after them:

```text
test result: ok. 47 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
test result: ok. 42 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
```

Commit your work:

```bash
git add .
git commit -m "In the browser"
```

## Make it yours

Two small challenges to try on your own. This is the last chapter, so the game works the same with or without them.

1. **A loading line.** The page stays navy while the game downloads. Show the word Loading in the middle of the page until the game starts.
2. **The size of every build.** Make `build-web.sh` print the size of `plus_out_bg.wasm` when it's done.

<details>
<summary>Show the answers</summary>

1. In `index.html`, add a style for the line below the one for the canvas:

   ```html
       canvas { display: block; outline: none; }
       #loading {
         position: fixed; inset: 0; display: grid; place-items: center;
         color: #f7ecd6; font: 16px system-ui, sans-serif; pointer-events: none;
       }
   ```

   Add the line itself below the stage:

   ```html
     <div id="stage"><canvas id="bevy"></canvas></div>
     <div id="loading">Loading</div>
   ```

   And take it away when `init` is done, whether it ended well or not:

   ```html
         if (!String(error).includes("Using exceptions for control flow")) throw error;
       } finally {
         document.getElementById("loading").remove();
       }
   ```

   `position: fixed` with `inset: 0` lays the line over the whole page, and `display: grid` with `place-items: center` puts the word in the middle. `pointer-events: none` lets every click through to the game. `finally` runs after the `try` and the `catch`, however they ended, and `init` ends once the game has started. Run `game/build-web.sh` again and reload.

2. Add a line at the end of `build-web.sh`:

   ```sh
   du -h game/web/dist/plus_out_bg.wasm
   ```

   Every build now ends with its size:

   ```text
      Compiling plus_out v0.1.0 (/path/to/plus_out/game)
       Finished `release` profile [optimized] target(s) in 9.61s
   103M	game/web/dist/plus_out_bg.wasm
   ```

</details>

## Recap

- A target is the kind of system a build is for, named by a triple such as `aarch64-apple-darwin`. `cargo build --target` builds for another one, once rustup has its standard library.
- WebAssembly is the code browsers run beside JavaScript. Rust builds it for the target `wasm32-unknown-unknown`, which has no operating system.
- wasm-bindgen connects the game to JavaScript: the crate inside the game, and the tool that writes `plus_out.js`, which must have the same version.
- A page with a canvas and a module script runs the game. `canvas`, `fit_canvas_to_parent` and `prevent_default_event_handling` fit the window to the page, and `AssetMetaCheck::Never` stops the lookups for `.meta` files.
- Conditional compilation keeps code only for the builds whose condition holds, with `#[cfg(...)]` in Rust and `[target.'cfg(...)'.dependencies]` in `Cargo.toml`. The save has a half for each target.
- localStorage keeps text under keys for each site, across reloads. web-sys reaches it from Rust, with a feature for each part of the browser.
- A profile with `opt-level = "z"` and link-time optimization, and then wasm-opt, make the game less than a fifth of its size.
- Any static web host can serve the folder `game/web/dist`.

The finished code for this chapter is in [`steps/15-in-the-browser`](https://github.com/JohannesCleve/plus-out-bevy/tree/main/tutorial/steps/15-in-the-browser). If something behaves differently on your machine, compare your files with those.

For the ideas behind everything you built, read the guide [How Bevy thinks](https://johannescleve.com/guides/how-bevy-thinks/). It explains why Bevy works the way it does, from entities and systems to the world that draws, with a small game of its own.

> ![Pip, wink](images/pip-wink.svg)
>
> **Pip:** That's the whole game, from an empty folder to a page anyone can open! The finished game in the repository has a few more touches, such as a board of its own for each new player. Now it's your game: change a rule, add a tile, and share the link.
