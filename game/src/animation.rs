//! Everything that moves. Two animations, `Pop` and `Grow`, that any module
//! may insert on a UI node, and the choreography for taps, wins and deals.
//!
//! Attaches by observing: the moments `game.rs` announces (`Tapped`,
//! `Dealt`), and the spawn of things older modules made (`hint::HintRing`,
//! `banner::Banner`). A module newer than this one inserts
//! `Pop` or `Grow` itself.
//!
//! Owns: every write to `UiTransform` in the crate, the overlays it puts on
//! tiles (the tap ring and the zero flash), and the hint ring's `BorderColor`
//! once `hint.rs` has spawned it. It never writes a tile's colours, which
//! belong to `board.rs`, nor the plus `Outline`, which belongs to `input.rs`.
//!
//! An animation is a component on the entity it moves. It needs no cleanup:
//! when the entity goes, the animation goes with it.
//!
//! Hides: clocks, easing curves, stagger maths.

use std::f32::consts::TAU;
use std::time::Duration;

use bevy::prelude::*;
use plus_out_core::{SIZE, Status};

use crate::banner::Banner;
use crate::board::Tile;
use crate::game::{Dealt, Tapped};
use crate::hint::HintRing;
use crate::theme;

// The timings are the iOS app's, in seconds.
const POP_UP: f32 = 0.09;
const POP_DOWN: f32 = 0.24;
const RING: f32 = 0.45;
const FLASH: f32 = 0.55;
/// The iOS app grows with springs that overshoot once and settle. `BackOut`
/// over this time peaks when they do, about a quarter of a second in.
const GROW: f32 = 0.45;
const DEAL_STEP: f32 = 0.035;
const RIPPLE_STEP: f32 = 0.055;
const BREATH: f32 = 1.4;

const FLASH_ALPHA: f32 = 0.7;

struct Clock {
    delay: f32,
    timer: Timer,
}

impl Clock {
    fn new(delay: f32, length: f32) -> Clock {
        Clock {
            delay,
            timer: Timer::from_seconds(delay + length, TimerMode::Once),
        }
    }

    /// Returns the seconds since the delay ran out, which are negative while
    /// it is still running.
    fn tick(&mut self, delta: Duration) -> f32 {
        self.timer.tick(delta).elapsed_secs() - self.delay
    }

    fn is_finished(&self) -> bool {
        self.timer.is_finished()
    }
}

/// Swell to `peak` and settle back to full size. Removes itself when done.
#[derive(Component)]
pub struct Pop {
    peak: f32,
    clock: Clock,
}

impl Pop {
    pub fn new(peak: f32) -> Pop {
        Pop {
            peak,
            clock: Clock::new(0.0, POP_UP + POP_DOWN),
        }
    }

    /// Start `seconds` from now.
    pub fn after(self, seconds: f32) -> Pop {
        Pop {
            clock: Clock::new(seconds, POP_UP + POP_DOWN),
            ..self
        }
    }

    fn advance(&mut self, delta: Duration) -> f32 {
        pop_scale(self.peak, self.clock.tick(delta))
    }
}

/// Grow from `from` to full size with a small overshoot. Removes itself when
/// done. While it waits out its delay the node stays at `from`.
#[derive(Component)]
pub struct Grow {
    from: f32,
    clock: Clock,
}

impl Grow {
    pub fn from(scale: f32) -> Grow {
        Grow {
            from: scale,
            clock: Clock::new(0.0, GROW),
        }
    }

    pub fn after(self, seconds: f32) -> Grow {
        Grow {
            clock: Clock::new(seconds, GROW),
            ..self
        }
    }

    fn advance(&mut self, delta: Duration) -> f32 {
        grow_scale(self.from, self.clock.tick(delta))
    }
}

#[derive(Component)]
struct Ring {
    clock: Clock,
}

#[derive(Component)]
struct Flash {
    clock: Clock,
}

#[derive(Component)]
struct Pulse;

pub fn plugin(app: &mut App) {
    app.add_observer(on_tapped)
        .add_observer(on_dealt)
        .add_observer(pulse_hint)
        .add_observer(grow_banner)
        .add_systems(Update, (animate_scale, fade_rings, fade_flashes, pulse));
}

