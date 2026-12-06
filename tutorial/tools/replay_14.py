"""Replays tutorial chapter 14 from chapter 13's step folder, in the chapter's order.

Every snippet the chapter shows is applied here as an edit, every command the
chapter runs is run here, and its output is saved to OUT/NN-name.txt, with the
work folder's path written as /path/to/plus_out and the home folder as ~.
Each stage's source files are kept in OUT/snapshots/, for the chapter check.

Every run of the game moves and clicks a virtual mouse and presses keys, with
drive.rs from this folder copied into the game for that run. The window is
960 by 820 points, as in chapter 13. Pictures are 1920 by 1640 pixels.
Every frame moves the game's clock on by exactly 1/60 of a second (FRAME in
drive.rs), as in chapter 11, so every picture comes out the same in each run.
The game plays its sounds through the speakers while it runs.

From this chapter on the game saves itself into the preferences folder, which
on macOS is $HOME/Library/Preferences. Every run of the game gets HOME set to
OUT/home, so the replay never reads or writes the real one, and the replay
decides which save each run starts from.

Cargo works offline and uses the step folder's Cargo.lock, so nothing is
downloaded. The build folder target/tutorial-replay is shared with the other
replays, so Bevy compiles once.

With --write-step, the reader's finished project is copied to
steps/14-stars-and-saving. Without it, the reader's files must equal
that folder's.

Usage: python3 -I replay_14.py REPO OUT [--write-step]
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
STEP = REPO / "tutorial/steps/14-stars-and-saving"
TARGET = REPO / "target/tutorial-replay"
DRIVE_RS = pathlib.Path(__file__).resolve().parent / "drive.rs"
shutil.rmtree(OUT, ignore_errors=True)
# shutil.copy gives every file a new timestamp. The build folder is shared, so a
# file that kept its old one could look older than another chapter's build of
# the same crate, and Cargo would run that build instead of this chapter's code.
shutil.copytree(REPO / "tutorial/steps/13-the-backdrop-shader", WORK, ignore=shutil.ignore_patterns("target"),
                copy_function=shutil.copy)
TARGET.mkdir(exist_ok=True)
os.symlink(TARGET, WORK / "target")
subprocess.run(["git", "init", "-q"], cwd=WORK, check=True)
SRC = WORK / "game/src"
CORE = WORK / "core/src"
MAIN, GAME, SOUND = (SRC / f"{name}.rs" for name in ["main", "game", "sound"])
STARS, SAVE, STORAGE = (SRC / f"{name}.rs" for name in ["stars", "save", "storage"])
SHADER = WORK / "game/assets/shaders/backdrop.wesl"
# The preferences folder of every run of the game, and the save in it.
HOME = OUT.resolve() / "home"
SAVE_FILE = HOME / "Library/Preferences/plus_out/save.json"
ENV = dict(os.environ, CARGO_NET_OFFLINE="true")
# Cargo and rustup find their folders through HOME, unless these say where.
CARGO_HOME = os.environ.get("CARGO_HOME", str(pathlib.Path.home() / ".cargo"))
RUSTUP_HOME = os.environ.get("RUSTUP_HOME", str(pathlib.Path.home() / ".rustup"))
runs = 0


def save(name, text):
    global runs
    runs += 1
    text = re.sub(r"\x1b\[[0-9;]*m", "", text)  # Bevy colours its log lines
    # The game's own home folder, OUT/home, reads as the reader's ~.
    text = text.replace(str(WORK), "/path/to/plus_out").replace(str(HOME), "~")
    text = text.replace(str(pathlib.Path.home()), "~")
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
    for path in SRC.glob("*.rs"):
        shutil.copy(path, folder / path.name)
    for path in CORE.glob("*.rs"):
        shutil.copy(path, folder / f"core-{path.name}")
    if SHADER.exists():
        shutil.copy(SHADER, folder / SHADER.name)


def formatted():
    """Every snippet is written the way `cargo fmt` would write it."""
    done = subprocess.run(["cargo", "fmt", "--check"], cwd=WORK, capture_output=True, text=True, env=ENV)
    assert done.returncode == 0, done.stdout


def play(name, script):
    """Runs the game with `cargo run`, as the reader does, with the virtual mouse
    and keyboard following `script` (see drive.rs). Saves what the game printed.
    A `shot NAME` step saves OUT/NAME.png."""
    kept = MAIN.read_text()
    shutil.copy(DRIVE_RS, SRC / "drive.rs")
    MAIN.write_text(kept.replace("use bevy::prelude::*;\n", "use bevy::prelude::*;\n\nmod drive;\n", 1)
                    .replace("        .add_systems(Startup, spawn_camera)\n",
                             "        .add_plugins(drive::plugin)\n        .add_systems(Startup, spawn_camera)\n"))
    try:
        assert subprocess.run(["cargo", "build", "-q"], cwd=WORK, env=ENV).returncode == 0
        env = dict(ENV, DRIVE=script, SHOT_DIR=str(OUT.resolve()), WINDOW="960x820", FRAME="0.0166667",
                   HOME=str(HOME), CARGO_HOME=CARGO_HOME, RUSTUP_HOME=RUSTUP_HOME)
        done = subprocess.run(["cargo", "run"], cwd=WORK, env=env, capture_output=True, text=True, timeout=120)
        save(name, done.stdout + done.stderr + f"\n[replay: exit {done.returncode}]\n")
    finally:
        MAIN.write_text(kept)
        (SRC / "drive.rs").unlink()




def fresh_start():
    """The next run of the game finds no save, as for a new player."""
    shutil.rmtree(HOME, ignore_errors=True)


def show_save(name):
    """Saves the text of the save file as an output, as `cat` prints it."""
    save(name, SAVE_FILE.read_text() + "\n")


# Where tile 0's middle is in the 960 by 820 window.
LEFT, TOP = 312, 284
OFF = "920 800"
# Board 1 is the same board as in chapter 7, and its solution taps these.
BOARD_1 = [4, 9, 19]
# Board 2's shortest solution taps 13, 17 and 22.
BOARD_2_FIRST = 13
# The SOUND button at the right of the top bar.
SWITCH = "632 68"


def at(index):
    """The middle of a tile, as `x y`."""
    row, column = divmod(index, 5)
    return f"{LEFT + 84 * column} {TOP + 84 * row}"


def taps(indices, start=2.5):
    """Script steps that tap each tile, 0.9 seconds apart. The pointer leaves
    the board after each tap. A tap counts when the button comes up, 0.2
    seconds after its start."""
    steps = [f"2 move {OFF}"]
    for index in indices:
        steps += [f"{start:.2f} move {at(index)}", f"{start + 0.1:.2f} press", f"{start + 0.2:.2f} release",
                  f"{start + 0.22:.2f} move {OFF}"]
        start += 0.9
    return steps


def add_test(path, after, test):
    """Puts `test` into the tests module, after the line `after` ends."""
    edit(path, after, "\n" + test)


IDLE = f"2 move {OFF}, 2.5 shot {{}}, 3 quit"
# Board 1 cleared in three taps. The winning tap counts at 4.5 seconds.
CLEAR_1 = taps(BOARD_1)

# The packages `serde_json` brings, as an online `cargo build` writes them into
# Cargo.lock. Offline, Cargo can only choose crate versions it has cached, so
# it would also move three crates for other systems back to older versions.
LOCK_PACKAGES = {
    "itoa": """name = "itoa"
