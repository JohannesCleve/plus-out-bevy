use bevy::prelude::*;

fn main() {
    App::new()
        .add_plugins(DefaultPlugins.set(WindowPlugin {
            primary_window: Some(Window {
                title: "Plus Out".into(),
                resolution: (960, 840).into(),
                ..default()
            }),
            ..default()
        }))
        .insert_resource(ClearColor(Color::srgb_u8(0x0B, 0x15, 0x30)))
        .add_systems(Startup, spawn_camera)
        .run();
}

/// One camera draws everything the game shows.
fn spawn_camera(mut commands: Commands) {
    commands.spawn(Camera2d);
}
