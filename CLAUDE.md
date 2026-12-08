# Plus Out in Bevy

Plus Out is a puzzle game, ported here to Bevy. This repository holds the game and a tutorial series that teaches Rust and Bevy by building it.

- `core/` is the rules crate, `plus_out_core`. It knows nothing about Bevy.
- `game/` is the Bevy game, `plus_out`. Run it with `cargo run -p plus_out`. `game/build-web.sh` builds the browser version.
- `tutorial/` is the series: one Markdown chapter per file, the reader's project after each chapter in `tutorial/steps/`, and the tools that check it all. The site johannescleve.com reads the chapters from this folder.
- `prototype/` is ignored scratch work and never part of the game.

The site's own repository, johannescleve-com, also holds Pip's challenges, three a week, with their starter code in the public repo pips-challenges. Its CLAUDE.md and the Challenges section of its README say how to write one.

## Writing the tutorial

Read these before you write or change a chapter:

- [tutorial/STYLE.md](tutorial/STYLE.md) covers Pip's voice, the shape of a chapter, terms, code, pictures and the steps to write one.
- [tutorial/tools/README.md](tutorial/tools/README.md) covers the replays and checks. `tutorial/tools/check.sh` must pass before a chapter is done.
- [tutorial/README.md](tutorial/README.md) covers the files, the front matter, and what earlier chapters left for later.

Then read the newest chapter in full. Its voice is the one to match.

## Moving to a new Bevy version

The series always follows the newest Bevy release. When a new one comes out, follow [MIGRATION.md](MIGRATION.md). It moves the game, every chapter, every step folder and every picture to the new version together, on a branch.

## Rules

- Never write Bevy code from memory. Bevy changes its API every few months. Check every name against the version in use, in the tagged examples and crate sources under `~/.cargo/registry/src/*/bevy-<version>/` and `bevy_*-<version>/`. The same goes for Rust, Cargo and Astro.
- Write one tutorial chapter per go-ahead. The owner reads and tests each chapter before the next one is written. A move to a new Bevy version is the one exception: it takes one go-ahead for the whole series.
- Commit locally when the work is done. A push needs the owner's yes every time, and so does a redeploy of the site.
- Ask before downloading anything. The replays run Cargo offline.
- Commits use Conventional Commits, such as `docs(tutorial): add chapter 6, where the reader draws the board with Bevy's UI`, with a body that says why. The author is the GitHub noreply address the existing commits use.
- Keep personal details out of every file: no email addresses and no home folder paths. Outputs in chapters show the work folder as `/path/to/plus_out`.