version = "1.0.19"
source = "registry+https://github.com/rust-lang/crates.io-index"
checksum = "3bd1574e617a9a6c1f8f8181bd7e841e1f20e4277607ef28945765188d6284d4"
""",
    "serde_json": """name = "serde_json"
version = "1.0.154"
source = "registry+https://github.com/rust-lang/crates.io-index"
checksum = "e7e9cc8b1b85264074fbcc02a88680c4096b1e47df8f739dceb03bf482f04bd6"
dependencies = [
 "itoa",
 "memchr",
 "serde",
 "serde_core",
 "zmij",
]
""",
    "zmij": """name = "zmij"
version = "1.0.23"
source = "registry+https://github.com/rust-lang/crates.io-index"
checksum = "29666d0abbfad1e3dc4dcf6144730dd3a3ab225bbbdac83319345b1b44ccfc1b"
""",
}
LOCK_GAME_OLD = """name = "plus_out"
version = "0.1.0"
dependencies = [
 "bevy",
 "plus_out_core",
]
"""
LOCK_GAME_NEW = """name = "plus_out"
version = "0.1.0"
dependencies = [
 "bevy",
 "plus_out_core",
 "serde",
 "serde_json",
]
"""


def lock_serde_json():
    """Writes the new packages into Cargo.lock, each before the first package
    whose name sorts after it, or at the end, as Cargo orders them."""
    path = WORK / "Cargo.lock"
    head, *blocks = path.read_text().split("\n[[package]]\n")
    for name, block in LOCK_PACKAGES.items():
        names = [re.match(r'name = "([^"]+)"', b).group(1) for b in blocks]
        place = next((i for i, other in enumerate(names) if other > name), len(blocks))
        blocks.insert(place, block)
    path.write_text("\n[[package]]\n".join([head] + blocks))
    replace(path, LOCK_GAME_OLD, LOCK_GAME_NEW)


# A card for the stars.
STARS_B = """//! Stars. A card over the board shows the three stars a win earned, and
//! the top bar counts every star in the book.
//!
//! A winning tap lights the card's stars one at a time. A win that is put
//! in place without a tap, such as one loaded from a save, shows them all
//! at once.

use bevy::prelude::*;
use plus_out_core::Stars;

use crate::game::Game;
use crate::page::{self, Area, Page};
use crate::theme::{self, Fonts};

/// The size of a star on the card.
const CARD_STAR: f32 = 40.0;
/// The width of each star's column on the card, so the three stand evenly
/// apart whatever their captions say.
const CARD_COLUMN: f32 = 110.0;

/// The words under the three stars, in order.
const CAPTIONS: [&str; 3] = ["CLEARED", "NO UNDO", "PAR"];

/// The card over the board.
#[derive(Component)]
struct Card;

/// One of the card's stars. `place` counts from 1: the clear itself, no
/// undo, and par.
#[derive(Component)]
struct Star {
    place: usize,
}

/// The word under the star at `place`.
#[derive(Component)]
struct Caption {
    place: usize,
}

/// Whether `stars` holds the star at `place`.
fn earned(place: usize, stars: Stars) -> bool {
    match place {
        1 => true,
        2 => stars.no_undo,
        _ => stars.par,
    }
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, spawn_stars)
        .add_systems(Update, paint_card.run_if(resource_changed::<Game>));
}

fn spawn_stars(
    mut commands: Commands,
    page: Single<Entity, With<Page>>,
    assets: Res<AssetServer>,
    fonts: Res<Fonts>,
) {
    // A picture, because the font has no star. White, so a colour on the
    // node tints it.
    let star = assets.load("images/star.png");
    // In the board's row, so it lies over the board without moving any row.
    commands.spawn((
        Card,
        Node {
            display: Display::Grid,
            grid_template_columns: RepeatedGridTrack::px(3, CARD_COLUMN),
            align_self: AlignSelf::Center,
            padding: UiRect::all(px(24)),
            border: UiRect::all(px(2)),
            border_radius: BorderRadius::all(px(24)),
            ..page::area(Area::Board)
        },
        BackgroundColor(theme::NAVY_RAISED),
        BorderColor::all(theme::NAVY_LINE),
        // Above the tiles, whichever of the two was spawned first.
        ZIndex(1),
        Visibility::Hidden,
        ChildOf(*page),
        children![
            star_and_caption(1, &star, &fonts),
            star_and_caption(2, &star, &fonts),
            star_and_caption(3, &star, &fonts),
        ],
    ));
}

