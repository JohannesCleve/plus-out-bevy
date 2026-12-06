"""Replays tutorial chapter 12 from chapter 11's step folder, in the chapter's order.

Every snippet the chapter shows is applied here as an edit, every command the
chapter runs is run here, and its output is saved to OUT/NN-name.txt, with the
work folder's path written as /path/to/plus_out and the home folder as ~.
Each stage's source files are kept in OUT/snapshots/, for the chapter check.

Every run of the game moves and clicks a virtual mouse and presses keys, with
drive.rs from this folder copied into the game for that run. The window is
560 by 820 points, as in chapter 10, and pictures are 1120 by 1640 pixels.
Every frame moves the game's clock on by exactly 1/60 of a second (FRAME in
drive.rs), as in chapter 11. The game plays its sounds through the speakers
while it runs.

Cargo works offline and uses the step folder's Cargo.lock, so nothing is
downloaded. The build folder target/tutorial-replay is shared with the other
replays, so Bevy compiles once.

With --write-step, the reader's finished project is copied to
steps/12-sound. Without it, the reader's files must equal that folder's.

Usage: python3 -I replay_12.py REPO OUT [--write-step]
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
STEP = REPO / "tutorial/steps/12-sound"
TARGET = REPO / "target/tutorial-replay"
DRIVE_RS = pathlib.Path(__file__).resolve().parent / "drive.rs"
shutil.rmtree(OUT, ignore_errors=True)
# shutil.copy gives every file a new timestamp. The build folder is shared, so a
# file that kept its old one could look older than another chapter's build of
# the same crate, and Cargo would run that build instead of this chapter's code.
shutil.copytree(REPO / "tutorial/steps/11-animation", WORK, ignore=shutil.ignore_patterns("target"),
                copy_function=shutil.copy)
TARGET.mkdir(exist_ok=True)
os.symlink(TARGET, WORK / "target")
subprocess.run(["git", "init", "-q"], cwd=WORK, check=True)
SRC = WORK / "game/src"
CORE = WORK / "core/src"
MAIN, SOUND = (SRC / f"{name}.rs" for name in ["main", "sound"])
CARGO_TOML = WORK / "game/Cargo.toml"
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
# The SOUND button at the right of the top bar.
SWITCH = "432 68"


def at(index):
    """The middle of a tile, as `x y`."""
    row, column = divmod(index, 5)
    return f"{112 + 84 * column} {TOP + 84 * row}"


def taps(indices, start=2.5):
    """Script steps that tap each tile, 0.9 seconds apart. The pointer leaves
    the board after each tap."""
    steps = [f"2 move {OFF}"]
    for index in indices:
        steps += [f"{start:.2f} move {at(index)}", f"{start + 0.1:.2f} press", f"{start + 0.2:.2f} release",
                  f"{start + 0.22:.2f} move {OFF}"]
        start += 0.9
    return steps


def add_test(path, after, test):
    """Puts `test` into the tests module, after the line `after` ends."""
    edit(path, after, "\n" + test)


# Turn on sound.
CARGO_OLD = 'bevy = { version = "0.20.1", default-features = false, features = ["2d", "ui"] }\n'
CARGO_NEW = 'bevy = { version = "0.20.1", default-features = false, features = ["2d", "ui", "bevy_audio", "wav"] }\n'

# One note.
SOUND_A = """//! Sound. Every tap, win, loss and new board plays a short cue that the game
//! makes itself, and a switch in the top bar turns sound off and on.

use std::f64::consts::PI;

/// How many samples make one second of sound.
const SAMPLE_RATE: f64 = 44_100.0;

/// Seconds a note takes to swell to full volume. A note that starts at full
/// volume clicks.
const ATTACK: f64 = 0.003;

/// A note fades to 37% of its volume after this share of its length.
const DECAY: f64 = 0.4;

/// How loud a cue may get, as a share of the loudest sample there is. A mix
/// louder than this is scaled down to it, and then every mix is scaled by it
/// once more, so that no cue clips.
const HEADROOM: f64 = 0.85;

/// One note of a cue. Times in seconds, frequency in hertz.
struct Note {
    frequency: f64,
    start: f64,
    duration: f64,
    gain: f64,
}

