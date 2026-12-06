//! Everything that moves. Each animation is a component on the node it
//! moves, and observers start them when something happens in the game.

use std::f32::consts::TAU;
use std::time::Duration;

use bevy::prelude::*;
use plus_out_core::{Board, SIZE, Status};

use crate::banner::Banner;
use crate::board::Tile;
use crate::game::{Dealt, Game, Tapped};
use crate::hint::HintRing;
use crate::theme;

// How long each part takes, in seconds.
const POP_UP: f32 = 0.09;
const POP_DOWN: f32 = 0.24;
const RING: f32 = 0.45;
const FLASH: f32 = 0.55;
const RIPPLE_STEP: f32 = 0.055;
const GROW: f32 = 0.45;
const DEAL_STEP: f32 = 0.035;
const BREATH: f32 = 1.4;

/// A timer that first waits out a delay.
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

    /// Moves the clock on, and gives back the seconds since the delay ran
    /// out. They're negative while the delay is still running.
    fn tick(&mut self, delta: Duration) -> f32 {
        self.timer.tick(delta).elapsed_secs() - self.delay
    }

    fn is_finished(&self) -> bool {
        self.timer.is_finished()
    }
}

/// Swells a node to `peak` times its size, and back. Removes itself when
/// it's done.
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

    /// The same pop, `seconds` from now.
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

/// Grows a node from `from` times its size to full size, a little past it
/// and back. Removes itself when it's done.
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

    /// The same growth, `seconds` from now. Until then the node stays small.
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

/// A lime ring over a tile that fades away.
#[derive(Component)]
struct Ring {
    clock: Clock,
}

/// A lime fill over a tile that fades away.
#[derive(Component)]
struct Flash {
    clock: Clock,
}

/// Makes a node's border breathe, dim and bright and dim again.
#[derive(Component)]
struct Pulse;

pub fn plugin(app: &mut App) {
    app.add_observer(on_tapped)
        .add_observer(on_dealt)
        .add_observer(pulse_hint)
        .add_observer(grow_banner)
        .add_systems(Update, (animate_scale, fade_rings, fade_flashes, pulse));
}

/// A pop's scale `t` seconds after it started.
fn pop_scale(peak: f32, t: f32) -> f32 {
    let lift = if t < POP_UP {
        EaseFunction::CubicOut.sample_clamped(t / POP_UP)
    } else {
        1.0 - EaseFunction::SineInOut.sample_clamped((t - POP_UP) / POP_DOWN)
    };
    1.0 + (peak - 1.0) * lift
}

/// A growth's scale `t` seconds after it started.
fn grow_scale(from: f32, t: f32) -> f32 {
    from + (1.0 - from) * EaseFunction::BackOut.sample_clamped(t / GROW)
}

/// The scale of a node is the product of everything that moves it. This is
/// the only system that writes `UiTransform`.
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

/// How visible an overlay is `t` seconds after it started, fading from
/// `from` to nothing in `length` seconds. Hidden while it waits.
fn fade(from: f32, length: f32, t: f32) -> f32 {
    if t < 0.0 {
        return 0.0;
    }
    from * (1.0 - t / length).max(0.0)
}

/// A node that covers its parent, with the parent's rounded corners, and
/// lets the pointer through.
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
        let alpha = fade(0.7, FLASH, flash.clock.tick(time.delta()));
        fill.0 = theme::LIME.with_alpha(alpha);
        if flash.clock.is_finished() {
            commands.entity(entity).despawn();
        }
    }
}

/// How long a tile waits before it pops on a win: one step for each tile
/// between it and the tapped tile's plus.
fn ripple_delay(from: usize, to: usize) -> f32 {
    let distance = (from / SIZE).abs_diff(to / SIZE) + (from % SIZE).abs_diff(to % SIZE);
    distance.saturating_sub(1) as f32 * RIPPLE_STEP
}