/// A pop's scale `t` seconds after it started. 1 before it starts.
fn pop_scale(peak: f32, t: f32) -> f32 {
    let lift = if t < POP_UP {
        EaseFunction::CubicOut.sample_clamped(t / POP_UP)
    } else {
        1.0 - EaseFunction::SineInOut.sample_clamped((t - POP_UP) / POP_DOWN)
    };
    1.0 + (peak - 1.0) * lift
}

/// A grow's scale `t` seconds after it started. `from` before it starts.
fn grow_scale(from: f32, t: f32) -> f32 {
    from + (1.0 - from) * EaseFunction::BackOut.sample_clamped(t / GROW)
}

fn fade(from: f32, length: f32, t: f32) -> f32 {
    if t < 0.0 {
        return 0.0;
    }
    from * (1.0 - t / length).max(0.0)
}

fn breath(seconds: f32) -> f32 {
    0.35 + 0.65 * (0.5 + 0.5 * (seconds * TAU / BREATH).sin())
}

fn deal_delay(index: usize) -> f32 {
    let diagonal = index / SIZE + index % SIZE;
    diagonal as f32 * DEAL_STEP
}

fn ripple_delay(from: usize, to: usize) -> f32 {
    let distance = (from / SIZE).abs_diff(to / SIZE) + (from % SIZE).abs_diff(to % SIZE);
    let steps_beyond_the_plus = distance.saturating_sub(1);
    steps_beyond_the_plus as f32 * RIPPLE_STEP
}

fn overlay(radius: BorderRadius, border: f32) -> impl Bundle {
    (
        Pickable::IGNORE,
        Node {
            position_type: PositionType::Absolute,
            width: percent(100),
            height: percent(100),
            border: UiRect::all(px(border)),
            border_radius: radius,
            ..default()
        },
    )
}

/// The one system that writes `UiTransform`. A node's scale is the product
/// of everything moving it, so a tile tapped while it still grows in gets
/// one answer, and a node with nothing on it sits at full size.
fn animate_scale(
    time: Res<Time>,
    mut nodes: Query<(Entity, &mut UiTransform)>,
    mut pops: Query<&mut Pop>,
    mut grows: Query<&mut Grow>,
    mut commands: Commands,
) {
    for (entity, mut transform) in &mut nodes {
        let mut scale = 1.0;
        if let Ok(mut pop) = pops.get_mut(entity) {
            scale *= pop.advance(time.delta());
            if pop.clock.is_finished() {
                commands.entity(entity).remove::<Pop>();
            }
        }
        if let Ok(mut grow) = grows.get_mut(entity) {
            scale *= grow.advance(time.delta());
            if grow.clock.is_finished() {
                commands.entity(entity).remove::<Grow>();
            }
        }
        let scale = Vec2::splat(scale);
        if transform.scale != scale {
            transform.scale = scale;
        }
    }
}

fn fade_rings(
    time: Res<Time>,
    mut rings: Query<(Entity, &mut Ring, &mut BorderColor)>,
    mut commands: Commands,
) {
    for (entity, mut ring, mut border) in &mut rings {
        let alpha = fade(1.0, RING, ring.clock.tick(time.delta()));
        border.set_all(theme::LIME.with_alpha(alpha));
        if ring.clock.is_finished() {
            commands.entity(entity).despawn();
        }
    }
}

fn fade_flashes(
    time: Res<Time>,
    mut flashes: Query<(Entity, &mut Flash, &mut BackgroundColor)>,
    mut commands: Commands,
) {
    for (entity, mut flash, mut fill) in &mut flashes {
        let alpha = fade(FLASH_ALPHA, FLASH, flash.clock.tick(time.delta()));
        fill.0 = theme::LIME.with_alpha(alpha);
        if flash.clock.is_finished() {
            commands.entity(entity).despawn();
        }
    }
}

/// Changes only the opacity, so the ring keeps the colour `hint.rs` gave it.
fn pulse(time: Res<Time>, mut rings: Query<&mut BorderColor, With<Pulse>>) {
    let alpha = breath(time.elapsed_secs());
    for mut border in &mut rings {
        let color = border.top.with_alpha(alpha);
        border.set_all(color);
    }
}