/// One column of the card: a star over its caption.
fn star_and_caption(place: usize, star: &Handle<Image>, fonts: &Fonts) -> impl Bundle {
    (
        Node {
            flex_direction: FlexDirection::Column,
            align_items: AlignItems::Center,
            row_gap: px(8),
            ..default()
        },
        children![
            (
                Star { place },
                ImageNode::new(star.clone()).with_color(theme::NAVY_LINE),
                Node {
                    width: px(CARD_STAR),
                    height: px(CARD_STAR),
                    ..default()
                },
            ),
            (
                Caption { place },
                theme::label(CAPTIONS[place - 1], theme::SMALL, theme::CREAM, fonts)
            ),
        ],
    )
}

/// Shows the card while the board is won. An earned star is lime. A missed
/// one keeps the colour of a line, and its caption turns dim.
fn paint_card(
    game: Res<Game>,
    mut card: Single<&mut Visibility, With<Card>>,
    mut stars: Query<(&Star, &mut ImageNode)>,
    mut captions: Query<(&Caption, &mut TextColor)>,
) {
    let Some(won) = game.session().stars() else {
        card.set_if_neq(Visibility::Hidden);
        return;
    };
    card.set_if_neq(Visibility::Inherited);
    for (star, mut image) in &mut stars {
        image.color = if earned(star.place, won) {
            theme::LIME
        } else {
            theme::NAVY_LINE
        };
    }
    for (caption, mut ink) in &mut captions {
        ink.0 = if earned(caption.place, won) {
            theme::CREAM
        } else {
            theme::DIM
        };
    }
}
"""
MOD_STARS = "mod stars;\n"
PLUGIN_STARS = "        .add_plugins(stars::plugin)\n"
HINT_FIRST = f"2 move {OFF}, 2.3 key KeyH, " + ", ".join(taps(BOARD_1)[1:])

# One star at a time.
USES_B = """use bevy::prelude::*;
use plus_out_core::Stars;

use crate::game::Game;
"""
USES_C = """use bevy::prelude::*;
use plus_out_core::{Stars, Status};

use crate::animation::Grow;
use crate::game::{Game, Tapped};
"""
TIMINGS = """// How long the reveal waits, in seconds. The first star waits for the
// board's ripple and the win's chime. A missed star doesn't light, so the
// next one comes sooner.
const FIRST_STAR: f32 = 0.7;
const AFTER_EARNED: f32 = 0.38;
const AFTER_MISSED: f32 = 0.15;

"""
REVEAL = """
/// On the card while its stars light one at a time.
#[derive(Component)]
struct Reveal {
    /// Runs down to the next star's turn.
    timer: Timer,
    /// How many stars have had their turn, from 0 to 3.
    shown: usize,
}
"""
PLUGIN_B = """pub fn plugin(app: &mut App) {
    app.add_systems(Startup, spawn_stars)
        .add_systems(Update, paint_card.run_if(resource_changed::<Game>));
}
"""
PLUGIN_C = """pub fn plugin(app: &mut App) {
    app.add_systems(Startup, spawn_stars)
        .add_systems(Update, (step_reveal, paint_card).chain())
        .add_observer(on_tapped);
}
"""
ON_TAPPED_STEP = """
/// A winning tap starts the reveal. `apply` changes `Game` before it
/// triggers `Tapped`, so the win is already there.
fn on_tapped(
    _tapped: On<Tapped>,
    game: Res<Game>,
    card: Single<Entity, With<Card>>,
    mut commands: Commands,
) {
    if game.session().status() == Status::Won {
        commands.entity(*card).insert(Reveal {
            timer: Timer::from_seconds(FIRST_STAR, TimerMode::Once),
            shown: 0,
        });
    }
}

/// Gives the next star its turn when the timer runs out. An earned star
/// grows in as it lights. The reveal ends after the third star, or when a
/// new board ends the win halfway through.
fn step_reveal(
    time: Res<Time>,
    game: Res<Game>,
    mut cards: Query<(Entity, &mut Reveal)>,
    stars: Query<(Entity, &Star)>,
    mut commands: Commands,
) {
    for (card, mut reveal) in &mut cards {
        let Some(won) = game.session().stars() else {
            commands.entity(card).remove::<Reveal>();
            continue;
        };
        if !reveal.timer.tick(time.delta()).just_finished() {
            continue;
        }
        reveal.shown += 1;
        let place = reveal.shown;
        if place == 1 {
            commands.entity(card).insert(Grow::from(0.9));
        }
        let pause = if earned(place, won) {
            for (entity, star) in &stars {
                if star.place == place {
                    commands.entity(entity).insert(Grow::from(0.85));
                }
            }
            AFTER_EARNED
        } else {
            AFTER_MISSED
        };
        if place == 3 {
            commands.entity(card).remove::<Reveal>();
        } else {
            reveal.timer = Timer::from_seconds(pause, TimerMode::Once);
        }
    }
}
"""
PAINT_B = """/// Shows the card while the board is won. An earned star is lime. A missed
/// one keeps the colour of a line, and its caption turns dim.
fn paint_card(
    game: Res<Game>,
    mut card: Single<&mut Visibility, With<Card>>,
    mut stars: Query<(&Star, &mut ImageNode)>,
    mut captions: Query<(&Caption, &mut TextColor)>,
) {
    let Some(won) = game.session().stars() else {
        card.set_if_neq(Visibility::Hidden);
        return;
    };
    card.set_if_neq(Visibility::Inherited);
    for (star, mut image) in &mut stars {
        image.color = if earned(star.place, won) {
            theme::LIME
        } else {
            theme::NAVY_LINE
        };
    }
    for (caption, mut ink) in &mut captions {
        ink.0 = if earned(caption.place, won) {
            theme::CREAM
        } else {
            theme::DIM
        };
    }
}
"""
PAINT_C = """/// Shows the card while the board is won, and lights the stars that had
/// their turn. Runs every frame, because a reveal moves on while `Game`
/// stays the same, so it writes only what differs.
fn paint_card(
    game: Res<Game>,
    card: Single<(&mut Visibility, Option<&Reveal>), With<Card>>,
    mut stars: Query<(&Star, &mut ImageNode)>,
    mut captions: Query<(&Caption, &mut TextColor)>,
) {
    let (mut visibility, reveal) = card.into_inner();
    // With no reveal on the card, every star has had its turn.
    let shown = match reveal {
        Some(reveal) => reveal.shown,
        None => 3,
    };
    let won = game.session().stars();
    // The card waits for the first star, so it doesn't hide the board's
    // ripple.
    let visible = won.is_some() && shown >= 1;
    visibility.set_if_neq(if visible {
        Visibility::Inherited
    } else {
        Visibility::Hidden
    });
    let Some(won) = won else {
        return;
    };
    for (star, mut image) in &mut stars {
        let color = if earned(star.place, won) && star.place <= shown {
            theme::LIME
        } else {
            theme::NAVY_LINE
        };
        if image.color != color {
            image.color = color;
        }
    }
    for (caption, mut ink) in &mut captions {
        let color = if earned(caption.place, won) {
            theme::CREAM
        } else {
            theme::DIM
        };
        ink.set_if_neq(TextColor(color));
    }
}
"""
# The winning tap counts at 4.5 s, the first star lights at 5.2 s, the second
# at 5.58 s, and the third at 5.96 s.
REVEAL_SHOT = ", ".join(CLEAR_1 + ["5.75 shot 14-reveal", "6 quit"])
CARD_WAITS = ", ".join(CLEAR_1 + ["4.9 shot x-waits", "5.1 quit"])

# The total.
TOTAL_STARS = """    /// The best stars of every cleared board, added up.
    pub fn total_stars(&self) -> usize {
        let mut total = 0;
        for stars in self.best.values() {
            total += stars.count();
        }
        total
    }

