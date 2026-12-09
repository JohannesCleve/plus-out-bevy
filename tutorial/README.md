# Plus Out in Bevy, the tutorial

The chapters of the tutorial series, written in Markdown. The site at johannescleve.com reads them straight from this folder.

## What is here

- Each chapter is one file, numbered, such as `01-set-up.md`.
- `steps/` holds the reader's project as it stands at the end of each chapter, in a folder named like the chapter, such as `steps/01-set-up/`. Every step folder is a complete workspace that builds and passes its tests on its own.
- `series.yml` is what the site says about the series as a whole: its title, a one-line summary, its tags, the address of the finished game, and the chapters still to come.
- `glossary.yml` lists every term the series explains, with the chapter that explains it. Terms for chapters not written yet are in it too, so no chapter forgets one.
- `experiments/` holds the change each experiment asks for, so Pocketstar Labs, the new site, can play the experiment in the page. An experiment is a `###` question where Pip asks the reader to change the code. `experiments/07-tap-a-tile/why-does-click_tile-check-for-a-tile.patch` is the change for the heading "Why does click_tile check for a tile?" in chapter 7: a label for the page on the first line, then a `git diff` against the chapter's step folder. Only an experiment whose changed step still builds has one. [tools/make_experiments.py](tools/make_experiments.py) writes them all.
- `images/` holds the pictures. `pip-<mood>.svg` are Pip's eight moods. A picture that belongs to one chapter starts with that chapter's number, such as `01-cell-index.svg`.
- [STYLE.md](STYLE.md) says how a chapter is written: Pip's voice, the shape of a chapter, terms, code and pictures.
- [tools/](tools/README.md) holds the scripts that replay each chapter and check it against real runs.
- [MIGRATION.md](../MIGRATION.md), in the repository's root, says how the series moves to a new Bevy version.

johannescleve.com only reads the numbered chapters, `series.yml`, `glossary.yml` and `images/`. Pocketstar Labs also reads `experiments/`.

## Front matter

Each chapter starts with these fields, which the site needs:

- `title`, `chapter` (its number) and `part`, the group of chapters it belongs to;
- `description`, one line for the table of contents;
- `endsWith`, what the reader has at the end, which the chapter repeats after "You will end with";
- `minutes`, how long the chapter takes a reader;
- `rust` and `bevy`, the versions every output was captured with;
- `checked`, the date the replay last ran;
- `step`, the chapter's step folder, such as `steps/06-draw-the-board`.

To start a chapter, move its `title`, `part` and `description` out of the `coming` list in `series.yml`. The site's build fails when a written chapter is still listed there.

## How to test a chapter

Follow the chapter in an empty folder outside this repository, exactly as a reader would. At the end, compare your files with the chapter's step folder. To check the step folder itself, run this inside it:

```bash
cargo test
```

To replay every chapter and check it against its text, its step folder and its pictures, run this from the repository's root:

```bash
tutorial/tools/check.sh
```

## Left for later chapters

The finished game in `core/` and `game/` is where the series ends. Early chapters build smaller versions of some parts, and a later chapter has to grow each one into the finished shape:

