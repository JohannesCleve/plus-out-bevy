# Moving to a new Bevy version

The series follows the newest Bevy release. When a new one comes out, the finished game, every chapter, every step folder and every picture move to it together, so the site never shows a series that's half on one version and half on another. This guide gives the order to do it in, for the owner and for an AI agent alike.

The same steps cover a new Rust version. A new Bevy often needs a newer Rust than the series pins, so the two usually move together.

The examples below move from Bevy 0.20.1 to 0.21.0. Use the real version numbers.

## Rules for the whole move

- Never write Bevy code from memory. Check every name against the new version's sources in `~/.cargo/registry/src/*/bevy-<version>/` and `bevy_*-<version>/`, and against its tagged examples. The same goes for Rust and Cargo.
- Ask the owner before downloading anything: the new crates, a new Rust toolchain, a new wasm-bindgen CLI or a new wasm-opt.
- Work on a branch. The site reads the series from `main` on GitHub every time it builds, so `main` keeps the old version, complete, until the new one is complete too.
- Commit locally as you go: one commit for the game, one for the tools, and one per chapter. Pushing and redeploying need the owner's yes, each time.
- The move is one piece of work. The owner gives one go-ahead for the whole move, instead of one per chapter, and reviews the branch before it's merged.
- Keep the move a move. When the new Bevy could make a chapter simpler or better, write that down as a follow-up and keep the chapter's teaching as it is, unless the old way no longer exists.

## 1. Read what changed

1. Read the release's migration guide. Bevy keeps one page per release at [bevy.org/learn/migration-guides](https://bevy.org/learn/migration-guides/), such as [0.19 to 0.20](https://bevy.org/learn/migration-guides/0-19-to-0-20/). The release post on [bevy.org/news](https://bevy.org/news/) says what's new.
2. Write down every item that touches the series: renamed types and functions, moved modules, changed Cargo features, and changed behaviour. Then search for each old name in the chapters, the game and the tools:

   ```bash
   git grep -n "OldName" -- 'tutorial/*.md' game/src tutorial/tools
   ```

3. Find the Rust version the new Bevy needs. The release post names it, and a build with a toolchain that's too old stops with an error that says which version it requires.

## 2. Start the branch

Tag the last commit on the old version, and branch from it:

```bash
git switch main
git tag bevy-0.20.1
git switch -c bevy-0.21.0
```

The tag keeps the old version's chapters and step folders on GitHub, for readers who started on it. The site makes an edition of each `bevy-*` tag, and keeps the readers who started on that version there. While `main` still names the tag's own version, as it does until the move is merged, the site skips the tag, so this tag is all the site needs.

Then list every place the old version numbers are written, so none is forgotten:

```bash
git grep -n -F "0.20" -- ':!tutorial/steps' ':!tutorial/images' ':!Cargo.lock'
git grep -n -F "1.100.1" -- ':!tutorial/steps' ':!tutorial/images' ':!Cargo.lock'
```

They find:

- the root `Cargo.toml` and `rust-toolchain.toml`;
- every chapter's front matter;
- the `Cargo.toml` and toolchain blocks that chapters 1, 5, 12, 14 and 15 show;
- links pinned to a version, such as `docs.rs/bevy/0.20.1/...` and `github.com/bevyengine/bevy/blob/v0.20.1/...`;
- sentences that name a version, such as "Bevy 0.20 has a widget" in chapter 9;
- outputs that hold a version, such as a path into `bevy_audio-0.20.1` in chapter 12;
- the replays that write a version: `replay_05.py`, `replay_12.py` and `replay_15.py`.

The step folders are left out, because the replays write them. So are the pictures, because their drawing coordinates can contain the same digits.

## 3. Get the new crates and tools (ask first)

1. Raise `bevy` in `[workspace.dependencies]` in the root `Cargo.toml`. If Rust moves too, raise `channel` in `rust-toolchain.toml`.
2. With the owner's yes, download what the new versions need:

   ```bash
   rustup toolchain install
   cargo fetch
   ```

   Inside the repository, `rustup toolchain install` installs the toolchain that `rust-toolchain.toml` names, with its components and targets. `cargo fetch` downloads every crate in the new `Cargo.lock`, for every target, without building anything. The replays run Cargo offline, so they need these crates in Cargo's cache.
