"""Writes the change each experiment makes to its chapter's step, as a patch the
site applies to play the experiment in the page.

An experiment is a `###` question where Pip asks the reader to change something.
Only an experiment whose changed step still builds gets a patch. One about a
compile error shows the error in the chapter, and one that needs no change plays
as the step itself.

Each patch goes to tutorial/experiments/<chapter>/<heading id>.patch: a label on
the first line, which the page shows on the experiment's bar, then a `git diff`
against the chapter's step folder, with paths relative to it. The change is made
in a copy, so the step folders stay as they are. Patches of experiments no
longer listed here are deleted.

With --build OUT, each changed copy goes to OUT/<chapter>/<heading id>/plus_out,
and Cargo builds it there for this computer, offline and locked as the site's
build is. The build folder is the one the replays share.

Usage: python3 -I make_experiments.py REPO [--build OUT]
"""
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass

REPO = pathlib.Path(sys.argv[1]).resolve()
OUT = pathlib.Path(sys.argv[sys.argv.index("--build") + 1]).resolve() if "--build" in sys.argv else None
TUTORIAL = REPO / "tutorial"
EXPERIMENTS = TUTORIAL / "experiments"
# The user's own Git settings, such as diff.noprefix, mustn't change the patches.
GIT_ENV = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")


@dataclass
class Experiment:
    chapter: str
    heading: str
    label: str
    # Each edit is a file in the step, the text to replace, which must occur
    # exactly once, and the new text.
    edits: list


LIST = [
    Experiment("06-draw-the-board", "why-does-the-page-spawn-in-prestartup", "Step 6 with the page spawned in Startup", [
        ("game/src/page.rs", "app.add_systems(PreStartup, spawn_page);", "app.add_systems(Startup, spawn_page);"),
    ]),
    Experiment("06-draw-the-board", "what-if-bevy-cant-find-the-font", "Step 6 with the wrong file name for the font", [
        ("game/src/board.rs", '"fonts/Fredoka-Variable.ttf"', '"fonts/Fredoka.ttf"'),
    ]),
    Experiment("07-tap-a-tile", "why-does-click_tile-check-for-a-tile", "Step 7 with a log line for every click", [
        ("game/src/input.rs", "mut commands: Commands) {\n    if click.button",
         'mut commands: Commands) {\n    info!("click on {}", click.event_target());\n    if click.button'),
    ]),
    Experiment("07-tap-a-tile", "what-if-the-press-and-the-release-land-on-different-things",
               "Step 7 without Pickable::IGNORE on the digits", [
        ("game/src/board.rs", "                TextColor(theme::NAVY),\n                Pickable::IGNORE,\n",
         "                TextColor(theme::NAVY),\n"),
    ]),
    Experiment("08-show-the-state", "what-if-the-resource-is-missing", "Step 8 without theme::plugin", [
        ("game/src/main.rs", ".add_plugins((theme::plugin, page::plugin, game::plugin, board::plugin))",
         ".add_plugins((page::plugin, game::plugin, board::plugin))"),
    ]),
    Experiment("08-show-the-state", "which-row-comes-first", "Step 8 with Status above Board", [
        ("game/src/page.rs", "    Stats,\n    Board,\n    Status,\n", "    Stats,\n    Status,\n    Board,\n"),
    ]),
    Experiment("10-the-boards-screen", "what-does-init_state-do", "Step 10 without init_state", [
        ("game/src/screens.rs", "    app.init_state::<Screen>()\n        .add_observer(go_to)",
         "    app\n        .add_observer(go_to)"),
    ]),
    Experiment("10-the-boards-screen", "why-set_if_different", "Step 10 with set, and tiers of three boards", [
        ("game/src/screens.rs", "mut next: ResMut<NextState<Screen>>) {\n    next.set_if_different(Screen::Playing);",
         "mut next: ResMut<NextState<Screen>>) {\n    next.set(Screen::Playing);"),
        ("core/src/tier.rs", "pub const BOARDS_PER_TIER: u32 = 15;", "pub const BOARDS_PER_TIER: u32 = 3;"),
    ]),
    Experiment("11-animation", "what-does-the-delay-do", "Step 11 without the if in fade", [
        ("game/src/animation.rs", "-> f32 {\n    if t < 0.0 {\n        return 0.0;\n    }\n", "-> f32 {\n"),
    ]),
    Experiment("12-sound", "why-start-from-silence", "Step 12 without the swell", [
        ("game/src/sound.rs", "(t / ATTACK).min(1.0) * ", ""),
    ]),
    # Not "what-if-bevy-cant-read-wav" yet. Without an audio format, Bevy's
    # AudioPlugin adds no Assets<AudioSource>, so the game stops as its window
    # opens, where chapter 12 says it stops at the first sound.
    Experiment("13-the-backdrop-shader", "what-if-the-shader-has-a-mistake", "Step 13 with smothstep in the shader", [
        ("game/assets/shaders/backdrop.wesl", "smoothstep(0.0, 1.0, uv.y)", "smothstep(0.0, 1.0, uv.y)"),
    ]),
]