"""
TEST_TOTAL = """    #[test]
    fn the_total_adds_up_the_best_stars_of_every_board() {
        let mut book = ProgressBook::default();
        assert_eq!(book.total_stars(), 0);
        book.record(&won(1, true, true));
        book.record(&won(16, false, true));
        assert_eq!(book.total_stars(), 1 + 2);
        book.record(&won(1, false, false));
        assert_eq!(book.total_stars(), 3 + 2);
    }
"""
USE_GROW = "use crate::animation::Grow;\n"
USE_GROW_POP = "use crate::animation::{Grow, Pop};\n"
TOTAL_STAR = """/// The size of the star beside the total.
const TOTAL_STAR: f32 = 16.0;
"""
TOTAL = """
/// The star total in the top bar. Remembers the number it shows, so that a
/// new number can tell whether it grew.
#[derive(Component, Default)]
struct Total {
    shown: Option<usize>,
}
"""
PLUGIN_D = """pub fn plugin(app: &mut App) {
    app.add_systems(Startup, spawn_stars)
        .add_systems(
            Update,
            (
                (step_reveal, paint_card).chain(),
                paint_total.run_if(resource_changed::<Game>),
            ),
        )
        .add_observer(on_tapped);
}
"""
SPAWN_END = """            star_and_caption(3, &star, &fonts),
        ],
    ));
"""
TOTAL_PILL = """    // The middle third of the top bar, between BOARDS and SOUND. Filled and
    // with no outline, so it reads as a count, not a button.
    commands.spawn((
        page::third(Area::TopBar, JustifySelf::Center),
        ChildOf(*page),
        children![(
            Node {
                justify_content: JustifyContent::Center,
                align_items: AlignItems::Center,
                column_gap: px(6),
                border_radius: BorderRadius::all(px(22)),
                ..default()
            },
            BackgroundColor(theme::NAVY_RAISED),
            children![
                (
                    ImageNode::new(star).with_color(theme::LIME),
                    Node {
                        width: px(TOTAL_STAR),
                        height: px(TOTAL_STAR),
                        ..default()
                    },
                ),
                (
                    Total::default(),
                    theme::label("", 18.0, theme::LIME, &fonts)
                ),
            ],
        )],
    ));
"""
PAINT_TOTAL = """
/// Writes the total when it changed, and pops it when it grew.
fn paint_total(
    game: Res<Game>,
    total: Single<(Entity, &mut Total, &mut Text)>,
    mut commands: Commands,
) {
    let (entity, mut total, mut text) = total.into_inner();
    let new = game.book().total_stars();
    if total.shown == Some(new) {
        return;
    }
    let grew = match total.shown {
        Some(old) => new > old,
        // The first paint has nothing to compare with, so a total loaded
        // from a save just appears.
        None => false,
    };
    if grew {
        commands.entity(entity).insert(Pop::new(1.3));
    }
    total.shown = Some(new);
    text.0 = new.to_string();
}
"""
TOTAL_SHOT = ", ".join(CLEAR_1 + ["4.62 shot x-pop", "6.8 shot 14-total", "7 quit"])

# Test the stars.
TESTS_STARS = """
#[cfg(test)]
mod tests {
    use std::time::Duration;

    use bevy::ecs::system::RunSystemOnce;

    use super::*;
    use crate::game::Action;
    use crate::game::testing::{cleared_up_to, send, table};

    /// A table with the card, its stars and captions, the total, and the
    /// observer that starts a reveal.
    fn stars_table() -> World {
        let mut world = table();
        world.init_resource::<Time>();
        world.add_observer(on_tapped);
        world.spawn((Card, Visibility::Hidden));
        for place in 1..=3 {
            world.spawn((Star { place }, ImageNode::default()));
            world.spawn((Caption { place }, Text::default()));
        }
        world.spawn((Total::default(), Text::default()));
        world
    }

    /// Moves the clock on by `seconds`, then runs the card's two systems,
    /// as one frame of the running game would.
    fn frame(world: &mut World, seconds: f32) {
        world
            .resource_mut::<Time>()
            .advance_by(Duration::from_secs_f32(seconds));
        world.run_system_once(step_reveal).unwrap();
        world.run_system_once(paint_card).unwrap();
    }