3. Check that the wasm-bindgen CLI still matches the wasm-bindgen crate. If their versions differ, wasm-bindgen stops with an error when `build-web.sh` runs it:

   ```bash
   grep -A1 'name = "wasm-bindgen"' Cargo.lock
   .tools/bin/wasm-bindgen --version
   ```

   If they differ, install the CLI with the crate's version into `.tools`, with the owner's yes. This is how the current 0.2.130 was installed:

   ```bash
   cargo install wasm-bindgen-cli --version 0.2.130 --root .tools
   ```

   wasm-opt, in `.tools/npm`, rarely needs a new version. Update it only when `build-web.sh` fails in it.

## 4. Move the finished game

The finished game in `game/` is where the series ends, so it moves first, and it shows what the chapters must become.

1. Fix the game until it builds, with the migration guide and the new sources at hand. `core/` knows nothing about Bevy, so only a new Rust version can touch it.
2. Run the checks from the repository's root:

   ```bash
   cargo fmt --check
   cargo clippy
   cargo test
   ```

3. Play it with `cargo run -p plus_out`, and try everything the series built: taps, undo, the hint, restart, the boards screen, sound, the backdrop, the stars, and a save that's still there after the game restarts.
4. Build it for the browser with `game/build-web.sh wasm-release`, serve `game/web/dist`, and play that too.
5. Commit.

## 5. Move the tools

From chapter 6 on, the replays copy small Bevy plugins of their own into the reader's game for a run, so these move next:

- `tutorial/tools/drive.rs`, the virtual mouse, and `tutorial/tools/shot.rs`, which takes pictures;
- `tutorial/tools/game-shot/shot.rs`, which takes chapter 1's picture of the finished game;
- the version strings in `replay_05.py`, `replay_12.py` and `replay_15.py`, and the wasm-bindgen version that `tutorial/tools/README.md` names.

Chapter 1 has no replay. If Rust moves, change `channel` in `tutorial/steps/01-set-up/rust-toolchain.toml` by hand, run the commands chapter 1 shows, and copy their outputs into the chapter yourself.

Commit.

## 6. Move the chapters, in order

Each replay starts from the previous chapter's step folder, so the chapters move one at a time, from 2 to 15. For each chapter NN:

1. Change the chapter wherever the release touches it: code blocks, the explanations around them, Go deeper boxes, links pinned to a version, and sentences that name one.
2. Make the same changes to the snippets in `tutorial/tools/replay_NN.py`. Every code block in a chapter must equal a string in its replay, letter for letter.
3. Replay the chapter and write its step folder:

   ```bash
   python3 -I tutorial/tools/replay_NN.py "$PWD" "$PWD/target/tutorial-out/NN" --write-step
   ```

4. Write the experiments' patches again, so they move with the step folder. Each patch in `tutorial/experiments/` is the change an experiment asks for, and the site applies it to the step to play the experiment in the page:

   ```bash
   python3 -I tutorial/tools/make_experiments.py "$PWD"
   ```

   The script makes each patch from the step folder as it is now. When it stops because an edit's text isn't in the step folder any more, change that edit in `make_experiments.py` the way the chapter's experiment changed. When an experiment no longer builds with its change, or no longer needs one, take it out of the script's list.
5. Copy the new outputs from `target/tutorial-out/NN/` into the chapter's `text` blocks. Compiler messages and Bevy's log lines often change between versions, even where the code didn't.
6. Look at every picture the replay took. Where one changed, copy it into `tutorial/images/`, and check that its alt text still describes it. Keep the screen unlocked while a replay runs, or its pictures come out black.
7. Check every fact the chapter states about Bevy against the new sources, not only its code. No tool checks a sentence such as "a resource that was just added counts as changed".
8. Set `bevy`, `rust` and `checked` in the front matter.
9. Run the chapter's checks twice, so a picture that changes between runs shows up. They also check that each experiment's patch still applies to the step:

   ```bash
   tutorial/tools/check.sh NN
   ```