- Chapter 3 leaves out `SplitMix64::pick` and repeated taps on one cell. It explains `match` but keeps it out of the glossary.
- Chapter 4's `Session::tap` returns a `bool` instead of a `TapOutcome`, and `Session` has no `history()`, and no `undos_used()` or `hints_used()`. Chapter 9 adds `can_undo`, the answer to chapter 4's Make it yours.
- Chapter 6's page has no `fit_page` with `UiScale`, and `Game` has no `new(seed)`. Its board 1 comes from `generate_with_tap_count(1, 3, 0)`, so it differs from the finished game's board 1.
- Chapter 7's `Action` derives no `Debug`, `PartialEq` or `Eq`. `Pointer` is private, with no `over()` and `down()`. `out_tile` clears `over` for any tile, where the finished game first checks that it's the same tile. Every tile keeps an `Outline` and only its colour changes, as Bevy's docs suggest, where the finished game inserts and removes the component.
- Chapter 8's panel has no `Tier` readout, no `Note` beside the meter ("+2 SPARE", "HINT USED") and no `MAX_PIPS` that hides the meter of a long board. The status line never says PERFECT CLEAR, which only a Make it yours answer adds. `Pip` derives only `Debug` and `PartialEq`, and `pips` counts the used taps as the allowance minus `remaining()`, because the reader's `Session` has no `history()`. `Area` derives nothing. `paint_status` takes its components with `into_inner()`, where the finished game writes `&mut *line`. The tests build board 1 with `generate_with_tap_count`, not with the game's `testing` helpers.
- Chapter 9's `Game` has no `parked` session. Its `allows` lets a restart through exactly when an undo would work, where the finished game also restarts a won board. It refuses a hint while an off-course answer is shown, where the finished game asks again, and it doesn't check a tap's cell index. There's no question dialog before a restart and no TRY AGAIN button (only a Make it yours answer adds one), and Enter does nothing. `buttons.rs` works out a pill's colours in a separate `colours` function, and `Look` derives only `Clone` and `Copy`. The hint ring is despawned and spawned anew after every change, and the keys live in `keys.rs`, where the finished game reads them in `controls.rs`.
- Chapter 10's `ProgressBook` keeps only the best `Stars` of each board, where the finished game keeps a `BoardRecord` with the puzzle itself. It has no `BoardSlot`, and its `record` returns nothing. Every tier after the tenth climbs like the tenth, with no `LEGEND_PATTERN` and no `repeat_taps_for_board`, so `generate_with_tap_count` takes no `repeats`. With no parked session, `apply` works out `Dealt` by comparing the board's number before and after the change. A locked tier only greys out NEXT BOARD, where the finished game puts a BOARDS control in its place. `BoardCell` is private, and the keys of chapter 9 run only in `Screen::Playing`.
- Chapter 11's `Tapped` carries only the tapped tile's index, where the finished game's carries the rules' `TapOutcome`, which `Session::tap` doesn't return yet. So `on_tapped` reads `Game` to find out whether the tap won and which cells it cleared. The flash's 0.7 is written into `fade_flashes`, where the finished game names it `FLASH_ALPHA`.
- Chapter 12's cues have no `Star` and no `Perfect`, so `CUES` has ten entries. `cue_for` takes the board's `Status` and a count of cleared cells, where the finished game reads a `TapOutcome`, and `on_tapped` counts the cleared cells itself, so `play` doesn't clamp `Zero` to five. `Cue` and `Play` are private, because nothing outside `sound.rs` uses them yet.
- Chapter 13's `reactions` takes the board's `Status`, where the finished game reads a `TapOutcome`, so `on_tapped` reads `Game` to find out whether the tap won. Its tests have no world test for a winning tap's wave, and its tap test doesn't cross the hour where the shader's clock wraps. The shader's comments differ from the finished game's.
- Chapter 14's card has no NEW BEST capsule and no line that says how many more stars open the next tier, the boards screen shows no stars in its cells, and the stars light without the `Star` and `Perfect` cues. The captions are fixed words, where the finished game writes PAR 3 or HINT USED. The rules derive serde with no checks, so a save whose board doesn't match its taps would load, where the finished core checks every part, and `Game::resume` checks only that the board on the table is cleared or the next one to clear. Everyone plays seed 0, where the finished game gives each new player a seed of their own, and there's no parked session to save.
- Chapter 15's `storage` has no `fresh_seed`, because everyone still plays seed 0, so the game needs no `js-sys`. Its two halves sit in `storage/native.rs` and `storage/web.rs` beside `storage.rs`, where the finished game has `storage/mod.rs`. `build-web.sh` finds wasm-bindgen and wasm-opt on the `PATH`, leaves out the TypeScript files and prints no list of files at the end. `index.html` imports the glue with a plain `import` and has no Loading line, which only a Make it yours answer adds.

When a chapter leaves something out, add it to this list. When a chapter catches up, remove it.
