"""Replays tutorial chapter 11 from chapter 10's step folder, in the chapter's order.

Every snippet the chapter shows is applied here as an edit, every command the
chapter runs is run here, and its output is saved to OUT/NN-name.txt, with the
work folder's path written as /path/to/plus_out and the home folder as ~.
Each stage's source files are kept in OUT/snapshots/, for the chapter check.

Every run of the game moves and clicks a virtual mouse and presses keys, with
drive.rs from this folder copied into the game for that run. The window is
560 by 820 points, as in chapter 10, and pictures are 1120 by 1640 pixels.
Every frame moves the game's clock on by exactly 1/60 of a second (FRAME in
drive.rs), so a picture of something moving shows the same moment each run.

Cargo works offline and uses the step folder's Cargo.lock, so nothing is
downloaded. The build folder target/tutorial-replay is shared with the other
replays, so Bevy compiles once.

With --write-step, the reader's finished project is copied to
steps/11-animation. Without it, the reader's files must equal that folder's.

Usage: python3 -I replay_11.py REPO OUT [--write-step]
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
STEP = REPO / "tutorial/steps/11-animation"
TARGET = REPO / "target/tutorial-replay"
DRIVE_RS = pathlib.Path(__file__).resolve().parent / "drive.rs"
shutil.rmtree(OUT, ignore_errors=True)
# shutil.copy gives every file a new timestamp. The build folder is shared, so a
# file that kept its old one could look older than another chapter's build of
# the same crate, and Cargo would run that build instead of this chapter's code.
shutil.copytree(REPO / "tutorial/steps/10-the-boards-screen", WORK, ignore=shutil.ignore_patterns("target"),
                copy_function=shutil.copy)
TARGET.mkdir(exist_ok=True)
os.symlink(TARGET, WORK / "target")
subprocess.run(["git", "init", "-q"], cwd=WORK, check=True)
SRC = WORK / "game/src"
CORE = WORK / "core/src"
MAIN, GAME, HINT, BANNER, ANIMATION = (SRC / f"{name}.rs" for name in ["main", "game", "hint", "banner", "animation"])
ENV = dict(os.environ, CARGO_NET_OFFLINE="true")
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
    for path in SRC.glob("*.rs"):
        shutil.copy(path, folder / path.name)
    for path in CORE.glob("*.rs"):
        shutil.copy(path, folder / f"core-{path.name}")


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
        env = dict(ENV, DRIVE=script, SHOT_DIR=str(OUT.resolve()), WINDOW="560x820", FRAME="0.0166667")
        done = subprocess.run(["cargo", "run"], cwd=WORK, env=env, capture_output=True, text=True, timeout=120)
        save(name, done.stdout + done.stderr + f"\n[replay: exit {done.returncode}]\n")
    finally:
        MAIN.write_text(kept)
        (SRC / "drive.rs").unlink()




# Where tile 0's middle is in the 560 by 820 window.
TOP = 284
OFF = "520 800"
# Board 1 is the same board as in chapter 7, and its solution taps these.
BOARD_1 = [4, 9, 19]


def at(index):
    """The middle of a tile, as `x y`."""
    row, column = divmod(index, 5)
    return f"{112 + 84 * column} {TOP + 84 * row}"


def win(after):
    """A script that clears board 1 and then follows `after`, timed from the
    last release. The pointer leaves the board after each tap."""
    steps = [f"2 move {OFF}"]
    start = 2.5
    for index in BOARD_1:
        steps += [f"{start:.2f} move {at(index)}", f"{start + 0.1:.2f} press", f"{start + 0.2:.2f} release",
                  f"{start + 0.22:.2f} move {OFF}"]
        start += 0.9
    last = start - 0.9 + 0.2
    return ", ".join(steps + [f"{last + t:.2f} {step}" for t, step in after])


# Tapped.
TAPPED = """/// The game allowed a tap on the tile at `index`, and made it.
#[derive(Event, Clone, Copy)]
pub struct Tapped {
    pub index: usize,
}
"""
APPLY_OLD = """/// Carries out a request, if the game allows it. The only code that changes
/// the game. Triggers `Dealt` when that puts a different board on the table.
fn apply(action: On<Action>, mut game: ResMut<Game>, mut commands: Commands) {
    // `allows` only reads, so asking doesn't mark `Game` as changed. A
    // refused request changes nothing, and nothing gets painted again.
    if !game.allows(*action) {
        return;
    }
    let before = game.session().puzzle().number;
    game.change(*action);
    let after = game.session().puzzle().number;
"""
APPLY_NEW = """/// Carries out a request, if the game allows it. The only code that changes
/// the game. Triggers `Tapped` after a tap, and `Dealt` when the change puts
/// a different board on the table.
fn apply(action: On<Action>, mut game: ResMut<Game>, mut commands: Commands) {
    // `allows` only reads, so asking doesn't mark `Game` as changed. A
    // refused request changes nothing, and nothing gets painted again.
    if !game.allows(*action) {
        return;
    }
    let before = game.session().puzzle().number;
    game.change(*action);
    if let Action::Tap(index) = *action {
        commands.trigger(Tapped { index });
    }
    let after = game.session().puzzle().number;
"""

# A tap pops.
ANIMATION_A = """//! Everything that moves. Each animation is a component on the node it
//! moves, and observers start them when something happens in the game.

use std::time::Duration;

use bevy::prelude::*;
use plus_out_core::Board;

use crate::board::Tile;
use crate::game::Tapped;

// How long each part takes, in seconds.
const POP_UP: f32 = 0.09;
const POP_DOWN: f32 = 0.24;

/// A timer that first waits out a delay.
struct Clock {
    delay: f32,
    timer: Timer,
}

impl Clock {
    fn new(delay: f32, length: f32) -> Clock {
        Clock {
            delay,
            timer: Timer::from_seconds(delay + length, TimerMode::Once),
        }
    }

    /// Moves the clock on, and gives back the seconds since the delay ran
    /// out. They're negative while the delay is still running.
    fn tick(&mut self, delta: Duration) -> f32 {
        self.timer.tick(delta).elapsed_secs() - self.delay
    }

    fn is_finished(&self) -> bool {
        self.timer.is_finished()
    }
}

/// Swells a node to `peak` times its size, and back. Removes itself when
/// it's done.
#[derive(Component)]
pub struct Pop {
    peak: f32,
    clock: Clock,
}

impl Pop {
    pub fn new(peak: f32) -> Pop {
        Pop {
            peak,
            clock: Clock::new(0.0, POP_UP + POP_DOWN),
        }
    }

    fn advance(&mut self, delta: Duration) -> f32 {
        pop_scale(self.peak, self.clock.tick(delta))
    }
}

@@PLUGIN_A@@
/// A pop's scale `t` seconds after it started.
fn pop_scale(peak: f32, t: f32) -> f32 {
    let lift = if t < POP_UP {
        EaseFunction::CubicOut.sample_clamped(t / POP_UP)
    } else {
        1.0 - EaseFunction::SineInOut.sample_clamped((t - POP_UP) / POP_DOWN)
    };
    1.0 + (peak - 1.0) * lift
}

@@ANIMATE_SCALE_A@@
@@ON_TAPPED_A@@
#[cfg(test)]
mod tests {
    use super::*;

    fn near(a: f32, b: f32) -> bool {
        (a - b).abs() < 1e-4
    }

    fn seconds(s: f32) -> Duration {
        Duration::from_secs_f32(s)
    }

    #[test]
    fn a_pop_starts_and_ends_at_full_size() {
        let mut pop = Pop::new(1.14);
        assert!(near(pop.advance(seconds(POP_UP)), 1.14));
        assert!(!pop.clock.is_finished());
        // A millisecond more than the rest, so that rounding can't leave the
        // timer a hair short of its end.
        assert!(near(pop.advance(seconds(POP_DOWN + 0.001)), 1.0));
        assert!(pop.clock.is_finished());
    }
}
"""
PLUGIN_A = """pub fn plugin(app: &mut App) {
    app.add_observer(on_tapped)
        .add_systems(Update, animate_scale);
}
"""
ANIMATE_SCALE_A = """/// The scale of a node is the product of everything that moves it. This is
/// the only system that writes `UiTransform`.
fn animate_scale(
    time: Res<Time>,
    mut nodes: Query<(Entity, &mut UiTransform)>,
    mut pops: Query<&mut Pop>,
    mut commands: Commands,
) {
    for (entity, mut transform) in &mut nodes {
        let mut scale = 1.0;
        if let Ok(mut pop) = pops.get_mut(entity) {
            scale *= pop.advance(time.delta());
            if pop.clock.is_finished() {
                commands.entity(entity).remove::<Pop>();
            }
        }
        let scale = Vec2::splat(scale);
        if transform.scale != scale {
            transform.scale = scale;
        }
    }
}
"""
ON_TAPPED_A = """/// Pops the tapped tile's plus, the tapped tile most.
fn on_tapped(tapped: On<Tapped>, tiles: Query<(Entity, &Tile)>, mut commands: Commands) {
    let plus = Board::group(tapped.index);
    for (entity, tile) in &tiles {
        if !plus.contains(&tile.index) {
            continue;
        }
        let peak = if tile.index == tapped.index {
            1.14
        } else {
            1.07
        };
        commands.entity(entity).insert(Pop::new(peak));
    }
}
"""
for name in ["PLUGIN_A", "ANIMATE_SCALE_A", "ON_TAPPED_A"]:
    ANIMATION_A = ANIMATION_A.replace(f"@@{name}@@", globals()[name])
MOD_ANIMATION = "mod animation;\n"
PLUGINS_SCREENS = "        .add_plugins((screens::plugin, boards::plugin, banner::plugin))\n"
PLUGIN_ANIMATION = "        .add_plugins(animation::plugin)\n"

# Rings and flashes.
USE_GAME_A = "use crate::game::Tapped;\n"
USE_GAME_B = """use crate::game::{Game, Tapped};
use crate::theme;
"""
CONSTS_B = """const RING: f32 = 0.45;
const FLASH: f32 = 0.55;
"""
RING_FLASH = """/// A lime ring over a tile that fades away.
#[derive(Component)]
struct Ring {
    clock: Clock,
}

/// A lime fill over a tile that fades away.
#[derive(Component)]
struct Flash {
    clock: Clock,
}
"""
PLUGIN_B = """pub fn plugin(app: &mut App) {
    app.add_observer(on_tapped)
        .add_systems(Update, (animate_scale, fade_rings, fade_flashes));
}
"""
FADE_B = """/// How visible an overlay is `t` seconds after it started, fading from
/// `from` to nothing in `length` seconds.
fn fade(from: f32, length: f32, t: f32) -> f32 {
    from * (1.0 - t / length).max(0.0)
}
"""
OVERLAYS = """/// A node that covers its parent, with the parent's rounded corners, and
/// lets the pointer through.
fn overlay(radius: BorderRadius, border: f32) -> impl Bundle {
    (
        Pickable::IGNORE,
        Node {
            position_type: PositionType::Absolute,
            width: percent(100),
            height: percent(100),
            border: UiRect::all(px(border)),
            border_radius: radius,
            ..default()
        },
    )
}

fn fade_rings(
    time: Res<Time>,
    mut rings: Query<(Entity, &mut Ring, &mut BorderColor)>,
    mut commands: Commands,
) {
    for (entity, mut ring, mut border) in &mut rings {
        let alpha = fade(1.0, RING, ring.clock.tick(time.delta()));
        border.set_all(theme::LIME.with_alpha(alpha));
        if ring.clock.is_finished() {
            commands.entity(entity).despawn();
        }
    }
}

fn fade_flashes(
    time: Res<Time>,
    mut flashes: Query<(Entity, &mut Flash, &mut BackgroundColor)>,
    mut commands: Commands,
) {
    for (entity, mut flash, mut fill) in &mut flashes {
        let alpha = fade(0.7, FLASH, flash.clock.tick(time.delta()));
        fill.0 = theme::LIME.with_alpha(alpha);
        if flash.clock.is_finished() {
            commands.entity(entity).despawn();
        }
    }
}
"""
ON_TAPPED_B = """/// Pops the tapped tile's plus, the tapped tile most. Every tile that pops
/// gets a ring, and every tile that went to 0 a flash.
fn on_tapped(
    tapped: On<Tapped>,
    game: Res<Game>,
    tiles: Query<(Entity, &Tile, &Node)>,
    mut commands: Commands,
) {
    let board = game.session().board();
    let plus = Board::group(tapped.index);
    for (entity, tile, node) in &tiles {
        if !plus.contains(&tile.index) {
            continue;
        }
        let peak = if tile.index == tapped.index {
            1.14
        } else {
            1.07
        };
        let mut tile_entity = commands.entity(entity);
        tile_entity.insert(Pop::new(peak));
        // A tap adds 1 to its plus, so a cell of it that is 0 now was 3.
        if board.cell(tile.index) == 0 {
            tile_entity.with_child((
                Flash {
                    clock: Clock::new(0.0, FLASH),
                },
                overlay(node.border_radius, 0.0),
            ));
        }
        tile_entity.with_child((
            Ring {
                clock: Clock::new(0.0, RING),
            },
            overlay(node.border_radius, 4.0),
        ));
    }
}
"""

# A win ripples.
USE_CORE_A = "use plus_out_core::Board;\n"
USE_CORE_D = "use plus_out_core::{Board, SIZE, Status};\n"
CONST_RIPPLE = "const RIPPLE_STEP: f32 = 0.055;\n"
POP_AFTER = """    /// The same pop, `seconds` from now.
    pub fn after(self, seconds: f32) -> Pop {
        Pop {
            clock: Clock::new(seconds, POP_UP + POP_DOWN),
            ..self
        }
    }
"""
FADE_D = """/// How visible an overlay is `t` seconds after it started, fading from
/// `from` to nothing in `length` seconds. Hidden while it waits.
fn fade(from: f32, length: f32, t: f32) -> f32 {
    if t < 0.0 {
        return 0.0;
    }
    from * (1.0 - t / length).max(0.0)
}
"""
GUARD = """    if t < 0.0 {
        return 0.0;
    }
"""
RIPPLE_DELAY = """/// How long a tile waits before it pops on a win: one step for each tile
/// between it and the tapped tile's plus.
fn ripple_delay(from: usize, to: usize) -> f32 {
    let distance = (from / SIZE).abs_diff(to / SIZE) + (from % SIZE).abs_diff(to % SIZE);
    distance.saturating_sub(1) as f32 * RIPPLE_STEP
}
"""
ON_TAPPED_D = """/// Pops the tapped tile's plus, the tapped tile most. On a win every tile
/// pops, in a ripple that spreads out from the plus. Every tile that pops
/// gets a ring, and every tile that went to 0 a flash.
fn on_tapped(
    tapped: On<Tapped>,
    game: Res<Game>,
    tiles: Query<(Entity, &Tile, &Node)>,
    mut commands: Commands,
) {
    let board = game.session().board();
    let won = game.session().status() == Status::Won;
    let plus = Board::group(tapped.index);
    for (entity, tile, node) in &tiles {
        if !won && !plus.contains(&tile.index) {
            continue;
        }
        let delay = ripple_delay(tapped.index, tile.index);
        let peak = if tile.index == tapped.index {
            1.14
        } else {
            1.07
        };
        let mut tile_entity = commands.entity(entity);
        tile_entity.insert(Pop::new(peak).after(delay));
        // A tap adds 1 to its plus, so a cell of it that is 0 now was 3.
        if board.cell(tile.index) == 0 {
            tile_entity.with_child((
                Flash {
                    clock: Clock::new(delay, FLASH),
                },
                overlay(node.border_radius, 0.0),
            ));
        }
        tile_entity.with_child((
            Ring {
                clock: Clock::new(delay, RING),
            },
            overlay(node.border_radius, 4.0),
        ));
    }
}
"""
TEST_OVERLAY = """    #[test]
    fn an_overlay_stays_hidden_until_its_delay_is_over() {
        assert_eq!(fade(0.7, FLASH, -0.01), 0.0);
        assert_eq!(fade(0.7, FLASH, 0.0), 0.7);
        assert_eq!(fade(0.7, FLASH, FLASH), 0.0);
    }
"""

# A new board grows in.
USE_GAME_E = "use crate::game::{Dealt, Game, Tapped};\n"
CONSTS_E = """const GROW: f32 = 0.45;
const DEAL_STEP: f32 = 0.035;
"""
GROW_STRUCT = """/// Grows a node from `from` times its size to full size, a little past it
/// and back. Removes itself when it's done.
#[derive(Component)]
pub struct Grow {
    from: f32,
    clock: Clock,
}

impl Grow {
    pub fn from(scale: f32) -> Grow {
        Grow {
            from: scale,
            clock: Clock::new(0.0, GROW),
        }
    }

    /// The same growth, `seconds` from now. Until then the node stays small.
    pub fn after(self, seconds: f32) -> Grow {
        Grow {
            clock: Clock::new(seconds, GROW),
            ..self
        }
    }

    fn advance(&mut self, delta: Duration) -> f32 {
        grow_scale(self.from, self.clock.tick(delta))
    }
}
"""
PLUGIN_E = """pub fn plugin(app: &mut App) {
    app.add_observer(on_tapped)
        .add_observer(on_dealt)
        .add_systems(Update, (animate_scale, fade_rings, fade_flashes));
}
"""
GROW_SCALE = """/// A growth's scale `t` seconds after it started.
fn grow_scale(from: f32, t: f32) -> f32 {
    from + (1.0 - from) * EaseFunction::BackOut.sample_clamped(t / GROW)
}
"""
ANIMATE_SCALE_E = """/// The scale of a node is the product of everything that moves it. This is
/// the only system that writes `UiTransform`.
fn animate_scale(
    time: Res<Time>,
    mut nodes: Query<(Entity, &mut UiTransform)>,
    mut pops: Query<&mut Pop>,
    mut grows: Query<&mut Grow>,
    mut commands: Commands,
) {
    for (entity, mut transform) in &mut nodes {
        let mut scale = 1.0;
        if let Ok(mut pop) = pops.get_mut(entity) {
            scale *= pop.advance(time.delta());
            if pop.clock.is_finished() {
                commands.entity(entity).remove::<Pop>();
            }
        }
        if let Ok(mut grow) = grows.get_mut(entity) {
            scale *= grow.advance(time.delta());
            if grow.clock.is_finished() {
                commands.entity(entity).remove::<Grow>();
            }
        }
        let scale = Vec2::splat(scale);
        if transform.scale != scale {
            transform.scale = scale;
        }
    }
}
"""
DEAL = """/// How long a tile waits before it grows in: one step for each diagonal
/// between it and the top left corner.
fn deal_delay(index: usize) -> f32 {
    let diagonal = index / SIZE + index % SIZE;
    diagonal as f32 * DEAL_STEP
}

fn on_dealt(_dealt: On<Dealt>, tiles: Query<(Entity, &Tile)>, mut commands: Commands) {
    for (entity, tile) in &tiles {
        commands
            .entity(entity)
            .insert(Grow::from(0.55).after(deal_delay(tile.index)));
    }
}
"""
TEST_GROW = """    #[test]
    fn a_grow_waits_small_and_ends_at_full_size() {
        let mut grow = Grow::from(0.55).after(0.1);
        assert!(near(grow.advance(seconds(0.05)), 0.55));
        assert!(near(
            grow.advance(seconds(0.05 + GROW / 2.0)),
            grow_scale(0.55, GROW / 2.0)
        ));
        assert!(near(grow.advance(seconds(GROW / 2.0 + 0.001)), 1.0));
        assert!(grow.clock.is_finished());
    }
"""

# The hint breathes.
USE_HINT = "use crate::hint::HintRing;\n"
USE_TAU = "use std::f32::consts::TAU;\n"
CONST_BREATH = "const BREATH: f32 = 1.4;\n"
PULSE_STRUCT = """/// Makes a node's border breathe, dim and bright and dim again.
#[derive(Component)]
struct Pulse;
"""
PLUGIN_F = """pub fn plugin(app: &mut App) {
    app.add_observer(on_tapped)
        .add_observer(on_dealt)
        .add_observer(pulse_hint)
        .add_systems(Update, (animate_scale, fade_rings, fade_flashes, pulse));
}
"""
BREATHE = """/// How bright the hint ring is at `seconds`: from 0.35 up to 1 and back,
/// once every `BREATH` seconds.
fn breath(seconds: f32) -> f32 {
    0.35 + 0.65 * (0.5 + 0.5 * (seconds * TAU / BREATH).sin())
}

fn pulse(time: Res<Time>, mut rings: Query<&mut BorderColor, With<Pulse>>) {
    let alpha = breath(time.elapsed_secs());
    for mut border in &mut rings {
        let color = border.top.with_alpha(alpha);
        border.set_all(color);
    }
}

fn pulse_hint(add: On<Add<HintRing>>, mut commands: Commands) {
    commands.entity(add.entity).insert(Pulse);
}
"""
PULSE_HINT = """fn pulse_hint(add: On<Add<HintRing>>, mut commands: Commands) {
    commands.entity(add.entity).insert(Pulse);
}
"""

# The banner grows.
USE_BANNER = "use crate::banner::Banner;\n"
PLUGIN_G = """pub fn plugin(app: &mut App) {
    app.add_observer(on_tapped)
        .add_observer(on_dealt)
        .add_observer(pulse_hint)
        .add_observer(grow_banner)
        .add_systems(Update, (animate_scale, fade_rings, fade_flashes, pulse));
}
"""
GROW_BANNER = """fn grow_banner(add: On<Add<Banner>>, mut commands: Commands) {
    commands.entity(add.entity).insert(Grow::from(0.8));
}
"""

# Tests with a world.
SEND = """    /// Sends one request, then runs what the observers queued, such as
    /// `Tapped`. In the running game Bevy does that second step itself.
    pub fn send(world: &mut World, action: Action) {
        world.trigger(action);
        world.flush();
    }
"""
TESTS_USE_OLD = """mod tests {
    use super::*;
"""
TESTS_USE_NEW = """mod tests {
    use plus_out_core::CELL_COUNT;

    use super::*;
    use crate::game::Action;
    use crate::game::testing::{send, table};
"""
WORLD_TESTS = """    /// A table with the animation's observers, and the 25 tiles they look for.
    fn board() -> World {
        let mut world = table();
        world.add_observer(on_tapped);
        world.add_observer(on_dealt);
        for index in 0..CELL_COUNT {
            world.spawn((Tile { index }, Node::default()));
        }
        world
    }

    /// Every tile with a pop, as its index, peak and delay.
    fn pops(world: &mut World) -> Vec<(usize, f32, f32)> {
        let mut query = world.query::<(&Tile, &Pop)>();
        let mut pops: Vec<_> = query
            .iter(world)
            .map(|(tile, pop)| (tile.index, pop.peak, pop.clock.delay))
            .collect();
        pops.sort_by_key(|&(index, _, _)| index);
        pops
    }

    #[test]
    fn a_tap_pops_its_plus_and_the_tapped_tile_most() {
        let mut world = board();
        send(&mut world, Action::Tap(12));
        let pops = pops(&mut world);
        let popped: Vec<usize> = pops.iter().map(|&(index, _, _)| index).collect();
        assert_eq!(popped, [7, 11, 12, 13, 17]);
        for &(index, peak, delay) in &pops {
            assert_eq!(peak, if index == 12 { 1.14 } else { 1.07 });
            assert_eq!(delay, 0.0);
        }
    }

    #[test]
    fn a_win_pops_every_tile_later_the_further_it_is() {
        let mut world = board();
        let solution = world.resource::<Game>().session().puzzle().solution.clone();
        for &index in &solution {
            send(&mut world, Action::Tap(index));
        }
        let last = *solution.last().unwrap();
        let pops = pops(&mut world);
        assert_eq!(pops.len(), CELL_COUNT);
        for &(index, _, delay) in &pops {
            assert_eq!(delay, ripple_delay(last, index));
        }
        let far = pops.iter().map(|&(_, _, delay)| delay).fold(0.0, f32::max);
        assert!(far > 0.0);
    }

    #[test]
    fn a_new_board_grows_in_along_the_diagonals() {
        let mut world = board();
        let solution = world.resource::<Game>().session().puzzle().solution.clone();
        for &index in &solution {
            send(&mut world, Action::Tap(index));
        }
        send(&mut world, Action::NextBoard);
        let mut query = world.query::<(&Tile, &Grow)>();
        let grows: Vec<(usize, f32)> = query
            .iter(&world)
            .map(|(tile, grow)| (tile.index, grow.clock.delay))
            .collect();
        assert_eq!(grows.len(), CELL_COUNT);
        for &(index, delay) in &grows {
            let diagonal = index / SIZE + index % SIZE;
            assert_eq!(delay, diagonal as f32 * DEAL_STEP);
        }
    }
"""

# Make it yours.
DEAL_DELAY = """/// How long a tile waits before it grows in: one step for each diagonal
/// between it and the top left corner.
fn deal_delay(index: usize) -> f32 {
    let diagonal = index / SIZE + index % SIZE;
    diagonal as f32 * DEAL_STEP
}
"""
DEAL_MIDDLE = """/// How long a tile waits before it grows in: one step for each tile
/// between it and the middle of the board.
fn deal_delay(index: usize) -> f32 {
    let middle = SIZE / 2;
    let distance = (index / SIZE).abs_diff(middle) + (index % SIZE).abs_diff(middle);
    distance as f32 * DEAL_STEP
}
"""
NUDGE = """fn pulse_hint(add: On<Add<HintRing>>, parents: Query<&ChildOf>, mut commands: Commands) {
    commands.entity(add.entity).insert(Pulse);
    if let Ok(child_of) = parents.get(add.entity) {
        commands.entity(child_of.parent()).insert(Pop::new(1.1));
    }
}
"""


def add_test(path, after, test):
    """Puts `test` into the tests module, after the line `after` ends."""
    edit(path, after, "\n" + test)


# Tapped.
edit(GAME, "    pub new_tier: Option<Tier>,\n}\n", "\n" + TAPPED)
replace(GAME, APPLY_OLD, APPLY_NEW)
formatted()
run("build-tapped", "cargo", "build")
snapshot("a-tapped")

# A tap pops.
ANIMATION.write_text(ANIMATION_A)
edit(MAIN, "mod banner;\n", MOD_ANIMATION, before=True)
edit(MAIN, PLUGINS_SCREENS, PLUGIN_ANIMATION)
formatted()
run("test-pop", "cargo", "test", "animation")
snapshot("b-pop")

# Rings and flashes.
replace(ANIMATION, USE_GAME_A, USE_GAME_B)
edit(ANIMATION, "const POP_DOWN: f32 = 0.24;\n", CONSTS_B)
edit(ANIMATION, "pub fn plugin(app: &mut App) {\n", RING_FLASH + "\n", before=True)
replace(ANIMATION, PLUGIN_A, PLUGIN_B)
edit(ANIMATION, ON_TAPPED_A, FADE_B + "\n" + OVERLAYS + "\n", before=True)
replace(ANIMATION, ON_TAPPED_A, ON_TAPPED_B)
formatted()
run("build-rings", "cargo", "build")
snapshot("c-rings")
play("play-pop", f"2 move {OFF}, 2.5 move {at(4)}, 2.6 press, 2.7 release, 2.72 move {OFF}, 2.78 shot 11-pop, "
     "3.2 quit")

# A win ripples.
replace(ANIMATION, USE_CORE_A, USE_CORE_D)
edit(ANIMATION, "const FLASH: f32 = 0.55;\n", CONST_RIPPLE)
edit(ANIMATION, "    fn advance(&mut self, delta: Duration) -> f32 {\n        pop_scale(", POP_AFTER + "\n",
     before=True)
replace(ANIMATION, FADE_B, FADE_D)
edit(ANIMATION, ON_TAPPED_B, RIPPLE_DELAY + "\n", before=True)
replace(ANIMATION, ON_TAPPED_B, ON_TAPPED_D)
add_test(ANIMATION, "        assert!(pop.clock.is_finished());\n    }\n", TEST_OVERLAY)
formatted()
run("test-ripple", "cargo", "test", "animation")
snapshot("d-ripple")
play("play-ripple", win([(0.15, "shot 11-ripple"), (0.5, "quit")]))
kept = ANIMATION.read_text()
replace(ANIMATION, GUARD, "")
play("play-no-delay", win([(0.15, "shot 11-no-delay"), (0.5, "quit")]))
ANIMATION.write_text(kept)

# A new board grows in.
replace(ANIMATION, USE_GAME_B.split("\n")[0] + "\n", USE_GAME_E)
edit(ANIMATION, CONST_RIPPLE, CONSTS_E)
edit(ANIMATION, RING_FLASH, GROW_STRUCT + "\n", before=True)
replace(ANIMATION, PLUGIN_B, PLUGIN_E)
edit(ANIMATION, ANIMATE_SCALE_A, GROW_SCALE + "\n", before=True)
replace(ANIMATION, ANIMATE_SCALE_A, ANIMATE_SCALE_E)
edit(ANIMATION, "#[cfg(test)]\n", DEAL + "\n", before=True)
add_test(ANIMATION, "        assert_eq!(fade(0.7, FLASH, FLASH), 0.0);\n    }\n", TEST_GROW)
formatted()
run("test-grow", "cargo", "test", "animation")
snapshot("e-grow")
play("play-deal", win([(1.0, "key KeyN"), (1.15, "shot 11-deal"), (1.5, "quit")]))

# The hint breathes.
edit(ANIMATION, USE_GAME_E, USE_HINT)
run("build-private", "cargo", "build")
replace(HINT, "\nstruct HintRing;\n", "\npub struct HintRing;\n")
edit(ANIMATION, "use std::time::Duration;\n", USE_TAU, before=True)
edit(ANIMATION, CONSTS_E, CONST_BREATH)
edit(ANIMATION, "pub fn plugin(app: &mut App) {\n", PULSE_STRUCT + "\n", before=True)
replace(ANIMATION, PLUGIN_E, PLUGIN_F)
edit(ANIMATION, "#[cfg(test)]\n", BREATHE + "\n", before=True)
formatted()
run("build-pulse", "cargo", "build")
snapshot("f-pulse")

# The banner grows.
edit(ANIMATION, "use crate::board::Tile;\n", USE_BANNER, before=True)
replace(BANNER, "\nstruct Banner {\n", "\npub struct Banner {\n")
replace(ANIMATION, PLUGIN_F, PLUGIN_G)
edit(ANIMATION, "#[cfg(test)]\n", GROW_BANNER + "\n", before=True)
formatted()
run("build-banner", "cargo", "build")
snapshot("g-banner")

# Tests with a world.
replace(GAME, "    fn table() -> World {\n", "    pub fn table() -> World {\n")
edit(GAME, "        world.add_observer(apply);\n        world\n    }\n", "\n" + SEND)
replace(ANIMATION, TESTS_USE_OLD, TESTS_USE_NEW)
add_test(ANIMATION, "        assert!(grow.clock.is_finished());\n    }\n", WORLD_TESTS)
formatted()
run("test-world", "cargo", "test", "animation")
snapshot("h-world")
kept = GAME.read_text()
replace(GAME, "        world.flush();\n", "")
run("test-no-flush", "cargo", "test", "animation")
GAME.write_text(kept)

# Tidy up.
run("fmt-check", "cargo", "fmt", "--check")
run("clippy", "cargo", "clippy")
run("test", "cargo", "test")

FILES = ["Cargo.toml", "Cargo.lock", "core/src/lib.rs", "core/src/tier.rs", "core/src/puzzle.rs",
         "core/src/progress.rs", "core/src/session.rs", "game/Cargo.toml", "game/src/main.rs",
         "game/src/game.rs", "game/src/theme.rs", "game/src/page.rs", "game/src/board.rs", "game/src/input.rs",
         "game/src/hud.rs", "game/src/keys.rs", "game/src/hint.rs", "game/src/buttons.rs", "game/src/controls.rs",
         "game/src/screens.rs", "game/src/boards.rs", "game/src/banner.rs", "game/src/animation.rs",
         "game/assets/fonts/Fredoka-Variable.ttf", "game/assets/fonts/OFL.txt"]
if WRITE_STEP:
    shutil.rmtree(STEP, ignore_errors=True)
    shutil.copytree(WORK, STEP, ignore=shutil.ignore_patterns("target", ".git"), symlinks=True)
    print("wrote", STEP)
for name in FILES:
    print(name, "matches the step folder:", (WORK / name).read_bytes() == (STEP / name).read_bytes())

# Make it yours, both answers, then put the files back.
replace(ANIMATION, DEAL_DELAY, DEAL_MIDDLE)
formatted()
run("challenge-middle", "cargo", "test", "animation")
replace(ANIMATION, DEAL_MIDDLE, DEAL_DELAY)
replace(ANIMATION, PULSE_HINT, NUDGE)
formatted()
run("challenge-nudge-clippy", "cargo", "clippy")
play("play-nudge", f"2 move {OFF}, 2.5 key KeyH, 2.6 shot x-nudge, 3 quit")
replace(ANIMATION, NUDGE, PULSE_HINT)