/// A cue of one note.
fn single(frequency: f64, duration: f64, gain: f64) -> Vec<Note> {
    vec![Note {
        frequency,
        start: 0.0,
        duration,
        gain,
    }]
}

/// Mixes the notes into one wave, as 16-bit samples.
fn render(notes: &[Note]) -> Vec<i16> {
    let end = notes
        .iter()
        .map(|note| note.start + note.duration)
        .fold(0.0, f64::max);
    let mut mix = vec![0.0; (end * SAMPLE_RATE) as usize + 1];
    for note in notes {
        let first = (note.start * SAMPLE_RATE) as usize;
        let count = (note.duration * SAMPLE_RATE) as usize;
        for (n, slot) in mix.iter_mut().skip(first).take(count).enumerate() {
            let t = n as f64 / SAMPLE_RATE;
            let envelope = (t / ATTACK).min(1.0) * (-t / (note.duration * DECAY)).exp();
            let wave = (2.0 * PI * note.frequency * t).sin()
                + 0.3 * (4.0 * PI * note.frequency * t).sin()
                + 0.1 * (6.0 * PI * note.frequency * t).sin();
            *slot += wave * envelope * note.gain;
        }
    }
    let peak = mix.iter().map(|sample| sample.abs()).fold(0.0, f64::max);
    let scale = (HEADROOM / peak).min(1.0) * HEADROOM;
    mix.iter()
        .map(|sample| ((sample * scale).clamp(-1.0, 1.0) * f64::from(i16::MAX)) as i16)
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_note_starts_from_silence() {
        let samples = render(&single(392.0, 0.07, 0.8));
        assert_eq!(samples.len(), 3088);
        assert_eq!(samples[0], 0);
        assert!(samples[1].abs() < 50, "clicks in at {}", samples[1]);
    }
}
"""
MOD_SOUND = "mod sound;\n"
ATTACK_FACTOR = "(t / ATTACK).min(1.0) * "

# Cues.
PENTATONIC = """
/// Five notes from C upwards that sound well together, in hertz.
const PENTATONIC: [f64; 5] = [523.25, 587.33, 659.25, 783.99, 880.0];
"""
CUE = """/// Every sound the game can make.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Cue {
    Tap,
    /// A tap that cleared this many cells, 1 to 5.
    Zero(usize),
    Win,
    Fail,
    /// Walking into a new tier.
    Tier,
    /// A different board on the table.
    Deal,
}

const CUES: [Cue; 10] = [
    Cue::Tap,
    Cue::Zero(1),
    Cue::Zero(2),
    Cue::Zero(3),
    Cue::Zero(4),
    Cue::Zero(5),
    Cue::Win,
    Cue::Fail,
    Cue::Tier,
    Cue::Deal,
];
"""
NOTES = """
/// The notes that make up `cue`.
fn notes(cue: Cue) -> Vec<Note> {
    match cue {
        Cue::Tap => single(392.0, 0.07, 0.8),
        Cue::Zero(count) => PENTATONIC
            .iter()
            .take(count)
            .enumerate()
            .map(|(k, &frequency)| Note {
                frequency,
                start: k as f64 * 0.012,
                duration: 0.18 + 0.03 * k as f64,
                gain: 0.6,
            })
            .collect(),
        Cue::Win => run(
            &[523.25, 659.25, 783.99, 1046.5],
            Run {
                gap: 0.08,
                duration: 0.22,
                last_duration: 0.45,
                gain: 0.7,
            },
        ),
        Cue::Fail => run(
            &[220.0, 196.0, 164.81],
            Run {
                gap: 0.12,
                duration: 0.16,
                last_duration: 0.34,
                gain: 0.7,
            },
        ),
        Cue::Tier => run(
            &[523.25, 659.25, 783.99, 1046.5, 1318.5],
            Run {
                gap: 0.1,
                duration: 0.4,
                last_duration: 0.8,
                gain: 0.7,
            },
        ),
        Cue::Deal => (0..6)
            .map(|k| Note {
                frequency: 330.0 + 55.0 * k as f64,
                start: k as f64 * 0.03,
                duration: 0.07,
                gain: 0.35,
            })
            .collect(),
    }
}
"""
RUN = """
/// Notes played one after another, `gap` seconds apart. Each lasts
/// `duration` seconds, except the last, which rings for `last_duration`.
struct Run {
    gap: f64,
    duration: f64,
    last_duration: f64,
    gain: f64,
}

