//! Plus Out. The table of contents of the crate: one `mod` line and one
//! place in an `add_plugins` call per module, in the order they were added.

use bevy::asset::AssetMetaCheck;
use bevy::prelude::*;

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
        .insert_resource(ClearColor(Color::srgb_u8(0x0B, 0x15, 0x30)))
        .add_systems(Startup, spawn_camera)
        .run();
}

/// One camera draws the whole UI.
fn spawn_camera(mut commands: Commands) {
    commands.spawn(Camera2d);
}
