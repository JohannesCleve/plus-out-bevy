---
title: Tap a tile
chapter: 7
part: Bevy draws the game
description: Turn a mouse click into a tap, and outline the cells a tap will change.
endsWith: A board you can play with the mouse, which outlines the cells a tap will change before you tap
minutes: 60
rust: 1.100.1
bevy: 0.20.1
checked: 2026-12-06
step: steps/07-tap-a-tile
---

# 7. Tap a tile

> ![Pip, happy](images/pip-happy.svg)
>
> **Pip:** Welcome back! Last time the board appeared, but it ignored every click. Today your clicks become taps, and you get to clear board 1 yourself.

In this chapter the mouse gets into the game. First the game finds out which tile you clicked, and writes it in the log. Then a click becomes a tap: input code asks for it, the game module carries it out, and the board changes. Last, the tiles under the mouse get an outline. It shows the cells a tap would change, and it turns lime while you hold the button down. This is where the chapter ends:

![Board 1 with the mouse button held down on the empty socket in the middle row, fourth column. Lime outlines ring that socket and the four tiles around it: an empty socket on its left, a deep coral 3 above it and one below it, and a coral 2 on its right.](images/07-press.png)

**You will end with** a board you can play with the mouse, which outlines the cells a tap will change before you tap.

## A click on a tile

You don't have to work out yourself which tile is under the mouse. Bevy does it for you, and that's called **picking**. On every frame, Bevy looks at where the pointer is and finds the entity under it. The `ui` feature from chapter 5 includes picking for UI nodes, so every node of the board can already be clicked. Nothing listens yet.

When the pointer does something to an entity, Bevy sends that entity an **event**: a message that something just happened. `PointerOver` says the pointer moved onto it, `PointerPress` says a button went down over it, and `PointerClick` says a button went down and came back up over it. Code that runs when an event arrives is an **observer**.

The observer will need to know which tile it hears from, but `Tile` is private to `board.rs`. Open `board.rs` and make `Tile` and its field public:

```rust
/// One cell of the board. `index` is row * 5 + column, the index the rules use.
#[derive(Component)]
pub struct Tile {
    pub index: usize,
}
```

`pub` on the struct lets other modules name the type, and `pub` on the field lets them read the index. Each needs its own `pub`. A public struct can still keep its fields private, as `Game` does.

Make a new file, `game/src/input.rs`:

```rust
//! The mouse on the board. Turns a click on a tile into a tap.

use bevy::prelude::*;

use crate::board::Tile;

pub fn plugin(app: &mut App) {
    app.add_observer(click_tile);
}

/// Runs for every click, anywhere, and acts only on a click on a tile.
fn click_tile(click: On<PointerClick>, tiles: Query<&Tile>) {
    if click.button != PointerButton::Primary {
        return;
    }
    let Ok(tile) = tiles.get(click.event_target()) else {
        return;
    };
    info!("clicked tile {}", tile.index);
}
```

- `app.add_observer(click_tile)` adds an observer. Bevy runs `click_tile` every time the event in its first parameter happens.
- `On<PointerClick>` is that first parameter. It names the event the observer listens for, and it holds the event itself, so `click.button` is the button that clicked. The other parameters work like a system's.
- `PointerButton::Primary` is the main button, usually the left one. Any other button returns straight away.
- `click.event_target()` is the entity the click is on. A question below shows why that needs a check.
- `tiles.get(...)` looks up one entity in the query. Its answer is a **Result**: `Ok` with the entity's `Tile` when it has one, or `Err` with the reason when it doesn't. A `Result` is like the `Option` from chapter 3, but its second variant carries an error instead of nothing.
- `let Ok(tile) = ... else { return; };` is the `let ... else` from chapter 4. The function goes on only when the pattern fits, so only for a tile.
- `info!` works like `println!`, but it writes a log line with the time and the module, like the lines Bevy prints.

Then open `main.rs`. Add this line below `mod game;`:

```rust
mod input;
```

And add `input::plugin` to the list of plugins:

```rust
        .add_plugins((page::plugin, game::plugin, board::plugin, input::plugin))
```

