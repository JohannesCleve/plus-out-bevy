---
title: Stars and saving
chapter: 14
part: Save and share
description: Show the stars each clear earns, and save the game so it's waiting the next time you play.
endsWith: A game that lights the stars of each clear one at a time on a card over the board, counts every star in the top bar, and saves itself after every change, so it's waiting the next time you play
minutes: 55
rust: 1.100.1
bevy: 0.20.1
checked: 2026-12-06
step: steps/14-stars-and-saving
---

# 14. Stars and saving

> ![Pip, happy](images/pip-happy.svg)
>
> **Pip:** Welcome back! Last time a shader brought the backdrop to life. Today every clear shows off its stars, and the game learns to remember where you were.

Since chapter 4 the rules have worked out the stars of every clear, and since chapter 10 the book has kept the best stars of each board. The player never sees them. In this chapter a card over the board shows the three stars after every win, and lights them one at a time. The top bar counts every star in the book. Then the game learns to save: the rules turn into text, the text goes into a file, and the next run reads it back, so the game is waiting where you left it. This is where the chapter ends:

![Board 1 cleared without a hint, in a window 960 points wide. In the middle of the top bar, between BOARDS and SOUND ON, a filled navy pill shows a small lime star and the number 3 in lime. The panel says BOARD 1, PAR 3 and TAPS LEFT 0, and every tile is dark. Over the board, the card shows three lime stars, over CLEARED, NO UNDO and PAR. Under the board are BOARD CLEARED and a lime NEXT BOARD button.](images/14-total.png)

**You will end with** a game that lights the stars of each clear one at a time on a card over the board, counts every star in the top bar, and saves itself after every change, so it's waiting the next time you play.

## The star picture

The font has no star, so the star is a picture: a white star on a clear background, 128 pixels square. It's white so that the game can colour it. Make a folder `game/assets/images`, and download [`star.png`](https://github.com/JohannesCleve/plus-out-bevy/raw/main/tutorial/steps/14-stars-and-saving/game/assets/images/star.png) from this chapter's step folder into it.

## A card for the stars

A win earns up to three stars. The first is the clear itself. The rules' `Stars` from chapter 4 holds the other two: `no_undo` for a clear without an undo, and `par` for a clear without a hint. The card shows all three in a row, each over a caption, and colours the ones the win earned.

Make a new file, `game/src/stars.rs`:

```rust
//! Stars. A card over the board shows the three stars a win earned, and
//! the top bar counts every star in the book.
//!
//! A winning tap lights the card's stars one at a time. A win that is put
//! in place without a tap, such as one loaded from a save, shows them all
//! at once.

use bevy::prelude::*;
use plus_out_core::Stars;

use crate::game::Game;
use crate::page::{self, Area, Page};
use crate::theme::{self, Fonts};

/// The size of a star on the card.
const CARD_STAR: f32 = 40.0;
/// The width of each star's column on the card, so the three stand evenly
/// apart whatever their captions say.
const CARD_COLUMN: f32 = 110.0;

/// The words under the three stars, in order.
const CAPTIONS: [&str; 3] = ["CLEARED", "NO UNDO", "PAR"];

/// The card over the board.
#[derive(Component)]
struct Card;

/// One of the card's stars. `place` counts from 1: the clear itself, no
/// undo, and par.
#[derive(Component)]
struct Star {
    place: usize,
}

/// The word under the star at `place`.
#[derive(Component)]
struct Caption {
    place: usize,
}

/// Whether `stars` holds the star at `place`.
fn earned(place: usize, stars: Stars) -> bool {
    match place {
        1 => true,
        2 => stars.no_undo,
        _ => stars.par,
    }
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, spawn_stars)
        .add_systems(Update, paint_card.run_if(resource_changed::<Game>));
}

fn spawn_stars(
    mut commands: Commands,
    page: Single<Entity, With<Page>>,
    assets: Res<AssetServer>,
    fonts: Res<Fonts>,
) {
    // A picture, because the font has no star. White, so a colour on the
    // node tints it.
    let star = assets.load("images/star.png");
    // In the board's row, so it lies over the board without moving any row.
    commands.spawn((
        Card,
        Node {
            display: Display::Grid,
            grid_template_columns: RepeatedGridTrack::px(3, CARD_COLUMN),
            align_self: AlignSelf::Center,
            padding: UiRect::all(px(24)),
            border: UiRect::all(px(2)),
            border_radius: BorderRadius::all(px(24)),
            ..page::area(Area::Board)
        },
        BackgroundColor(theme::NAVY_RAISED),
        BorderColor::all(theme::NAVY_LINE),
        // Above the tiles, whichever of the two was spawned first.
        ZIndex(1),
        Visibility::Hidden,
        ChildOf(*page),
        children![
            star_and_caption(1, &star, &fonts),
            star_and_caption(2, &star, &fonts),
            star_and_caption(3, &star, &fonts),
        ],
    ));
}

/// One column of the card: a star over its caption.
fn star_and_caption(place: usize, star: &Handle<Image>, fonts: &Fonts) -> impl Bundle {
    (
        Node {
            flex_direction: FlexDirection::Column,
            align_items: AlignItems::Center,
            row_gap: px(8),
            ..default()
        },
        children![
            (
                Star { place },
                ImageNode::new(star.clone()).with_color(theme::NAVY_LINE),
                Node {
                    width: px(CARD_STAR),
                    height: px(CARD_STAR),
                    ..default()
                },
            ),
            (
                Caption { place },
                theme::label(CAPTIONS[place - 1], theme::SMALL, theme::CREAM, fonts)
            ),
        ],
    )
}

/// Shows the card while the board is won. An earned star is lime. A missed
/// one keeps the colour of a line, and its caption turns dim.
fn paint_card(
    game: Res<Game>,
    mut card: Single<&mut Visibility, With<Card>>,
    mut stars: Query<(&Star, &mut ImageNode)>,
    mut captions: Query<(&Caption, &mut TextColor)>,
) {
    let Some(won) = game.session().stars() else {
        card.set_if_neq(Visibility::Hidden);
        return;
    };
    card.set_if_neq(Visibility::Inherited);
    for (star, mut image) in &mut stars {
        image.color = if earned(star.place, won) {
            theme::LIME
        } else {
            theme::NAVY_LINE
        };
    }
    for (caption, mut ink) in &mut captions {
        ink.0 = if earned(caption.place, won) {
            theme::CREAM
        } else {
            theme::DIM
        };
    }
}
```

