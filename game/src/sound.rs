//! Sound. A short synthesized cue for each moment of the game, and the SOUND
//! switch in the top bar.
//!
//! This is the "audio" module. `AudioPlayer`, `AudioSource`,
//! `PlaybackSettings` and `Volume` appear here and nowhere else. A module
//! that wants a sound writes
//!
//!     commands.trigger(Play(Cue::Star(2)));
//!
//! and it plays unless the player has turned sound off with the switch or
//! the M key. Taps and deals need no such line. This module listens for
//! `Tapped` and `Dealt` itself.
//!
//! There are no sound files. Each cue is a few notes, rendered once at
//! startup into WAV bytes. Bevy's `Pitch` plays a bare sine wave, which has
//! no overtones and no decay.
//!
//! Hides: the notes of each cue, synthesis, the WAV format, playback
//! entities, the on/off check.

use std::collections::HashMap;
use std::f64::consts::PI;

use bevy::audio::Volume;
use bevy::prelude::*;
use plus_out_core::{Status, TapOutcome};

use crate::buttons::{self, Activate, Look};
use crate::game::{Dealt, Tapped};
use crate::page::{self, Area, Page};
use crate::theme::Fonts;

const SAMPLE_RATE: f64 = 44_100.0;

/// Seconds a note takes to swell to full volume. A note that starts at full volume clicks.
const ATTACK: f64 = 0.003;

/// A note fades to 37% of its volume after this share of its length.
const DECAY: f64 = 0.4;

/// Headroom, as a share of full scale. A mix louder than this is scaled down to
/// it, and then every mix is scaled by it again, so no cue clips.
const HEADROOM: f64 = 0.85;

const PLAYBACK: PlaybackSettings = PlaybackSettings::DESPAWN.with_volume(Volume::Linear(0.5));

const PENTATONIC: [f64; 5] = [523.25, 587.33, 659.25, 783.99, 880.0];

/// Every sound the game can make.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum Cue {
    Tap,
    /// A tap that brought this many cells to zero, 1 to 5. Larger counts play as 5.
    Zero(usize),
    Win,
    Fail,
    /// The first, second or third star appearing, numbered 1 to 3.
    Star(usize),
    Perfect,
    /// Walking into a new tier.
    Tier,
    /// A different board on the table.
    Deal,
}

const CUES: [Cue; 14] = [
    Cue::Tap,
    Cue::Zero(1),
    Cue::Zero(2),
    Cue::Zero(3),
    Cue::Zero(4),
    Cue::Zero(5),
    Cue::Win,
    Cue::Fail,
    Cue::Star(1),
    Cue::Star(2),
    Cue::Star(3),
    Cue::Perfect,
    Cue::Tier,
    Cue::Deal,
];

/// Ask for a sound. Does nothing while sound is off.
#[derive(Event, Clone, Copy, Debug)]
pub struct Play(pub Cue);

/// Whether sound is on. On unless the player turns it off.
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

/// The rendered cues, one `AudioSource` each.
#[derive(Resource)]
struct Bank {
    sounds: HashMap<Cue, Handle<AudioSource>>,
}

/// The SOUND pill in the top bar.
#[derive(Component)]
struct Switch;