    /// Clears the board on the table with its solution, tap by tap, as a
    /// player would.
    fn clear_live(world: &mut World) {
        let solution = world.resource::<Game>().session().puzzle().solution.clone();
        for index in solution {
            send(world, Action::Tap(index));
        }
    }

    fn card_shows(world: &mut World) -> bool {
        let mut card = world.query_filtered::<&Visibility, With<Card>>();
        *card.single(world).unwrap() == Visibility::Inherited
    }

    fn revealing(world: &mut World) -> bool {
        let mut reveals = world.query::<&Reveal>();
        reveals.iter(world).count() > 0
    }

    /// The places of the lit stars.
    fn lit(world: &mut World) -> Vec<usize> {
        let mut stars = world.query::<(&Star, &ImageNode)>();
        let mut places: Vec<usize> = stars
            .iter(world)
            .filter(|(_, image)| image.color == theme::LIME)
            .map(|(star, _)| star.place)
            .collect();
        places.sort();
        places
    }

    #[test]
    fn a_winning_tap_lights_the_stars_one_at_a_time() {
        let mut world = stars_table();
        clear_live(&mut world);
        assert!(revealing(&mut world));

        frame(&mut world, 0.65);
        assert!(!card_shows(&mut world), "the card waits for the first star");
        frame(&mut world, 0.06);
        assert!(card_shows(&mut world));
        assert_eq!(lit(&mut world), [1]);
        frame(&mut world, 0.33);
        assert_eq!(lit(&mut world), [1]);
        frame(&mut world, 0.06);
        assert_eq!(lit(&mut world), [1, 2]);
        frame(&mut world, 0.39);
        assert_eq!(lit(&mut world), [1, 2, 3]);
        assert!(!revealing(&mut world));
    }

    #[test]
    fn a_win_put_in_place_without_a_tap_shows_its_stars_at_once() {
        let mut world = stars_table();
        // A hint costs the par star, the third.
        world.insert_resource(cleared_up_to(1, 2));

        frame(&mut world, 0.0);
        assert!(card_shows(&mut world));
        assert_eq!(lit(&mut world), [1, 2]);
        assert!(!revealing(&mut world));
    }

    /// What the total says, and whether it's popping.
    fn total(world: &mut World) -> (String, bool) {
        world.run_system_once(paint_total).unwrap();
        let mut totals = world.query_filtered::<(&Text, Has<Pop>), With<Total>>();
        let (text, popping) = totals.single(world).unwrap();
        (text.0.clone(), popping)
    }

    #[test]
    fn the_total_counts_the_books_stars_and_pops_only_when_it_grows() {
        let mut world = stars_table();
        // As if loaded from a save: two boards with two stars each.
        world.insert_resource(cleared_up_to(2, 2));
        assert_eq!(total(&mut world), ("4".to_string(), false));

        send(&mut world, Action::NextBoard);
        assert_eq!(total(&mut world), ("4".to_string(), false));

        clear_live(&mut world);
        assert_eq!(total(&mut world), ("7".to_string(), true));
    }
}
"""

# The rules as text.
SERDE_DEP = 'serde = { version = "1.0.229", features = ["derive"] }\n'
USE_SERDE = "use serde::{Deserialize, Serialize};\n\n"
BOARD_DERIVE_OLD = "#[derive(Clone, Copy, Debug, PartialEq)]\npub struct Board {\n"
BOARD_DERIVE = "#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]\npub struct Board {\n"
BOARD_TOP = """use serde::{Deserialize, Serialize};

pub const SIZE: usize = 5;
pub const CELL_COUNT: usize = SIZE * SIZE;
pub const MODULUS: u8 = 4;

/// A 5x5 board of values 0 to 3. Cell index is `row * 5 + column`.
#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub struct Board {
    cells: [u8; CELL_COUNT],
}
"""
PUZZLE_DERIVE_OLD = "#[derive(Clone, Debug, PartialEq)]\npub struct Puzzle {\n"
PUZZLE_DERIVE = "#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]\npub struct Puzzle {\n"
STARS_DERIVE_OLD = "#[derive(Clone, Copy, Debug, PartialEq)]\npub struct Stars {\n"
STARS_DERIVE = "#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]\npub struct Stars {\n"
STARS_DERIVE_BROKEN = "#[derive(Clone, Copy, Debug, PartialEq, Serialize)]\npub struct Stars {\n"
SESSION_DERIVE_OLD = "#[derive(Clone, Debug, PartialEq)]\npub struct Session {\n"
SESSION_DERIVE = "#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]\npub struct Session {\n"
BOOK_DERIVE_OLD = "#[derive(Clone, Debug, Default, PartialEq)]\npub struct ProgressBook {\n"
BOOK_DERIVE = "#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]\npub struct ProgressBook {\n"

# Where the save lives.
STORAGE_RS = r"""//! Where the save text lives: one file in the player's preferences folder.
//!
//!     macOS    ~/Library/Preferences/plus_out/save.json
//!     Linux    ~/.config/plus_out/save.json
//!     Windows  the local app-data folder, then plus_out\save.json

use std::path::{Path, PathBuf};

use bevy::platform::dirs::preferences_dir;
use bevy::prelude::*;

/// Where the save goes, or `None` on a system with no preferences folder.
fn path() -> Option<PathBuf> {
    Some(preferences_dir()?.join("plus_out").join("save.json"))
}

/// The saved text, or `None` when there's no save, or it can't be read.
pub fn load() -> Option<String> {
    std::fs::read_to_string(path()?).ok()
}

/// Replaces the saved text. A save that fails is worth a warning, but not
/// worth stopping the game for.
pub fn save(text: &str) {
    let Some(path) = path() else {
        warn!("there is no preferences folder, so the game is not saved");
        return;
    };
    if let Err(error) = write(&path, text) {
        warn!("the game could not be saved to {}: {error}", path.display());
    }
}