- `Card`, `Star` and `Caption` are marker components, as in chapter 6. `Star` and `Caption` also carry their `place`, from 1 to 3, so `paint_card` knows which star each one is.
- `earned` says whether a win's `Stars` holds the star at a place. A won board always has the first one.
- `assets.load("images/star.png")` loads the picture as an asset, like the font in chapter 6, and gives back a handle. Every star the game draws shares this one picture.
- The card is a grid of three columns, each `CARD_COLUMN` wide, so the stars stand evenly apart, however long their captions are.
- `..page::area(Area::Board)` fills in the rest of the node from chapter 8's `page::area`, which puts the card in the board's row of the page. The board is in that row too, and two nodes in one grid cell lie on top of each other. `ZIndex(1)` draws the card above the tiles, as in chapter 10. `align_self: AlignSelf::Center` centres the card in the row, where it would otherwise stretch to the row's full height.
- `Visibility::Hidden` hides a node and everything in it. A hidden node still keeps its place in the layout, and clicks go through it to the tiles below. `Visibility::Inherited`, the default, shows a node whenever its parent shows.
- `ImageNode::new` draws a picture in a node. `with_color` tints it: every pixel's colour is multiplied by the tint, so a white star takes on the tint's colour exactly. The stars start in `NAVY_LINE`, the colour of a missed star.
- `paint_card` runs when `Game` changes. While the board isn't won, it hides the card. `set_if_neq` sets a value only when it differs from the one already there, so Bevy's change detection, from chapter 7, doesn't see a change that isn't one.

Open `game/src/main.rs`, and add the module and its plugin:

```rust
mod sound;
mod stars;
mod theme;
```

```rust
        .add_plugins(backdrop::plugin)
        .add_plugins(stars::plugin)
```

Run `cargo run`. Press H for a hint, and then clear board 1 with chapter 7's three taps: the top right tile, the one below it and the last tile of the fourth row. The card appears over the board:

![Board 1 just after its third tap, cleared, in a window 960 points wide. At the top are BOARDS and SOUND ON. The panel says BOARD 1, PAR 3 and TAPS LEFT 0, with three empty pips, and every tile is dark. Over the middle of the board lies a navy card with a thin outline and round corners. It holds three stars in a row, each over a caption: a lime star over CLEARED, a lime star over NO UNDO, and a dark blue star over PAR, whose caption is a paler, bluish cream. Under the board are BOARD CLEARED and a lime NEXT BOARD button.](images/14-card.png)

The hint cost the par star, so it keeps the colour of a line, and its caption turns dim. Press N, clear board 2 without a hint, and all three stars light.

> ![Pip, surprised](images/pip-surprised.svg)
>
> **Pip:** Those stars have been in the rules since chapter 4, counted on every single win. All they needed was a card to stand on!

## One star at a time

The card appears the moment the board clears, all at once, and right over the ring of light that chapter 11 sends through the tiles. It's kinder to wait a moment, then light the stars one by one, each with a little grow. In `stars.rs`, take `Status`, `Grow` and `Tapped` into the `use` lines:

```rust
use bevy::prelude::*;
use plus_out_core::{Stars, Status};

use crate::animation::Grow;
use crate::game::{Game, Tapped};
```

Add three timings above `CARD_STAR`:

```rust
// How long the reveal waits, in seconds. The first star waits for the
// board's ripple and the win's chime. A missed star doesn't light, so the
// next one comes sooner.
const FIRST_STAR: f32 = 0.7;
const AFTER_EARNED: f32 = 0.38;
const AFTER_MISSED: f32 = 0.15;
```

Add a component below `Caption`:

```rust
/// On the card while its stars light one at a time.
#[derive(Component)]
struct Reveal {
    /// Runs down to the next star's turn.
    timer: Timer,
    /// How many stars have had their turn, from 0 to 3.
    shown: usize,
}
```

Change `plugin`:

```rust
pub fn plugin(app: &mut App) {
    app.add_systems(Startup, spawn_stars)
        .add_systems(Update, (step_reveal, paint_card).chain())
        .add_observer(on_tapped);
}
```

Add two systems below `star_and_caption`:

```rust
/// A winning tap starts the reveal. `apply` changes `Game` before it
/// triggers `Tapped`, so the win is already there.
fn on_tapped(
    _tapped: On<Tapped>,
    game: Res<Game>,
    card: Single<Entity, With<Card>>,
    mut commands: Commands,
) {
    if game.session().status() == Status::Won {
        commands.entity(*card).insert(Reveal {
            timer: Timer::from_seconds(FIRST_STAR, TimerMode::Once),
            shown: 0,
        });
    }
}

/// Gives the next star its turn when the timer runs out. An earned star
/// grows in as it lights. The reveal ends after the third star, or when a
/// new board ends the win halfway through.
fn step_reveal(
    time: Res<Time>,
    game: Res<Game>,
    mut cards: Query<(Entity, &mut Reveal)>,
    stars: Query<(Entity, &Star)>,
    mut commands: Commands,
) {
    for (card, mut reveal) in &mut cards {
        let Some(won) = game.session().stars() else {
            commands.entity(card).remove::<Reveal>();
            continue;
        };
        if !reveal.timer.tick(time.delta()).just_finished() {
            continue;
        }
        reveal.shown += 1;
        let place = reveal.shown;
        if place == 1 {
            commands.entity(card).insert(Grow::from(0.9));
        }
        let pause = if earned(place, won) {
            for (entity, star) in &stars {
                if star.place == place {
                    commands.entity(entity).insert(Grow::from(0.85));
                }
            }
            AFTER_EARNED
        } else {
            AFTER_MISSED
        };
        if place == 3 {
            commands.entity(card).remove::<Reveal>();
        } else {
            reveal.timer = Timer::from_seconds(pause, TimerMode::Once);
        }
    }
}
```

And replace `paint_card` with this one:

```rust
/// Shows the card while the board is won, and lights the stars that had
/// their turn. Runs every frame, because a reveal moves on while `Game`
/// stays the same, so it writes only what differs.
fn paint_card(
    game: Res<Game>,
    card: Single<(&mut Visibility, Option<&Reveal>), With<Card>>,
    mut stars: Query<(&Star, &mut ImageNode)>,
    mut captions: Query<(&Caption, &mut TextColor)>,
) {
    let (mut visibility, reveal) = card.into_inner();
    // With no reveal on the card, every star has had its turn.
    let shown = match reveal {
        Some(reveal) => reveal.shown,
        None => 3,
    };
    let won = game.session().stars();
    // The card waits for the first star, so it doesn't hide the board's
    // ripple.
    let visible = won.is_some() && shown >= 1;
    visibility.set_if_neq(if visible {
        Visibility::Inherited
    } else {
        Visibility::Hidden
    });
    let Some(won) = won else {
        return;
    };
    for (star, mut image) in &mut stars {
        let color = if earned(star.place, won) && star.place <= shown {
            theme::LIME
        } else {
            theme::NAVY_LINE
        };
        if image.color != color {
            image.color = color;
        }
    }
    for (caption, mut ink) in &mut captions {
        let color = if earned(caption.place, won) {
            theme::CREAM
        } else {
            theme::DIM
        };
        ink.set_if_neq(TextColor(color));
    }
}
```

