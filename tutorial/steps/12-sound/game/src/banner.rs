//! The banner that greets a new tier, "TIER 2" over "DEEP". It comes up
//! when the player goes on from the last board of a tier, and goes away
//! after a few seconds, or on a click.

use bevy::prelude::*;

use crate::buttons::{self, Activate};
use crate::game::Dealt;
use crate::screens::Screen;
use crate::theme::{self, Fonts};

/// How long the banner stays up, unless it's clicked, in seconds.
const SHOWN_FOR: f32 = 2.6;

/// The banner, with the timer that ends it.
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
    if banners.contains(click.event_target()) {
        commands.entity(click.event_target()).despawn();
    }
}

fn time_out(time: Res<Time>, mut banners: Query<(Entity, &mut Banner)>, mut commands: Commands) {
    for (entity, mut banner) in &mut banners {
        if banner.timer.tick(time.delta()).is_finished() {
            commands.entity(entity).despawn();
        }
    }
}
