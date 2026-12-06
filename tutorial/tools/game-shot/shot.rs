//! For chapter 1's picture of the finished game. run.sh patches this into the
//! game for one run: it sizes the window to 800 by 807, saves one screenshot
//! after 8 s to the path in SHOT_PATH, then quits. Never part of the game.

use bevy::prelude::*;
use bevy::render::view::screenshot::{Screenshot, save_to_disk};
use bevy::window::{CursorOptions, PrimaryWindow};

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, size_window).add_systems(Update, shoot);
}

/// The pointer passes through the window, so no tile shows a hover preview.
fn size_window(
    mut window: Single<(&mut Window, &mut CursorOptions), With<PrimaryWindow>>,
) {
    window.0.resolution.set(800.0, 807.0);
    window.1.hit_test = false;
}

fn shoot(
    time: Res<Time>,
    window: Single<&Window, With<PrimaryWindow>>,
    mut commands: Commands,
    mut exit: MessageWriter<AppExit>,
    mut shot: Local<bool>,
) {
    let t = time.elapsed_secs();
    if !*shot && t > 8.0 {
        *shot = true;
        info!(
            "SHOT scale {} physical {}x{}",
            window.scale_factor(),
            window.physical_width(),
            window.physical_height()
        );
        let path = std::env::var("SHOT_PATH").expect("SHOT_PATH");
        commands
            .spawn(Screenshot::primary_window())
            .observe(save_to_disk(path));
    }
    if t > 11.0 {
        exit.write(AppExit::Success);
    }
}