/// One note of a cue. Times in seconds, frequency in hertz.
#[derive(Debug)]
struct Note {
    frequency: f64,
    start: f64,
    duration: f64,
    gain: f64,
}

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
        Cue::Star(1) => single(659.25, 0.24, 0.8),
        Cue::Star(2) => single(783.99, 0.24, 0.8),
        Cue::Star(_) => single(987.77, 0.32, 0.8),
        Cue::Perfect => run(
            &[1046.5, 1318.5, 1568.0, 2093.0],
            Run {
                gap: 0.07,
                duration: 0.25,
                last_duration: 0.6,
                gain: 0.6,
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
    let final_index = frequencies.len() - 1;
    frequencies
        .iter()
        .enumerate()
        .map(|(i, &frequency)| Note {
            frequency,
            start: i as f64 * timing.gap,
            duration: if i == final_index {
                timing.last_duration
            } else {
                timing.duration
            },
            gain: timing.gain,
        })
        .collect()
}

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
    // The size of everything after this field, which is the rest of the header and the data.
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

fn cue_for(outcome: &TapOutcome) -> Cue {
    match outcome.status {
        Status::Won => Cue::Win,
        Status::Failed => Cue::Fail,
        Status::Playing => match outcome.became_zero.len() {
            0 => Cue::Tap,
            zeros => Cue::Zero(zeros),
        },
    }
}

fn label(sound: &Sound) -> &str {
    if sound.is_on() {
        "SOUND ON"
    } else {
        "SOUND OFF"
    }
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

fn fill_bank(mut commands: Commands, mut sources: ResMut<Assets<AudioSource>>) {
    let sounds = CUES
        .into_iter()
        .map(|cue| {
            let bytes = wav(&render(&notes(cue))).into();
            (cue, sources.add(AudioSource { bytes }))
        })
        .collect();
    commands.insert_resource(Bank { sounds });
}

/// The only place a sound starts.
fn play(request: On<Play>, sound: Res<Sound>, bank: Res<Bank>, mut commands: Commands) {
    if !sound.is_on() {
        return;
    }
    let cue = match request.0 {
        Cue::Zero(count) => Cue::Zero(count.min(5)),
        cue => cue,
    };
    if let Some(source) = bank.sounds.get(&cue) {
        commands.spawn((AudioPlayer::new(source.clone()), PLAYBACK));
    }
}

fn on_tapped(tapped: On<Tapped>, mut commands: Commands) {
    commands.trigger(Play(cue_for(&tapped.0)));
}

fn on_dealt(dealt: On<Dealt>, mut commands: Commands) {
    let cue = if dealt.new_tier.is_some() {
        Cue::Tier
    } else {
        Cue::Deal
    };
    commands.trigger(Play(cue));
}

fn spawn_switch(
    mut commands: Commands,
    page: Single<Entity, With<Page>>,
    sound: Res<Sound>,
    fonts: Res<Fonts>,
) {
    commands.spawn((
        Node {
            justify_self: JustifySelf::End,
            ..page::area(Area::TopBar)
        },
        ChildOf(*page),
        // Quiet in both states. A lime pill means the next thing to do.
        children![(Switch, buttons::pill(label(&sound), Look::Quiet, &fonts))],
    ));
}

fn click_switch(click: On<Activate>, switches: Query<(), With<Switch>>, mut sound: ResMut<Sound>) {
    if switches.contains(click.entity) {
        sound.on = !sound.on;
    }
}

fn key(keys: Res<ButtonInput<KeyCode>>, mut sound: ResMut<Sound>) {
    if keys.just_pressed(KeyCode::KeyM) {
        sound.on = !sound.on;
    }
}

/// The words on a pill are a `Text` on one of its children.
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
    use bevy::audio::{PlaybackMode, Source};
    use bevy::ecs::system::RunSystemOnce;
    use plus_out_core::CELL_COUNT;

    use super::*;
    use crate::game::{Action, Game, testing};

    fn outcome(became_zero: &[usize], status: Status) -> TapOutcome {
        TapOutcome {
            index: 12,
            affected: vec![7, 11, 12, 13, 17],
            became_zero: became_zero.to_vec(),
            status,
        }
    }

    #[test]
    fn a_tap_plays_one_cue_and_a_win_or_fail_replaces_it() {
        assert_eq!(cue_for(&outcome(&[], Status::Playing)), Cue::Tap);
        assert_eq!(cue_for(&outcome(&[12], Status::Playing)), Cue::Zero(1));
        assert_eq!(
            cue_for(&outcome(&[7, 11, 13], Status::Playing)),
            Cue::Zero(3)
        );
        assert_eq!(cue_for(&outcome(&[], Status::Won)), Cue::Win);
        assert_eq!(cue_for(&outcome(&[7, 11, 12], Status::Won)), Cue::Win);
        assert_eq!(cue_for(&outcome(&[], Status::Failed)), Cue::Fail);
        assert_eq!(cue_for(&outcome(&[12], Status::Failed)), Cue::Fail);
    }

    fn assert_notes(cue: Cue, expected: &[(f64, f64, f64, f64)]) {
        let notes = notes(cue);
        assert_eq!(notes.len(), expected.len(), "{cue:?}");
        for (note, &(frequency, start, duration, gain)) in notes.iter().zip(expected) {
            let near = |a: f64, b: f64| (a - b).abs() < 1e-9;
            assert!(near(note.frequency, frequency), "{cue:?} {note:?}");
            assert!(near(note.start, start), "{cue:?} {note:?}");
            assert!(near(note.duration, duration), "{cue:?} {note:?}");
            assert!(near(note.gain, gain), "{cue:?} {note:?}");
        }
    }

    #[test]
    fn more_zeros_stack_a_bigger_chord() {
        assert_notes(Cue::Zero(1), &[(523.25, 0.0, 0.18, 0.6)]);
        assert_notes(
            Cue::Zero(3),
            &[
                (523.25, 0.0, 0.18, 0.6),
                (587.33, 0.012, 0.21, 0.6),
                (659.25, 0.024, 0.24, 0.6),
            ],
        );
        assert_eq!(notes(Cue::Zero(5)).len(), 5);
        assert_eq!(notes(Cue::Zero(5))[4].frequency, 880.0);
    }

    #[test]
    fn a_deal_is_six_quiet_rising_notes() {
        assert_notes(
            Cue::Deal,
            &[
                (330.0, 0.0, 0.07, 0.35),
                (385.0, 0.03, 0.07, 0.35),
                (440.0, 0.06, 0.07, 0.35),
                (495.0, 0.09, 0.07, 0.35),
                (550.0, 0.12, 0.07, 0.35),
                (605.0, 0.15, 0.07, 0.35),
            ],
        );
    }

    #[test]
    fn a_win_rises_and_rings_out_on_its_last_note() {
        assert_notes(
            Cue::Win,
            &[
                (523.25, 0.0, 0.22, 0.7),
                (659.25, 0.08, 0.22, 0.7),
                (783.99, 0.16, 0.22, 0.7),
                (1046.5, 0.24, 0.45, 0.7),
            ],
        );
    }

    fn loudest(samples: &[i16]) -> i16 {
        samples.iter().map(|sample| sample.abs()).max().unwrap()
    }

    const CEILING: i16 = (0.85 * 0.85 * 32767.0) as i16;

    // The lengths and peaks below are the iOS app's own, worked out with the
    // same f64 arithmetic as `Feedback.wav(for:)`.

    #[test]
    fn a_cue_lasts_until_its_last_note_ends() {
        assert_eq!(render(&notes(Cue::Tap)).len(), 3088);
        assert_eq!(render(&notes(Cue::Deal)).len(), 9703);
        // 0.69 seconds times 44 100 lands a hair under 30 429 in f64.
        assert_eq!(render(&notes(Cue::Win)).len(), 30429);
        assert_eq!(render(&notes(Cue::Tier)).len(), 52921);
    }

    #[test]
    fn loud_cues_share_one_peak_and_quiet_cues_stay_quiet() {
        for cue in CUES {
            assert!(loudest(&render(&notes(cue))) <= CEILING, "{cue:?}");
        }
        assert_eq!(loudest(&render(&notes(Cue::Win))), CEILING);
        assert_eq!(loudest(&render(&notes(Cue::Zero(5)))), CEILING);
        assert_eq!(loudest(&render(&notes(Cue::Tap))), 22374);
        assert_eq!(loudest(&render(&notes(Cue::Deal))), 13065);
    }

    #[test]
    fn a_cue_starts_from_silence() {
        for cue in CUES {
            let samples = render(&notes(cue));
            assert_eq!(samples[0], 0, "{cue:?}");
            assert!(samples[1].abs() < 50, "{cue:?} clicks in at {}", samples[1]);
        }
    }

    fn u16_at(bytes: &[u8], at: usize) -> u16 {
        u16::from_le_bytes([bytes[at], bytes[at + 1]])
    }

    fn u32_at(bytes: &[u8], at: usize) -> u32 {
        u32::from_le_bytes([bytes[at], bytes[at + 1], bytes[at + 2], bytes[at + 3]])
    }

    #[test]
    fn the_header_describes_mono_16_bit_samples_at_44_100() {
        let samples = render(&notes(Cue::Tap));
        let bytes = wav(&samples);
        assert_eq!(bytes.len(), 44 + 2 * samples.len());
        assert_eq!(&bytes[0..4], b"RIFF");
        assert_eq!(u32_at(&bytes, 4) as usize, bytes.len() - 8);
        assert_eq!(&bytes[8..16], b"WAVEfmt ");
        assert_eq!(u32_at(&bytes, 16), 16, "format block size");
        assert_eq!(u16_at(&bytes, 20), 1, "PCM");
        assert_eq!(u16_at(&bytes, 22), 1, "channels");
        assert_eq!(u32_at(&bytes, 24), 44_100, "samples per second");
        assert_eq!(u32_at(&bytes, 28), 88_200, "bytes per second");
        assert_eq!(u16_at(&bytes, 32), 2, "bytes per sample");
        assert_eq!(u16_at(&bytes, 34), 16, "bits per sample");
        assert_eq!(&bytes[36..40], b"data");
        assert_eq!(u32_at(&bytes, 40) as usize, 2 * samples.len());
        let at = 44 + 2 * 100;
        assert_eq!(i16::from_le_bytes([bytes[at], bytes[at + 1]]), samples[100]);
    }

    #[test]
    fn bevy_decodes_every_cue() {
        for cue in CUES {
            let samples = render(&notes(cue));
            let decoder = AudioSource {
                bytes: wav(&samples).into(),
            }
            .decoder();
            assert_eq!(decoder.sample_rate().get(), 44_100, "{cue:?}");
            assert_eq!(decoder.channels().get(), 1, "{cue:?}");
            assert_eq!(decoder.count(), samples.len(), "{cue:?}");
        }
    }

    fn add_sound(world: &mut World) {
        world.init_resource::<Sound>();
        world.init_resource::<Assets<AudioSource>>();
        world.run_system_once(fill_bank).expect("the bank fills");
        world.add_observer(play);
        world.add_observer(on_tapped);
        world.add_observer(on_dealt);
    }

    fn playing(world: &mut World) -> Vec<Cue> {
        let mut players = world.query::<(&AudioPlayer, &PlaybackSettings)>();
        let bank = world.resource::<Bank>();
        players
            .iter(world)
            .map(|(player, settings)| {
                assert!(matches!(settings.mode, PlaybackMode::Despawn));
                assert_eq!(settings.volume, Volume::Linear(0.5));
                let (cue, _) = bank
                    .sounds
                    .iter()
                    .find(|(_, source)| **source == player.0)
                    .expect("every sound comes from the bank");
                *cue
            })
            .collect()
    }

    fn tap_that_zeroes_nothing(world: &World) -> usize {
        let session = world.resource::<Game>().session().clone();
        (0..CELL_COUNT)
            .find(|&index| {
                let outcome = session.clone().tap(index).expect("the board is in play");
                outcome.became_zero.is_empty() && outcome.status == Status::Playing
            })
            .expect("some tap zeroes nothing")
    }

    #[test]
    fn a_tap_plays_one_sound() {
        let mut world = testing::table();
        add_sound(&mut world);
        let index = tap_that_zeroes_nothing(&world);
        testing::send(&mut world, Action::Tap(index));
        assert_eq!(playing(&mut world), [Cue::Tap]);
    }

    #[test]
    fn a_winning_tap_plays_only_the_win() {
        let mut world = testing::table();
        let mut taps = testing::winning_taps();
        let last = taps.pop().expect("a board takes at least one tap");
        for tap in taps {
            testing::send(&mut world, tap);
        }
        add_sound(&mut world);
        testing::send(&mut world, last);
        assert_eq!(world.resource::<Game>().session().status(), Status::Won);
        assert_eq!(playing(&mut world), [Cue::Win]);
    }

    #[test]
    fn nothing_plays_while_sound_is_off() {
        let mut world = testing::table();
        add_sound(&mut world);
        world.insert_resource(Sound::new(false));
        let index = tap_that_zeroes_nothing(&world);
        testing::send(&mut world, Action::Tap(index));
        assert!(playing(&mut world).is_empty());
    }

    #[test]
    fn undo_hint_and_restart_are_silent() {
        let mut world = testing::table();
        testing::send(&mut world, Action::Tap(0));
        testing::send(&mut world, Action::Tap(1));
        add_sound(&mut world);
        for action in [Action::Hint, Action::Undo, Action::Restart] {
            assert!(world.resource::<Game>().allows(action), "{action:?}");
            testing::send(&mut world, action);
        }
        assert!(playing(&mut world).is_empty());
    }

    #[test]
    fn a_new_board_plays_the_deal() {
        let mut world = testing::table();
        testing::clear(&mut world, 3);
        add_sound(&mut world);
        testing::send(&mut world, Action::NextBoard);
        assert_eq!(world.resource::<Game>().session().puzzle().number, 2);
        assert_eq!(playing(&mut world), [Cue::Deal]);
    }

    #[test]
    fn a_new_tier_plays_the_tier_instead_of_the_deal() {
        let mut world = testing::table();
        testing::clear_up_to(&mut world, 15, 3);
        add_sound(&mut world);
        testing::send(&mut world, Action::NextBoard);
        assert_eq!(world.resource::<Game>().session().puzzle().number, 16);
        assert_eq!(playing(&mut world), [Cue::Tier]);
    }

    fn heard_after(cue: Cue) -> Vec<Cue> {
        let mut world = World::new();
        add_sound(&mut world);
        world.trigger(Play(cue));
        world.flush();
        playing(&mut world)
    }

    #[test]
    fn every_cue_has_a_sound() {
        let cues = [
            Cue::Tap,
            Cue::Zero(1),
            Cue::Zero(2),
            Cue::Zero(3),
            Cue::Zero(4),
            Cue::Zero(5),
            Cue::Win,
            Cue::Fail,
            Cue::Star(1),
            Cue::Star(2),
            Cue::Star(3),
            Cue::Perfect,
            Cue::Tier,
            Cue::Deal,
        ];
        for cue in cues {
            assert_eq!(heard_after(cue), [cue]);
        }
    }

    #[test]
    fn a_zero_count_above_five_plays_as_five() {
        assert_eq!(heard_after(Cue::Zero(7)), [Cue::Zero(5)]);
    }

    #[test]
    fn the_switch_says_whether_sound_is_on() {
        let mut world = World::new();
        world.insert_resource(Sound::new(false));
        let words = world.spawn(Text::new("SOUND ON")).id();
        world.spawn(Switch).add_child(words);
        world.run_system_once(label_switch).unwrap();
        assert_eq!(world.get::<Text>(words).unwrap().0, "SOUND OFF");

        world.insert_resource(Sound::new(true));
        world.run_system_once(label_switch).unwrap();
        assert_eq!(world.get::<Text>(words).unwrap().0, "SOUND ON");
    }

    #[test]
    fn m_turns_sound_off_and_on_without_marking_idle_frames() {
        let mut world = World::new();
        world.init_resource::<Sound>();
        world.init_resource::<ButtonInput<KeyCode>>();
        let changed = world.resource_ref::<Sound>().last_changed();
        world.increment_change_tick();

        world.run_system_once(key).unwrap();
        assert!(world.resource::<Sound>().is_on());
        assert_eq!(world.resource_ref::<Sound>().last_changed(), changed);

        world
            .resource_mut::<ButtonInput<KeyCode>>()
            .press(KeyCode::KeyM);
        world.run_system_once(key).unwrap();
        assert!(!world.resource::<Sound>().is_on());
    }

    #[test]
    fn only_the_switch_turns_sound_off() {
        let mut world = World::new();
        world.init_resource::<Sound>();
        world.add_observer(click_switch);
        let switch = world.spawn(Switch).id();
        let other = world.spawn_empty().id();

        world.trigger(Activate { entity: other });
        assert!(world.resource::<Sound>().is_on());
        world.trigger(Activate { entity: switch });
        assert!(!world.resource::<Sound>().is_on());
        world.trigger(Activate { entity: switch });
        assert!(world.resource::<Sound>().is_on());
    }
}