/// Pops the tapped tile's plus, the tapped tile most. On a win every tile
/// pops, in a ripple that spreads out from the plus. Every tile that pops
/// gets a ring, and every tile that went to 0 a flash.
fn on_tapped(
    tapped: On<Tapped>,
    game: Res<Game>,
    tiles: Query<(Entity, &Tile, &Node)>,
    mut commands: Commands,
) {
    let board = game.session().board();
    let won = game.session().status() == Status::Won;
    let plus = Board::group(tapped.index);
    for (entity, tile, node) in &tiles {
        if !won && !plus.contains(&tile.index) {
            continue;
        }
        let delay = ripple_delay(tapped.index, tile.index);
        let peak = if tile.index == tapped.index {
            1.14
        } else {
            1.07
        };
        let mut tile_entity = commands.entity(entity);
        tile_entity.insert(Pop::new(peak).after(delay));
        // A tap adds 1 to its plus, so a cell of it that is 0 now was 3.
        if board.cell(tile.index) == 0 {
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

/// How long a tile waits before it grows in: one step for each diagonal
/// between it and the top left corner.
fn deal_delay(index: usize) -> f32 {
    let diagonal = index / SIZE + index % SIZE;
    diagonal as f32 * DEAL_STEP
}

fn on_dealt(_dealt: On<Dealt>, tiles: Query<(Entity, &Tile)>, mut commands: Commands) {
    for (entity, tile) in &tiles {
        commands
            .entity(entity)
            .insert(Grow::from(0.55).after(deal_delay(tile.index)));
    }
}

/// How bright the hint ring is at `seconds`: from 0.35 up to 1 and back,
/// once every `BREATH` seconds.
fn breath(seconds: f32) -> f32 {
    0.35 + 0.65 * (0.5 + 0.5 * (seconds * TAU / BREATH).sin())
}

fn pulse(time: Res<Time>, mut rings: Query<&mut BorderColor, With<Pulse>>) {
    let alpha = breath(time.elapsed_secs());
    for mut border in &mut rings {
        let color = border.top.with_alpha(alpha);
        border.set_all(color);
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
    use plus_out_core::CELL_COUNT;

    use super::*;
    use crate::game::Action;
    use crate::game::testing::{send, table};

    fn near(a: f32, b: f32) -> bool {
        (a - b).abs() < 1e-4
    }

    fn seconds(s: f32) -> Duration {
        Duration::from_secs_f32(s)
    }

    #[test]
    fn a_pop_starts_and_ends_at_full_size() {
        let mut pop = Pop::new(1.14);
        assert!(near(pop.advance(seconds(POP_UP)), 1.14));
        assert!(!pop.clock.is_finished());
        // A millisecond more than the rest, so that rounding can't leave the
        // timer a hair short of its end.
        assert!(near(pop.advance(seconds(POP_DOWN + 0.001)), 1.0));
        assert!(pop.clock.is_finished());
    }

    #[test]
    fn an_overlay_stays_hidden_until_its_delay_is_over() {
        assert_eq!(fade(0.7, FLASH, -0.01), 0.0);
        assert_eq!(fade(0.7, FLASH, 0.0), 0.7);
        assert_eq!(fade(0.7, FLASH, FLASH), 0.0);
    }

    #[test]
    fn a_grow_waits_small_and_ends_at_full_size() {
        let mut grow = Grow::from(0.55).after(0.1);
        assert!(near(grow.advance(seconds(0.05)), 0.55));
        assert!(near(
            grow.advance(seconds(0.05 + GROW / 2.0)),
            grow_scale(0.55, GROW / 2.0)
        ));
        assert!(near(grow.advance(seconds(GROW / 2.0 + 0.001)), 1.0));
        assert!(grow.clock.is_finished());
    }

    /// A table with the animation's observers, and the 25 tiles they look for.
    fn board() -> World {
        let mut world = table();
        world.add_observer(on_tapped);
        world.add_observer(on_dealt);
        for index in 0..CELL_COUNT {
            world.spawn((Tile { index }, Node::default()));
        }
        world
    }

    /// Every tile with a pop, as its index, peak and delay.
    fn pops(world: &mut World) -> Vec<(usize, f32, f32)> {
        let mut query = world.query::<(&Tile, &Pop)>();
        let mut pops: Vec<_> = query
            .iter(world)
            .map(|(tile, pop)| (tile.index, pop.peak, pop.clock.delay))
            .collect();
        pops.sort_by_key(|&(index, _, _)| index);
        pops
    }

    #[test]
    fn a_tap_pops_its_plus_and_the_tapped_tile_most() {
        let mut world = board();
        send(&mut world, Action::Tap(12));
        let pops = pops(&mut world);
        let popped: Vec<usize> = pops.iter().map(|&(index, _, _)| index).collect();
        assert_eq!(popped, [7, 11, 12, 13, 17]);
        for &(index, peak, delay) in &pops {
            assert_eq!(peak, if index == 12 { 1.14 } else { 1.07 });
            assert_eq!(delay, 0.0);
        }
    }

    #[test]
    fn a_win_pops_every_tile_later_the_further_it_is() {
        let mut world = board();
        let solution = world.resource::<Game>().session().puzzle().solution.clone();
        for &index in &solution {
            send(&mut world, Action::Tap(index));
        }
        let last = *solution.last().unwrap();
        let pops = pops(&mut world);
        assert_eq!(pops.len(), CELL_COUNT);
        for &(index, _, delay) in &pops {
            assert_eq!(delay, ripple_delay(last, index));
        }
        let far = pops.iter().map(|&(_, _, delay)| delay).fold(0.0, f32::max);
        assert!(far > 0.0);
    }

    #[test]
    fn a_new_board_grows_in_along_the_diagonals() {
        let mut world = board();
        let solution = world.resource::<Game>().session().puzzle().solution.clone();
        for &index in &solution {
            send(&mut world, Action::Tap(index));
        }
        send(&mut world, Action::NextBoard);
        let mut query = world.query::<(&Tile, &Grow)>();
        let grows: Vec<(usize, f32)> = query
            .iter(&world)
            .map(|(tile, grow)| (tile.index, grow.clock.delay))
            .collect();
        assert_eq!(grows.len(), CELL_COUNT);
        for &(index, delay) in &grows {
            let diagonal = index / SIZE + index % SIZE;
            assert_eq!(delay, diagonal as f32 * DEAL_STEP);
        }
    }
}