10. Commit, such as `docs(tutorial): move chapter 6 to Bevy 0.21`.

When a type or function a chapter teaches is renamed, rename its entry in `tutorial/glossary.yml` too. The site's build fails when a chapter stops writing one of its glossary terms in bold. When the finished game changes shape, update the list of what earlier chapters left for later in [tutorial/README.md](tutorial/README.md).

## 7. Check the whole series

1. Run every chapter's checks:

   ```bash
   tutorial/tools/check.sh
   ```

2. Build each step with each of its experiments' changes, offline and locked. The script names every one that doesn't build:

   ```bash
   python3 -I tutorial/tools/make_experiments.py "$PWD" --build "$PWD/target/experiments"
   ```

3. Check that every chapter names the same versions. Each command prints one line:

   ```bash
   grep -h '^bevy:' tutorial/[0-9]*.md | sort -u
   grep -h '^rust:' tutorial/[0-9]*.md | sort -u
   ```

4. Build the site with this branch checked out. In the site's checkout, `npm run build` reads the chapters straight from this folder, and checks every glossary term and link.

## 8. Tell readers what changed

A reader halfway through the series when it moves has code from the old version, and the next chapter may not fit it. Write a note for them in a `changes` field in `tutorial/series.yml`. It says what changed since the edition before: the date, the new version, what changed in the reader's code chapter by chapter, and a link to the old edition.

Write the note in Markdown, as a block: `changes: |`, then the note's lines, indented. Links and inline code work. Give it a comment, as the other fields have:

```yaml
# What changed since the edition before, in Markdown. The site shows it to
# readers who are still on an older edition.
changes: |
  On 12 March 2027 the series moved from Bevy 0.20.1 to 0.21.0.

  - Chapter 6: what changed in the reader's code, and why.
  - Chapter 12: the same for this chapter.

  The [Bevy 0.20.1 edition](/tutorials/plus-out/editions/bevy-0.20.1) stays on the site for readers who started on it.
```

- The site shows the newest edition's note to readers on an older edition, with a button to move up, and each chapter page links to it.
- Link to the old edition by its address on the site, `/tutorials/plus-out/editions/bevy-0.20.1`. Its chapters and step folders are on GitHub too, at `https://github.com/JohannesCleve/plus-out-bevy/tree/bevy-0.20.1/tutorial`.
- Each edition has its own note: the `series.yml` at a tag holds that edition's note. So replace the note from the move before instead of adding to it. That one stays at its own tag.

## 9. Merge and publish (ask first)

1. The owner reviews the branch and plays the game.
2. Merge the branch into `main`:

   ```bash
   git switch main
   git merge --ff-only bevy-0.21.0
   ```

3. With the owner's yes, push `main` and the old version's tag:

   ```bash
   git push origin main
   git push origin bevy-0.20.1
   ```

   Keep every version tag. If a tag is deleted, the site retires its edition and moves its readers to the newest.

4. With the owner's yes, redeploy the site. Then open the series page and a few chapters on the live site.

## Other repositories

Every other series lives in its own repository, with its own copy of this guide. They move in the same pass, and so do the site's own guides, How Bevy thinks and Rust for Bevy, so the site shows one Bevy and one Rust version everywhere. Their example code is in the site's repository, under `guides/`, and the Guides section of the site's README says how to move them.

Pip's challenges move in the same pass too. Their starter code is in the public repository pips-challenges, one workspace with one Rust and one Bevy version, and their solutions are in the site's repository, under `challenges/`. The Challenges section of the site's README says how to move them, and `npm run check-challenges` checks them all.

## When something goes wrong

- A replay stops because Cargo can't find a crate offline. Cargo's cache is missing it, for example because a disk cleaner emptied `~/.cargo/registry`. With the owner's yes, run `cargo fetch` again.
- A picture comes out all black. The window drew no frames, usually because the screen was locked. Unlock it, and run the check again.
- A check fails on a line of output that changes from run to run. Show only the lines that stay the same, as chapter 15 does for its release build.
- This guide turns out to be wrong or incomplete. Fix this file in the same branch, so the next move starts from a guide that worked.
