//! Plus Out. The table of contents of the crate: one `mod` line per module,
//! and one place in an `add_plugins` call per plugin, in the order they were
//! added.

use bevy::asset::AssetMetaCheck;
use bevy::prelude::*;

mod animation;
mod backdrop;
mod banner;
mod board;
mod boards;
mod buttons;
mod controls;
mod game;
mod hint;
mod hud;
mod input;
mod page;
mod save;
mod screens;
mod sound;
mod stars;
mod storage;
mod theme;

fn main() {
    App::new()
        .add_plugins(
            DefaultPlugins
                .set(WindowPlugin {
                    primary_window: Some(Window {
                        title: "Plus Out".into(),
                        resolution: (960, 840).into(),
                        // The three lines below matter only in the browser.
                        canvas: Some("#bevy".into()),
                        fit_canvas_to_parent: true,
                        prevent_default_event_handling: false,
                        ..default()
                    }),
                    ..default()
                })
                // A static web host has no `.meta` files to serve.
                .set(AssetPlugin {
                    meta_check: AssetMetaCheck::Never,
                    ..default()
                }),
        )
        .insert_resource(ClearColor(theme::NAVY))
        .add_plugins((theme::plugin, page::plugin, game::plugin, board::plugin))
        .add_plugins(input::plugin)
        .add_plugins(hud::plugin)
        .add_plugins((buttons::plugin, controls::plugin, hint::plugin))
        .add_plugins((screens::plugin, boards::plugin, banner::plugin))
        .add_plugins(animation::plugin)
        .add_plugins(sound::plugin)
        .add_plugins(backdrop::plugin)
        .add_plugins((stars::plugin, save::plugin))
        .add_systems(Startup, spawn_camera)
        .run();
}

/// One camera draws the whole UI.
fn spawn_camera(mut commands: Commands) {
    commands.spawn(Camera2d);
}