fn on_tapped(tapped: On<Tapped>, tiles: Query<(Entity, &Tile, &Node)>, mut commands: Commands) {
    let outcome = &tapped.0;
    let won = outcome.status == Status::Won;
    for (entity, tile, node) in &tiles {
        if !won && !outcome.affected.contains(&tile.index) {
            continue;
        }
        let delay = ripple_delay(outcome.index, tile.index);
        let peak = if tile.index == outcome.index {
            1.14
        } else {
            1.07
        };
        let mut tile_entity = commands.entity(entity);
        tile_entity.insert(Pop::new(peak).after(delay));
        if won || outcome.became_zero.contains(&tile.index) {
            tile_entity.with_child((
                Flash {
                    clock: Clock::new(delay, FLASH),
                },
                overlay(node.border_radius, 0.0),
            ));
        }
        tile_entity.with_child((
            Ring {
                clock: Clock::new(delay, RING),
            },
            overlay(node.border_radius, 4.0),
        ));
    }
}

fn on_dealt(_dealt: On<Dealt>, tiles: Query<(Entity, &Tile)>, mut commands: Commands) {
    for (entity, tile) in &tiles {
        commands
            .entity(entity)
            .insert(Grow::from(0.55).after(deal_delay(tile.index)));
    }
}

fn pulse_hint(add: On<Add<HintRing>>, mut commands: Commands) {
    commands.entity(add.entity).insert(Pulse);
}

fn grow_banner(add: On<Add<Banner>>, mut commands: Commands) {
    commands.entity(add.entity).insert(Grow::from(0.8));
}

#[cfg(test)]
mod tests {
    use plus_out_core::{Board, CELL_COUNT};

    use super::*;
    use crate::game::{Action, Game, testing};

    fn near(a: f32, b: f32) -> bool {
        (a - b).abs() < 1e-4
    }

    fn seconds(s: f32) -> Duration {
        Duration::from_secs_f32(s)
    }

    fn watch(world: &mut World) {
        world.add_observer(on_tapped);
        world.add_observer(on_dealt);
        for index in 0..CELL_COUNT {
            world.spawn((Tile { index }, Node::default()));
        }
    }

    fn board() -> World {
        let mut world = testing::table();
        watch(&mut world);
        world
    }

    fn pops(world: &mut World) -> Vec<(usize, f32, f32)> {
        let mut query = world.query::<(&Tile, &Pop)>();
        let mut pops: Vec<_> = query
            .iter(world)
            .map(|(tile, pop)| (tile.index, pop.peak, pop.clock.delay))
            .collect();
        pops.sort_by_key(|&(index, ..)| index);
        pops
    }

    fn manhattan(a: usize, b: usize) -> usize {
        (a / SIZE).abs_diff(b / SIZE) + (a % SIZE).abs_diff(b % SIZE)
    }

    #[test]
    fn a_tap_pops_the_plus_and_the_tapped_tile_most() {
        let mut world = board();
        testing::send(&mut world, Action::Tap(12));
        assert_eq!(world.resource::<Game>().session().status(), Status::Playing);

        let pops = pops(&mut world);
        let mut plus = Board::group(12);
        plus.sort();
        let popped: Vec<usize> = pops.iter().map(|&(index, ..)| index).collect();
        assert_eq!(popped, plus);
        let tapped = pops.iter().find(|&&(index, ..)| index == 12).unwrap().1;
        assert!(pops.iter().filter(|p| p.0 != 12).all(|p| p.1 < tapped));
        assert!(pops.iter().all(|&(.., delay)| delay == 0.0));
    }

    fn won_by_a_watched_tap() -> (World, usize) {
        let mut world = testing::table();
        let mut taps = testing::winning_taps();
        let Some(Action::Tap(last)) = taps.pop() else {
            panic!("the winning taps end with a tap");
        };
        for tap in taps {
            testing::send(&mut world, tap);
        }
        watch(&mut world);
        testing::send(&mut world, Action::Tap(last));
        assert_eq!(world.resource::<Game>().session().status(), Status::Won);
        (world, last)
    }

    #[test]
    fn a_winning_tap_ripples_out_from_the_tapped_tile() {
        let (mut world, last) = won_by_a_watched_tap();
        let pops = pops(&mut world);
        assert_eq!(pops.len(), CELL_COUNT);
        for &(a, _, delay_a) in &pops {
            if manhattan(a, last) <= 1 {
                assert_eq!(delay_a, 0.0, "the plus pops at once");
            }
            for &(b, _, delay_b) in &pops {
                if manhattan(a, last) < manhattan(b, last) && manhattan(b, last) > 1 {
                    assert!(delay_a < delay_b, "{b} is further out than {a}");
                }
            }
        }
    }

