//! Sound. Every tap, win, loss and new board plays a short cue that the game
//! makes itself, and a switch in the top bar turns sound off and on.

use std::collections::HashMap;
use std::f64::consts::PI;

use bevy::audio::Volume;
use bevy::prelude::*;
use plus_out_core::{Board, Status};

use crate::buttons::{self, Activate, Look};
use crate::game::{Dealt, Game, Tapped};
use crate::page::{self, Area, Page};
use crate::theme::Fonts;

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

/// Every sound plays at half volume, and despawns its entity when it ends.
const PLAYBACK: PlaybackSettings = PlaybackSettings::DESPAWN.with_volume(Volume::Linear(0.5));

/// Five notes from C upwards that sound well together, in hertz.
const PENTATONIC: [f64; 5] = [523.25, 587.33, 659.25, 783.99, 880.0];

/// Every sound the game can make.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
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

/// One note of a cue. Times in seconds, frequency in hertz.
struct Note {
    frequency: f64,
    start: f64,
    duration: f64,
    gain: f64,
}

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

/// A cue of one note.
fn single(frequency: f64, duration: f64, gain: f64) -> Vec<Note> {
    vec![Note {
        frequency,
        start: 0.0,
        duration,
        gain,
    }]
}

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

/// Asks for a sound.
#[derive(Event, Clone, Copy)]
struct Play(Cue);

/// Every cue, rendered once, as an asset.
#[derive(Resource)]
struct Bank {
    sounds: HashMap<Cue, Handle<AudioSource>>,
}

/// Whether sound is on. It starts on.
#[derive(Resource)]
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

/// The SOUND button in the top bar.
#[derive(Component)]
struct Switch;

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

fn label(sound: &Sound) -> &str {
    if sound.on { "SOUND ON" } else { "SOUND OFF" }
}

pub fn plugin(app: &mut App) {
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

/// The only place a sound starts. Does nothing while sound is off.
fn play(request: On<Play>, sound: Res<Sound>, bank: Res<Bank>, mut commands: Commands) {
    if !sound.on {
        return;
    }
    if let Some(source) = bank.sounds.get(&request.0) {
        commands.spawn((AudioPlayer::new(source.clone()), PLAYBACK));
    }
}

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

#[cfg(test)]
mod tests {
    use bevy::audio::Source;
    use bevy::ecs::system::RunSystemOnce;

    use super::*;
    use crate::game::Action;
    use crate::game::testing::{send, table};

    #[test]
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

    #[test]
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

    #[test]
    fn a_tap_plays_one_cue_and_a_win_or_a_loss_replaces_it() {
        assert_eq!(cue_for(Status::Playing, 0), Cue::Tap);
        assert_eq!(cue_for(Status::Playing, 1), Cue::Zero(1));
        assert_eq!(cue_for(Status::Playing, 3), Cue::Zero(3));
        assert_eq!(cue_for(Status::Won, 0), Cue::Win);
        assert_eq!(cue_for(Status::Won, 3), Cue::Win);
        assert_eq!(cue_for(Status::Failed, 1), Cue::Fail);
    }

    /// A table with the sound's observers, and its bank filled.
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
}