- `Reveal` sits on the card while its stars light. Its timer, chapter 10's `Timer`, runs down to the next star's turn, and `shown` counts the stars that had their turn so far.
- `on_tapped` observes `Tapped`, as chapter 13's backdrop does. When the tap won the board, it puts a `Reveal` on the card, with the timer set to `FIRST_STAR`.
- `step_reveal` ticks the timer with the frame's time. `just_finished` is true on the frame the timer runs out, and then the next star has its turn. The first turn grows the card in, with chapter 11's `Grow`. An earned star grows in as well, and the next turn comes after `AFTER_EARNED`. A missed star stays dark, so the next one comes sooner, after `AFTER_MISSED`. After the third turn, `remove::<Reveal>()` takes the component off the card.
- `let Some(won) = ... else` ends the reveal early when the board isn't won anymore, such as after N in the middle of it.
- `(step_reveal, paint_card).chain()` runs the two systems in that order, every frame, so `paint_card` sees the turn that `step_reveal` just gave.
- `paint_card` has no run condition now. A reveal moves on while `Game` stays the same, so it runs every frame, and writes only what differs. `ImageNode` can't be compared as a whole, so it compares the star's colour before it writes.
- `Option<&Reveal>` in the query matches the card with or without a `Reveal`, and gives back `None` when there's none. `into_inner` takes the `Single` apart, as in chapter 8.
- With no reveal on the card, every star has had its turn. That's the card's resting state, and it's also what a win that came without a tap shows.

Run the game, and clear board 1 again. For 0.7 seconds after the winning tap, the card waits, while the tiles ripple and the win plays. Then it grows in with the first star, and the other two follow. Here it is a moment after the second star lit:

![The same board, cleared this time without a hint, a moment after the card's second star lit. The stars over CLEARED and NO UNDO are lime. The third star, over PAR, is still dark blue, though its caption is already cream, because the win earned it.](images/14-reveal.png)

> ![Pip, thinking](images/pip-thinking.svg)
>
> **Pip:** It's like turning over cards one at a time. Shown all at once, they'd say the same, but the wait makes each one count.

### Why does a win without a tap skip the reveal?

Only a winning `Tapped` puts a `Reveal` on the card. A board that is won some other way never gets one, so `paint_card` counts every star as shown, and lights them all on the first frame. So far a win always comes from a tap. By the end of this chapter the game reads a won board back from a save, and its card shouldn't put on a show for a win that happened yesterday.

## The total

The book knows the best stars of each board, but nothing adds them all up yet. Open `core/src/progress.rs`, and add a method above `stars_in`:

```rust
    /// The best stars of every cleared board, added up.
    pub fn total_stars(&self) -> usize {
        let mut total = 0;
        for stars in self.best.values() {
            total += stars.count();
        }
        total
    }
```

`best.values()` goes through the book's stars, one board at a time, without the board numbers. Add a test below `stars_from_two_attempts_add_up`:

```rust
    #[test]
    fn the_total_adds_up_the_best_stars_of_every_board() {
        let mut book = ProgressBook::default();
        assert_eq!(book.total_stars(), 0);
        book.record(&won(1, true, true));
        book.record(&won(16, false, true));
        assert_eq!(book.total_stars(), 1 + 2);
        book.record(&won(1, false, false));
        assert_eq!(book.total_stars(), 3 + 2);
    }
```

Chapter 10's `won` clears a board with a hint, an undo, both or neither. Board 1 first earns one star, board 16 earns two, and a better clear of board 1 raises its best to three. Run the test:

```bash
cargo test total
```

```text
...
running 1 test
test progress::tests::the_total_adds_up_the_best_stars_of_every_board ... ok

test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 41 filtered out; finished in 0.00s
...
```

Now the top bar. Back in `stars.rs`, take `Pop` into the `use` line of `animation`:

```rust
use crate::animation::{Grow, Pop};
```

Add a size below `CARD_COLUMN`:

```rust
/// The size of the star beside the total.
const TOTAL_STAR: f32 = 16.0;
```

Add a component below `Caption`:

```rust
/// The star total in the top bar. Remembers the number it shows, so that a
/// new number can tell whether it grew.
#[derive(Component, Default)]
struct Total {
    shown: Option<usize>,
}
```

Change `plugin`:

```rust
pub fn plugin(app: &mut App) {
    app.add_systems(Startup, spawn_stars)
        .add_systems(
            Update,
            (
                (step_reveal, paint_card).chain(),
                paint_total.run_if(resource_changed::<Game>),
            ),
        )
        .add_observer(on_tapped);
}
```

In `spawn_stars`, below the card, spawn the total:

```rust
    // The middle third of the top bar, between BOARDS and SOUND. Filled and
    // with no outline, so it reads as a count, not a button.
    commands.spawn((
        page::third(Area::TopBar, JustifySelf::Center),
        ChildOf(*page),
        children![(
            Node {
                justify_content: JustifyContent::Center,
                align_items: AlignItems::Center,
                column_gap: px(6),
                border_radius: BorderRadius::all(px(22)),
                ..default()
            },
            BackgroundColor(theme::NAVY_RAISED),
            children![
                (
                    ImageNode::new(star).with_color(theme::LIME),
                    Node {
                        width: px(TOTAL_STAR),
                        height: px(TOTAL_STAR),
                        ..default()
                    },
                ),
                (
                    Total::default(),
                    theme::label("", 18.0, theme::LIME, &fonts)
                ),
            ],
        )],
    ));
```

And add a system at the end of the file:

```rust
/// Writes the total when it changed, and pops it when it grew.
fn paint_total(
    game: Res<Game>,
    total: Single<(Entity, &mut Total, &mut Text)>,
    mut commands: Commands,
) {
    let (entity, mut total, mut text) = total.into_inner();
    let new = game.book().total_stars();
    if total.shown == Some(new) {
        return;
    }
    let grew = match total.shown {
        Some(old) => new > old,
        // The first paint has nothing to compare with, so a total loaded
        // from a save just appears.
        None => false,
    };
    if grew {
        commands.entity(entity).insert(Pop::new(1.3));
    }
    total.shown = Some(new);
    text.0 = new.to_string();
}
```

- `page::third(Area::TopBar, JustifySelf::Center)` is the middle third of the top bar. BOARDS in chapter 10 took the left third, and SOUND in chapter 12 the right.
- Inside it sits a pill with the star and the number. It has a fill and no outline, so it reads as a count, and not as a button.
- `Total` remembers the number on screen in `shown`. Before the first paint there's no number yet, so it starts as `None`.
- `paint_total` runs when `Game` changes, beside the chained pair. When the total grew, it pops, with chapter 11's `Pop`. On the first paint there's nothing to compare with, so the total just appears.

Run the game, and clear board 1. The total pops to 3:

![Board 1 cleared without a hint, in a window 960 points wide. In the middle of the top bar, between BOARDS and SOUND ON, a filled navy pill shows a small lime star and the number 3 in lime. The panel says BOARD 1, PAR 3 and TAPS LEFT 0, and every tile is dark. Over the board, the card shows three lime stars, over CLEARED, NO UNDO and PAR. Under the board are BOARD CLEARED and a lime NEXT BOARD button.](images/14-total.png)

## Test the stars

The card's tests put its parts into a world, as chapter 13's backdrop tests did, and move Bevy's clock on by hand. Add a tests module at the end of `stars.rs`:

```rust
#[cfg(test)]
mod tests {
    use std::time::Duration;

    use bevy::ecs::system::RunSystemOnce;

    use super::*;
    use crate::game::Action;
    use crate::game::testing::{cleared_up_to, send, table};

    /// A table with the card, its stars and captions, the total, and the
    /// observer that starts a reveal.
    fn stars_table() -> World {
        let mut world = table();
        world.init_resource::<Time>();
        world.add_observer(on_tapped);
        world.spawn((Card, Visibility::Hidden));
        for place in 1..=3 {
            world.spawn((Star { place }, ImageNode::default()));
            world.spawn((Caption { place }, Text::default()));
        }
        world.spawn((Total::default(), Text::default()));
        world
    }

    /// Moves the clock on by `seconds`, then runs the card's two systems,
    /// as one frame of the running game would.
    fn frame(world: &mut World, seconds: f32) {
        world
            .resource_mut::<Time>()
            .advance_by(Duration::from_secs_f32(seconds));
        world.run_system_once(step_reveal).unwrap();
        world.run_system_once(paint_card).unwrap();
    }

    /// Clears the board on the table with its solution, tap by tap, as a
    /// player would.
    fn clear_live(world: &mut World) {
        let solution = world.resource::<Game>().session().puzzle().solution.clone();
        for index in solution {
            send(world, Action::Tap(index));
        }
    }

    fn card_shows(world: &mut World) -> bool {
        let mut card = world.query_filtered::<&Visibility, With<Card>>();
        *card.single(world).unwrap() == Visibility::Inherited
    }

    fn revealing(world: &mut World) -> bool {
        let mut reveals = world.query::<&Reveal>();
        reveals.iter(world).count() > 0
    }

    /// The places of the lit stars.
    fn lit(world: &mut World) -> Vec<usize> {
        let mut stars = world.query::<(&Star, &ImageNode)>();
        let mut places: Vec<usize> = stars
            .iter(world)
            .filter(|(_, image)| image.color == theme::LIME)
            .map(|(star, _)| star.place)
            .collect();
        places.sort();
        places
    }

    #[test]
    fn a_winning_tap_lights_the_stars_one_at_a_time() {
        let mut world = stars_table();
        clear_live(&mut world);
        assert!(revealing(&mut world));

        frame(&mut world, 0.65);
        assert!(!card_shows(&mut world), "the card waits for the first star");
        frame(&mut world, 0.06);
        assert!(card_shows(&mut world));
        assert_eq!(lit(&mut world), [1]);
        frame(&mut world, 0.33);
        assert_eq!(lit(&mut world), [1]);
        frame(&mut world, 0.06);
        assert_eq!(lit(&mut world), [1, 2]);
        frame(&mut world, 0.39);
        assert_eq!(lit(&mut world), [1, 2, 3]);
        assert!(!revealing(&mut world));
    }

    #[test]
    fn a_win_put_in_place_without_a_tap_shows_its_stars_at_once() {
        let mut world = stars_table();
        // A hint costs the par star, the third.
        world.insert_resource(cleared_up_to(1, 2));

        frame(&mut world, 0.0);
        assert!(card_shows(&mut world));
        assert_eq!(lit(&mut world), [1, 2]);
        assert!(!revealing(&mut world));
    }

    /// What the total says, and whether it's popping.
    fn total(world: &mut World) -> (String, bool) {
        world.run_system_once(paint_total).unwrap();
        let mut totals = world.query_filtered::<(&Text, Has<Pop>), With<Total>>();
        let (text, popping) = totals.single(world).unwrap();
        (text.0.clone(), popping)
    }

    #[test]
    fn the_total_counts_the_books_stars_and_pops_only_when_it_grows() {
        let mut world = stars_table();
        // As if loaded from a save: two boards with two stars each.
        world.insert_resource(cleared_up_to(2, 2));
        assert_eq!(total(&mut world), ("4".to_string(), false));

        send(&mut world, Action::NextBoard);
        assert_eq!(total(&mut world), ("4".to_string(), false));

        clear_live(&mut world);
        assert_eq!(total(&mut world), ("7".to_string(), true));
    }
}
```

- `stars_table` adds what the systems touch to chapter 9's `table`: Bevy's clock, the `on_tapped` observer, the card, three stars, three captions and the total. They're the components the systems read, with no nodes around them.
- `frame` moves the clock on with `advance_by`, then runs `step_reveal` and `paint_card` with `run_system_once`, as one frame of the game would.
- `clear_live` taps board 1's solution, so `apply` triggers `Tapped` after each tap, as in the game.
- `card_shows`, `revealing` and `lit` read the world back: whether the card is visible, whether it has a `Reveal`, and which stars are lime.
- The first test steps through a reveal frame by frame. The card stays hidden until 0.7 seconds have passed, the second star needs 0.38 seconds more, and the third as long again.
- The second test puts a won `Game` in place, as a save will, without a tap. The card shows on the first frame, with the two stars the win earned, and no reveal.
- The third test reads the total after each change. `Has<Pop>` is `true` when the total has a `Pop`, as in chapter 9. A total that comes with the game doesn't pop, and neither does one that stays the same, but a win that adds three stars does.

Run them:

```bash
cargo test stars::
```

```text
running 3 tests
test stars::tests::a_win_put_in_place_without_a_tap_shows_its_stars_at_once ... ok
test stars::tests::a_winning_tap_lights_the_stars_one_at_a_time ... ok
test stars::tests::the_total_counts_the_books_stars_and_pops_only_when_it_grows ... ok

test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 37 filtered out; finished in 0.00s
...
```

The colons after `stars` pick the tests in the `stars` module. Without them, `cargo test` would also run every test with `stars` anywhere in its name, such as the rules' new test for the total.

## The rules as text

A game that remembers needs its state outside the program, in a file, and a file holds bytes. Turning a value into text or bytes that can be stored or sent is called **serialization**, and turning them back into a value is deserialization. Rust's crate for both is **serde**. Its traits `Serialize` and `Deserialize` say how a type turns into data and back, and other crates pick the format.

The game's format is **JSON**, a text format for data that most languages can read. An object sits in braces, with a name and a value for each field. A list sits in square brackets. The values are strings in double quotes, numbers, `true` and `false`, and further objects and lists.

The rules go first. Open `core/Cargo.toml`, and add serde:

```toml
[dependencies]
serde = { version = "1.0.229", features = ["derive"] }
```

The `derive` feature turns on serde's derive macros, which write the code of both traits for a struct, field by field, the way Rust writes `Debug` for you. Open `core/src/board.rs`, take the two traits in at the top, and add them to the derive:

```rust
use serde::{Deserialize, Serialize};

pub const SIZE: usize = 5;
pub const CELL_COUNT: usize = SIZE * SIZE;
pub const MODULUS: u8 = 4;

/// A 5x5 board of values 0 to 3. Cell index is `row * 5 + column`.
#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub struct Board {
    cells: [u8; CELL_COUNT],
}
```

Do the same in three more files. Each takes in the traits with the same `use` line at the top. In `core/src/puzzle.rs`:

```rust
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Puzzle {
```

In `core/src/session.rs`, for two structs:

```rust
#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub struct Stars {
```

```rust
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Session {
```

And in `core/src/progress.rs`, where the `use` line goes below the one for `BTreeMap`:

```rust
use std::collections::BTreeMap;

use serde::{Deserialize, Serialize};
```

```rust
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct ProgressBook {
```

The derive works inside the module, so it can read and write private fields such as the session's `history`. Run `cargo build`:

```bash
cargo build
```

```text
   Compiling plus_out_core v0.1.0 (/path/to/plus_out/core)
   Compiling plus_out v0.1.0 (/path/to/plus_out/game)
    Finished `dev` profile [optimized + debuginfo] target(s) in 2.14s
```

Bevy uses serde too, so Cargo built it, derive macros and all, long ago. Only the rules and the game build again, and the game looks no different yet.

> ![Pip, oops](images/pip-oops.svg)
>
> **Pip:** I once left out a single derive and stared at the error for far too long. In `session.rs`, take `Deserialize` out of the derive on `Stars`, and run `cargo build`.

```text
   Compiling plus_out_core v0.1.0 (/path/to/plus_out/core)
error[E0277]: the trait bound `Stars: serde::Deserialize<'de>` is not satisfied
    --> core/src/progress.rs:16:11
     |
  16 |     best: BTreeMap<u32, Stars>,
     |           ^^^^^^^^^^^^^^^^^^^^ unsatisfied trait bound
     |
help: the trait `Deserialize<'_>` is not implemented for `Stars`
    --> core/src/session.rs:27:1
     |
  27 | pub struct Stars {
     | ^^^^^^^^^^^^^^^^
     = note: for local types consider adding `#[derive(serde::Deserialize)]` to your `Stars` type
...
     = note: required for `BTreeMap<u32, Stars>` to implement `Deserialize<'_>`
...
error: could not compile `plus_out_core` (lib) due to 3 previous errors
```

The error points at `progress.rs`, not at `session.rs`. `ProgressBook` derives `Deserialize`, and the code the derive writes reads each field. Its `best` field is a `BTreeMap<u32, Stars>`, and a map can only be read when its keys and values can. A demand like that, that a type must have a trait, is called a **trait bound**, and `Stars` doesn't meet it anymore. The `'de` after `Deserialize` is a lifetime, the name serde gives to the text being read, and you can leave it be here. The rules crate fails on its own, before Cargo ever gets to the game. Put `Deserialize` back.

## Where the save lives

Every operating system has a folder for the settings of the programs on it. Bevy finds it with `preferences_dir`. The save goes into a folder `plus_out` inside it, in a file `save.json`. Make a new file, `game/src/storage.rs`:

```rust
//! Where the save text lives: one file in the player's preferences folder.
//!
//!     macOS    ~/Library/Preferences/plus_out/save.json
//!     Linux    ~/.config/plus_out/save.json
//!     Windows  the local app-data folder, then plus_out\save.json

use std::path::{Path, PathBuf};

use bevy::platform::dirs::preferences_dir;
use bevy::prelude::*;

/// Where the save goes, or `None` on a system with no preferences folder.
fn path() -> Option<PathBuf> {
    Some(preferences_dir()?.join("plus_out").join("save.json"))
}

/// The saved text, or `None` when there's no save, or it can't be read.
pub fn load() -> Option<String> {
    std::fs::read_to_string(path()?).ok()
}

/// Replaces the saved text. A save that fails is worth a warning, but not
/// worth stopping the game for.
pub fn save(text: &str) {
    let Some(path) = path() else {
        warn!("there is no preferences folder, so the game is not saved");
        return;
    };
    if let Err(error) = write(&path, text) {
        warn!("the game could not be saved to {}: {error}", path.display());
    }
}

/// Writes the text to a temporary file first, then renames it over the
/// save. A rename replaces the file in one step, so a crash halfway through
/// the write leaves the old save as it was.
fn write(path: &Path, text: &str) -> std::io::Result<()> {
    if let Some(folder) = path.parent() {
        std::fs::create_dir_all(folder)?;
    }
    let temporary = path.with_extension("json.tmp");
    std::fs::write(&temporary, text)?;
    std::fs::rename(&temporary, path)
}

#[cfg(test)]
mod tests {
    use super::*;

    /// An empty folder of the test's own, never the real preferences folder.
    fn test_folder(name: &str) -> PathBuf {
        let folder = format!("plus_out_{name}_{}", std::process::id());
        let folder = std::env::temp_dir().join(folder);
        // Whatever a failed run left behind.
        let _ = std::fs::remove_dir_all(&folder);
        folder
    }

    #[test]
    fn a_write_makes_the_folder_and_replaces_the_save_whole() {
        let folder = test_folder("replace");
        let path = folder.join("plus_out").join("save.json");

        write(&path, "first").unwrap();
        write(&path, "second").unwrap();

        assert_eq!(std::fs::read_to_string(&path).unwrap(), "second");
        let mut names = Vec::new();
        for entry in std::fs::read_dir(path.parent().unwrap()).unwrap() {
            names.push(entry.unwrap().file_name());
        }
        assert_eq!(names, ["save.json"], "no temporary file is left behind");
        std::fs::remove_dir_all(&folder).unwrap();
    }

    #[test]
    fn a_write_that_fails_leaves_the_old_save_as_it_was() {
        let folder = test_folder("fail");
        let path = folder.join("save.json");
        write(&path, "first").unwrap();
        // A folder where the temporary file should go makes the write fail.
        std::fs::create_dir(folder.join("save.json.tmp")).unwrap();

        assert!(write(&path, "second").is_err());
        assert_eq!(std::fs::read_to_string(&path).unwrap(), "first");
        std::fs::remove_dir_all(&folder).unwrap();
    }
}
```

- `preferences_dir` comes from `bevy::platform`, Bevy's module for what differs from one operating system to another. It gives back an `Option`, with `None` where there's no such folder.
- In `path`, the `?` after `preferences_dir()` gives back `None` at once when there's no folder, as `?` does with a `Result` in chapter 3. `join` adds a name to a path.
- `std::fs` is Rust's module for files. `read_to_string` reads a whole file as text, and gives back a `Result`, which fails when there's no file yet. `.ok()` turns a `Result` into an `Option` and drops the error, because to the game, a save it can't read is the same as no save.
- `warn!` writes a warning to the game's log, like the ERROR lines of chapter 13, with WARN in front. A failed save is worth a warning, but the game plays on.
- `write` makes the folder with `create_dir_all`, which does nothing when it's there already. Then it writes the text to `save.json.tmp`, and renames that over `save.json`. A rename replaces the file in one step, so whoever reads the save finds either the old text or the new one, never half of it. That's called an **atomic write**. A plain `std::fs::write` straight into `save.json` would empty the file first, and a crash at that moment would lose the save.
- The tests work in `temp_dir`, the operating system's folder for temporary files, in a folder named after the test and the test run's process id. `let _ =` ignores the result of `remove_dir_all`, which fails when there's nothing to remove.
- The first test writes twice, and checks that the second text replaced the first and that no `.tmp` file was left behind.
- The second test puts a folder where the temporary file goes, so the write fails halfway, and checks that the save still holds the old text. A `write` with no temporary file would pass the first test, but fail this one.

Add the module to `main.rs`, below `stars`:

```rust
mod stars;
mod storage;
mod theme;
```

Run the tests:

```bash
cargo test storage
```

```text
running 2 tests
test storage::tests::a_write_that_fails_leaves_the_old_save_as_it_was ... ok
test storage::tests::a_write_makes_the_folder_and_replaces_the_save_whole ... ok

test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 40 filtered out; finished in 0.00s
...
warning: function `path` is never used
  --> game/src/storage.rs:13:4
...
warning: function `load` is never used
  --> game/src/storage.rs:18:8
...
warning: function `save` is never used
  --> game/src/storage.rs:24:8
...
```

Both pass. Nothing calls `load` and `save` yet, and so nothing calls `path` either. The next section does, so leave the warnings for now.

> ![Pip, calm](images/pip-calm.svg)
>
> **Pip:** The tests never touch your real save. Each one works in a fresh folder of its own, and tidies it away at the end.

### Where is my save?

The module's first lines say where `preferences_dir` points. On macOS the save is `~/Library/Preferences/plus_out/save.json`. On Linux it's `~/.config/plus_out/save.json`, unless `XDG_CONFIG_HOME` names another folder. On Windows it's `%LOCALAPPDATA%\plus_out\save.json`, in the folder `AppData\Local` of your user. The game makes the folder the first time it saves.

## Save and resume

Now the game decides what goes into the save, and when. Open `game/Cargo.toml`, and add serde and `serde_json`, serde's crate for JSON:

```toml
[dependencies]
bevy = { version = "0.20.1", default-features = false, features = ["2d", "ui", "bevy_audio", "wav"] }
plus_out_core = { path = "../core" }
serde = { version = "1.0.229", features = ["derive"] }
serde_json = "1.0.154"
```

The save keeps the sound switch too, so `save.rs` needs to read it and make one. In `game/src/sound.rs`, make `Sound` public, and give it two methods:

```rust
#[derive(Resource)]
pub struct Sound {
    on: bool,
}

impl Sound {
    pub fn new(on: bool) -> Sound {
        Sound { on }
    }

    pub fn is_on(&self) -> bool {
        self.on
    }
}

impl Default for Sound {
    fn default() -> Sound {
        Sound::new(true)
    }
}
```

`new` makes a switch that's on or off, and `is_on` reads it. The field stays private, so no other module can flip the switch behind the sound's back.

A save holds a session and a book, and a `Game` keeps a promise about the two, chapter 10's rule for `Play`: the board on the table is a cleared one, or the next one to clear. Open `game/src/game.rs`, and add a function at the top of `impl Game`:

```rust
    /// A saved game, put back together. `None` when the board on the table
    /// is one the book doesn't allow: a board that is neither cleared nor
    /// the next one to clear can only come from a broken save.
    pub fn resume(session: Session, book: ProgressBook) -> Option<Game> {
        let number = session.puzzle().number;
        let cleared = book.best_for(number).is_some();
        if !cleared && number != book.frontier() {
            return None;
        }
        Some(Game {
            session,
            hint: None,
            book,
        })
    }
```

A save that breaks the promise can only come from a file that was changed by hand, or went wrong, so `resume` gives back `None` for it.

Make a new file, `game/src/save.rs`:

```rust
//! Saving and resuming. Knows what is saved and when. Where the text is
//! kept is up to `storage`.
//!
//! The game saves after every change, so there is no "save on quit" to get
//! wrong, and nothing is lost when the window is closed.

use bevy::prelude::*;
use plus_out_core::{ProgressBook, Session};
use serde::{Deserialize, Serialize};

use crate::game::Game;
use crate::sound::Sound;
use crate::storage;

/// Bump this when `SaveFile` changes shape. A save of another version
/// starts a new game.
const VERSION: u32 = 1;

/// Everything the game keeps from one run to the next.
#[derive(Serialize, Deserialize)]
struct SaveFile {
    version: u32,
    session: Session,
    book: ProgressBook,
    sound: bool,
}

/// The game and the sound switch, as JSON text.
fn save_text(game: &Game, sound: &Sound) -> String {
    let file = SaveFile {
        version: VERSION,
        session: game.session().clone(),
        book: game.book().clone(),
        sound: sound.is_on(),
    };
    serde_json::to_string(&file).expect("a save holds only numbers, lists and flags")
}

/// The game and the sound switch from a save's text. `None` when the text
/// isn't a save of this version, or holds a game that can't be.
fn resume(text: &str) -> Option<(Game, Sound)> {
    let file: SaveFile = serde_json::from_str(text).ok()?;
    if file.version != VERSION {
        return None;
    }
    let game = Game::resume(file.session, file.book)?;
    Some((game, Sound::new(file.sound)))
}

/// What the game starts with: the saved game, or a new one when there's no
/// save or it can't be read.
fn start(saved: Option<String>) -> (Game, Sound) {
    if let Some(text) = saved {
        if let Some(resumed) = resume(&text) {
            return resumed;
        }
        warn!("the save could not be read, so a new game starts");
    }
    (Game::default(), Sound::default())
}

/// Puts the saved game in place before the app runs. `game` and `sound`
/// add theirs with `init_resource`, which leaves a resource that's already
/// there alone, so the order of the plugins doesn't matter.
pub fn plugin(app: &mut App) {
    let (game, sound) = start(storage::load());
    app.insert_resource(game)
        .insert_resource(sound)
        .add_systems(Update, save_when_changed);
}

/// Saves when the game or the sound switch changed. Not every change to
/// `Game` changes what is saved: the hint isn't saved, for one. So a new
/// text is written only when it differs from the last one.
fn save_when_changed(game: Res<Game>, sound: Res<Sound>, mut written: Local<String>) {
    if !game.is_changed() && !sound.is_changed() {
        return;
    }
    let text = save_text(&game, &sound);
    if text != *written {
        storage::save(&text);
        *written = text;
    }
}
```

- `SaveFile` is everything the game keeps: the session on the table, the book and the sound switch. It derives serde's traits, so its fields must have them too, which the rules' types now do.
- `version` is there for the day `SaveFile` changes shape. A save of another version starts a new game.
- `save_text` builds a `SaveFile` from the game, and `serde_json::to_string` turns it into JSON. It gives back a `Result`, because some values have no JSON, such as a map whose keys aren't strings or numbers. A save holds none of those, so `expect` says why it can't fail.
- `resume` goes the other way. `serde_json::from_str` reads the text, and the type `SaveFile` after `file:` tells it what to read. Each `?` gives back `None` at the first thing that's wrong: text that isn't a `SaveFile`, another version, or a board the book doesn't allow.
- `start` decides what the game starts with. A save that's there but can't be read gets a warning.
- `plugin` runs when `main` adds it, before the app runs, so the saved game is in place before the first frame. It puts the game and the switch in with `insert_resource`, which replaces a resource that's there. `game.rs` and `sound.rs` add theirs with `init_resource`, which leaves a resource that's already there alone, so whichever plugin comes first, the saved game wins.
- `save_when_changed` saves after every change. `is_changed` is true on the frames a resource changed, and on the first frame. `Local<String>` is a **Local**, a value a system keeps for itself from one run to the next. Here it's the last text written, so the game writes only when the save would really be different. A hint changes `Game`, but no saved field.

Add the module to `main.rs`, and its plugin below the stars':

```rust
mod page;
mod save;
mod screens;
```

```rust
        .add_plugins(stars::plugin)
        .add_plugins(save::plugin)
```

Run the game. Clear board 1 and press N. On board 2, tap the fourth tile of the middle row. Click SOUND ON to turn sound off, and close the window. The save is a file, so you can read it. On macOS:

```bash
cat ~/Library/Preferences/plus_out/save.json
```

On Linux, write `~/.config/plus_out/save.json` instead. On Windows, open the file from the question above in Notepad. `cat` prints the file all on one line. Here it is again with line breaks and spaces, so it's easier to read:

```json
{
  "version": 1,
  "session": {
    "puzzle": {
      "number": 2,
      "start": { "cells": [0, 0, 0, 0, 0, 0, 0, 0, 3, 0, 0, 0, 2, 3, 3, 0, 3, 2, 2, 0, 0, 3, 2, 3, 0] },
      "solution": [13, 17, 22],
      "allowance": 3
    },
    "history": [13],
    "undos_used": 0,
    "hints_used": 0,
    "board": { "cells": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 0, 0, 0, 3, 2, 3, 0, 0, 3, 2, 3, 0] }
  },
  "book": {
    "best": {
      "1": { "no_undo": true, "par": true }
    }
  },
  "sound": false
}
```

- `version` is 1.
- `session` holds board 2's puzzle, with where it started, its solution and its allowance, then the one tap in `history`, the undos and hints used, and the board as it is now.
- `book` holds the best stars of board 1. JSON names are always strings, so serde writes the board number 1 as `"1"`.
- `sound` is `false`.

Now run the game again:

![Board 2, back after the game was closed and run again, in a window 960 points wide. The top bar shows BOARDS, the pill with a lime star and 3, and SOUND OFF. The panel says BOARD 2, PAR 3 and TAPS LEFT 2, with one empty pip and two lime ones. No card covers the board. Seven tiles show numbers, all in the middle three columns of the bottom three rows: a 3 in the middle of the third row, and in each of the two bottom rows a 3, a 2 and a 3. The other 18 tiles are dark. Under the board are UNDO, HINT and RESTART.](images/14-resumed.png)

Board 2 is back, with its one tap and two taps left. The total says 3 and doesn't pop, and the sound is still off.

> ![Pip, proud](images/pip-proud.svg)
>
> **Pip:** Close the window whenever you like. The game is waiting right where you left it!

### Why save after every change?

A game can end without a goodbye: a crash, a forced quit, a laptop that runs out of power. In the next chapter, a browser tab closes the same way. A game that saves only when it quits loses everything since the last save each time. Saving costs little here. The text is a few hundred characters, and the game writes it only when it changed.

### What if the save is broken?

Find out! Keep a copy of your save, and write something into the file that isn't a save:

```bash
cp ~/Library/Preferences/plus_out/save.json ~/save-copy.json
echo "not a save" > ~/Library/Preferences/plus_out/save.json
cargo run
```

```text
...
2026-12-06T19:34:55.029043Z  WARN plus_out::save: the save could not be read, so a new game starts
...
```

`serde_json` can't read it, so `start` logs the warning, and board 1 starts as a new game. On its first frame, the game saves the new game over the broken file. Close the window, and put your save back:

```bash
cp ~/save-copy.json ~/Library/Preferences/plus_out/save.json
```

## Test the save

The functions in `save.rs` take text and give back text, so they can be tested without a file. Add a tests module at the end of `save.rs`:

```rust
#[cfg(test)]
mod tests {
    use plus_out_core::Puzzle;

    use super::*;
    use crate::game::testing::cleared_up_to;

    /// That `started` is a new game: board 1 with no taps, an empty book,
    /// and sound on.
    fn assert_new_game(started: &(Game, Sound)) {
        let (game, sound) = started;
        let new = Game::default();
        assert_eq!(game.session(), new.session());
        assert_eq!(game.book(), new.book());
        assert!(sound.is_on());
    }

    #[test]
    fn a_saved_game_comes_back_as_it_was() {
        // Three boards cleared, each with a hint.
        let game = cleared_up_to(3, 2);
        let (resumed, sound) = start(Some(save_text(&game, &Sound::new(false))));
        assert_eq!(resumed.session(), game.session());
        assert_eq!(resumed.book(), game.book());
        assert!(!sound.is_on());
    }

    #[test]
    fn a_save_of_another_version_starts_a_new_game() {
        let text = save_text(&cleared_up_to(2, 3), &Sound::new(false));
        let other = text.replacen(r#""version":1"#, r#""version":2"#, 1);
        assert_ne!(other, text);
        assert_new_game(&start(Some(other)));
    }

    #[test]
    fn text_that_is_not_a_save_starts_a_new_game() {
        let text = save_text(&cleared_up_to(2, 3), &Sound::new(false));
        let cut = &text[..text.len() / 2];
        for garbage in ["", "not a save", "{}", cut] {
            assert_new_game(&start(Some(garbage.to_string())));
        }
    }

    #[test]
    fn no_save_starts_a_new_game() {
        assert_new_game(&start(None));
    }

    /// A save of `session` and `book`, put together by hand.
    fn save_of(session: Session, book: ProgressBook) -> String {
        let file = SaveFile {
            version: VERSION,
            session,
            book,
            sound: true,
        };
        serde_json::to_string(&file).unwrap()
    }

    fn board(number: u32) -> Session {
        Session::new(Puzzle::generate(number, 0))
    }

    #[test]
    fn a_board_the_book_does_not_allow_starts_a_new_game() {
        let book = cleared_up_to(2, 3).book().clone();
        // A cleared board, and the next board to clear, come back.
        assert!(resume(&save_of(board(1), book.clone())).is_some());
        assert!(resume(&save_of(board(3), book.clone())).is_some());
        // Any board past that can only come from a broken save.
        assert_new_game(&start(Some(save_of(board(4), book))));
        assert_new_game(&start(Some(save_of(board(2), ProgressBook::default()))));
    }
}
```

- `assert_new_game` checks a start against a new `Game` and the default switch.
- The first test saves three cleared boards with the sound off, and starts from that text. The session, the book and the switch all come back.
- The second changes the version in the text with `replacen`, which replaces the first match only. `assert_ne!` checks that the text really changed, so the test can't pass by accident.
- The third tries four texts that aren't saves: an empty one, plain words, an empty JSON object and half of a real save.
- `save_of` builds a save by hand from any session and book, even ones `Game` wouldn't allow. The last test uses it to check `Game::resume`'s promise: with boards 1 and 2 cleared, board 1 and board 3 come back, but board 4 and an empty book with board 2 start a new game.

Run them:

```bash
cargo test save::
```

```text
running 5 tests
test save::tests::no_save_starts_a_new_game ... ok
test save::tests::a_saved_game_comes_back_as_it_was ... ok
test save::tests::a_save_of_another_version_starts_a_new_game ... ok
test save::tests::a_board_the_book_does_not_allow_starts_a_new_game ... ok
test save::tests::text_that_is_not_a_save_starts_a_new_game ... ok

test result: ok. 5 passed; 0 failed; 0 ignored; 0 measured; 42 filtered out; finished in 0.00s
...
```

<details class="deeper">
<summary>Go deeper: when the save changes shape</summary>

Say a later version of the game adds a field to `SaveFile`, such as a colour theme. `serde_json` refuses an old save without it, so the old save would start a new game, and the player loses their stars. There are two kinder ways. Mark the new field with `#[serde(default)]`, and an old save loads with the field's default value. Or keep the old `SaveFile` as its own type, read old saves with it, and turn them into the new one. That's called a migration, and `version` is what tells the game which type to read.

serde also trusts what it reads. A save changed by hand could hold a board that doesn't match its taps, which breaks chapter 4's promise about a session. `Game::resume` checks only which board is on the table. The finished game checks every part of a save after reading it, and starts a new game when any part is wrong.

Serde's site lists [the attributes](https://serde.rs/attributes.html) that change what the derive writes, and [the formats](https://serde.rs/#data-formats) it knows besides JSON. [json.org](https://www.json.org/) shows the whole of JSON on one page.

</details>

## Tidy up

Run the two tools again:

```bash
cargo fmt
cargo clippy
```

Neither should find anything to fix. `cargo test` now gives the game's 47 tests first, and the rules' 42 after them:

```text
test result: ok. 47 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
test result: ok. 42 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
```

Commit your work:

```bash
git add .
git commit -m "Stars and saving"
```

## Make it yours

Two small challenges to try on your own. Chapter 15 works the same with or without them.

1. **A star you missed.** The stars' tests never check a missed star in a reveal. Write a test where an undo costs the no-undo star. Star 3 should light only `AFTER_MISSED` after star 2's turn.
2. **A save you can read.** `serde_json::to_string_pretty` writes JSON with line breaks and spaces. Use it in `save_text`. Which test fails, and why?

<details>
<summary>Show the answers</summary>

1. Add this test to the stars' tests:

   ```rust
       #[test]
       fn a_missed_star_stays_dark_and_the_next_one_comes_sooner() {
           let mut world = stars_table();
           // An undo costs the no-undo star, the second.
           send(&mut world, Action::Tap(0));
           send(&mut world, Action::Undo);
           clear_live(&mut world);

           frame(&mut world, 0.71);
           assert_eq!(lit(&mut world), [1]);
           // The second star's turn, which lights nothing.
           frame(&mut world, 0.39);
           assert_eq!(lit(&mut world), [1]);
           frame(&mut world, 0.16);
           assert_eq!(lit(&mut world), [1, 3]);
       }
   ```

   An undo first, then the solution. The first star lights after 0.71 seconds, the second turn 0.39 seconds later lights nothing, and the third star lights 0.16 seconds after that:

   ```text
   running 4 tests
   test stars::tests::a_win_put_in_place_without_a_tap_shows_its_stars_at_once ... ok
   test stars::tests::a_winning_tap_lights_the_stars_one_at_a_time ... ok
   test stars::tests::a_missed_star_stays_dark_and_the_next_one_comes_sooner ... ok
   test stars::tests::the_total_counts_the_books_stars_and_pops_only_when_it_grows ... ok

   test result: ok. 4 passed; 0 failed; 0 ignored; 0 measured; 44 filtered out; finished in 0.00s
   ```

2. Change the last line of `save_text`:

   ```rust
       serde_json::to_string_pretty(&file).expect(\"a save holds only numbers, lists and flags\")
   ```

   The version test fails:

   ```text
   test save::tests::a_save_of_another_version_starts_a_new_game ... FAILED
   ...
   thread 'save::tests::a_save_of_another_version_starts_a_new_game' (2296534) panicked at game/src/save.rs:117:9:
   assertion `left != right` failed
   ...
   test result: FAILED. 4 passed; 1 failed; 0 ignored; 0 measured; 42 filtered out; finished in 0.00s
   ```

   The pretty text writes `"version": 1`, with a space, so `replacen` finds nothing to replace, and `assert_ne!` catches it. Write the space into the test's two strings:

   ```rust
           let other = text.replacen(r#""version": 1"#, r#""version": 2"#, 1);\n
   ```

   Run the game once, and `cat` shows the save over 86 lines, with every number of the two boards on a line of its own:

   ```text
   {
     "version": 1,
     "session": {
       "puzzle": {
         "number": 2,
         "start": {
           "cells": [
             0,
             0,
   ...
     "sound": false
   }
   ```

   The compact text is smaller, and nobody needs to read it, so put `to_string` and the test's strings back afterwards.

</details>

## Recap

- A card over the board shows the stars of a win. `ImageNode` draws a picture in a node, and `with_color` tints a white picture any colour. `Visibility::Hidden` hides a node, and `set_if_neq` writes only a value that differs.
- A winning `Tapped` puts a `Reveal` on the card, and its timer gives each star its turn. A win that comes without a tap shows its stars at once.
- Serialization turns a value into text or bytes, and deserialization turns them back. serde derives both, and `serde_json` writes and reads JSON.
- A derive of `Deserialize` needs every field to have the trait. A trait bound is such a demand, and the compiler checks it where the derive is.
- An atomic write puts the text in a temporary file and renames it over the save, so a crash never leaves half a save.
- The game saves after every change, and only when the text differs. A `Local` keeps a value of one system's own from one run to the next.
- A save that can't be read, has another version or breaks `Game`'s promise starts a new game.

The finished code for this chapter is in [`steps/14-stars-and-saving`](https://github.com/JohannesCleve/plus-out-bevy/tree/main/tutorial/steps/14-stars-and-saving). If something behaves differently on your machine, compare your files with those.

> ![Pip, wink](images/pip-wink.svg)
>
> **Pip:** Your game remembers you now, but it only lives on your own computer. In the last chapter it moves into the browser, onto a page anyone with the link can open and play.