    #[test]
    fn a_win_rings_and_flashes_every_tile_without_catching_the_pointer() {
        let (mut world, _) = won_by_a_watched_tap();
        let mut tiles = world.query::<(&Tile, &Children)>();
        let overlays: Vec<Entity> = tiles
            .iter(&world)
            .flat_map(|(_, children)| children.iter())
            .collect();
        let rings = overlays.iter().filter(|&&e| world.get::<Ring>(e).is_some());
        let flashes = overlays
            .iter()
            .filter(|&&e| world.get::<Flash>(e).is_some());
        assert_eq!((rings.count(), flashes.count()), (CELL_COUNT, CELL_COUNT));
        assert_eq!(overlays.len(), 2 * CELL_COUNT);
        assert!(
            overlays
                .iter()
                .all(|&e| world.get::<Pickable>(e) == Some(&Pickable::IGNORE))
        );
    }

    #[test]
    fn a_deal_grows_every_tile_along_the_diagonals() {
        let mut world = board();
        testing::clear(&mut world, 3);
        testing::send(&mut world, Action::NextBoard);

        let mut query = world.query::<(&Tile, &Grow)>();
        let grows: Vec<(usize, f32, f32)> = query
            .iter(&world)
            .map(|(tile, grow)| (tile.index, grow.from, grow.clock.delay))
            .collect();
        assert_eq!(grows.len(), CELL_COUNT);
        let diagonal = |index: usize| index / SIZE + index % SIZE;
        for &(a, from, delay_a) in &grows {
            assert!(from < 1.0);
            for &(b, _, delay_b) in &grows {
                if diagonal(a) < diagonal(b) {
                    assert!(delay_a < delay_b, "{a} grows before {b}");
                }
            }
        }
    }

    #[test]
    fn a_refused_request_animates_nothing() {
        let mut world = testing::table();
        for tap in testing::winning_taps() {
            testing::send(&mut world, tap);
        }
        watch(&mut world);

        for action in [Action::Tap(0), Action::Undo, Action::Hint, Action::Play(1)] {
            assert!(!world.resource::<Game>().allows(action));
            testing::send(&mut world, action);
        }
        let mut moving = world.query_filtered::<(), Or<(With<Pop>, With<Grow>, With<Children>)>>();
        assert_eq!(moving.iter(&world).count(), 0);
    }

    #[test]
    fn a_pop_starts_and_ends_at_full_size() {
        let mut pop = Pop::new(1.14).after(0.1);
        assert_eq!(pop.advance(seconds(0.05)), 1.0);
        assert!(near(pop.advance(seconds(0.05 + POP_UP)), 1.14));
        assert!(!pop.clock.is_finished());
        // A millisecond over, so rounding to whole nanoseconds cannot leave
        // the clock a hair short of its end.
        assert!(near(pop.advance(seconds(POP_DOWN + 0.001)), 1.0));
        assert!(pop.clock.is_finished());
    }

    #[test]
    fn a_grow_starts_at_its_size_and_ends_at_full_size() {
        let mut grow = Grow::from(0.55).after(0.1);
        assert!(near(grow.advance(seconds(0.05)), 0.55));
        assert!(near(grow.advance(seconds(0.05)), 0.55));
        assert!(!grow.clock.is_finished());
        assert!(near(grow.advance(seconds(GROW + 0.001)), 1.0));
        assert!(grow.clock.is_finished());
    }

    #[test]
    fn an_overlay_stays_hidden_until_its_delay_is_over() {
        assert_eq!(fade(0.7, FLASH, -0.01), 0.0);
        assert_eq!(fade(0.7, FLASH, 0.0), 0.7);
        assert_eq!(fade(0.7, FLASH, FLASH), 0.0);
        assert_eq!(fade(0.7, FLASH, 2.0 * FLASH), 0.0);
    }

    #[test]
    fn the_hint_ring_breathes_between_dim_and_full() {
        let samples: Vec<f32> = (0..=140)
            .map(|step| breath(step as f32 * BREATH / 140.0))
            .collect();
        let low = samples.iter().copied().fold(f32::MAX, f32::min);
        let high = samples.iter().copied().fold(f32::MIN, f32::max);
        assert!(near(low, 0.35), "{low}");
        assert!(near(high, 1.0), "{high}");
    }
}