fn run(frequencies: &[f64], timing: Run) -> Vec<Note> {
    let last = frequencies.len() - 1;
    frequencies
        .iter()
        .enumerate()
        .map(|(i, &frequency)| Note {
            frequency,
            start: i as f64 * timing.gap,
            duration: if i == last {
                timing.last_duration
            } else {
                timing.duration
            },
            gain: timing.gain,
        })
        .collect()
}
"""
TEST_NOTE = """    #[test]
    fn a_note_starts_from_silence() {
        let samples = render(&single(392.0, 0.07, 0.8));
        assert_eq!(samples.len(), 3088);
        assert_eq!(samples[0], 0);
        assert!(samples[1].abs() < 50, "clicks in at {}", samples[1]);
    }
"""
TESTS_CUES = """    #[test]
    fn more_cleared_cells_stack_a_bigger_chord() {
        assert_eq!(notes(Cue::Zero(1)).len(), 1);
        let chord = notes(Cue::Zero(3));
        assert_eq!(chord.len(), 3);
        assert_eq!(chord[2].frequency, 659.25);
        assert_eq!(chord[2].start, 0.024);
    }

    #[test]
    fn a_cue_lasts_until_its_last_note_ends() {
        assert_eq!(render(&notes(Cue::Tap)).len(), 3088);
        assert_eq!(render(&notes(Cue::Deal)).len(), 9703);
        assert_eq!(render(&notes(Cue::Tier)).len(), 52921);
    }

    #[test]
    fn a_cue_starts_from_silence() {
        for cue in CUES {
            let samples = render(&notes(cue));
            assert_eq!(samples[0], 0, "{cue:?}");
            assert!(samples[1].abs() < 50, "{cue:?} clicks in at {}", samples[1]);
        }
    }
"""

# A WAV file.
USE_BEVY_D = "\nuse bevy::prelude::*;\n"
WAV = """
/// The samples as the bytes of a WAV file: a 44-byte header, then the
/// samples themselves.
fn wav(samples: &[i16]) -> Vec<u8> {
    let format_size: u32 = 16;
    let pcm: u16 = 1;
    let channels: u16 = 1;
    let rate = SAMPLE_RATE as u32;
    let bits: u16 = 16;
    let block_size = channels * bits / 8;
    let byte_rate = rate * u32::from(block_size);
    let data_size = samples.len() as u32 * u32::from(block_size);

    let mut bytes = Vec::new();
    bytes.extend_from_slice(b"RIFF");
    // The size of everything after this field: the rest of the header, and
    // the samples.
    bytes.extend_from_slice(&(36 + data_size).to_le_bytes());
    bytes.extend_from_slice(b"WAVE");
    bytes.extend_from_slice(b"fmt ");
    bytes.extend_from_slice(&format_size.to_le_bytes());
    bytes.extend_from_slice(&pcm.to_le_bytes());
    bytes.extend_from_slice(&channels.to_le_bytes());
    bytes.extend_from_slice(&rate.to_le_bytes());
    bytes.extend_from_slice(&byte_rate.to_le_bytes());
    bytes.extend_from_slice(&block_size.to_le_bytes());
    bytes.extend_from_slice(&bits.to_le_bytes());
    bytes.extend_from_slice(b"data");
    bytes.extend_from_slice(&data_size.to_le_bytes());
    for sample in samples {
        bytes.extend_from_slice(&sample.to_le_bytes());
    }
    bytes
}
"""
TESTS_USE_D = """    use bevy::audio::Source;

    use super::*;
"""
TEST_DECODE = """    #[test]
    fn bevy_reads_every_cue() {
        for cue in CUES {
            let samples = render(&notes(cue));
            let source = AudioSource {
                bytes: wav(&samples).into(),
            };
            let decoder = source.decoder();
            assert_eq!(decoder.sample_rate().get(), 44_100, "{cue:?}");
            assert_eq!(decoder.channels().get(), 1, "{cue:?}");
            assert_eq!(decoder.count(), samples.len(), "{cue:?}");
        }
    }
