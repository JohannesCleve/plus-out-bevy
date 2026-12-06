---
title: Animation
chapter: 11
part: Polish
description: Animate taps, new boards, the hint and the banner.
endsWith: A game where a tap pops its plus, a win ripples across the board, a new board grows in diagonal by diagonal, the hint ring breathes and the banner grows into view
minutes: 60
rust: 1.100.1
bevy: 0.20.1
checked: 2026-12-06
step: steps/11-animation
---

# 11. Animation

> ![Pip, happy](images/pip-happy.svg)
>
> **Pip:** Welcome back! Last time the game learned to remember. Today it learns to move: tiles pop, wins ripple, and new boards grow in.

So far everything in the game happens between two frames: a tapped tile jumps to its new number, and a new board is just there. In this chapter things start to move. First the game announces every tap with an event. Then a tap makes its plus pop, with a ring around each tile it touched and a flash on each tile it cleared, and a win sends a ripple across the whole board. A new board grows in, one diagonal after another, the hint ring breathes, and the banner grows into view. Last, tests play a game in a world of their own and check what moves. This is where the chapter ends:

![Board 1 a moment after the winning tap. TAPS LEFT says 0, and the three pips are empty. Every tile is 0 now, so none shows a number. Eighteen tiles glow lime with a bright ring, spreading out from the right end of the fourth row, where the last tap landed. The seven tiles furthest from it are still dark: the first three of the top row, the first two of the second row, and the first tile of the third and of the bottom row. Under the board, BOARD CLEARED in lime, and a lime NEXT BOARD button.](images/11-ripple.png)

**You will end with** a game where a tap pops its plus, a win ripples across the board, a new board grows in diagonal by diagonal, the hint ring breathes and the banner grows into view.

## Tapped

A tile should move when the game makes a tap, not whenever the mouse clicks one. A click on a cleared board changes nothing, so nothing should move either. Only `apply` knows whether a tap went through, so `apply` announces it, the way it announces `Dealt` in chapter 10.

Open `game/src/game.rs`, and add a new event below `Dealt`:

```rust
/// The game allowed a tap on the tile at `index`, and made it.
#[derive(Event, Clone, Copy)]
pub struct Tapped {
    pub index: usize,
}
```

In `apply`, trigger it right after the change:

```rust
    game.change(*action);
    if let Action::Tap(index) = *action {
        commands.trigger(Tapped { index });
    }
```

And say so in the doc comment above `apply`:

```rust
/// Carries out a request, if the game allows it. The only code that changes
/// the game. Triggers `Tapped` after a tap, and `Dealt` when the change puts
/// a different board on the table.
```

- `Tapped` carries the index of the tile that was tapped. Like `Dealt`, it's a struct, and `#[derive(Event)]` makes it an event.
- `if let Action::Tap(index) = *action` runs its block only when the action is a tap, and takes the index out of it on the way. It works like a `match` with a single arm, as `if let Some(edge)` in chapter 6.
- `apply` returns early when the game refuses an action, so a refused tap never gets this far, and triggers nothing.

Run `cargo build`:

```text
warning: field `index` is never read
  --> game/src/game.rs:35:9
   |
34 | pub struct Tapped {
   |            ------ field in this struct
35 |     pub index: usize,
   |         ^^^^^
...
warning: `plus_out` (bin "plus_out") generated 1 warning
```

Nothing reads the index yet. The animations will, so leave the warning for now.

## A tap pops

Bevy draws each node where the layout puts it. To make a tile bigger for a moment without pushing its neighbours aside, you change its **transform** instead: a component that moves, scales or turns a node after the layout has placed it. For a UI node that's `UiTransform`. `Node` requires it, the way it requires `BackgroundColor` in chapter 9, so every tile already has one. Its `scale` holds two factors, for the width and the height, and both are 1 until something changes them. Whatever a transform does to a node, it does to the node's children too, so a tile's number grows with it.

A pop swells a tile to 1.14 times its size in 0.09 seconds, and lets it settle back in 0.24:

![A chart of the tapped tile's scale over a third of a second. A lime curve rises fast from 1.00 to 1.14 in the first 0.09 seconds, slowing as it nears the top, and then falls back to 1.00 more slowly, in a gentle S shape that ends at 0.33 seconds. The tile swells fast and settles slowly.](images/11-pop.svg)

The two halves have different shapes. On the way up, the tile starts fast and slows down near the top. On the way down, it starts slowly, speeds up, and slows down again before it lands. Each shape is an **easing function**: a curve that takes how far along an animation is, from 0 at its start to 1 at its end, and gives back how far along the change should be. Bevy has nearly forty of them in `EaseFunction`.

> ![Pip, thinking](images/pip-thinking.svg)
>
> **Pip:** `CubicOut` is a ball you toss up: fast off your hand, slow at the top. `SineInOut` is a lift: it pulls away gently and stops gently.

An animation in this game is a component on the node it moves. It holds a clock, and a system moves every clock on, each frame, and works out the node's scale from it. When the clock runs out, the animation removes itself. Make a new file, `game/src/animation.rs`:

```rust
//! Everything that moves. Each animation is a component on the node it
//! moves, and observers start them when something happens in the game.

use std::time::Duration;

use bevy::prelude::*;
use plus_out_core::Board;

use crate::board::Tile;
use crate::game::Tapped;

// How long each part takes, in seconds.
const POP_UP: f32 = 0.09;
const POP_DOWN: f32 = 0.24;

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

    fn advance(&mut self, delta: Duration) -> f32 {
        pop_scale(self.peak, self.clock.tick(delta))
    }
}

pub fn plugin(app: &mut App) {
    app.add_observer(on_tapped)
        .add_systems(Update, animate_scale);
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

/// The scale of a node is the product of everything that moves it. This is
/// the only system that writes `UiTransform`.
fn animate_scale(
    time: Res<Time>,
    mut nodes: Query<(Entity, &mut UiTransform)>,
    mut pops: Query<&mut Pop>,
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
        let scale = Vec2::splat(scale);
        if transform.scale != scale {
            transform.scale = scale;
        }
    }
}

/// Pops the tapped tile's plus, the tapped tile most.
fn on_tapped(tapped: On<Tapped>, tiles: Query<(Entity, &Tile)>, mut commands: Commands) {
    let plus = Board::group(tapped.index);
    for (entity, tile) in &tiles {
        if !plus.contains(&tile.index) {
            continue;
        }
        let peak = if tile.index == tapped.index {
            1.14
        } else {
            1.07
        };
        commands.entity(entity).insert(Pop::new(peak));
    }
}

#[cfg(test)]
mod tests {
    use super::*;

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
}
```

- `Clock` is a timer, like the banner's in chapter 10, that first waits out a delay. Its `tick` moves the timer on, and gives back the seconds since the delay ran out, so they're negative while the delay is still running. Every delay in this step is 0. The win later in this chapter needs tiles that wait.
- `Pop` holds the size to swell to, and a clock that runs for both halves. `Pop` and `new` are `pub`, so other modules can make their own nodes pop.
- `advance` moves the clock on, and asks `pop_scale` how big the node is now.
- `pop_scale` works out the lift, 0 at full size and 1 at the peak. For the first 0.09 seconds, the lift is `CubicOut` of the time so far divided by `POP_UP`, which climbs from 0 to 1. After that, it's 1 minus `SineInOut`, which falls back from 1 to 0. `sample_clamped` reads a curve at a point, and first keeps the point between 0 and 1, so a time after the end reads the curve's end.
- `1.0 + (peak - 1.0) * lift` is **linear interpolation**: it finds the value that lies a fraction `lift` of the way from 1 to `peak`. A lift of 0 gives 1, a lift of 1 gives the peak, and a lift of 0.5 gives the number halfway between.
- `animate_scale` runs every frame, for every node. It starts from a scale of 1, and multiplies in the pop's scale if the node has a `Pop`. `pops.get_mut(entity)` asks the query for one entity's `Pop`, and gives back an `Err` when that entity has none. Once the clock has run out, `remove::<Pop>()` takes the pop off the node.
- `Vec2::splat(scale)` makes a `Vec2` with the same number for the width and the height. The system writes the scale only when it changed, for the reason chapter 7's `release` checks before it writes: change detection counts every write.
- `time.delta()` is the time since the last frame, as in the banner's `time_out`. The pop moves on by the time that really passed, not by a fixed step each frame, so it takes a third of a second whether your screen draws 60 frames a second or 144. This is called **frame-rate independence**.
- `on_tapped` observes `Tapped`. `Board::group` from chapter 2 gives the indices of the tapped tile's plus. Every tile in it gets a `Pop`, and the tapped tile a bigger one. `insert` replaces a pop that's still running, so a quick second tap starts the pop over.
- The test moves a pop on to its peak, and then past its end, and checks the scale at both moments. `near` compares two `f32` values with a little room, because sums with fractions are rarely exact.

Open `main.rs`. Add the module above `mod banner;`:

```rust
mod animation;
```

And add its plugin on a line of its own, below the screens' line:

```rust
        .add_plugins(animation::plugin)
```

Run the test:

```bash
cargo test animation
```

```text
running 1 test
test animation::tests::a_pop_starts_and_ends_at_full_size ... ok

test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 15 filtered out; finished in 0.00s

running 0 tests

test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 41 filtered out; finished in 0.00s
```

Now `cargo run`, and tap a tile. Its plus jumps out and settles back, the tapped tile most.

## Rings and flashes

A pop says where the tap landed. Two more touches say what it did: a lime ring around each tile of the plus, and a lime flash on each tile the tap cleared. Both fade out by themselves. Each is a node of its own, laid over a tile.

In `animation.rs`, change the `use` line for the game, and bring in the theme below it:

```rust
use crate::game::{Game, Tapped};
use crate::theme;
```

Add two lengths below `POP_DOWN`:

```rust
const RING: f32 = 0.45;
const FLASH: f32 = 0.55;
```

Add two components above `plugin`:

```rust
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
```

Run two more systems every frame:

```rust
pub fn plugin(app: &mut App) {
    app.add_observer(on_tapped)
        .add_systems(Update, (animate_scale, fade_rings, fade_flashes));
}
```

Add these functions above `on_tapped`:

```rust
/// How visible an overlay is `t` seconds after it started, fading from
/// `from` to nothing in `length` seconds.
fn fade(from: f32, length: f32, t: f32) -> f32 {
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
```

And replace `on_tapped`:

```rust
/// Pops the tapped tile's plus, the tapped tile most. Every tile that pops
/// gets a ring, and every tile that went to 0 a flash.
fn on_tapped(
    tapped: On<Tapped>,
    game: Res<Game>,
    tiles: Query<(Entity, &Tile, &Node)>,
    mut commands: Commands,
) {
    let board = game.session().board();
    let plus = Board::group(tapped.index);
    for (entity, tile, node) in &tiles {
        if !plus.contains(&tile.index) {
            continue;
        }
        let peak = if tile.index == tapped.index {
            1.14
        } else {
            1.07
        };
        let mut tile_entity = commands.entity(entity);
        tile_entity.insert(Pop::new(peak));
        // A tap adds 1 to its plus, so a cell of it that is 0 now was 3.
        if board.cell(tile.index) == 0 {
            tile_entity.with_child((
                Flash {
                    clock: Clock::new(0.0, FLASH),
                },
                overlay(node.border_radius, 0.0),
            ));
        }
        tile_entity.with_child((
            Ring {
                clock: Clock::new(0.0, RING),
            },
            overlay(node.border_radius, 4.0),
        ));
    }
}
```

- `Ring` and `Flash` each hold a clock. They're private, because no other module makes them.
- `fade` works out how visible an overlay is: `from` at the start, and nothing at all after `length` seconds. It's a linear interpolation again, from `from` down to 0. `max(0.0)` keeps the result from going below 0 once the time is up.
- `overlay` is a bundle for a node that covers its parent, like the hint ring in chapter 9. `PositionType::Absolute` takes it out of the layout, and a width and height of 100% make it as big as its parent. It takes the tile's `border_radius`, so its corners match the tile's. `Pickable::IGNORE` lets clicks through to the tile underneath.
- `fade_rings` moves each ring's clock on, and paints its border lime, faded with `with_alpha` from chapter 10. Once its clock runs out, the ring despawns itself.
- `fade_flashes` does the same for a flash's background, starting from 0.7, so the tile's colour still shows through a little.
- `on_tapped` now reads `Game` too, and gets each tile's `Node`, for its rounded corners. It keeps `commands.entity(entity)` in a variable, because up to three things happen to the tile: the pop, a flash and a ring. `with_child` spawns an entity as a child of the tile, as for the hint ring.
- A tap adds 1 to every cell of its plus, and by chapter 2's modular arithmetic a cell goes from 3 back round to 0. So a cell of the plus that shows 0 after the tap showed 3 before it: the tap cleared it, and it gets a flash.

Run `cargo run`, and tap the top right tile, the first tap of board 1's solution in chapter 7:

![Board 1 a moment after a tap on the top right tile. TAPS LEFT says 2. Three tiles have lime rings: the tapped tile, the tile left of it and the tile below it. The tapped tile shows 3, and is drawn a little bigger than its neighbours. The tile left of it went from 3 to 0, and a lime flash fills it. Six tiles show 3 and one shows 2, all in the two right columns.](images/11-pop.png)

The ring and the flash sit on the tile, so the tapped tile's ring grows with its pop.

## A win ripples

A win deserves more than one plus. Every tile on the board pops, starting from the winning tap and spreading outwards, like a ripple on water. Each tile waits one step for every tile between it and the plus of the winning tap, so the further away it is, the later it pops.

On a grid where you can move only along rows and columns, the number of steps between two cells is the difference between their rows plus the difference between their columns. This is the **Manhattan distance**, named after the street grid of that city, where you can't cut across a block. From the middle tile, a corner is 4 steps away.

Bring in two more names from the rules:

```rust
use plus_out_core::{Board, SIZE, Status};
```

Add a step below `FLASH`:

```rust
const RIPPLE_STEP: f32 = 0.055;
```

In `impl Pop`, add a method between `new` and `advance`:

```rust
    /// The same pop, `seconds` from now.
    pub fn after(self, seconds: f32) -> Pop {
        Pop {
            clock: Clock::new(seconds, POP_UP + POP_DOWN),
            ..self
        }
    }
```

Replace `fade`:

```rust
/// How visible an overlay is `t` seconds after it started, fading from
/// `from` to nothing in `length` seconds. Hidden while it waits.
fn fade(from: f32, length: f32, t: f32) -> f32 {
    if t < 0.0 {
        return 0.0;
    }
    from * (1.0 - t / length).max(0.0)
}
```

Add the ripple's delay above `on_tapped`:

```rust
/// How long a tile waits before it pops on a win: one step for each tile
/// between it and the tapped tile's plus.
fn ripple_delay(from: usize, to: usize) -> f32 {
    let distance = (from / SIZE).abs_diff(to / SIZE) + (from % SIZE).abs_diff(to % SIZE);
    distance.saturating_sub(1) as f32 * RIPPLE_STEP
}
```

Replace `on_tapped` once more:

```rust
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
```

And add a test below the first one:

```rust
    #[test]
    fn an_overlay_stays_hidden_until_its_delay_is_over() {
        assert_eq!(fade(0.7, FLASH, -0.01), 0.0);
        assert_eq!(fade(0.7, FLASH, 0.0), 0.7);
        assert_eq!(fade(0.7, FLASH, FLASH), 0.0);
    }
```

- `after` takes the pop by value and gives back the same pop, with a clock that waits `seconds` first. `..self` takes every other field from `self`, the way `..default()` takes them from the default in every `Node`.
- `Pop::new(peak).after(delay)` reads like the sentence it stands for: a pop to this peak, after this delay.
- `fade` now gives 0 while the clock's time is negative, so an overlay stays hidden until its delay is over.
- `ripple_delay` works out the Manhattan distance between two tiles. `abs_diff` gives the difference between two unsigned numbers, whichever of them is bigger, so it never goes below 0. `saturating_sub(1)` from chapter 10 keeps the tapped tile and its plus, at a distance of 0 or 1, from waiting at all. A tile 8 steps away, in the opposite corner, waits 7 steps of 0.055 seconds.
- `on_tapped` asks the session whether this tap won. On a win no tile is skipped, and each waits its ripple delay. On any other tap only the plus pops, and its delay is 0, as before.
- The test checks three moments of a fade: just before the delay is over, the start, and the end.

Run the tests:

```bash
cargo test animation
```

```text
running 2 tests
test animation::tests::an_overlay_stays_hidden_until_its_delay_is_over ... ok
test animation::tests::a_pop_starts_and_ends_at_full_size ... ok

test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 15 filtered out; finished in 0.00s
...
```

Run the game, and clear board 1 with chapter 7's three taps: the top right tile, the one below it, and the last tile of the fourth row. A moment after the last tap, you get the picture at the start of this chapter. The ripple spreads from the right end of the fourth row, and the seven tiles furthest from it haven't lit up yet.

> ![Pip, surprised](images/pip-surprised.svg)
>
> **Pip:** Twenty-five tiles, each waiting its turn, and not one of them knows about the others!

No tile waits for another. Each got its own delay when the winning tap came in, and its own clock counts it down.

### What does the delay do?

> ![Pip, curious](images/pip-curious.svg)
>
> **Pip:** In `fade`, delete the three lines of the `if`, and win board 1 again. Guess first: when do the far tiles light up?

![The same moment of the win with the three lines deleted. All 25 tiles glow lime with a bright ring at once, and the tiles furthest from the last tap, at the top left, are even a little brighter than the ones near it.](images/11-no-delay.png)

All at once. The pops still wait: a time below 0 makes `sample_clamped` read the start of the curve, which is full size. But without the `if`, `fade` works on negative times too. `1.0 - t / length` is more than 1 while `t` is negative, so every ring and flash shows at full strength from the first frame, and starts to fade only once its delay is over. Put the three lines back.

## A new board grows in

When a new board comes onto the table, its tiles grow in from a little over half their size, one diagonal after another, from the top left corner. Each tile grows a little past full size, and settles back:

![A chart of a new tile's scale over half a second. A lime curve climbs from 0.55, fast at first, passes the dashed line at 1.00, peaks at 1.05 after 0.26 seconds, and settles back to 1.00 at 0.45 seconds. A new tile grows a little past full size, and settles back.](images/11-grow.svg)

That overshoot comes from `BackOut`, an easing function that runs past its end and comes back to it.

Change the `use` line for the game once more:

```rust
use crate::game::{Dealt, Game, Tapped};
```

Add two more lengths below `RIPPLE_STEP`:

```rust
const GROW: f32 = 0.45;
const DEAL_STEP: f32 = 0.035;
```

Add the second animation above `Ring`:

```rust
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
```

Observe `Dealt` from chapter 10:

```rust
pub fn plugin(app: &mut App) {
    app.add_observer(on_tapped)
        .add_observer(on_dealt)
        .add_systems(Update, (animate_scale, fade_rings, fade_flashes));
}
```

Add its curve below `pop_scale`:

```rust
/// A growth's scale `t` seconds after it started.
fn grow_scale(from: f32, t: f32) -> f32 {
    from + (1.0 - from) * EaseFunction::BackOut.sample_clamped(t / GROW)
}
```

Let `animate_scale` multiply in a grow too:

```rust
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
```

Add these two functions above the tests:

```rust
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
```

And a test below the last one:

```rust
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
```

- `Grow` is built like `Pop`: a scale to start from, and a clock. `Grow::from(0.55)` reads as "grow from 0.55", and `after` works as it does for a pop. While its delay runs, a grow keeps the node small.
- `grow_scale` is a linear interpolation from `from` to 1, along `BackOut`. That curve passes 1 before its end and comes back, so the tile grows to 1.05 before it settles.
- `animate_scale` multiplies the pop's scale and the grow's scale together. A node with neither stays at 1.
- `deal_delay` counts the diagonals between a tile and the top left corner, its row plus its column. The tiles on one diagonal, such as 4, 8, 12, 16 and 20, have the same sum, so they grow in together.
- `on_dealt` gives every tile a `Grow` that waits for its diagonal. As in chapter 10's `play_after_deal`, `_dealt` starts with `_`, because the observer only needs to know that a board was dealt.
- The test checks that a grow waits at 0.55, follows the curve halfway, and ends at full size.

Run the tests:

```bash
cargo test animation
```

```text
running 3 tests
test animation::tests::a_grow_waits_small_and_ends_at_full_size ... ok
test animation::tests::an_overlay_stays_hidden_until_its_delay_is_over ... ok
test animation::tests::a_pop_starts_and_ends_at_full_size ... ok

test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 15 filtered out; finished in 0.00s
...
```

Run the game, clear board 1, and press N:

![Board 2 a moment after N. The panel says BOARD 2, PAR 3 and TAPS LEFT 3, with three lime pips. The tiles grow in from the top left corner: the top left tile is at full size, each diagonal after it is a little smaller, and the bottom right tile is still only a little over half its size. Ten tiles show numbers, six 3s and four 2s, shrunk along with their tiles. UNDO and RESTART are greyed out.](images/11-deal.png)

### Why does one system write every scale?

A tile can pop and grow at the same time: tap it while the new board is still growing in. If one system wrote the pop's scale and another the grow's, whichever ran last would win, and the other animation would vanish. `animate_scale` multiplies them instead. A tile at 0.8 of its size on the way in, popped to 1.1, is drawn at 0.88. That's why its doc comment says it's the only system that writes `UiTransform`.

## The hint breathes

The hint ring from chapter 9 just sits there. Make it breathe: its border dims and brightens, slowly, so the eye finds it. `hint.rs` spawns the ring, so `animation.rs` needs to hear about each new one, and that starts with the ring's name.

> ![Pip, oops](images/pip-oops.svg)
>
> **Pip:** I once wrote a whole observer for a component I wasn't allowed to name. In `animation.rs`, add `use crate::hint::HintRing;` below the `use` line for the game, and run `cargo build`.

```text
error[E0603]: struct `HintRing` is private
  --> game/src/animation.rs:11:18
   |
11 | use crate::hint::HintRing;
   |                  ^^^^^^^^ private struct
   |
note: the struct `HintRing` is defined here
  --> game/src/hint.rs:14:1
   |
14 | struct HintRing;
   | ^^^^^^^^^^^^^^^^
```

`HintRing` has no `pub`, so only `hint.rs` may use it, like the fields of `Session` in chapter 4. The error points at your `use` line first, and then at the struct, so you know which file to open. Open `game/src/hint.rs`, and make the marker public:

```rust
pub struct HintRing;
```

Back in `animation.rs`, bring in a constant from the standard library, above the `use` line for `Duration`:

```rust
use std::f32::consts::TAU;
```

Add the length of a breath below `DEAL_STEP`:

```rust
const BREATH: f32 = 1.4;
```

Add a marker below `Flash`:

```rust
/// Makes a node's border breathe, dim and bright and dim again.
#[derive(Component)]
struct Pulse;
```

Observe new hint rings, and run one more system:

```rust
pub fn plugin(app: &mut App) {
    app.add_observer(on_tapped)
        .add_observer(on_dealt)
        .add_observer(pulse_hint)
        .add_systems(Update, (animate_scale, fade_rings, fade_flashes, pulse));
}
```

And add these functions above the tests:

```rust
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
```

- `Pulse` marks a node whose border breathes.
- `breath` follows a sine wave. `sin` goes from 0 up to 1, down to -1 and back to 0 once every `TAU`, about 6.28, so `seconds * TAU / BREATH` makes one breath every 1.4 seconds. `0.5 + 0.5 * ...` moves the wave to between 0 and 1, and the rest to between 0.35 and 1, so the ring never quite goes out.
- `pulse` gives every ring with a `Pulse` the same alpha, worked out from `time.elapsed_secs()`, the seconds since the game started. It keeps the border's colour, read from its `top` edge, and changes only the alpha. `set_all` paints all four edges.
- `pulse_hint` observes `Add<HintRing>`, a **lifecycle event**: Bevy triggers `Add` by itself whenever a component is added to an entity. So whenever `hint.rs` spawns a ring, `pulse_hint` runs, finds the new ring in `add.entity`, and gives it a `Pulse`. `hint.rs` needs no other change. It doesn't even know that its ring breathes.

Run the game, and press H. The ring around the hinted tile breathes, slowly, until you tap.

## The banner grows

Chapter 10's banner just appears. Let it grow into view, with the same `Grow` the tiles use. `Banner` is private to `banner.rs`, as `HintRing` was, so open `game/src/banner.rs` and make it public:

```rust
pub struct Banner {
```

Its field stays private: other modules may name the banner, but not touch its timer.

In `animation.rs`, bring it in above the `use` line for `Tile`:

```rust
use crate::banner::Banner;
```

Observe new banners too:

```rust
pub fn plugin(app: &mut App) {
    app.add_observer(on_tapped)
        .add_observer(on_dealt)
        .add_observer(pulse_hint)
        .add_observer(grow_banner)
        .add_systems(Update, (animate_scale, fade_rings, fade_flashes, pulse));
}
```

And add one more function above the tests:

```rust
fn grow_banner(add: On<Add<Banner>>, mut commands: Commands) {
    commands.entity(add.entity).insert(Grow::from(0.8));
}
```

`grow_banner` observes `Add<Banner>`, and gives each new banner a `Grow` from 0.8. With no `after`, it starts at once. The banner's words grow along with it, because a transform scales a node's children too.

`cargo build` has no warnings left. To watch the banner grow, make the tiers three boards long, as in chapter 10, and walk into the second tier. Put the 15 back afterwards.

## Test the animations

The tests so far check one pop or one grow on its own. Chapter 9's tests play whole games in a `World`, through the real `apply`. The animations can be tested the same way: play a game, and look at which tiles got a `Pop` or a `Grow`.

In `game.rs`, make the testing module's `table` public, so the animation's tests can use it:

```rust
    pub fn table() -> World {
```

And add a helper below it:

```rust
    /// Sends one request, then runs what the observers queued, such as
    /// `Tapped`. In the running game Bevy does that second step itself.
    pub fn send(world: &mut World, action: Action) {
        world.trigger(action);
        world.flush();
    }
```

`world.trigger` runs the observers of an action straight away, so `apply` runs. But `apply` triggers `Tapped` with `commands`, and as chapter 7 showed, a command happens a moment later, once Bevy applies it. A bare world has no schedule that does that, so `world.flush()` applies every command that waits in the world. `Tapped` is triggered, `on_tapped` runs, and the pops and rings it queues are applied too.

In `animation.rs`, the tests need a few more names. Change the start of the `tests` module:

```rust
mod tests {
    use plus_out_core::CELL_COUNT;

    use super::*;
    use crate::game::Action;
    use crate::game::testing::{send, table};
```

And add these at the end of the module:

```rust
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
```

- `board` makes a table with the two observers, and 25 entities that each have a `Tile` and a `Node`, which is all `on_tapped` and `on_dealt` look for. There's no window and no layout: here a `Node` is just a component.
- `pops` collects every tile's pop with `world.query`, which works like a system's `Query`, but straight on a world. It reads the pop's private fields, which a test inside the module may do, as in chapter 4. `sort_by_key` sorts the list by index, because a query gives back its entities in no promised order.
- The first test taps the middle tile, and checks that exactly its plus pops, the middle tile most, with no delay.
- The second test clears board 1 with its solution, and checks that all 25 tiles pop, each after its ripple delay from the last tap. `fold(0.0, f32::max)` walks the delays with a running value that starts at 0.0, and keeps the bigger of the two at each step: the longest delay. An iterator's own `max` can't compare `f32` values, because they can't always be put in order: NaN, "not a number", is neither bigger nor smaller than anything.
- The third test deals the next board too, and checks each tile's delay against its diagonal.

Run the tests:

```bash
cargo test animation
```

```text
running 6 tests
test animation::tests::a_pop_starts_and_ends_at_full_size ... ok
test animation::tests::an_overlay_stays_hidden_until_its_delay_is_over ... ok
test animation::tests::a_grow_waits_small_and_ends_at_full_size ... ok
test animation::tests::a_tap_pops_its_plus_and_the_tapped_tile_most ... ok
test animation::tests::a_win_pops_every_tile_later_the_further_it_is ... ok
test animation::tests::a_new_board_grows_in_along_the_diagonals ... ok

test result: ok. 6 passed; 0 failed; 0 ignored; 0 measured; 15 filtered out; finished in 0.00s
...
```

### Why flush?

> ![Pip, curious](images/pip-curious.svg)
>
> **Pip:** In `send`, delete `world.flush();`, and run the tests again. Which ones still pass?

```text
test animation::tests::a_win_pops_every_tile_later_the_further_it_is ... FAILED
test animation::tests::a_tap_pops_its_plus_and_the_tapped_tile_most ... FAILED
test animation::tests::a_new_board_grows_in_along_the_diagonals ... FAILED
...
thread 'animation::tests::a_tap_pops_its_plus_and_the_tapped_tile_most' (1923600) panicked at game/src/animation.rs:391:9:
assertion `left == right` failed
  left: []
 right: [7, 11, 12, 13, 17]
...
thread 'animation::tests::a_new_board_grows_in_along_the_diagonals' (1923598) panicked at game/src/animation.rs:428:9:
assertion `left == right` failed
  left: 0
 right: 25
...
test result: FAILED. 3 passed; 3 failed; 0 ignored; 0 measured; 15 filtered out; finished in 0.00s
```

The three tests that play a game fail, and the three that move one animation on pass. `apply` still runs, and still queues `Tapped`, but nothing applies the queue, so `on_tapped` never runs. Not one tile got a `Pop`: the first test finds an empty list, and the other two count 0 tiles where they expect 25. The running game needs no `flush`, because there Bevy applies the commands itself. Put `world.flush();` back.

<details class="deeper">
<summary>Go deeper: Bevy's other ways to animate</summary>

Bevy's `EaseFunction` has nearly forty curves, and [its documentation](https://docs.rs/bevy/0.20.1/bevy/curve/easing/enum.EaseFunction.html) draws each one. Bevy's own example [`easing_functions.rs`](https://github.com/bevyengine/bevy/blob/v0.20.1/examples/animation/easing_functions.rs) plays them all side by side.

Bevy also has a whole animation system, with animation clips that change the properties of an entity over time, and graphs that blend several clips together. It's mostly used for 3D models, whose clips often come from a tool such as Blender, but it can animate a UI node too, as the example [`animated_ui.rs`](https://github.com/bevyengine/bevy/blob/v0.20.1/examples/animation/animated_ui.rs) shows. For a few nodes that pop and grow when something happens, a component with a clock is less to learn, and tests read it directly.

</details>

## Tidy up

Run the two tools again:

```bash
cargo fmt
cargo clippy
```

Neither should find anything to fix. `cargo test` now gives the game's 21 tests first, and the rules' 41 after them:

```text
test result: ok. 21 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
test result: ok. 41 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
```

Commit your work:

```bash
git add .
git commit -m "Animation"
```

## Make it yours

Two small challenges to try on your own. Chapter 12 works the same with or without them.

1. **Deal from the middle.** Let a new board grow in from the middle tile outwards, instead of from the top left corner. Which test fails?
2. **Nudge the hinted tile.** When a hint ring appears, make the tile under it pop once. The ring is a child of its tile, and a child has a `ChildOf` component that knows its parent.

<details>
<summary>Show the answers</summary>

1. Count Manhattan steps from the middle tile, in `deal_delay`:

   ```rust
   /// How long a tile waits before it grows in: one step for each tile
   /// between it and the middle of the board.
   fn deal_delay(index: usize) -> f32 {
       let middle = SIZE / 2;
       let distance = (index / SIZE).abs_diff(middle) + (index % SIZE).abs_diff(middle);
       distance as f32 * DEAL_STEP
   }
   ```

   `SIZE / 2` is 2, the middle row and the middle column. The middle tile grows first, then the four around it, and the corners last. One test fails, the one that checks the diagonals:

   ```text
   test animation::tests::a_new_board_grows_in_along_the_diagonals ... FAILED
   ...
   assertion `left == right` failed
     left: 0.105000004
    right: 0.175
   ...
   test result: FAILED. 5 passed; 1 failed; 0 ignored; 0 measured; 15 filtered out; finished in 0.00s
   ```

   The first tile that doesn't match waits 3 steps of 0.035 seconds, where the test expects 5. Change the test to count from the middle too, or put the diagonals back.

2. In `pulse_hint`, find the ring's parent, and pop it:

   ```rust
   fn pulse_hint(add: On<Add<HintRing>>, parents: Query<&ChildOf>, mut commands: Commands) {
       commands.entity(add.entity).insert(Pulse);
       if let Ok(child_of) = parents.get(add.entity) {
           commands.entity(child_of.parent()).insert(Pop::new(1.1));
       }
   }
   ```

   `parents.get(add.entity)` gets the new ring's `ChildOf`, and `parent()` gives the entity of the tile it sits on. `with_child` spawns the ring together with its `ChildOf`, so the `ChildOf` is already there when `Add<HintRing>` is triggered. A peak of 1.1 is a gentler pop than a tap's.

</details>

## Recap

- A transform moves, scales or turns a node after the layout has placed it, and its children with it. Every node has a `UiTransform`.
- An easing function shapes how an animation moves from its start to its end. `sample_clamped` reads one at a point between 0 and 1.
- Linear interpolation finds the value a fraction of the way from one value to another.
- Frame-rate independence means an animation moves on by the time since the last frame, so it takes as long on every screen.
- An animation here is a component with a clock. One system moves every clock on, writes the scale, and removes the animation when it's done.
- The Manhattan distance between two cells of a grid is the difference between their rows plus the difference between their columns.
- A lifecycle event, such as `Add`, is triggered by Bevy itself when a component is added, so one module can react to what another spawns.
- `world.flush()` applies the commands waiting in a world, which a test needs after `world.trigger`.

The finished code for this chapter is in [`steps/11-animation`](https://github.com/JohannesCleve/plus-out-bevy/tree/main/tutorial/steps/11-animation). If something behaves differently on your machine, compare your files with those.

> ![Pip, wink](images/pip-wink.svg)
>
> **Pip:** The game moves now, but it doesn't make a sound. In the next chapter, every tap clicks and every win chimes, with sounds the game makes all by itself.