/// Writes the text to a temporary file first, then renames it over the
/// save. A rename replaces the file in one step, so a crash halfway through
/// the write leaves the old save as it was.
fn write(path: &Path, text: &str) -> std::io::Result<()> {
    if let Some(folder) = path.parent() {
        std::fs::create_dir_all(folder)?;
    }
    let temporary = path.with_extension("json.tmp");
    std::fs::write(&temporary, text)?;
    std::fs::rename(&temporary, path)
}
"""
TESTS_STORAGE = """
#[cfg(test)]
mod tests {
    use super::*;

    /// An empty folder of the test's own, never the real preferences folder.
    fn test_folder(name: &str) -> PathBuf {
        let folder = format!("plus_out_{name}_{}", std::process::id());
        let folder = std::env::temp_dir().join(folder);
        // Whatever a failed run left behind.
        let _ = std::fs::remove_dir_all(&folder);
        folder
    }

    #[test]
    fn a_write_makes_the_folder_and_replaces_the_save_whole() {
        let folder = test_folder("replace");
        let path = folder.join("plus_out").join("save.json");

        write(&path, "first").unwrap();
        write(&path, "second").unwrap();

        assert_eq!(std::fs::read_to_string(&path).unwrap(), "second");
        let mut names = Vec::new();
        for entry in std::fs::read_dir(path.parent().unwrap()).unwrap() {
            names.push(entry.unwrap().file_name());
        }
        assert_eq!(names, ["save.json"], "no temporary file is left behind");
        std::fs::remove_dir_all(&folder).unwrap();
    }

    #[test]
    fn a_write_that_fails_leaves_the_old_save_as_it_was() {
        let folder = test_folder("fail");
        let path = folder.join("save.json");
        write(&path, "first").unwrap();
        // A folder where the temporary file should go makes the write fail.
        std::fs::create_dir(folder.join("save.json.tmp")).unwrap();

        assert!(write(&path, "second").is_err());
        assert_eq!(std::fs::read_to_string(&path).unwrap(), "first");
        std::fs::remove_dir_all(&folder).unwrap();
    }
}
"""
MOD_STORAGE = "mod storage;\n"

# Save and resume.
GAME_DEPS = """serde = { version = "1.0.229", features = ["derive"] }
serde_json = "1.0.154"
"""
SOUND_OLD = """#[derive(Resource)]
struct Sound {
    on: bool,
}

impl Default for Sound {
    fn default() -> Sound {
        Sound { on: true }
    }
}
"""
SOUND_NEW = """#[derive(Resource)]
pub struct Sound {
    on: bool,
}

impl Sound {
    pub fn new(on: bool) -> Sound {
        Sound { on }
    }

    pub fn is_on(&self) -> bool {
        self.on
    }
}

impl Default for Sound {
    fn default() -> Sound {
        Sound::new(true)
    }
}
"""
RESUME = """    /// A saved game, put back together. `None` when the board on the table
    /// is one the book doesn't allow: a board that is neither cleared nor
    /// the next one to clear can only come from a broken save.
    pub fn resume(session: Session, book: ProgressBook) -> Option<Game> {
        let number = session.puzzle().number;
        let cleared = book.best_for(number).is_some();
        if !cleared && number != book.frontier() {
            return None;
        }
        Some(Game {
            session,
            hint: None,
            book,
        })
    }

"""
SAVE_RS = """//! Saving and resuming. Knows what is saved and when. Where the text is
//! kept is up to `storage`.
//!
//! The game saves after every change, so there is no "save on quit" to get
//! wrong, and nothing is lost when the window is closed.

use bevy::prelude::*;
use plus_out_core::{ProgressBook, Session};
use serde::{Deserialize, Serialize};

use crate::game::Game;
use crate::sound::Sound;
use crate::storage;

/// Bump this when `SaveFile` changes shape. A save of another version
/// starts a new game.
const VERSION: u32 = 1;

/// Everything the game keeps from one run to the next.
#[derive(Serialize, Deserialize)]
struct SaveFile {
    version: u32,
    session: Session,
    book: ProgressBook,
    sound: bool,
}

/// The game and the sound switch, as JSON text.
fn save_text(game: &Game, sound: &Sound) -> String {
    let file = SaveFile {
        version: VERSION,
        session: game.session().clone(),
        book: game.book().clone(),
        sound: sound.is_on(),
    };
    serde_json::to_string(&file).expect("a save holds only numbers, lists and flags")
}

/// The game and the sound switch from a save's text. `None` when the text
/// isn't a save of this version, or holds a game that can't be.
fn resume(text: &str) -> Option<(Game, Sound)> {
    let file: SaveFile = serde_json::from_str(text).ok()?;
    if file.version != VERSION {
        return None;
    }
    let game = Game::resume(file.session, file.book)?;
    Some((game, Sound::new(file.sound)))
}

/// What the game starts with: the saved game, or a new one when there's no
/// save or it can't be read.
fn start(saved: Option<String>) -> (Game, Sound) {
    if let Some(text) = saved {
        if let Some(resumed) = resume(&text) {
            return resumed;
        }
        warn!("the save could not be read, so a new game starts");
    }
    (Game::default(), Sound::default())
}

/// Puts the saved game in place before the app runs. `game` and `sound`
/// add theirs with `init_resource`, which leaves a resource that's already
/// there alone, so the order of the plugins doesn't matter.
pub fn plugin(app: &mut App) {
    let (game, sound) = start(storage::load());
    app.insert_resource(game)
        .insert_resource(sound)
        .add_systems(Update, save_when_changed);
}

/// Saves when the game or the sound switch changed. Not every change to
/// `Game` changes what is saved: the hint isn't saved, for one. So a new
/// text is written only when it differs from the last one.
fn save_when_changed(game: Res<Game>, sound: Res<Sound>, mut written: Local<String>) {
    if !game.is_changed() && !sound.is_changed() {
        return;
    }
    let text = save_text(&game, &sound);
    if text != *written {
        storage::save(&text);
        *written = text;
    }
}
"""
MOD_SAVE = "mod save;\n"
PLUGIN_SAVE = "        .add_plugins(save::plugin)\n"
# Clear board 1, go on to board 2 with N, tap its first tile, turn sound off,
# and close the window.
FIRST_RUN = ", ".join(CLEAR_1 + ["5.6 key KeyN", f"7 move {at(BOARD_2_FIRST)}", "7.1 press", "7.2 release",
                                 f"7.8 move {SWITCH}", "7.9 press", "8 release", f"8.1 move {OFF}",
                                 "8.6 shot x-before-quit", "8.8 quit"])
NOT_A_SAVE = "not a save\n"

# Test the save.
TESTS_SAVE = """
#[cfg(test)]
mod tests {
    use plus_out_core::Puzzle;