Run `cargo run`, and click three tiles: the last tile in the second row, the top left tile, and the tile in the middle of the board. Each click writes a line:

```text
2026-12-06T11:33:01.053396Z  INFO plus_out::input: clicked tile 9
2026-12-06T11:33:02.053657Z  INFO plus_out::input: clicked tile 0
2026-12-06T11:33:03.053528Z  INFO plus_out::input: clicked tile 12
```

Those are the cells' indexes from chapter 1, in row-major order: 9 is row 1, column 4, counting from 0, and 12 is the middle of the board. A click between two tiles, or outside the board, writes nothing.

### Why does click_tile check for a tile?

> ![Pip, curious](images/pip-curious.svg)
>
> **Pip:** Find out who else hears a click! Add this line at the start of `click_tile`, then run the game and click the last tile in the second row once.

```rust
    info!("click on {}", click.event_target());
```

One click, six lines:

```text
2026-12-06T11:33:11.656624Z  INFO plus_out::input: click on 391v0
2026-12-06T11:33:11.656662Z  INFO plus_out::input: click on 366v0
2026-12-06T11:33:11.656665Z  INFO plus_out::input: clicked tile 9
2026-12-06T11:33:11.656669Z  INFO plus_out::input: click on 356v0
2026-12-06T11:33:11.656671Z  INFO plus_out::input: click on 353v0
2026-12-06T11:33:11.656674Z  INFO plus_out::input: click on 67v0
```

`391v0` and the others are entity IDs. Yours may have other numbers. A pointer event starts at the entity under the pointer, and then goes to its parent, and to that one's parent, all the way up. Bevy calls this **propagation**. On web pages the same idea is called bubbling. The click started at tile 9's digit, `391v0`, which sits on top of the tile. Then it went to the tile, `366v0`, where `click_tile` found a `Tile` and wrote its line. Then it went on to the board and the page, and last to the window, `67v0`. That's the same ID as in Bevy's line "Creating new window Plus Out (67v0)" near the top of the log.

So `click_tile` runs five times for one click, and `event_target()` is where the click has got to each time. Only one of the five is a tile, so the check matters. Thanks to propagation, a click on the digit still reaches its tile.

Bevy can also attach an observer to a single entity, with `.observe`, so that it hears only that entity and its children. This game uses one observer for the whole board instead, which keeps all the mouse code in `input.rs`. Bevy's pointer events have changed more than once in recent versions, and if they change again, only this file has to follow. Remove the line again.

### What if the press and the release land on different things?

> ![Pip, oops](images/pip-oops.svg)
>
> **Pip:** Here's a trap I fell into. Press the button near the left edge of that same tile, hold it, slide onto its digit, and let go.

Nothing shows up in the log, although you never left the tile. A click needs the press and the release on the same entity. The press landed on the tile, because the digit wasn't under the pointer. The release landed on the digit, which sits on top of the tile and hides it from picking. The digit is in the way.

The digit is only there to be read, so let picking look through it. In `board.rs`, add this line to the digit's components, below `TextColor(theme::NAVY),`:

```rust
                Pickable::IGNORE,
```

`Pickable` says how picking treats an entity. `Pickable::IGNORE` means it never gets pointer events, and it doesn't hide what's under it. Picking finds the tile below the digit instead. Run the game and slide onto the digit again. Now the click counts:

```text
2026-12-06T11:33:31.866249Z  INFO plus_out::input: clicked tile 9
```

<details class="deeper">
<summary>Go deeper: observers, and the other ways parts of a game talk</summary>

An observer is a system too. It takes the same parameters, such as `Res` and `Query`, but it runs when its event is triggered, instead of once a frame on a schedule. Bevy has two more ways for parts of a game to talk. Most of the time, one system changes shared data and another reads it, as `paint_tiles` reads `Game`. And a system can write a Bevy `Message`, which other systems read the next time they run.

