# Tools that check the tutorial

These scripts make sure every command, output, step folder and picture in a chapter comes from a real run. They need Python 3 and the Rust toolchain that `rust-toolchain.toml` pins, and nothing else. Run them from the repository's root.

## Check chapters

```bash
tutorial/tools/check.sh
```

`check.sh` checks every chapter. Give it chapter numbers, such as `tutorial/tools/check.sh 06`, to check only those. For each chapter it:

1. checks the prose with `check_prose.py`;
2. redraws the chapter's diagrams and compares them with `tutorial/images/`;
3. checks that each of the chapter's patches in `tutorial/experiments/` is named after one of its headings and still applies to its step folder, with `git apply --check`;
4. replays the chapter, and fails when the reader's files differ from the step folder;
5. checks the chapter's code blocks and outputs with `check_chapter.py`;
6. compares the replay's pictures with `tutorial/images/`. A difference is only reported, because a screen with another scale factor draws other pixels. A picture that comes out all black means the game's window drew no frames at that moment, for example while it was hidden. Run the check again.

Chapter 1 has no replay. For it, `check.sh` runs the step folder's tests.

Replays 05 and up run the game for a few seconds at a time, so windows open and close on the screen. Everything runs with Cargo offline, so the crates must already be in Cargo's cache. A build of the repo's own game puts them there. Outputs go to `target/tutorial-out/NN/`. Bevy's build for the replays is kept in `target/tutorial-replay/`, about 7 GB, so Bevy compiles only once. Each replay copies the previous step folder with new timestamps, so Cargo always rebuilds the reader's own crates, and never runs another chapter's build of them by mistake. Delete it to time a reader's first build, which takes about 5 minutes.

## What each file does

- `replay_NN.py REPO OUT [--write-step]` replays chapter NN. It copies the previous chapter's step folder to `OUT/plus_out`, applies every snippet of the chapter in order, and runs every command the chapter runs. Each command's output goes to `OUT/NN-name.txt`. Most replays also keep the source files of each stage in `OUT/snapshots/`. With `--write-step` it writes the finished project to the chapter's step folder. Without it, it prints whether each file matches the step folder.
- `check_chapter.py CHAPTER REPLAY OUT STEP [--allow FIRST_LINE ...]` checks that every `rust`, `toml`, `wgsl`, `html` and `sh` block of a chapter appears in one of the replay's strings, the step folder or a snapshot, that every line of a `text` block appears in an output, and that every `json` block holds the same data as one line of an output, however it's laid out. It treats timings, thread numbers and log times as equal. `--allow` skips blocks no replay can produce, such as a folder tree, by their first line. `check.sh` lists each chapter's allowed blocks.
- `check_prose.py CHAPTER ...` finds em and en dashes, American spellings and -ise forms in the prose, outside code and links.
- `make_experiments.py REPO [--build OUT]` writes the patches in `tutorial/experiments/`. Its list names each experiment whose change still builds, with the label the page shows and the edits the experiment asks for. It makes the edits in a copy of the step folder, writes `git diff` with the label above it, and deletes the patches of experiments no longer in the list. With `--build OUT`, it also builds each changed copy in `OUT`, offline and locked, in the replays' build folder.
- `make_diagrams_NN.py OUT_DIR` draws chapter NN's diagrams as SVG. The palette and fonts are in [STYLE.md](../STYLE.md).
- `shot.rs` is a small Bevy plugin for pictures. A replay's `shoot()` copies it into the reader's game for one run. It makes the window 560 by 560 points, saves a screenshot after 8 seconds to the path in `SHOT_PATH`, and quits. It turns off the window's hit test, so the mouse pointer can't leave a hover effect in the picture.
- `drive.rs` is a virtual mouse for the replays from chapter 7 on. A replay's `play()` copies it into the reader's game for one run. It makes the window 560 by 560 points, or the size in `WINDOW`, such as `560x680` for the taller page of chapter 8, `560x760` for the row of buttons in chapter 9 `560x820` for the top bar of chapter 10, or `960x820` to show chapter 13's backdrop beside the page, and follows the script in `DRIVE`: each move, press and release goes through Bevy's real picking, one step per frame. A `key KeyU` step presses and releases a key in one frame. `drive.rs` knows only the keys the chapters use, such as `KeyB`, `KeyM` and `Escape`, and stops at any other. A `shot NAME` step saves a picture to `SHOT_DIR/NAME.png`. With `FRAME`, such as `0.0166667`, every frame moves the game's clock on by exactly that many seconds, however long the frame really took. Steps then fall on the same frames in every run, so a picture of something moving, as in chapter 11, shows the same moment each time. The real mouse can't reach the window.
- `game-shot/run.sh OUT.png` takes chapter 1's picture of the finished game. It patches `game-shot/shot.rs` into `game/src/main.rs` for one release run at 800 by 807 points, then puts `main.rs` back as it was. It stops when a real save folder exists, so it never touches someone's progress. Every new player gets a seed of their own, so each run shows another board 1.
- `pip/mood-sheet.html` holds Pip in all eight moods. `pip/split_moods.py SHEET OUT_DIR` cuts it into the `pip-<mood>.svg` files in `tutorial/images/`.

## Write the replay for a new chapter

Copy the newest replay and keep its helpers:

- `edit(path, anchor, new)` puts new code after an anchor that occurs exactly once, or before it with `before=True`. `replace(path, old, new)` swaps text that occurs exactly once. Both stop the replay when the text isn't there, so a snippet that no longer fits fails loudly.
- `run(name, *command)` runs a command in the work folder and saves its output.
- `play(name, seconds)` runs the game for a few seconds and saves its log. `shoot(name)` saves a picture of the window to `OUT/name.png`.
- From chapter 7 on, `play(name, script)` drives the virtual mouse from `drive.rs` instead, and a `shot` step in the script takes each picture.
- `formatted()` asserts that `cargo fmt --check` passes, and `snapshot(name)` saves the sources of a stage.
- Chapter 15 builds the game for the browser. Its replay needs wasm-bindgen 0.2.130 and wasm-opt, on the `PATH` or in the repository's `.tools/bin` and `.tools/npm/node_modules/.bin`, and the Rust target `wasm32-unknown-unknown`. It never opens a browser: `serve(name)` starts Python's web server for a moment and fetches the page, the game and an asset from it. Its `wasm-release` build and wasm-opt take about ten minutes together.
- From chapter 14 on, the game saves itself into the preferences folder, which on macOS is `$HOME/Library/Preferences`. `play()` sets `HOME` to `OUT/home` for every run, so a replay never reads or writes the real save. `fresh_start()` empties that folder, and `show_save(name)` saves the save file's text as an output, as `cat` prints it.

Then write the chapter's steps as edits, in the chapter's order:

1. Keep each snippet as a string in the replay, written exactly as the chapter shows it, so `check_chapter.py` finds it.
2. Run what the chapter runs, right where the chapter runs it. Use the saved outputs in the chapter.
3. Replay each break-it-on-purpose experiment and each Make it yours answer too, and put the files back afterwards.
4. Name every picture `NN-name`, so `check.sh` compares it with `tutorial/images/`. Copy a new picture into `tutorial/images/` by hand.
5. Add the chapter's allowed blocks to `allowed()` in `check.sh`, if it has any.
6. Add each experiment whose changed step still builds to the list in `make_experiments.py`. Leave out experiments about a compile error, and ones that need no change.

Run the replay with `--write-step` once the chapter is done, then `make_experiments.py`, and then `check.sh NN`. Run it twice to be sure the pictures don't change between runs.
