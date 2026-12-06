//! For the replays. A replay copies this into the reader's game for one run.
//! It makes the window 560 by 560 points, or the size in WINDOW, such as
//! `560x680`. It moves and clicks a virtual mouse as the DRIVE script says,
//! and saves screenshots into the folder SHOT_DIR. Never part of a step folder.
//!
//! DRIVE is a list of steps separated by commas. Each step is a time in
//! seconds and an action: `1.5 move 280 280`, `2 press`, `2.2 release`,
//! `3 key KeyU`, `4 shot press`, `5 quit`. Positions are in points from the
//! window's top left. `key KeyU` presses and releases the U key in one frame,
//! and `shot press` saves SHOT_DIR/press.png.
//! With FRAME, such as `0.0166667`, every frame moves the game's clock on by
//! that many seconds, however long it really took. Steps then fall on the
//! same frames each run, and pictures of moving things come out the same.
//! The real mouse can't reach the window, so it never gets in the way.

use bevy::camera::RenderTarget;
use bevy::input::ButtonState;
use bevy::input::keyboard::{Key, KeyboardInput, NativeKey};
use bevy::picking::pointer::{Location, PointerAction, PointerButton, PointerId, PointerInput};
use bevy::prelude::*;
use bevy::render::view::screenshot::{Screenshot, save_to_disk};
use bevy::time::TimeUpdateStrategy;
use bevy::window::{CursorOptions, PrimaryWindow, WindowRef};
use std::time::Duration;

pub fn plugin(app: &mut App) {
    if let Ok(frame) = std::env::var("FRAME") {
        let seconds: f64 = frame.parse().expect("FRAME in seconds");
        app.insert_resource(TimeUpdateStrategy::ManualDuration(Duration::from_secs_f64(
            seconds,
        )));
    }
    app.add_systems(Startup, size_window)
        .add_systems(First, drive.in_set(bevy::picking::PickingSystems::Input));
}

fn size_window(mut window: Single<(&mut Window, &mut CursorOptions), With<PrimaryWindow>>) {
    let size = std::env::var("WINDOW").unwrap_or_else(|_| "560x560".to_string());
    let (width, height) = size.split_once('x').expect("WINDOW as WIDTHxHEIGHT");
    window
        .0
        .resolution
        .set(width.parse().unwrap(), height.parse().unwrap());
    window.1.hit_test = false;
}

/// The steps not taken yet, and where the virtual mouse is.
struct Script {
    steps: Vec<(f32, Vec<String>)>,
    next: usize,
    position: Vec2,
}

fn parse(text: &str) -> Script {
    let mut steps = Vec::new();
    for step in text
        .split(',')
        .map(str::trim)
        .filter(|step| !step.is_empty())
    {
        let words: Vec<String> = step.split_whitespace().map(String::from).collect();
        let at: f32 = words[0].parse().expect("a time in seconds");
        steps.push((at, words[1..].to_vec()));
    }
    Script {
        steps,
        next: 0,
        position: Vec2::ZERO,
    }
}

fn drive(
    time: Res<Time>,
    window: Single<(Entity, &Window), With<PrimaryWindow>>,
    mut script: Local<Option<Script>>,
    mut inputs: MessageWriter<PointerInput>,
    mut keys: MessageWriter<KeyboardInput>,
    mut commands: Commands,
    mut exit: MessageWriter<AppExit>,
) {
    let script = script.get_or_insert_with(|| parse(&std::env::var("DRIVE").unwrap_or_default()));
    // At most one step per frame. When frames come slowly, a move, a press and
    // a release in one frame would reach picking before the hover catches up,
    // and the click would be lost.
    let Some((at, words)) = script.steps.get(script.next).cloned() else {
        return;
    };
    if time.elapsed_secs() < at {
        return;
    }
    script.next += 1;
    let words: Vec<&str> = words.iter().map(String::as_str).collect();
    let action = match words.as_slice() {
        ["move", x, y] => {
            let to = Vec2::new(x.parse().unwrap(), y.parse().unwrap());
            let delta = to - script.position;
            script.position = to;
            PointerAction::Move { delta }
        }
        ["press"] => PointerAction::Press(PointerButton::Primary),
        ["release"] => PointerAction::Release(PointerButton::Primary),
        ["shot", name] => {
            info!(
                "SHOT {name} scale {} physical {}x{}",
                window.1.scale_factor(),
                window.1.physical_width(),
                window.1.physical_height()
            );
            let folder = std::env::var("SHOT_DIR").expect("SHOT_DIR");
            let path = format!("{folder}/{name}.png");
            commands
                .spawn(Screenshot::primary_window())
                .observe(save_to_disk(path));
            return;
        }
        ["key", name] => {
            let key_code = match *name {
                "KeyU" => KeyCode::KeyU,
                "KeyZ" => KeyCode::KeyZ,
                "KeyH" => KeyCode::KeyH,
                "KeyR" => KeyCode::KeyR,
                "KeyN" => KeyCode::KeyN,
                "KeyB" => KeyCode::KeyB,
                "KeyM" => KeyCode::KeyM,
                "Escape" => KeyCode::Escape,
                other => panic!("unknown key {other}"),
            };
            for state in [ButtonState::Pressed, ButtonState::Released] {
                keys.write(KeyboardInput {
                    key_code,
                    logical_key: Key::Unidentified(NativeKey::Unidentified),
                    state,
                    text: None,
                    repeat: false,
                    window: window.0,
                });
            }
            return;
        }
        ["quit"] => {
            exit.write(AppExit::Success);
            return;
        }
        other => panic!("unknown step {other:?}"),
    };
    let target = RenderTarget::Window(WindowRef::Primary)
        .normalize(Some(window.0))
        .expect("the primary window");
    let location = Location {
        target,
        position: script.position,
    };
    inputs.write(PointerInput::new(PointerId::Mouse, location, action));
}