def heading_ids(chapter):
    """The id the site gives each `###` heading: lower case, a `-` for each
    space, and only letters, digits, `-` and `_` kept."""
    ids = set()
    for line in (TUTORIAL / f"{chapter}.md").read_text().splitlines():
        if line.startswith("### "):
            text = line[4:].strip().lower().replace(" ", "-")
            ids.add("".join(c for c in text if c.isalnum() or c in "-_"))
    return ids


def git(folder, *args):
    return subprocess.run(["git", *args], cwd=folder, env=GIT_ENV, capture_output=True, text=True,
                          check=True).stdout


def copy_step(chapter, to):
    # shutil.copy gives every file a new timestamp, so Cargo never takes a
    # build of another copy of the same crate for this one.
    shutil.copytree(TUTORIAL / "steps" / chapter, to, ignore=shutil.ignore_patterns("target"),
                    copy_function=shutil.copy)


def make_patch(experiment):
    assert experiment.heading in heading_ids(experiment.chapter), \
        f"chapter {experiment.chapter} has no heading with the id {experiment.heading}"
    with tempfile.TemporaryDirectory() as temp:
        work = pathlib.Path(temp) / "step"
        copy_step(experiment.chapter, work)
        git(work, "init", "-q")
        git(work, "add", "-A")
        for path, old, new in experiment.edits:
            file = work / path
            text = file.read_text()
            assert text.count(old) == 1, f"{experiment.heading}: not exactly once in {path}: {old!r}"
            file.write_text(text.replace(old, new))
        # A change to a Cargo.toml can change Cargo.lock too. The reader's next
        # build rewrites it quietly, but the site builds with --locked, so the
        # patch carries the change. Like that build, this one changes no more
        # in the lock file than it must.
        subprocess.run(["cargo", "metadata", "--offline", "--format-version", "1"], cwd=work, check=True,
                       capture_output=True)
        diff = git(work, "diff", "--no-color", "--no-ext-diff", "--src-prefix=a/", "--dst-prefix=b/")
    return f"{experiment.label}\n\n{diff}"


def build(experiment, patch):
    work = OUT / experiment.chapter / experiment.heading / "plus_out"
    shutil.rmtree(work.parent, ignore_errors=True)
    work.parent.mkdir(parents=True)
    copy_step(experiment.chapter, work)
    (work.parent / "change.patch").write_text(patch)
    # The ceiling keeps Git from treating the copy as part of a repository around it.
    subprocess.run(["git", "apply", str(work.parent / "change.patch")], cwd=work, check=True,
                   env=dict(GIT_ENV, GIT_CEILING_DIRECTORIES=str(work.parent)))
    target = REPO / "target/tutorial-replay"
    target.mkdir(parents=True, exist_ok=True)
    os.symlink(target, work / "target")
    done = subprocess.run(["cargo", "build", "--locked"], cwd=work, capture_output=True, text=True,
                          env=dict(os.environ, CARGO_NET_OFFLINE="true"))
    (work.parent / "build.txt").write_text(done.stdout + done.stderr)
    return done.returncode == 0


written = set()
failed = []
for experiment in LIST:
    patch = make_patch(experiment)
    path = EXPERIMENTS / experiment.chapter / f"{experiment.heading}.patch"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(patch)
    written.add(path)
    line = f"{path.relative_to(REPO)}"
    if OUT:
        ok = build(experiment, patch)
        line += " builds" if ok else " FAILS to build"
        if not ok:
            failed.append(experiment.heading)
    print(line)

for path in EXPERIMENTS.glob("*/*.patch"):
    if path not in written:
        path.unlink()
        print(f"deleted {path.relative_to(REPO)}")
for folder in EXPERIMENTS.glob("*/"):
    if not any(folder.iterdir()):
        folder.rmdir()

if failed:
    sys.exit(f"these don't build: {', '.join(failed)}")