The guide How Bevy thinks compares the three, and says when to pick which, in [How the parts talk](https://johannescleve.com/guides/how-bevy-thinks/#how-the-parts-talk).

</details>

## Taps change the board

A click on a tile should tap its cell. But only `game.rs` can change the session, as chapter 6 made sure. So `input.rs` won't tap the cell itself. It asks for a tap, and `game.rs` carries it out.

Open `game.rs` and add this below the `use` lines:

```rust
/// A request to change the game.
#[derive(Event, Clone, Copy)]
pub enum Action {
    /// Tap the cell with this index (row * 5 + column).
    Tap(usize),
}
```

Then replace its `plugin` function with this:

```rust
pub fn plugin(app: &mut App) {
    app.init_resource::<Game>().add_observer(apply);
}

/// Carries out a request. The only code that changes the session.
fn apply(action: On<Action>, mut game: ResMut<Game>) {
    match *action {
        Action::Tap(index) => {
            game.session.tap(index);
        }
    }
}
```

- `Action` is an enum, like `Status` in chapter 4, and `#[derive(Event)]` makes it an event of your own. `Clone, Copy` let it be copied like a number.
- `Tap(usize)` is its only variant for now. Undo, a hint and a restart join it in later chapters.
- `apply` is an observer of `Action`. `ResMut<Game>` lets it change the `Game` resource, where `Res` would only let it read.
- `match *action` looks inside the `On` at the action. `*` is the dereference from chapter 3.
- `game.session.tap(index)` is chapter 4's `tap`. When the rules refuse a tap, it changes nothing.

Now `input.rs` can ask for a tap. Add this line below `use crate::board::Tile;`:

```rust
use crate::game::Action;
```

And replace `click_tile` with this, keeping its doc comment:

```rust
fn click_tile(click: On<PointerClick>, tiles: Query<&Tile>, mut commands: Commands) {
    if click.button != PointerButton::Primary {
        return;
    }
    let Ok(tile) = tiles.get(click.event_target()) else {
        return;
    };
    commands.trigger(Action::Tap(tile.index));
}
```

`commands.trigger` triggers an event. Bevy then runs every observer of that event, which here is `apply`. Like `spawn`, it's a command, so it happens a moment later, once `click_tile` is done.

There's nothing to change in `board.rs`. `apply` changes `Game`, so the run condition from chapter 6 runs `paint_tiles`, and it paints the new board. Run the game and click the last tile in the second row:

![Board 1 after one tap on the last tile of the second row. All five tiles of the right column are deep coral 3s now, and so are two tiles in the fourth column, at the top and in the fourth row. Every other tile is an empty socket.](images/07-one-tap.png)

Tile 9 is on the right edge, so its group from chapter 2 has four cells. The tap added 1 to each of them. The 2s above it, on it and below it became 3s, and the 3 on its left wrapped around to 0.

> ![Pip, proud](images/pip-proud.svg)
>
> **Pip:** That's your first real tap! The rules changed the board, and the screen just followed.

This is the path one click takes:

![Six steps in two rows. Bevy's picking finds the tile under the pointer. A PointerClick goes to the tile, then to the board, the page and the window. The observer click_tile in input.rs checks that it is a tile, and triggers the request Action::Tap(9). The observer apply in game.rs changes the session. paint_tiles in board.rs runs when Game changes, and paints the tiles. click_tile, Action::Tap and apply are the code this chapter adds.](images/07-click-to-tap.svg)

Picking sends its pointer events in `PreUpdate`, a schedule that runs before `Update` on every frame. So the session has changed by the time `paint_tiles` looks, and the board changes in the same frame as the click.

### Can you clear board 1?

> ![Pip, curious](images/pip-curious.svg)
>
> **Pip:** Board 1 can be cleared in three taps. Run the game again and find them!

Board 1 allows three taps, its allowance from chapter 3, and that's exactly as many as it needs. After the third tap the rules refuse every tap, so if three taps don't clear the board, it stays as it is. To try again, close the window and run `cargo run` once more. A later chapter adds a button for that.

<details>
<summary>Show the answer</summary>

Tap the last tile of the first, the second and the fourth row, cells 4, 9 and 19. Each 3 on the board needs one more tap to wrap around to 0, and each 2 needs two, and those three plus signs cover every cell just the right number of times. The order doesn't matter, because a tap only adds 1 to its cells, and the sum doesn't depend on the order. After the third tap every tile is an empty socket, and the rules refuse every further tap, because the board is won.

</details>

## Outline the plus

Before you tap, it helps to see which cells a tap will change. The finished game draws an outline around them while the pointer is over a tile.

First, add the outline's colour to `theme.rs`, below `NAVY_RAISED`:

```rust
pub const NAVY_LINE: Color = Color::srgb_u8(0x3D, 0x4F, 0x7F);
```

In `board.rs`, give each tile an outline. Add this line below its `BoxShadow`:

```rust
            Outline::new(px(3), px(3), Color::NONE),
```

`Outline` draws a line around a node, outside its edge. `Outline::new` takes the line's width, the gap between the line and the tile, and its colour. Each tile's outline is 3 pixels wide and 3 pixels away from it, and `Color::NONE` hides it. Bevy's docs suggest this for an outline you show and hide often: keep the component, and change its colour.

Now `input.rs`. Replace the `use` lines at the top with these:

```rust
use bevy::prelude::*;
use plus_out_core::{Board, Status};

use crate::board::Tile;
use crate::game::{Action, Game};
use crate::theme;
```

Add a resource below them:

```rust
/// Where the pointer is, in cells.
#[derive(Resource, Default)]
struct Pointer {
    /// The cell under the pointer.
    over: Option<usize>,
}
```

Replace the plugin with this one:

```rust
pub fn plugin(app: &mut App) {
    app.init_resource::<Pointer>()
        .add_observer(click_tile)
        .add_observer(over_tile)
        .add_observer(out_tile)
        .add_systems(Update, outline_plus);
}
```

And add three functions at the end of the file:

```rust
fn over_tile(over: On<PointerOver>, tiles: Query<&Tile>, mut pointer: ResMut<Pointer>) {
    let Ok(tile) = tiles.get(over.event_target()) else {
        return;
    };
    pointer.over = Some(tile.index);
}

fn out_tile(out: On<PointerOut>, tiles: Query<&Tile>, mut pointer: ResMut<Pointer>) {
    if tiles.contains(out.event_target()) {
        pointer.over = None;
    }
}

/// Outlines the cells that a tap on the tile under the pointer would change.
fn outline_plus(pointer: Res<Pointer>, game: Res<Game>, mut tiles: Query<(&Tile, &mut Outline)>) {
    if !pointer.is_changed() && !game.is_changed() {
        return;
    }
    let plus = match pointer.over {
        Some(index) if game.session().status() == Status::Playing => Board::group(index),
        _ => Vec::new(),
    };
    for (tile, mut outline) in &mut tiles {
        outline.color = if plus.contains(&tile.index) {
            theme::NAVY_LINE
        } else {
            Color::NONE
        };
    }
}
```

- `Pointer` remembers which cell the pointer is over, or `None`. It has no `pub`, because only `input.rs` needs it. `Default` gives it a starting value, with `over` set to `None`, so `init_resource` can make it.
- `over_tile` observes `PointerOver`, which arrives when the pointer moves onto an entity. It propagates like a click, so it checks for a tile in the same way.
- `out_tile` observes `PointerOut`, which arrives when the pointer leaves an entity. `tiles.contains` only asks whether the entity has a `Tile`, without handing it over.
- From one tile to the next, Bevy sends `PointerOut` for the old tile before `PointerOver` for the new one, in the same frame. So `over` ends up with the new tile.
- `outline_plus` is a system, like `paint_tiles`. It starts with **change detection**: Bevy notes every time a resource is changed, and `is_changed()` says whether that happened since this system last ran. When neither `Pointer` nor `Game` changed, the outlines are already right, and it returns.
- The `match` has a guard, as in chapter 4. Only while the game is being played does the plus come from `Board::group`, chapter 2's plus-shaped group. Otherwise it's an empty vector, and every outline is hidden.
- `plus.contains(&tile.index)` asks whether the tile is in the plus. Those tiles get the dim navy line, and the others none.

Run the game and move the pointer over the empty socket in the middle row, fourth column:

![Board 1 with the pointer over the empty socket in the middle row, fourth column. Thin, dim blue outlines ring it and the four tiles around it: an empty socket, a deep coral 3 above and one below, and a coral 2 on its right.](images/07-hover.png)

The outline follows the pointer from tile to tile, and disappears when the pointer leaves the board. Clear the board and the outline doesn't come back, because of the guard.

> ![Pip, surprised](images/pip-surprised.svg)
>
> **Pip:** Look at that! Now you can see a tap before you make it.

## Press and release

One last touch: while you hold the button down, the outline turns lime, the colour that says "this is about to happen". Add the colour to `theme.rs`, below `INK_ON_DEEP`:

```rust
pub const LIME: Color = Color::srgb_u8(0xC6, 0xFF, 0x2E);
```

In `input.rs`, add a second field to `Pointer`, below `over`:

```rust
    /// The cell the button went down on, while the button is held.
    down: Option<usize>,
```

Replace the plugin once more:

```rust
pub fn plugin(app: &mut App) {
    app.init_resource::<Pointer>()
        .add_observer(click_tile)
        .add_observer(over_tile)
        .add_observer(out_tile)
        .add_observer(press_tile)
        .add_observer(release)
        .add_systems(Update, outline_plus);
}
```

And replace `outline_plus` with these three functions:

```rust
fn press_tile(press: On<PointerPress>, tiles: Query<&Tile>, mut pointer: ResMut<Pointer>) {
    if press.button != PointerButton::Primary {
        return;
    }
    let Ok(tile) = tiles.get(press.event_target()) else {
        return;
    };
    pointer.down = Some(tile.index);
}

fn release(_release: On<PointerRelease>, mut pointer: ResMut<Pointer>) {
    if pointer.down.is_some() {
        pointer.down = None;
    }
}

/// Outlines the cells that a tap on the tile under the pointer would change:
/// dim while the pointer is over it, lime while the button is held on it.
fn outline_plus(pointer: Res<Pointer>, game: Res<Game>, mut tiles: Query<(&Tile, &mut Outline)>) {
    if !pointer.is_changed() && !game.is_changed() {
        return;
    }
    let plus = match pointer.over {
        Some(index) if game.session().status() == Status::Playing => Board::group(index),
        _ => Vec::new(),
    };
    let color = if pointer.down.is_some() && pointer.down == pointer.over {
        theme::LIME
    } else {
        theme::NAVY_LINE
    };
    for (tile, mut outline) in &mut tiles {
        outline.color = if plus.contains(&tile.index) {
            color
        } else {
            Color::NONE
        };
    }
}
```

- `press_tile` notes the tile the button went down on, in the same way `click_tile` finds its tile.
- `release` observes every `PointerRelease`, wherever the button comes up, so it doesn't look for a tile. The `_` at the start of `_release` tells Rust the parameter isn't used, so it doesn't warn about it.
- `release` checks before it writes, because change detection counts every write through `ResMut`, even one that leaves the value as it was. Without the check, every release anywhere in the window would mark `Pointer` as changed, and `outline_plus` would do its work for nothing.
- The outline is lime only when the button went down on the tile that's under the pointer now. `down` is `Some` then, and the same as `over`.

Run the game, and hold the button down on the empty socket in the middle row, fourth column. The outline turns lime, as in the picture at the start of the chapter. Let go, and the board takes the tap.

### What if you change your mind?

Press the button on a tile, hold it, and slide to another tile before you let go. The outline turns dim and moves to the new tile's plus, because `down` and `over` differ now. When you let go, nothing is tapped, because a click needs the press and the release on the same entity. That's how most buttons behave too: sliding off is how you take back a press.

<details class="deeper">
<summary>Go deeper: how does picking find the node under the pointer?</summary>

Picking works in stages, every frame, in `PreUpdate`:

1. **Pointers.** The mouse, each finger on a touch screen and each pen is a pointer, with a position and its buttons.
2. **Backends.** A backend knows one kind of thing that can be hit, and reports the entities under each pointer, nearest first. The `ui` feature brings the backend for UI nodes. Others know sprites or 3D meshes, and several can run at once.
3. **Hover.** Bevy combines the backends' reports into a hover map: which entities each pointer is over. It takes the nearest entity, and the ones below it only as long as each entity above lets them through. That's `Pickable`'s field `should_block_lower`, which is `true` unless you change it.
4. **Events.** Bevy compares the hover map with the last frame's, and with the buttons, and sends the events: `PointerOut`, `PointerOver`, `PointerPress`, `PointerRelease`, `PointerClick`, and more for drags and scrolling.

`Pickable::IGNORE` sets both of `Pickable`'s fields to `false`. With `is_hoverable` off, the digit never gets events, and with `should_block_lower` off, it lets picking through to the tile below it.

Bevy's docs on [the picking module](https://docs.rs/bevy/0.20.1/bevy/picking/index.html) describe each stage, and [observers](https://docs.rs/bevy/0.20.1/bevy/ecs/observer/index.html) has more on events and propagation.

</details>

## Tidy up

Run the two tools again:

```bash
cargo fmt
cargo clippy
```

Neither should find anything to fix. `cargo test` gives the same two results as in chapter 6, as no tests were added:

```text
test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
test result: ok. 32 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
```

Commit your work:

```bash
git add .
git commit -m "Tap a tile"
```

## Make it yours

Two small challenges to try on your own. Chapter 8 works the same with or without them.

1. **Taps left.** After every tap, write in the log how many taps are left. Chapter 4 gave `Session` a method for that. What does the log say once the taps run out?
2. **A bolder centre.** Make the outline of the tile under the pointer thicker than the outlines around it, so you can see which tile you're on.

<details>
<summary>Show the answers</summary>

1. In `apply` in `game.rs`, log `remaining()` right after the tap:

   ```rust
           Action::Tap(index) => {
               game.session.tap(index);
               info!("taps left: {}", game.session.remaining());
           }
   ```

   Click the top left tile again and again:

   ```text
   2026-12-06T11:35:00.356568Z  INFO plus_out::game: taps left: 2
   2026-12-06T11:35:01.063964Z  INFO plus_out::game: taps left: 1
   2026-12-06T11:35:01.757576Z  INFO plus_out::game: taps left: 0
   2026-12-06T11:35:02.463991Z  INFO plus_out::game: taps left: 0
   ```

   Every click after the third writes 0 again. The rules refuse those taps, but `apply` still runs for each `Action`, and logs.

2. In `outline_plus`, set each outline's width too. Add this at the start of the `for` loop:

   ```rust
           outline.width = if pointer.over == Some(tile.index) {
               px(5)
           } else {
               px(3)
           };
   ```

   `pointer.over == Some(tile.index)` compares two `Option`s, and it's true only for the tile under the pointer:

   ![Board 1 with the button held on the empty socket in the middle row, fourth column. Its lime outline is thicker than the lime outlines of the four tiles around it.](images/07-wide-centre.png)

Put both changes back afterwards, so your game matches the next chapter.

</details>

## Recap

- Picking finds the entity under the pointer and sends it pointer events, such as `PointerClick`, `PointerOver` and `PointerPress`.
- An observer runs when its event is triggered. `On<E>` names the event and holds it, and `add_observer` adds the observer to the app.
- A pointer event moves up from the entity under the pointer to its parents. That's propagation, so one observer checks `event_target()` for a tile.
- `Query::get` returns a `Result`, and `let Ok(...) else` keeps only the entities the query has.
- `Pickable::IGNORE` lets picking look through the digits to the tiles below.
- `Action` is an event of the game's own. `input.rs` triggers it, and `apply`, the only code that changes the session, carries it out.
- `Outline` draws a line around a node. Change detection tells `outline_plus` when the outlines need to change, and every write through `ResMut` counts as a change.
- A click needs the press and the release on the same entity, so sliding off a tile takes the press back.

The finished code for this chapter is in [`steps/07-tap-a-tile`](https://github.com/JohannesCleve/plus-out-bevy/tree/main/tutorial/steps/07-tap-a-tile). If something behaves differently on your machine, compare your files with those.

> ![Pip, wink](images/pip-wink.svg)
>
> **Pip:** The board answers your clicks now, but it keeps the score to itself. How many taps are left? Did you win? In the next chapter, the game tells you.
