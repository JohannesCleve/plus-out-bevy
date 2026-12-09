---
title: Sound
chapter: 12
part: Polish
description: Play a sound for every tap, new board and new tier, made by the game itself.
endsWith: A game that plays a sound for every tap, win, loss, new board and new tier, makes every one of those sounds itself, and has a switch that turns sound off
minutes: 60
rust: 1.100.1
bevy: 0.20.1
checked: 2026-12-09
step: steps/12-sound
---

# 12. Sound

> ![Pip, happy](images/pip-happy.svg)
>
> **Pip:** Welcome back! Last time the game learned to move. Today it learns to make a noise, and it makes every sound itself, out of nothing but numbers.

The game is silent so far. In this chapter every tap ticks, a tap that clears cells rings a chord, a win climbs up four notes, a loss falls down three, and every new board and new tier has a tune of its own. The game ships no sound files. When it starts, it works out the wave of every sound, writes each one as the bytes of a WAV file, and hands those to Bevy. First you switch on Bevy's audio. Then you build one note, the tunes made of notes, and the file that carries them. Then the game plays them, a switch in the top bar turns them off, and tests check what plays. This is where the chapter ends:

![Board 1 after one tap on the top right tile. The top bar has a BOARDS button at the left and a SOUND ON button at the right. The panel says BOARD 1, PAR 3 and TAPS LEFT 2, with one empty pip and two lime ones. Seven tiles show numbers, all in the two right columns: six 3s, and a 2 in the middle of the right column. The other 18 tiles are dark. Under the board are UNDO, HINT and RESTART.](images/12-sound.png)

**You will end with** a game that plays a sound for every tap, win, loss, new board and new tier, makes every one of those sounds itself, and has a switch that turns sound off.

## Turn on sound

Chapter 5 switched off Bevy's default features, and audio was one of them. Open `game/Cargo.toml`, and add two features to Bevy's line:

```toml
bevy = { version = "0.20.1", default-features = false, features = ["2d", "ui", "bevy_audio", "wav"] }
```

- `bevy_audio` is Bevy's audio: the components that play a sound, and the code that sends it to your speakers.
- `wav` lets Bevy read WAV files, the format this chapter writes. Ogg, MP3 and FLAC files each have a feature of their own.

Run `cargo build`. As chapter 5 said, Bevy compiles again when its features change, so this build takes a while. On my laptop it took almost five minutes. Cargo's first lines say what changed:

```text
     Locking 1 package to highest Rust 1.100.1 compatible version
      Adding hound v3.5.1
...
```

Bevy reads WAV files with a crate called `hound`, so the `wav` feature needs it. Cargo added it, and wrote the version it picked into `Cargo.lock`, the file from chapter 1 that pins every crate's exact version.

## One note

Sound is air that pushes and pulls on your ear, hundreds or thousands of times a second. A speaker makes it by moving back and forth, and the computer tells it where to be, many thousands of times a second. Each of those positions is a **sample**: a number for how far out or in the speaker is. The **sample rate** is how many samples make one second of sound. This game uses 44,100, the rate of a music CD.

> ![Pip, thinking](images/pip-thinking.svg)
>
> **Pip:** Samples are frames for your ears. Sixty pictures a second look like smooth motion, and 44,100 numbers a second sound like a smooth tone.

How many times a second the wave repeats is its **frequency**, counted in hertz. You hear it as the pitch: the tap's note repeats 392 times a second, and the top note of a win 1,046.5 times. A plain sine wave sounds thin, like a tuning fork. A real instrument adds quieter waves at two and three times the frequency, called **harmonics**, and they make the note sound round. And a note doesn't keep its volume. It swells in and fades away, and that shape is its **envelope**:

![A chart of the tap's note over its 70 milliseconds. A thin cream wave swings up and down 27 times, between two dashed lime lines, the envelope, that mirror each other above and below the middle. The envelope climbs from nothing to its loudest in the first 3 milliseconds, then curves down, and is at 37% after 28 milliseconds and nearly flat at the end. The wave fills the envelope all the way.](images/12-note.svg)

Make a new file, `game/src/sound.rs`:

```rust
//! Sound. Every tap, win, loss and new board plays a short cue that the game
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
```

- This file works in `f64`, the float with about twice as many digits as the `f32` that Bevy uses for sizes. `SAMPLE_RATE` and the lengths are `f64` too, so the sums need no casts between the two.
- `Note` holds one note: its frequency, when it starts and how long it lasts, in seconds, and its gain, how loud it is, from 0 to 1.
- `single` makes a list with one note in it that starts at once, with `vec!` from chapter 2.
- `render` mixes notes into samples. `end` is when the last note ends: `fold(0.0, f64::max)` keeps the biggest, as in chapter 11's tests. `vec![0.0; n]` makes a vector of `n` zeros, one for every sample, and the `+ 1` makes room for the sample at the very end.
- For each note, `first` is the sample it starts on, and `count` how many samples it lasts. `iter_mut` walks the mix with a mutable reference to each sample, `skip` and `take` keep only the note's own, and `enumerate` counts them from 0. So `t` is the time since the note started, in seconds.
- `envelope` multiplies two shapes. `(t / ATTACK).min(1.0)` climbs from 0 to 1 in the first 3 milliseconds. `exp` raises the number e, about 2.718, to a power. Here the power is minus the time, divided by 0.4 of the note's length, so the result starts at 1 and falls: after 0.4 of the note's length it's at 0.37, and it keeps falling.
- `wave` adds the note's sine wave and two harmonics. `sin` repeats once every 2π, so `2.0 * PI * note.frequency * t` repeats `frequency` times a second. `4.0 * PI` gives twice the frequency, at 0.3 of the volume, and `6.0 * PI` three times, at 0.1.
- `*slot +=` adds the note to whatever is already there. That's all **mixing** is: two sounds at once are their two waves added up.
- Last, `render` turns the mix into `i16` samples, 16-bit whole numbers from -32,768 to 32,767. A sample past the largest number would be cut off, which is called **clipping**, and it sounds like a crackle. `peak` is the loudest sample of the mix. `scale` shrinks a mix louder than `HEADROOM` until its peak is at `HEADROOM`, and then shrinks every mix by `HEADROOM` once more, so even the loudest cue stays well below the largest sample. `clamp` keeps every sample between -1 and 1, and `f64::from(i16::MAX)` turns 32,767 into an `f64`, which can't lose anything. `as i16` casts the result back, as in chapter 3.
- The test renders the tap's note. 0.07 seconds is 3,087 samples, plus the one at the end. The first sample must be 0, and the second close to it.

Open `main.rs`, and add the module above `mod theme;`:

```rust
mod sound;
```

Run the test:

```bash
cargo test sound
```

```text
running 1 test
test sound::tests::a_note_starts_from_silence ... ok

test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 21 filtered out; finished in 0.00s
...
```

### Why start from silence?

> ![Pip, oops](images/pip-oops.svg)
>
> **Pip:** I once wrote a note without its swell, and every tap clicked like a loose cable. In `render`, delete `(t / ATTACK).min(1.0) * `, and run the test.

```text
test sound::tests::a_note_starts_from_silence ... FAILED
...
thread 'sound::tests::a_note_starts_from_silence' (2021362) panicked at game/src/sound.rs:74:9:
clicks in at 2253
...
warning: constant `ATTACK` is never used
  --> game/src/sound.rs:11:7
   |
11 | const ATTACK: f64 = 0.003;
   |       ^^^^^^
```

Without the swell, the note's second sample is already at 2,253, where it should be close to 0. A speaker can't jump from rest to a position like that between two samples, and the jolt comes out as a click. The warning is a second clue: nothing reads `ATTACK` any more. Put the swell back.

## Cues

Each sound the game plays is a cue: a short tune of one note or more. A tap ticks with one low note. A tap that clears cells rings a chord instead, one note for each cleared cell, from five notes that sound well together in any mix. A win climbs four notes, a loss falls three, a new tier climbs five, and a new board patters six quick, quiet notes upwards. A chord starts its notes almost together, and a run plays them one after another:

![Three panels share one time axis, from 0 to 0.7 seconds, and each lime bar is one note, from its start to its end, with higher notes higher. Tap is one short note of 392 hertz, 0.07 seconds long. Zero(3), a chord, is three notes of 523.25, 587.33 and 659.25 hertz that start a hundredth of a second apart, each a little longer than the last, the longest ending at 0.264 seconds. Win, a run, is four notes that climb from 523.25 to 1046.5 hertz, 0.08 seconds apart. The first three last 0.22 seconds each, and the last rings until 0.69 seconds.](images/12-cues.svg)

In `sound.rs`, add the five notes below `HEADROOM`:

```rust
/// Five notes from C upwards that sound well together, in hertz.
const PENTATONIC: [f64; 5] = [523.25, 587.33, 659.25, 783.99, 880.0];
```

Add the cues above `Note`:

```rust
/// Every sound the game can make.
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
```

Add the notes of each cue below `Note`:

```rust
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
```

Add the runs below `single`:

```rust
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
```

And replace the test with three:

```rust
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
```

- `Cue` lists every sound. `Zero(usize)` carries a number, like `Action::Tap(usize)` in chapter 7. The derive makes a cue `Copy`, so it's copied wherever it goes, `Debug`, so a failing test can print it, and `PartialEq` and `Eq`, so tests can compare cues.
- `CUES` lists each cue once, with every chord size from 1 to 5, because a plus has five cells. Tests walk it, and so will the game.
- `notes` has an arm for every cue. A chord takes the first `count` notes of `PENTATONIC`. Each starts 12 milliseconds after the one below it and lasts a little longer, so the chord rolls upwards like a strummed guitar. `k as f64` turns each note's place into a float for the sums.
- `Run` holds the timing of a run, and `run` turns a list of frequencies into notes that start `gap` seconds apart. The last note gets `last_duration`, so it rings on. The struct gives each number a name where `run` is called, which four bare numbers in a row wouldn't.
- The deal's six notes climb from 330 hertz in steps of 55, built from the range `0..6`, like the ranges in chapter 10.
- The first test checks the chord of three cells: three notes, the third at 659.25 hertz, starting 0.024 seconds in.
- The second checks that a cue lasts until its last note ends. The deal's last note starts at 0.15 seconds and lasts 0.07, so the deal is 0.22 seconds long: 9,702 samples, and one more. The tier's last note starts at 0.4 and rings for 0.8.
- The third walks every cue. If one of them clicks, `{cue:?}` prints its name with `Debug`, so the message says which.

Run the tests:

```bash
cargo test sound
```

```text
running 3 tests
test sound::tests::more_cleared_cells_stack_a_bigger_chord ... ok
test sound::tests::a_cue_lasts_until_its_last_note_ends ... ok
test sound::tests::a_cue_starts_from_silence ... ok

test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 21 filtered out; finished in 0.01s
...
```

## A WAV file

Bevy plays sound files, not lists of numbers. So `sound.rs` writes its samples into the bytes of a file, in memory, and hands those over. A WAV file is the plainest kind there is: a header of 44 bytes that says how to read what follows, and then the samples, one after another. Here is the header of the tap's file:

![A table of the 13 fields of a WAV file's header for the tap's sound, one row each, with the offset where it starts, its bytes as numbers from 0 to 255, its name and what it says. Four fields are letters, in lime: RIFF, bytes 82 73 70 70, at offset 0; WAVE at 8; fmt with a space at 12; and data at 36. The rest are numbers, stored lowest byte first. The size at offset 4 is 6,212, bytes 68 24 0 0. The rate at 24 is 44,100, bytes 68 172 0 0. The data size at 40 is 6,176, bytes 32 24 0 0. Smaller fields say 16 bytes of format, 1 for plain samples, 1 channel, 88,200 bytes a second, 2 bytes a sample and 16 bits a sample. A dashed row at offset 44 holds the samples: 3,088 of them, 2 bytes each.](images/12-wav.svg)

Every number in the header takes 2 or 4 bytes, and each is stored lowest byte first, which is called **little-endian**. 44,100 is 172 times 256, plus 68, so it's stored as 68, 172, 0 and 0.

In `sound.rs`, bring in Bevy below the `use` line for `PI`:

```rust
use bevy::prelude::*;
```

Add the file below `render`:

```rust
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
```

Change the start of the `tests` module:

```rust
    use bevy::audio::Source;

    use super::*;
```

And add a test at the end of the module:

```rust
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
```

- The header's numbers each get the type of their size: `u32` for 4 bytes, `u16` for 2. `block_size` is the bytes of one sample for every channel, here 2, and `byte_rate` is the bytes of one second of sound.
- `u32::from(block_size)` makes a `u32` from a `u16`. That can't lose anything, so Rust offers `from` for it. Turning a `usize` into a `u32` can, so `samples.len()` needs `as`.
- `b"RIFF"` is a **byte string**: its letters as bytes, here 82, 73, 70 and 70, as a `&[u8; 4]`.
- `to_le_bytes` gives a number's bytes lowest first, `le` for little-endian, and `extend_from_slice` adds them to the end of `bytes`. A sample is a number too, so the samples go in the same way.
- The test wraps each cue's bytes in an `AudioSource`, Bevy's asset for a sound file. Its `bytes` field is an `Arc<[u8]>`, bytes that several owners can share without copying them, and `into` turns the vector into one.
- `decoder`, from Bevy's `Decodable` trait, reads the file with rodio, the crate Bevy plays sound with, just as Bevy will when it plays it. A decoder is an iterator over the samples, and the trait `Source` gives it `sample_rate` and `channels`. `count` reads every sample, so the test knows the file holds exactly the samples that `render` made.

Run the tests:

```bash
cargo test sound
```

```text
running 4 tests
test sound::tests::more_cleared_cells_stack_a_bigger_chord ... ok
test sound::tests::a_cue_lasts_until_its_last_note_ends ... ok
test sound::tests::a_cue_starts_from_silence ... ok
test sound::tests::bevy_reads_every_cue ... ok

test result: ok. 4 passed; 0 failed; 0 ignored; 0 measured; 21 filtered out; finished in 0.01s
...
```

### What if Bevy can't read WAV?

> ![Pip, curious](images/pip-curious.svg)
>
> **Pip:** Bevy reads each kind of file only with its feature. In `game/Cargo.toml`, delete `"wav"` from Bevy's features, and run the tests again. Guess first: does it still compile?

```text
test sound::tests::bevy_reads_every_cue ... FAILED
...
thread 'sound::tests::bevy_reads_every_cue' (2022468) panicked at ~/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/bevy_audio-0.20.1/src/audio_source.rs:101:14:
called `Result::unwrap()` on an `Err` value: UnrecognizedFormat
...
test result: FAILED. 3 passed; 1 failed; 0 ignored; 0 measured; 21 filtered out; finished in 0.01s
```

It compiles, and three tests pass. But `decoder` panics, deep in Bevy's own `audio_source.rs`, with `UnrecognizedFormat`. Without the feature, rodio knows no file format at all, so it can't make sense of the bytes, and Bevy calls `unwrap` on its answer. A panic inside a crate you didn't write often means a feature is missing, so check `Cargo.toml` first. The game would stop even sooner. Without any file format, Bevy's audio plugin doesn't make its store of sounds, which the next section fills at start-up. So the game would stop as soon as its window opened, with the "Resource does not exist" of chapter 8. Put `"wav"` back.

## A bank of sounds

The cues never change, so the game renders all ten once, at start-up, and keeps them as assets. In `sound.rs`, add `Hash` to the derive above `Cue`:

```rust
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
```

Change the `use` lines at the top:

```rust
use std::collections::HashMap;
use std::f64::consts::PI;

use bevy::audio::Volume;
use bevy::prelude::*;
```

Add the way every sound plays below `HEADROOM`:

```rust
/// Every sound plays at half volume, and despawns its entity when it ends.
const PLAYBACK: PlaybackSettings = PlaybackSettings::DESPAWN.with_volume(Volume::Linear(0.5));
```

And add these below `wav`:

```rust
/// Asks for a sound.
#[derive(Event, Clone, Copy)]
struct Play(Cue);

/// Every cue, rendered once, as an asset.
#[derive(Resource)]
struct Bank {
    sounds: HashMap<Cue, Handle<AudioSource>>,
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, fill_bank).add_observer(play);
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

/// The only place a sound starts.
fn play(request: On<Play>, bank: Res<Bank>, mut commands: Commands) {
    if let Some(source) = bank.sounds.get(&request.0) {
        commands.spawn((AudioPlayer::new(source.clone()), PLAYBACK));
    }
}
```

- `Bank` keeps one handle per cue in a `HashMap`, a map like chapter 10's `BTreeMap`, that keeps its keys in no particular order. To find a key quickly, it first works out a number from it, called **hashing**, so its keys must implement `Hash`. That's why `Cue` derives it now.
- `fill_bank` renders every cue, writes it as a WAV file, and adds it to `Assets<AudioSource>`, Bevy's store of sounds. `add` gives back a `Handle<AudioSource>`, the way `load` gives back a handle to the font in chapter 6, but this sound is there at once, with no file to wait for. Then `insert_resource` makes the bank a resource.
- `Play` is an event that asks for a cue. `play` observes it, looks up the cue's handle, and spawns an entity with an `AudioPlayer`. Bevy plays the sound of every entity that has one. `source.clone()` copies the handle, not the sound, as chapter 6's font handle does.
- `PLAYBACK` is a `PlaybackSettings`, the component that says how to play. `DESPAWN` plays the sound once, and despawns its entity when the sound ends, so finished sounds don't pile up. `with_volume` plays it at half its volume. `DESPAWN` is a constant, and `with_volume` is a `const fn`, a function Rust can run while it compiles, so `PLAYBACK` can be a constant too.
- `play` is the only place a sound starts. That will matter for the switch.

Open `main.rs`, and add the plugin on a line of its own, below the animation's line:

```rust
        .add_plugins(sound::plugin)
```

`cargo build` should pass without warnings, and the game is still silent: nothing asks for a sound yet.

## Which cue?

A tap asks for its cue once `apply` has made it, so `sound.rs` listens for chapter 11's `Tapped`, and for `Dealt` from chapter 10. Bring in the rules and the game's events below the `use` line for Bevy's prelude:

```rust
use plus_out_core::{Board, Status};

use crate::game::{Dealt, Game, Tapped};
```

Add a function below `Bank`:

```rust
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
```

Observe the game's events:

```rust
pub fn plugin(app: &mut App) {
    app.add_systems(Startup, fill_bank)
        .add_observer(play)
        .add_observer(on_tapped)
        .add_observer(on_dealt);
}
```

Add the observers below `play`:

```rust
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
```

And add a test at the end of the module:

```rust
    #[test]
    fn a_tap_plays_one_cue_and_a_win_or_a_loss_replaces_it() {
        assert_eq!(cue_for(Status::Playing, 0), Cue::Tap);
        assert_eq!(cue_for(Status::Playing, 1), Cue::Zero(1));
        assert_eq!(cue_for(Status::Playing, 3), Cue::Zero(3));
        assert_eq!(cue_for(Status::Won, 0), Cue::Win);
        assert_eq!(cue_for(Status::Won, 3), Cue::Win);
        assert_eq!(cue_for(Status::Failed, 1), Cue::Fail);
    }
```

- `cue_for` picks a tap's cue from the board's status after the tap, and the number of cells it cleared. A tap that wins plays only the win, without a tick or a chord, and a tap that loses plays only the loss. In the inner `match`, `count =>` matches every other number, and names it.
- `on_tapped` counts the cleared cells of the tapped plus, the way chapter 11's flashes find them, and asks for the cue. A plus has at most five cells, so `Zero` never gets more than five.
- `on_dealt` plays the fanfare for a new tier, and the deal for any other new board. `is_some` asks whether an `Option` holds a value, as in chapter 7.

Run the tests:

```bash
cargo test sound
```

```text
running 5 tests
test sound::tests::more_cleared_cells_stack_a_bigger_chord ... ok
test sound::tests::a_cue_lasts_until_its_last_note_ends ... ok
test sound::tests::a_cue_starts_from_silence ... ok
test sound::tests::bevy_reads_every_cue ... ok
test sound::tests::a_tap_plays_one_cue_and_a_win_or_a_loss_replaces_it ... ok

test result: ok. 5 passed; 0 failed; 0 ignored; 0 measured; 21 filtered out; finished in 0.01s
...
```

Now `cargo run`. Tap a tile: a short tick. Clear board 1 with chapter 7's three taps, the top right tile, the one below it and the last tile of the fourth row. The first two taps each clear cells and ring a chord, and the third plays the win. Press N, and the next board patters in. Then waste a board's taps to hear the loss.

> ![Pip, surprised](images/pip-surprised.svg)
>
> **Pip:** Ten sounds, and not a single sound file in the whole project! Each one is a few lines of maths.

## A switch

Sound isn't always welcome. A switch at the right of the top bar turns it off and on, and so does M, for mute. In `sound.rs`, change the `use` line for the game into these:

```rust
use crate::buttons::{self, Activate, Look};
use crate::game::{Dealt, Game, Tapped};
use crate::page::{self, Area, Page};
use crate::theme::Fonts;
```

Add these below `Bank`:

```rust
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
```

Let `play` check the switch:

```rust
/// The only place a sound starts. Does nothing while sound is off.
fn play(request: On<Play>, sound: Res<Sound>, bank: Res<Bank>, mut commands: Commands) {
    if !sound.on {
        return;
    }
    if let Some(source) = bank.sounds.get(&request.0) {
        commands.spawn((AudioPlayer::new(source.clone()), PLAYBACK));
    }
}
```

Add the switch's word below `cue_for`:

```rust
fn label(sound: &Sound) -> &str {
    if sound.on { "SOUND ON" } else { "SOUND OFF" }
}
```

Replace `plugin`:

```rust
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
```

And add these below `on_dealt`:

```rust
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
```

- `Sound` is a resource that says whether sound is on. Its `Default` starts it on, and `init_resource` uses that, as in chapter 6.
- `play` returns early while sound is off. Every cue goes through `play`, so one `if` silences the whole game.
- `Switch` marks the button. `spawn_switch` puts a pill in the right third of the top bar, the way chapter 10 put the BOARDS button in the left third.
- `click_switch` observes chapter 9's `Activate`, and flips `on` when the button pressed was the switch. `!` turns `true` into `false` and back. `switches.contains` asks whether the entity has a `Switch`, and the query's `()` means it reads nothing else.
- `key` flips it with M.
- `label` gives the pill's word. `if sound.on { ... } else { ... }` gives back a value, the way a `match` does. `label_switch` writes the word whenever `Sound` changes, with the run condition `resource_changed` from chapter 6. Chapter 9's `pill` puts its word in a `Text` on a child, so `label_switch` looks through the pill's children for it.

Run the game, and click SOUND ON, or press M:

![The same board a moment after a click on the switch. The button at the right of the top bar now says SOUND OFF. Nothing else has changed: TAPS LEFT still says 2, and the same seven tiles show their numbers.](images/12-sound-off.png)

Taps are silent now, and the pill says so. Click it again to turn sound back on.

## Test the sounds

Chapter 11's tests play games in a `World` and look at which tiles got a `Pop`. The sounds can be tested the same way: play a game, and look at which sounds started.

In `sound.rs`, change the start of the `tests` module once more:

```rust
    use bevy::audio::Source;
    use bevy::ecs::system::RunSystemOnce;

    use super::*;
    use crate::game::Action;
    use crate::game::testing::{send, table};
```

And add these at the end of the module:

```rust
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
```

- `with_sound` makes chapter 9's table, with what the sound needs: the `Sound` resource, Bevy's store of sounds, a filled bank and three observers. `run_system_once` runs a system once, straight on the world, so `fill_bank` fills the bank as it would at start-up. It gives back a `Result`, because a system can fail to run, and `unwrap` stops the test if it does.
- `playing` finds every `AudioPlayer` in the world, and looks up the cue its handle belongs to. Nothing comes out of your speakers: without Bevy's audio plugin nothing plays an `AudioPlayer`, and the test only looks at which ones were spawned.
- The first test taps a tile that clears nothing, and hears one tick.
- The second clears board 1 with its solution. Every tap plays one cue, none of them is a tick, and exactly one is the win.
- The third turns sound off, and hears nothing.

Run the tests:

```bash
cargo test sound
```

```text
running 8 tests
test sound::tests::more_cleared_cells_stack_a_bigger_chord ... ok
test sound::tests::a_cue_lasts_until_its_last_note_ends ... ok
test sound::tests::a_cue_starts_from_silence ... ok
test sound::tests::bevy_reads_every_cue ... ok
test sound::tests::a_tap_plays_one_cue_and_a_win_or_a_loss_replaces_it ... ok
test sound::tests::a_tap_plays_one_sound ... ok
test sound::tests::the_winning_tap_plays_only_the_win ... ok
test sound::tests::nothing_plays_while_sound_is_off ... ok

test result: ok. 8 passed; 0 failed; 0 ignored; 0 measured; 21 filtered out; finished in 0.01s
...
```

### Why does the test make `Assets<AudioSource>`?

In the game, Bevy's audio plugin makes the store of sounds. A bare world has no plugins, so `with_sound` makes the store itself. Delete that line, and run the tests:

```text
test sound::tests::a_tap_plays_one_sound ... FAILED
test sound::tests::nothing_plays_while_sound_is_off ... FAILED
test sound::tests::the_winning_tap_plays_only_the_win ... FAILED
...
thread 'sound::tests::a_tap_plays_one_sound' (2026515) panicked at game/src/sound.rs:420:42:
called `Result::unwrap()` on an `Err` value: Failed(SystemParamValidationError { skipped: false, message: "Resource does not exist", param: "<Enable the debug feature to see the name>", field: "" }
)
...
test result: FAILED. 5 passed; 3 failed; 0 ignored; 0 measured; 21 filtered out; finished in 0.01s
```

`fill_bank` asks for `ResMut<Assets<AudioSource>>`, the world has none, so `run_system_once` gives back an error, and `unwrap` panics with it. Bevy can name the missing resource only with its `debug` feature on, so this message says just "Resource does not exist". When a system can't run, check the resources it asks for first. Put the line back.

<details class="deeper">
<summary>Go deeper: sound files, and why 44,100</summary>

Most games load their sounds from files. With the feature for the file's format, `asset_server.load("sounds/tap.ogg")` gives back a `Handle<AudioSource>`, and an `AudioPlayer` plays it, as Bevy's example [`play_sound_effect.rs`](https://github.com/bevyengine/bevy/blob/v0.20.1/examples/audio/play_sound_effect.rs) shows. A game can also make its sound one sample at a time while it plays, without any file at all, by implementing `Decodable` itself, as in [`decodable.rs`](https://github.com/bevyengine/bevy/blob/v0.20.1/examples/audio/decodable.rs). This game's sounds are short and never change, so a WAV file in memory, made once, is the least code.

Why 44,100 samples a second? People hear pitches up to about 20,000 hertz, and to record a wave you need more than two samples each time it repeats, one near its top and one near its bottom. This rule is [the sampling theorem of Nyquist and Shannon](https://en.wikipedia.org/wiki/Nyquist%E2%80%93Shannon_sampling_theorem). 44,100 a second is a little more than twice 20,000, so it covers every pitch an ear can hear.

</details>

## Tidy up

Run the two tools again:

```bash
cargo fmt
cargo clippy
```

Neither should find anything to fix. `cargo test` now gives the game's 29 tests first, and the rules' 41 after them:

```text
test result: ok. 29 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
test result: ok. 41 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
```

Commit your work:

```bash
git add .
git commit -m "Sound"
```

## Make it yours

Two small challenges to try on your own. Chapter 13 works the same with or without them.

1. **Start in silence.** Let the game start with sound off. Which tests fail, and how do you mend them?
2. **A longer fanfare.** Give the new tier's tune a sixth note, 1,568 hertz. How many samples does the tune have now?

<details>
<summary>Show the answers</summary>

1. Start `Sound` off, in its `Default`:

   ```rust
   impl Default for Sound {
       fn default() -> Sound {
           Sound { on: false }
       }
   }
   ```

   The pill says SOUND OFF from the start, and two tests fail, the two that expect to hear something:

   ```text
   test sound::tests::a_tap_plays_one_sound ... FAILED
   test sound::tests::the_winning_tap_plays_only_the_win ... FAILED
   ...
   thread 'sound::tests::a_tap_plays_one_sound' (2037970) panicked at game/src/sound.rs:451:9:
   assertion `left == right` failed
     left: []
    right: [Tap]
   ...
   thread 'sound::tests::the_winning_tap_plays_only_the_win' (2037974) panicked at game/src/sound.rs:462:9:
   assertion `left == right` failed
     left: 0
    right: 3
   ...
   test result: FAILED. 6 passed; 2 failed; 0 ignored; 0 measured; 21 filtered out; finished in 0.01s
   ```

   The first test hears nothing where it expects a tick, and the second hears 0 sounds where it expects 3. `with_sound` takes the default, so in the tests sound is off too. Let the tests turn it on themselves: in `with_sound`, replace `world.init_resource::<Sound>();` with this line:

   ```rust
           world.insert_resource(Sound { on: true });
   ```

   `insert_resource` puts a `Sound` in the world, where `init_resource` asked its `Default` for one.

2. Add the note at the end of the tier's frequencies:

   ```rust
               &[523.25, 659.25, 783.99, 1046.5, 1318.5, 1568.0],
   ```

   The sixth note starts 0.5 seconds in and rings for 0.8, so the tune now lasts 1.3 seconds. The length test says how many samples that is:

   ```text
   test sound::tests::a_cue_lasts_until_its_last_note_ends ... FAILED
   ...
   assertion `left == right` failed
     left: 57331
    right: 52921
   ```

   1.3 seconds is 57,330 samples, and one more for the end. Write 57331 into the test.

</details>

## Recap

- A sound is a list of samples, numbers for where the speaker should be. The sample rate is how many make a second, here 44,100.
- A wave's frequency, in hertz, is its pitch. Harmonics, quieter waves at whole multiples of the frequency, make a note sound round.
- An envelope shapes a note's volume over time. A note that starts at full volume clicks.
- Mixing sounds is adding their waves. A sample past the largest number clips.
- A WAV file is a 44-byte header and the samples. Its numbers are little-endian, lowest byte first, and `to_le_bytes` writes them. A byte string such as `b"RIFF"` is letters as bytes.
- Bevy plays the `AudioSource` of every entity with an `AudioPlayer`, and its `PlaybackSettings` say how. Each file format needs its own Cargo feature.
- A `HashMap` finds a value by its key through hashing, so its keys must implement `Hash`.
- `run_system_once` runs a system straight on a world, which a test can use to set things up.

The finished code for this chapter is in [`steps/12-sound`](https://github.com/JohannesCleve/plus-out-bevy/tree/main/tutorial/steps/12-sound). If something behaves differently on your machine, compare your files with those.

> ![Pip, wink](images/pip-wink.svg)
>
> **Pip:** The game sounds alive now, but behind the board the window is still one flat navy. In the next chapter you write a shader, a small program for the graphics card, that fills it with a slowly drifting field of light.