"""
CARGO_NO_WAV = 'bevy = { version = "0.20.1", default-features = false, features = ["2d", "ui", "bevy_audio"] }\n'

# A bank of sounds.
DERIVE_OLD = "#[derive(Clone, Copy, Debug, PartialEq, Eq)]\nenum Cue {\n"
DERIVE_NEW = "#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]\nenum Cue {\n"
USE_HASHMAP = "use std::collections::HashMap;\n"
USE_VOLUME = "use bevy::audio::Volume;\n"
PLAYBACK = """
/// Every sound plays at half volume, and despawns its entity when it ends.
const PLAYBACK: PlaybackSettings = PlaybackSettings::DESPAWN.with_volume(Volume::Linear(0.5));
"""
PLAY_BANK = """
/// Asks for a sound.
#[derive(Event, Clone, Copy)]
struct Play(Cue);

/// Every cue, rendered once, as an asset.
#[derive(Resource)]
struct Bank {
    sounds: HashMap<Cue, Handle<AudioSource>>,
}
"""
PLUGIN_E = """
pub fn plugin(app: &mut App) {
    app.add_systems(Startup, fill_bank).add_observer(play);
}
"""
FILL_PLAY_E = """
fn fill_bank(mut sources: ResMut<Assets<AudioSource>>, mut commands: Commands) {
    let mut sounds = HashMap::new();
    for cue in CUES {
        let bytes = wav(&render(&notes(cue)));
        let source = AudioSource {
            bytes: bytes.into(),
        };
        sounds.insert(cue, sources.add(source));
    }
    commands.insert_resource(Bank { sounds });
}

/// The only place a sound starts.
fn play(request: On<Play>, bank: Res<Bank>, mut commands: Commands) {
    if let Some(source) = bank.sounds.get(&request.0) {
        commands.spawn((AudioPlayer::new(source.clone()), PLAYBACK));
    }
}
"""
PLUGINS_ANIMATION = "        .add_plugins(animation::plugin)\n"
PLUGIN_SOUND = "        .add_plugins(sound::plugin)\n"

# Which cue.
USE_GAME_F = """use plus_out_core::{Board, Status};

use crate::game::{Dealt, Game, Tapped};
"""
CUE_FOR = """
/// The cue for a tap that left the board in `status` and cleared `cleared`
/// cells. A win or a loss is the only sound its tap makes.
fn cue_for(status: Status, cleared: usize) -> Cue {
    match status {
        Status::Won => Cue::Win,
        Status::Failed => Cue::Fail,
        Status::Playing => match cleared {
            0 => Cue::Tap,
            count => Cue::Zero(count),
        },
    }
}
"""
PLUGIN_F = """pub fn plugin(app: &mut App) {
    app.add_systems(Startup, fill_bank)
        .add_observer(play)
        .add_observer(on_tapped)
        .add_observer(on_dealt);
}
"""
OBSERVERS_F = """
fn on_tapped(tapped: On<Tapped>, game: Res<Game>, mut commands: Commands) {
    let session = game.session();
    // A tap adds 1 to its plus, so a cell of it that is 0 now was 3.
    let cleared = Board::group(tapped.index)
        .into_iter()
        .filter(|&index| session.board().cell(index) == 0)
        .count();
    commands.trigger(Play(cue_for(session.status(), cleared)));
}

fn on_dealt(dealt: On<Dealt>, mut commands: Commands) {
    let cue = if dealt.new_tier.is_some() {
        Cue::Tier
    } else {
        Cue::Deal
    };
    commands.trigger(Play(cue));
}
"""
TEST_CUE_FOR = """    #[test]
    fn a_tap_plays_one_cue_and_a_win_or_a_loss_replaces_it() {
        assert_eq!(cue_for(Status::Playing, 0), Cue::Tap);
        assert_eq!(cue_for(Status::Playing, 1), Cue::Zero(1));
        assert_eq!(cue_for(Status::Playing, 3), Cue::Zero(3));
        assert_eq!(cue_for(Status::Won, 0), Cue::Win);
        assert_eq!(cue_for(Status::Won, 3), Cue::Win);
        assert_eq!(cue_for(Status::Failed, 1), Cue::Fail);
    }
"""

# A switch.
USE_CRATE_G = """use crate::buttons::{self, Activate, Look};
use crate::game::{Dealt, Game, Tapped};
use crate::page::{self, Area, Page};
use crate::theme::Fonts;
"""
SOUND_SWITCH = """
/// Whether sound is on. It starts on.
#[derive(Resource)]
struct Sound {
    on: bool,
}