    use super::*;
    use crate::game::testing::cleared_up_to;

    /// That `started` is a new game: board 1 with no taps, an empty book,
    /// and sound on.
    fn assert_new_game(started: &(Game, Sound)) {
        let (game, sound) = started;
        let new = Game::default();
        assert_eq!(game.session(), new.session());
        assert_eq!(game.book(), new.book());
        assert!(sound.is_on());
    }

    #[test]
    fn a_saved_game_comes_back_as_it_was() {
        // Three boards cleared, each with a hint.
        let game = cleared_up_to(3, 2);
        let (resumed, sound) = start(Some(save_text(&game, &Sound::new(false))));
        assert_eq!(resumed.session(), game.session());
        assert_eq!(resumed.book(), game.book());
        assert!(!sound.is_on());
    }

    #[test]
    fn a_save_of_another_version_starts_a_new_game() {
        let text = save_text(&cleared_up_to(2, 3), &Sound::new(false));
        let other = text.replacen(r#""version":1"#, r#""version":2"#, 1);
        assert_ne!(other, text);
        assert_new_game(&start(Some(other)));
    }

    #[test]
    fn text_that_is_not_a_save_starts_a_new_game() {
        let text = save_text(&cleared_up_to(2, 3), &Sound::new(false));
        let cut = &text[..text.len() / 2];
        for garbage in ["", "not a save", "{}", cut] {
            assert_new_game(&start(Some(garbage.to_string())));
        }
    }

    #[test]
    fn no_save_starts_a_new_game() {
        assert_new_game(&start(None));
    }

    /// A save of `session` and `book`, put together by hand.
    fn save_of(session: Session, book: ProgressBook) -> String {
        let file = SaveFile {
            version: VERSION,
            session,
            book,
            sound: true,
        };
        serde_json::to_string(&file).unwrap()
    }

    fn board(number: u32) -> Session {
        Session::new(Puzzle::generate(number, 0))
    }

    #[test]
    fn a_board_the_book_does_not_allow_starts_a_new_game() {
        let book = cleared_up_to(2, 3).book().clone();
        // A cleared board, and the next board to clear, come back.
        assert!(resume(&save_of(board(1), book.clone())).is_some());
        assert!(resume(&save_of(board(3), book.clone())).is_some());
        // Any board past that can only come from a broken save.
        assert_new_game(&start(Some(save_of(board(4), book))));
        assert_new_game(&start(Some(save_of(board(2), ProgressBook::default()))));
    }
}
"""

# Make it yours.
TEST_MISSED = """    #[test]
    fn a_missed_star_stays_dark_and_the_next_one_comes_sooner() {
        let mut world = stars_table();
        // An undo costs the no-undo star, the second.
        send(&mut world, Action::Tap(0));
        send(&mut world, Action::Undo);
        clear_live(&mut world);

        frame(&mut world, 0.71);
        assert_eq!(lit(&mut world), [1]);
        // The second star's turn, which lights nothing.
        frame(&mut world, 0.39);
        assert_eq!(lit(&mut world), [1]);
        frame(&mut world, 0.16);
        assert_eq!(lit(&mut world), [1, 3]);
    }
"""
TO_STRING = "    serde_json::to_string(&file).expect(\"a save holds only numbers, lists and flags\")\n"
TO_STRING_PRETTY = "    serde_json::to_string_pretty(&file).expect(\"a save holds only numbers, lists and flags\")\n"
VERSION_TEST_OLD = """        let other = text.replacen(r#""version":1"#, r#""version":2"#, 1);\n"""
VERSION_TEST_NEW = """        let other = text.replacen(r#""version": 1"#, r#""version": 2"#, 1);\n"""


# The star picture. The reader downloads it from the step folder.
(WORK / "game/assets/images").mkdir()
shutil.copy(REPO / "game/assets/images/star.png", WORK / "game/assets/images/star.png")

# A card for the stars.
STARS.write_text(STARS_B)
edit(MAIN, "mod theme;\n", MOD_STARS, before=True)
edit(MAIN, "        .add_plugins(backdrop::plugin)\n", PLUGIN_STARS)
formatted()
run("build-card", "cargo", "build")
snapshot("a-card")
play("play-card", ", ".join(CLEAR_1 + ["5.4 shot x-card", "5.6 quit"]))
play("play-hint-first", HINT_FIRST + ", 5.4 shot 14-card, 5.6 quit")

# One star at a time.
replace(STARS, USES_B, USES_C)
edit(STARS, "/// The size of a star on the card.\n", TIMINGS, before=True)
edit(STARS, "struct Caption {\n    place: usize,\n}\n", REVEAL)
replace(STARS, PLUGIN_B, PLUGIN_C)
edit(STARS, "            ),\n        ],\n    )\n}\n", ON_TAPPED_STEP)
replace(STARS, PAINT_B, PAINT_C)
formatted()
run("build-reveal", "cargo", "build")
snapshot("b-reveal")
play("play-waits", CARD_WAITS)
play("play-reveal", REVEAL_SHOT)

# The total.
edit(CORE / "progress.rs", "    /// The best stars of all the boards in `tier`, added up.\n", TOTAL_STARS, before=True)
add_test(CORE / "progress.rs", "        assert_eq!(book.best_for(2), None);\n    }\n", TEST_TOTAL)
replace(STARS, USE_GROW, USE_GROW_POP)
edit(STARS, "const CARD_COLUMN: f32 = 110.0;\n", TOTAL_STAR)
edit(STARS, "struct Caption {\n    place: usize,\n}\n", TOTAL)
replace(STARS, PLUGIN_C, PLUGIN_D)
edit(STARS, SPAWN_END, TOTAL_PILL)
STARS.write_text(STARS.read_text() + PAINT_TOTAL)
formatted()
run("test-total", "cargo", "test", "total")
run("build-total", "cargo", "build")
snapshot("c-total")
play("play-total", TOTAL_SHOT)

# Test the stars.
STARS.write_text(STARS.read_text() + TESTS_STARS)
formatted()
run("test-stars", "cargo", "test", "stars::")
snapshot("d-tests")

# The rules as text.
edit(WORK / "core/Cargo.toml", "[dependencies]\n", SERDE_DEP)
(CORE / "board.rs").write_text(USE_SERDE + (CORE / "board.rs").read_text())
replace(CORE / "board.rs", BOARD_DERIVE_OLD, BOARD_DERIVE)
(CORE / "puzzle.rs").write_text(USE_SERDE + (CORE / "puzzle.rs").read_text())
replace(CORE / "puzzle.rs", PUZZLE_DERIVE_OLD, PUZZLE_DERIVE)
(CORE / "session.rs").write_text(USE_SERDE + (CORE / "session.rs").read_text())
replace(CORE / "session.rs", STARS_DERIVE_OLD, STARS_DERIVE)
replace(CORE / "session.rs", SESSION_DERIVE_OLD, SESSION_DERIVE)
edit(CORE / "progress.rs", "use std::collections::BTreeMap;\n\n", USE_SERDE)
replace(CORE / "progress.rs", BOOK_DERIVE_OLD, BOOK_DERIVE)
formatted()
run("build-serde", "cargo", "build")
snapshot("e-serde")
replace(CORE / "session.rs", STARS_DERIVE, STARS_DERIVE_BROKEN)
run("build-no-deserialize", "cargo", "build")
replace(CORE / "session.rs", STARS_DERIVE_BROKEN, STARS_DERIVE)

# Where the save lives.
STORAGE.write_text(STORAGE_RS + TESTS_STORAGE)
edit(MAIN, "mod theme;\n", MOD_STORAGE, before=True)
formatted()
run("test-storage", "cargo", "test", "storage")
snapshot("f-storage")

# Save and resume.
edit(WORK / "game/Cargo.toml", 'plus_out_core = { path = "../core" }\n', GAME_DEPS)
lock_serde_json()
locked = (WORK / "Cargo.lock").read_text()
replace(SOUND, SOUND_OLD, SOUND_NEW)
edit(GAME, "impl Game {\n", RESUME)
SAVE.write_text(SAVE_RS)
edit(MAIN, "mod screens;\n", MOD_SAVE, before=True)
edit(MAIN, PLUGIN_STARS, PLUGIN_SAVE)
formatted()
run("build-save", "cargo", "build")
assert (WORK / "Cargo.lock").read_text() == locked, "the build changed Cargo.lock"
snapshot("g-save")
fresh_start()
play("play-first-run", FIRST_RUN)
show_save("cat-save")
play("play-resumed", IDLE.format("14-resumed"))
# A broken save, and the reader's own put back afterwards.
kept_save = SAVE_FILE.read_text()
SAVE_FILE.write_text(NOT_A_SAVE)
play("play-broken", IDLE.format("x-broken"))
show_save("cat-after-broken")
SAVE_FILE.write_text(kept_save)

# Test the save.
SAVE.write_text(SAVE.read_text() + TESTS_SAVE)
formatted()
run("test-save", "cargo", "test", "save::")
snapshot("h-save-tests")

# Tidy up.
run("fmt-check", "cargo", "fmt", "--check")
run("clippy", "cargo", "clippy")
run("test", "cargo", "test")

FILES = ["Cargo.toml", "Cargo.lock", "core/Cargo.toml", "core/src/lib.rs", "core/src/board.rs",
         "core/src/tier.rs", "core/src/puzzle.rs", "core/src/progress.rs", "core/src/session.rs",
         "game/Cargo.toml", "game/src/main.rs", "game/src/game.rs", "game/src/theme.rs", "game/src/page.rs",
         "game/src/board.rs", "game/src/input.rs", "game/src/hud.rs", "game/src/keys.rs", "game/src/hint.rs",
         "game/src/buttons.rs", "game/src/controls.rs", "game/src/screens.rs", "game/src/boards.rs",
         "game/src/banner.rs", "game/src/animation.rs", "game/src/sound.rs", "game/src/backdrop.rs",
         "game/src/stars.rs", "game/src/storage.rs", "game/src/save.rs", "game/assets/shaders/backdrop.wesl",
         "game/assets/images/star.png", "game/assets/fonts/Fredoka-Variable.ttf", "game/assets/fonts/OFL.txt"]
if WRITE_STEP:
    shutil.rmtree(STEP, ignore_errors=True)
    shutil.copytree(WORK, STEP, ignore=shutil.ignore_patterns("target", ".git"), symlinks=True)
    print("wrote", STEP)
for name in FILES:
    print(name, "matches the step folder:", (WORK / name).read_bytes() == (STEP / name).read_bytes())

# Make it yours, both answers, then put the files back.
add_test(STARS, "        assert_eq!(lit(&mut world), [1, 2, 3]);\n        assert!(!revealing(&mut world));\n    }\n",
         TEST_MISSED)
formatted()
run("challenge-missed", "cargo", "test", "stars::")
replace(STARS, "\n" + TEST_MISSED, "")
replace(SAVE, TO_STRING, TO_STRING_PRETTY)
run("challenge-pretty", "cargo", "test", "save::")
replace(SAVE, VERSION_TEST_OLD, VERSION_TEST_NEW)
run("challenge-pretty-fixed", "cargo", "test", "save::")
play("play-pretty", IDLE.format("x-pretty"))
show_save("cat-pretty")
replace(SAVE, VERSION_TEST_NEW, VERSION_TEST_OLD)
replace(SAVE, TO_STRING_PRETTY, TO_STRING)
