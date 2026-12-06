//! The one page of the game. It fills the window, and everything the game
//! shows sits on it.

use bevy::prelude::*;

/// Marks the page. There is exactly one, alive for the whole run.
#[derive(Component)]
pub struct Page;

pub fn plugin(app: &mut App) {
    // PreStartup, so that every `Startup` system finds the page.
    app.add_systems(PreStartup, spawn_page);
}

fn spawn_page(mut commands: Commands) {
    commands.spawn((
        Page,
        Node {
            width: percent(100),
            height: percent(100),
            justify_content: JustifyContent::Center,
            align_items: AlignItems::Center,
            ..default()
        },
    ));
}