impl Default for Sound {
    fn default() -> Sound {
        Sound { on: true }
    }
}

/// The SOUND button in the top bar.
#[derive(Component)]
struct Switch;
"""
PLAY_OLD = """/// The only place a sound starts.
fn play(request: On<Play>, bank: Res<Bank>, mut commands: Commands) {
    if let Some(source) = bank.sounds.get(&request.0) {
"""
PLAY_NEW = """/// The only place a sound starts. Does nothing while sound is off.
fn play(request: On<Play>, sound: Res<Sound>, bank: Res<Bank>, mut commands: Commands) {
    if !sound.on {
        return;
    }
    if let Some(source) = bank.sounds.get(&request.0) {
"""
LABEL = """
fn label(sound: &Sound) -> &str {
    if sound.on { "SOUND ON" } else { "SOUND OFF" }
}
"""
PLUGIN_G = """pub fn plugin(app: &mut App) {
    app.init_resource::<Sound>()
        .add_systems(Startup, (fill_bank, spawn_switch))
        .add_systems(
            Update,
            (key, label_switch.run_if(resource_changed::<Sound>)),
        )
        .add_observer(play)
        .add_observer(on_tapped)
        .add_observer(on_dealt)
        .add_observer(click_switch);
}
"""
SWITCH_G = """
/// The switch: a button at the right of the top bar.
fn spawn_switch(
    mut commands: Commands,
    page: Single<Entity, With<Page>>,
    sound: Res<Sound>,
    fonts: Res<Fonts>,
) {
    commands.spawn((
        page::third(Area::TopBar, JustifySelf::End),
        ChildOf(*page),
        children![(Switch, buttons::pill(label(&sound), Look::Quiet, &fonts))],
    ));
}

fn click_switch(click: On<Activate>, switches: Query<(), With<Switch>>, mut sound: ResMut<Sound>) {
    if switches.contains(click.event_target()) {
        sound.on = !sound.on;
    }
}

fn key(keys: Res<ButtonInput<KeyCode>>, mut sound: ResMut<Sound>) {
    if keys.just_pressed(KeyCode::KeyM) {
        sound.on = !sound.on;
    }
}

/// The word on a pill is a `Text` on one of its children.
fn label_switch(
    sound: Res<Sound>,
    switch: Single<&Children, With<Switch>>,
    mut texts: Query<&mut Text>,
) {
    for child in switch.iter() {
        if let Ok(mut text) = texts.get_mut(child) {
            text.0 = label(&sound).to_string();
        }
    }
}
"""

# Tests with a world.
TESTS_USE_H = """    use bevy::audio::Source;
    use bevy::ecs::system::RunSystemOnce;

    use super::*;
    use crate::game::Action;
    use crate::game::testing::{send, table};
"""
WORLD_TESTS = """    /// A table with the sound's observers, and its bank filled.
    fn with_sound() -> World {
        let mut world = table();
        world.init_resource::<Sound>();
        world.init_resource::<Assets<AudioSource>>();
        world.run_system_once(fill_bank).unwrap();
        world.add_observer(play);
        world.add_observer(on_tapped);
        world.add_observer(on_dealt);
        world
    }

    /// The cue of every sound that started.
    fn playing(world: &mut World) -> Vec<Cue> {
        let mut players = world.query::<&AudioPlayer>();
        let bank = world.resource::<Bank>();
        players
            .iter(world)
            .map(|player| {
                let (cue, _) = bank
                    .sounds
                    .iter()
                    .find(|(_, source)| **source == player.0)
                    .unwrap();
                *cue
            })
            .collect()
    }

    #[test]
    fn a_tap_plays_one_sound() {
        let mut world = with_sound();
        // On board 1 the top left tile and its neighbours are 0, so this tap
        // clears nothing.
        send(&mut world, Action::Tap(0));
        assert_eq!(playing(&mut world), [Cue::Tap]);
    }

    #[test]
    fn the_winning_tap_plays_only_the_win() {
        let mut world = with_sound();
        let solution = world.resource::<Game>().session().puzzle().solution.clone();
        for &index in &solution {
            send(&mut world, Action::Tap(index));
        }
        let heard = playing(&mut world);
        assert_eq!(heard.len(), solution.len());
        assert!(!heard.contains(&Cue::Tap));
        assert_eq!(heard.iter().filter(|&&cue| cue == Cue::Win).count(), 1);
    }

    #[test]
    fn nothing_plays_while_sound_is_off() {
        let mut world = with_sound();
        world.insert_resource(Sound { on: false });
        send(&mut world, Action::Tap(0));
        assert!(playing(&mut world).is_empty());
    }
"""
INIT_ASSETS = "        world.init_resource::<Assets<AudioSource>>();\n"

# Make it yours.
DEFAULT_ON = """impl Default for Sound {
    fn default() -> Sound {
        Sound { on: true }
    }
}
"""
DEFAULT_OFF = """impl Default for Sound {
    fn default() -> Sound {
        Sound { on: false }
    }
}
"""
WITH_SOUND_ON = "        world.insert_resource(Sound { on: true });\n"
TIER_OLD = "            &[523.25, 659.25, 783.99, 1046.5, 1318.5],\n"
TIER_NEW = "            &[523.25, 659.25, 783.99, 1046.5, 1318.5, 1568.0],\n"
TIER_TEST_OLD = "        assert_eq!(render(&notes(Cue::Tier)).len(), 52921);\n"
TIER_TEST_NEW = "        assert_eq!(render(&notes(Cue::Tier)).len(), 57331);\n"


# Turn on sound.
replace(CARGO_TOML, CARGO_OLD, CARGO_NEW)
run("build-audio", "cargo", "build")

# One note.
SOUND.write_text(SOUND_A)
edit(MAIN, "mod theme;\n", MOD_SOUND, before=True)
formatted()
run("test-note", "cargo", "test", "sound")
snapshot("a-note")
kept = SOUND.read_text()
replace(SOUND, ATTACK_FACTOR, "")
run("test-no-attack", "cargo", "test", "sound")
SOUND.write_text(kept)

# Cues.
edit(SOUND, "const HEADROOM: f64 = 0.85;\n", PENTATONIC)
edit(SOUND, "/// One note of a cue.", CUE + "\n", before=True)
edit(SOUND, "    gain: f64,\n}\n", NOTES)
edit(SOUND, "        gain,\n    }]\n}\n", RUN)
replace(SOUND, TEST_NOTE, TESTS_CUES)
formatted()
run("test-cues", "cargo", "test", "sound")
snapshot("b-cues")

# A WAV file.
edit(SOUND, "use std::f64::consts::PI;\n", USE_BEVY_D)
edit(SOUND, "\n#[cfg(test)]", WAV, before=True)
replace(SOUND, "    use super::*;\n", TESTS_USE_D)
add_test(SOUND, "            assert!(samples[1].abs() < 50, \"{cue:?} clicks in at {}\", samples[1]);\n        }\n    }\n",
         TEST_DECODE)
formatted()
run("test-wav", "cargo", "test", "sound")
snapshot("c-wav")
replace(CARGO_TOML, CARGO_NEW, CARGO_NO_WAV)
run("test-no-wav", "cargo", "test", "sound")
replace(CARGO_TOML, CARGO_NO_WAV, CARGO_NEW)

# A bank of sounds.
replace(SOUND, DERIVE_OLD, DERIVE_NEW)
edit(SOUND, "use std::f64::consts::PI;\n", USE_HASHMAP, before=True)
edit(SOUND, "use bevy::prelude::*;\n", USE_VOLUME, before=True)
edit(SOUND, "const HEADROOM: f64 = 0.85;\n", PLAYBACK)
edit(SOUND, "    bytes\n}\n", PLAY_BANK + PLUGIN_E + FILL_PLAY_E)
edit(MAIN, PLUGINS_ANIMATION, PLUGIN_SOUND)
formatted()
run("build-bank", "cargo", "build")
snapshot("d-bank")

# Which cue.
edit(SOUND, "use bevy::prelude::*;\n", USE_GAME_F)
edit(SOUND, "    sounds: HashMap<Cue, Handle<AudioSource>>,\n}\n", CUE_FOR)
replace(SOUND, PLUGIN_E.lstrip("\n"), PLUGIN_F)
edit(SOUND, "        commands.spawn((AudioPlayer::new(source.clone()), PLAYBACK));\n    }\n}\n", OBSERVERS_F)
add_test(SOUND, "            assert_eq!(decoder.count(), samples.len(), \"{cue:?}\");\n        }\n    }\n", TEST_CUE_FOR)
formatted()
run("test-cue-for", "cargo", "test", "sound")
run("build-cue-for", "cargo", "build")
snapshot("e-cue-for")
play("play-cues", ", ".join(taps(BOARD_1) + ["5.5 key KeyN", "7 quit"]))

# A switch.
replace(SOUND, "use crate::game::{Dealt, Game, Tapped};\n", USE_CRATE_G)
edit(SOUND, "    sounds: HashMap<Cue, Handle<AudioSource>>,\n}\n", SOUND_SWITCH)
replace(SOUND, PLAY_OLD, PLAY_NEW)
edit(SOUND, "            count => Cue::Zero(count),\n        },\n    }\n}\n", LABEL)
replace(SOUND, PLUGIN_F, PLUGIN_G)
edit(SOUND, "    commands.trigger(Play(cue));\n}\n", SWITCH_G)
formatted()
run("build-switch", "cargo", "build")
snapshot("f-switch")
play("play-switch", ", ".join(taps([4]) + ["3.8 shot 12-sound", f"4 move {SWITCH}", "4.1 press", "4.2 release",
                                            f"4.22 move {OFF}", "4.6 shot 12-sound-off", "4.8 key KeyM",
                                            "5.1 shot x-sound-on-again", "5.3 quit"]))

# Tests with a world.
replace(SOUND, TESTS_USE_D, TESTS_USE_H)
add_test(SOUND, "        assert_eq!(cue_for(Status::Failed, 1), Cue::Fail);\n    }\n", WORLD_TESTS)
formatted()
run("test-world", "cargo", "test", "sound")
snapshot("g-world")
replace(SOUND, INIT_ASSETS, "")
run("test-no-assets", "cargo", "test", "sound")
edit(SOUND, "        world.init_resource::<Sound>();\n", INIT_ASSETS)

# Tidy up.
run("fmt-check", "cargo", "fmt", "--check")
run("clippy", "cargo", "clippy")
run("test", "cargo", "test")

FILES = ["Cargo.toml", "Cargo.lock", "core/src/lib.rs", "core/src/tier.rs", "core/src/puzzle.rs",
         "core/src/progress.rs", "core/src/session.rs", "game/Cargo.toml", "game/src/main.rs",
         "game/src/game.rs", "game/src/theme.rs", "game/src/page.rs", "game/src/board.rs", "game/src/input.rs",
         "game/src/hud.rs", "game/src/keys.rs", "game/src/hint.rs", "game/src/buttons.rs", "game/src/controls.rs",
         "game/src/screens.rs", "game/src/boards.rs", "game/src/banner.rs", "game/src/animation.rs",
         "game/src/sound.rs", "game/assets/fonts/Fredoka-Variable.ttf", "game/assets/fonts/OFL.txt"]
if WRITE_STEP:
    shutil.rmtree(STEP, ignore_errors=True)
    shutil.copytree(WORK, STEP, ignore=shutil.ignore_patterns("target", ".git"), symlinks=True)
    print("wrote", STEP)
for name in FILES:
    print(name, "matches the step folder:", (WORK / name).read_bytes() == (STEP / name).read_bytes())

# Make it yours, both answers, then put the files back.
replace(SOUND, DEFAULT_ON, DEFAULT_OFF)
run("challenge-silence", "cargo", "test", "sound")
replace(SOUND, "        world.init_resource::<Sound>();\n", WITH_SOUND_ON)
formatted()
run("challenge-silence-fixed", "cargo", "test", "sound")
play("play-silence", f"2 move {OFF}, 2.5 shot x-silence, 3 quit")
replace(SOUND, WITH_SOUND_ON, "        world.init_resource::<Sound>();\n")
replace(SOUND, DEFAULT_OFF, DEFAULT_ON)
replace(SOUND, TIER_OLD, TIER_NEW)
formatted()
run("challenge-tier", "cargo", "test", "sound")
replace(SOUND, TIER_TEST_OLD, TIER_TEST_NEW)
run("challenge-tier-fixed", "cargo", "test", "sound")
replace(SOUND, TIER_TEST_NEW, TIER_TEST_OLD)
replace(SOUND, TIER_NEW, TIER_OLD)
