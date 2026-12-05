//! The banner that greets a new tier, "TIER 2" over "DEEP". It comes up when
//! the player walks from the last board of one tier into the next, and goes
//! after a few seconds, on a click, or when the boards screen opens.
//!
//! The banner is an entity that owns its own lifetime. It is not a screen:
//! nothing else in the game needs to know it is up.
//!
//! Hides: the banner's words, its look and how it goes away.

use bevy::prelude::*;

use crate::buttons::{self, Activate};
use crate::game::Dealt;
use crate::screens::Screen;
use crate::theme::{self, Fonts};

/// How long the banner stays up unless it is clicked, in seconds.
const SHOWN_FOR: f32 = 2.6;

/// At most one exists, because it covers the window and only the
/// `NextBoard` after a win can bring one up.
#[derive(Component)]
pub struct Banner {
    timer: Timer,
}

pub fn plugin(app: &mut App) {
    app.add_observer(show_banner)
        .add_observer(click_banner)
        .add_systems(Update, time_out);
}

fn show_banner(dealt: On<Dealt>, fonts: Res<Fonts>, mut commands: Commands) {
    let Some(tier) = dealt.new_tier else {
        return;
    };
    commands.spawn((
        Banner {
            timer: Timer::from_seconds(SHOWN_FOR, TimerMode::Once),
        },
        buttons::plain(),
        DespawnOnExit(Screen::Playing),
        Node {
            position_type: PositionType::Absolute,
            width: percent(100),
            height: percent(100),
            flex_direction: FlexDirection::Column,
            justify_content: JustifyContent::Center,
            align_items: AlignItems::Center,
            row_gap: px(8),
            ..default()
        },
        BackgroundColor(theme::NAVY.with_alpha(0.8)),
        GlobalZIndex(30),
        children![
            theme::label(&format!("TIER {}", tier.number()), 18.0, theme::DIM, &fonts),
            theme::label(&tier.name(), 56.0, theme::LIME, &fonts),
        ],
    ));
}

fn click_banner(click: On<Activate>, banners: Query<(), With<Banner>>, mut commands: Commands) {
    if !banners.contains(click.entity) {
        return;
    }
    commands.entity(click.entity).despawn();
}

fn time_out(time: Res<Time>, mut banners: Query<(Entity, &mut Banner)>, mut commands: Commands) {
    for (entity, mut banner) in &mut banners {
        if banner.timer.tick(time.delta()).is_finished() {
            commands.entity(entity).despawn();
        }
    }
}
