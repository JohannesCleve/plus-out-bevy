---
title: Show the state
chapter: 8
part: Bevy draws the game
description: Show the taps left, a tap meter and a status line that change after every tap.
endsWith: A board with a panel above it that shows the board's number, par, the taps left and a tap meter, and a status line under it that says how the board ended
minutes: 50
rust: 1.100.1
bevy: 0.20.1
checked: 2026-12-06
step: steps/08-show-the-state
---

# 8. Show the state

> ![Pip, happy](images/pip-happy.svg)
>
> **Pip:** Welcome back! Last time the board learned to take your taps, but it kept the score to itself. Today the game tells you how many taps are left, and whether you won.

In this chapter the game starts to talk. First the font moves into a resource that every module can use, because the board won't be the only thing with text any more. Then the page becomes a column of rows, and a status line under the board says how the board ended. Last, a panel above the board shows the board's number, its par and the taps left, with a row of pips that go dark one by one as you tap. This is where the chapter ends:

![Board 1 after two taps, with a panel above it. The panel shows BOARD 1, PAR 3 and, in coral, LAST TAP 1. Under the numbers sit three small round pips: two dark, spent ones and one lime. Four tiles on the board are still deep coral 3s: the bottom three of the right column, and the tile next to the middle one of those.](images/08-last-tap.png)

**You will end with** a board with a panel above it that shows the board's number, par, the taps left and a tap meter, and a status line under it that says how the board ended.

## The font gets a home

Chapter 6 loaded the font in `spawn_board`, because the digits were the only text. This chapter adds seven more pieces of text, in another module. Each could load the font again, but each would also repeat the bold weight and `Pickable::IGNORE`. Instead, `theme.rs` gets the font, and one function that makes a piece of text.

Open `theme.rs` and change its first line to this:

```rust
//! The game's colours and font, and the one way to make a piece of text.
```

Then add this at the end of the file:

```rust
/// The font every text uses.
#[derive(Resource)]
pub struct Fonts {
    rounded: Handle<Font>,
}

impl FromWorld for Fonts {
    fn from_world(world: &mut World) -> Fonts {
        Fonts {
            rounded: world
                .resource::<AssetServer>()
                .load("fonts/Fredoka-Variable.ttf"),
        }
    }
}

/// A piece of text in the game's font. The pointer passes through it, so a
/// text on a tile never takes the hover or the click from the tile.
pub fn label(text: &str, size: f32, color: Color, fonts: &Fonts) -> impl Bundle {
    (
        Text::new(text),
        TextFont {
            font: fonts.rounded.clone().into(),
            font_size: FontSize::Px(size),
            weight: FontWeight::BOLD,
            ..default()
        },
        TextColor(color),
        Pickable::IGNORE,
    )
}

pub fn plugin(app: &mut App) {
    // While the app is being built, so every `Startup` system finds it.
    app.init_resource::<Fonts>();
}
```

- `Fonts` is a resource, like `Game` in chapter 6. It holds the font's handle from chapter 6. Its field `rounded` has no `pub`, so other modules can't reach the handle. The only way to use it is `label`.
- `impl FromWorld for Fonts` tells Bevy how to make a `Fonts`. **FromWorld** is a Bevy trait with one function, `from_world`, which gets the whole `World`: every entity and every resource. `world.resource::<AssetServer>()` borrows the asset server from it, and `load` starts loading the font, as in chapter 6.
- `Game` used `Default` instead, because it needs nothing from the world to make itself. `init_resource` takes either, because Bevy implements `FromWorld` for every type that has a `Default`.
- `label` returns `impl Bundle`. A **bundle** is a group of components that you spawn together. A tuple of components is a bundle, and so is a tuple of bundles. `impl Bundle` says the function returns some type that is a bundle, without naming the type. That's called **impl Trait**. Here the type is a tuple of four components, and the Go deeper box below says more.
- `fonts.rounded.clone().into()` is chapter 6's `font.clone().into()`: a copy of the handle, turned into what `TextFont` wants.
- `plugin` makes the resource with `init_resource`, as `game.rs` does for `Game`. That happens while the app is built, before any system runs, so every `Startup` system can ask for `Res<Fonts>`.

Next, open `main.rs` and replace the line with the plugins with these two:

```rust
        .add_plugins((theme::plugin, page::plugin, game::plugin, board::plugin))
        .add_plugins(input::plugin)
```

`theme::plugin` joins at the front. The order makes no difference here, because Bevy builds every plugin before any system runs. With five plugins, the list would be too long for one line, and `cargo fmt` would spread it over seven. So `input::plugin` moves to a line of its own. From now on, each chapter adds its plugins on a new line, and `main.rs` shows which chapter brought what.

Now the board can use `label`. In `board.rs`, change the `use` line for the theme:

```rust
use crate::theme::{self, Fonts};
```

`self` in the braces brings in `theme` itself, so `theme::NAVY` still works next to `Fonts`. Replace the start of `spawn_board`, up to and including the `let font` line, with this one line:

```rust
fn spawn_board(mut commands: Commands, page: Single<Entity, With<Page>>, fonts: Res<Fonts>) {
```

And replace the digit's `children!`, which is twelve lines long, with this:

```rust
            children![(Digit { index }, theme::label("", 40.0, theme::NAVY, &fonts))],
```

The digit keeps its `Digit` marker, and gets the other four components from `label`. `(Digit { index }, theme::label(...))` is a tuple of a component and a bundle, so it's a bundle too. `label` asks for a `&Fonts`, and `&fonts` is a `&Res<Fonts>`. Rust turns one into the other on its own, because a `Res` dereferences to what it holds, as `*page` does for the `Single` in chapter 6.

Run `cargo run`. The board looks exactly as it did. That's the point: the same text, now made in one place.

### What if the resource is missing?

> ![Pip, oops](images/pip-oops.svg)
>
> **Pip:** I once forgot to add a plugin like this one. Take `theme::plugin` out of the list in `main.rs`, and run the game.

The build gives a warning, and the game stops as soon as its window opens:

```text
warning: function `plugin` is never used
  --> game/src/theme.rs:46:8
   |
46 | pub fn plugin(app: &mut App) {
   |        ^^^^^^
...
Encountered an error in system `<Enable the debug feature to see the name>`: Parameter `<Enable the debug feature to see the name>` failed validation: Resource does not exist
If this is an expected state, wrap the parameter in `Option<T>` and handle `None` when it happens, or wrap the parameter in `If<T>` to skip the system when it happens.
```

The compiler can only warn, because it can't know which resources the app will have when it runs. Bevy checks every parameter of a system before it runs the system. `spawn_board` asks for `Res<Fonts>`, and there is no `Fonts`, so Bevy stops the game with this error. A missing `Single` makes Bevy skip the system quietly, as chapter 6 showed, but a missing resource is an error.

The two `<Enable the debug feature to see the name>` stand for the names of the system and its parameter. Bevy leaves those names out of the program unless you turn on its `debug` feature, which this series doesn't. The last line names a way out, for a resource that may be missing on purpose: with `Option<Res<Fonts>>`, the system gets `None` and decides itself what to do. `Fonts` is never missing on purpose, so the fix is the plugin. Put `theme::plugin` back.

## Rows on the page

So far the page centres one thing, the board. Now it needs three rows: a panel above the board, the board, and a status line under it. A grid with one column does that, the way the board is a grid with five columns.

The status line's words, and later the panel's labels, need a quieter colour. Add it to `theme.rs`, below `LIME`:

```rust
pub const DIM: Color = Color::srgb_u8(0xB0, 0xBC, 0xDD);
```

Then replace all of `page.rs` with this:

```rust
//! The one page of the game: a column of rows. Each module spawns its own
//! node into the row it belongs in.

use bevy::prelude::*;

/// As wide as the board, so every row lines up with the board's edges.
pub const WIDTH: f32 = 444.0;

/// Marks the page. There is exactly one, alive for the whole run.
#[derive(Component)]
pub struct Page;

/// The rows of the page, top to bottom. The order here is the order on screen.
pub enum Area {
    Stats,
    Board,
    Status,
}

/// The layout for a node that sits in `area`, centred in its row.
pub fn area(area: Area) -> Node {
    Node {
        // Grid lines count from 1.
        grid_row: GridPlacement::start(area as i16 + 1),
        justify_self: JustifySelf::Center,
        ..default()
    }
}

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
            display: Display::Grid,
            grid_template_columns: RepeatedGridTrack::px(1, WIDTH),
            justify_content: JustifyContent::Center,
            align_content: AlignContent::Center,
            row_gap: px(14),
            ..default()
        },
    ));
}
```

- `WIDTH` is the board's width: five tiles of 76 pixels, four gaps of 8, and 16 pixels of padding on each side make 444. The page's one column is that wide.
- `Area` has one variant per row. Its variants hold no values, so Rust gives each one a number, its **discriminant**. They count from 0 in the order they're written: `Stats` is 0, `Board` is 1 and `Status` is 2.
- `area as i16` turns the variant into its discriminant. It's a cast, like `bound as u64` in chapter 3.
- `GridPlacement::start` puts a node in a grid row. Grid lines count from 1, so `area()` adds 1: `Stats` goes in row 1, `Board` in row 2 and `Status` in row 3.
- `area()` returns a whole `Node`, with only the row and `justify_self` set. `JustifySelf::Center` centres a node that's narrower than the column.
- In `spawn_page`, `Display::Grid` and `RepeatedGridTrack::px(1, WIDTH)` make the grid with one column, like the board's grid in chapter 6. `justify_content` and `align_content` centre the grid in the window, across and down, and `row_gap` puts 14 pixels between the rows.

Now put the board in its row. In `board.rs`, change the `use` line for the page:

```rust
use crate::page::{self, Area, Page};
```

In the board's `Node`, replace `..default()` with the board's area, so it ends like this:

```rust
                border_radius: BorderRadius::all(px(28)),
                ..page::area(Area::Board)
```

Chapter 5 explained `..default()` with chapter 4's `..small_puzzle()`: every field you don't set comes from another value. Here that value is the `Node` that `area` returns, so the board gets its row and its centring from there. Run `cargo build`:

```text
warning: variants `Stats` and `Status` are never constructed
...
warning: constant `DIM` is never used
```

The board sits in row 2 now. The warnings list what's still to come: two rows and a colour.

## The status line

Make a new file, `game/src/hud.rs`. HUD is short for heads-up display, the name games give to the numbers and words drawn around the play.

```rust
//! What the game says around the board, all painted from `Game`.

use bevy::prelude::*;
use plus_out_core::{Session, Status};

use crate::game::Game;
use crate::page::{self, Area, Page};
use crate::theme::{self, Fonts};

/// Marks the status line under the board.
#[derive(Component)]
struct StatusLine;

/// What the status line says, and in which colour. Nothing while playing.
fn status(session: &Session) -> (&'static str, Color) {
    match session.status() {
        Status::Playing => ("", theme::DIM),
        Status::Failed => ("OUT OF TAPS", theme::CORAL),
        Status::Won => ("BOARD CLEARED", theme::LIME),
    }
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, spawn_hud)
        .add_systems(Update, paint_status.run_if(resource_changed::<Game>));
}

fn spawn_hud(mut commands: Commands, page: Single<Entity, With<Page>>, fonts: Res<Fonts>) {
    commands.spawn((
        StatusLine,
        theme::label("", 20.0, theme::DIM, &fonts),
        // A fixed height, so the page doesn't jump when the line fills or empties.
        Node {
            min_height: px(28),
            ..page::area(Area::Status)
        },
        ChildOf(*page),
    ));
}

fn paint_status(game: Res<Game>, line: Single<(&mut Text, &mut TextColor), With<StatusLine>>) {
    let (words, color) = status(game.session());
    let (mut text, mut text_color) = line.into_inner();
    text.0 = words.to_string();
    text_color.0 = color;
}
```

- `StatusLine` marks the line's text, like `Digit` marks a digit in chapter 6.
- `status` works out what the line says from the session alone. It returns a tuple of the words and their colour, and empty words while you play.
- `&'static str` is a string slice that stays valid for the whole run. Text written in quotes is part of the program itself, so it always does.
- `plugin` gives `paint_status` the run condition of `paint_tiles`, so it runs only on frames where `Game` changed.
- `spawn_hud` makes the line a child of the page with `ChildOf`, as `spawn_board` does with the board. `..page::area(Area::Status)` puts it in row 3.
- `min_height: px(28)` keeps the row 28 pixels high, even while the line is empty. Without it, the row would grow when the board ends, and the whole page would jump.
- `let (words, color) = ...` is a pattern, like `let Some(last)` in chapter 4. It names both parts of the tuple. Every tuple of two fits it, so it needs no `else`.
- `paint_status` finds the line with `Single`, as `spawn_board` finds the page. `into_inner()` takes the two components out of the `Single` as a tuple, and the next pattern names them, with `mut` so they can be changed. `text.0` is the string the text shows, as in `paint_tiles`, and `text_color.0` is its colour.

Open `main.rs` and add the module below `mod game;`:

```rust
mod hud;
```

Then add its plugin on a new line, below the one for `input::plugin`:

```rust
        .add_plugins(hud::plugin)
```

Run `cargo build`. One warning is left, for the panel's row:

```text
warning: variant `Stats` is never constructed
```

Now `cargo run`, and clear board 1 with the three taps from chapter 7, on the last tile of the first, the second and the fourth row:

![Board 1 cleared: all 25 tiles are empty sockets. Under the board, in lime capitals, it says BOARD CLEARED.](images/08-cleared.png)

Run the game again and tap the top left tile three times. After the third tap the taps run out, and the line says OUT OF TAPS, in coral.

> ![Pip, proud](images/pip-proud.svg)
>
> **Pip:** The game talks! And every word comes from the session, through one small function.

This is the page the chapter builds. The panel's row is still empty, and the next section fills it:

![On the left, the three variants of Area: Stats is 0, so row 1. Board is 1, so row 2. Status is 2, so row 3. An arrow leads from each to a row of the page, a grid of one column. Row 1 holds the panel, from hud.rs. Row 2 holds the board, from board.rs. Row 3 holds the status line, also from hud.rs. The variants, the panel and the status line are new in this chapter.](images/08-page-rows.svg)

### Which row comes first?

> ![Pip, curious](images/pip-curious.svg)
>
> **Pip:** The order of the variants is the order on the screen. Swap `Board` and `Status` in `Area`, and clear the board again!

The status line moves above the board. Nothing in `hud.rs` or `board.rs` changed. Each module only says which area its node belongs in, and the order of `Area` decides where that is. The page has one list of rows, and nothing else to keep in step with it. Put `Board` back above `Status`.

## The panel above the board

The panel shows three numbers side by side, each a small label over a large value: the board's number, its par and the taps left. Under them sits the meter, a row of pips, one per tap of the allowance.

The labels need a size. Add it to `theme.rs`, below `DIM`:

```rust
/// The size of small print, such as the labels over the numbers.
pub const SMALL: f32 = 16.0;
```

The panel's three columns need a width. In `page.rs`, add this below `WIDTH`:

```rust
/// The space between two buttons side by side.
pub const BUTTON_GAP: f32 = 12.0;
/// The width of one of three buttons side by side across the page.
pub const THIRD: f32 = (WIDTH - 2.0 * BUTTON_GAP) / 3.0;
```

Chapter 9 puts three buttons side by side under the board. The panel's columns get the same widths, so they line up with the buttons. Rust works out `THIRD` when it builds the program: 444, minus two gaps of 12, divided by 3, is 140.

Now `hud.rs`. Add two new types above the doc comment of `StatusLine`:

```rust
/// A text that shows one fact about the session.
#[derive(Component, Clone, Copy)]
enum Readout {
    /// The board's number.
    Number,
    Par,
    /// "TAPS LEFT", or "LAST TAP" while one is left.
    TapsLabel,
    TapsLeft,
}

/// Holds the pips. Its children are made anew after every change.
#[derive(Component)]
struct Meter;
```

And a third one below `struct StatusLine;`:

```rust
/// One tap of the allowance, as the meter draws it.
enum Pip {
    /// Already used.
    Spent,
    /// Still to use, and within par: filled lime.
    Par,
    /// Still to use, beyond par: a lime ring.
    Spare,
}
```

- `Readout` is a component, and an enum. Each of the four texts that change gets one, and its variant says which fact the text shows. `Clone, Copy` let a system copy it out of a query, as with `Action` in chapter 7.
- `Meter` marks the row that holds the pips.
- `Pip` is what one pip of the meter shows. A used tap is spent. A tap still to use is filled up to par, and only a ring after par. Board 1's allowance is its par, 3, so it has no rings. A longer board gets a few taps more than par, the slack from chapter 3, and those are the rings.

Next, the functions that work out what the panel shows. Add them above the doc comment of `status`:

```rust
/// The pips for a session, the first tap on the left.
fn pips(session: &Session) -> Vec<Pip> {
    let allowance = session.puzzle().allowance;
    let par = session.puzzle().par();
    let used = allowance - session.remaining();
    let mut pips = Vec::new();
    for position in 0..allowance {
        if position < used {
            pips.push(Pip::Spent);
        } else if position < par {
            pips.push(Pip::Par);
        } else {
            pips.push(Pip::Spare);
        }
    }
    pips
}

/// True while the game is on and exactly one tap is left.
fn last_tap(session: &Session) -> bool {
    session.status() == Status::Playing && session.remaining() == 1
}

/// What the readout says for this session.
fn readout(readout: Readout, session: &Session) -> String {
    let puzzle = session.puzzle();
    match readout {
        Readout::Number => puzzle.number.to_string(),
        Readout::Par => puzzle.par().to_string(),
        Readout::TapsLabel if last_tap(session) => "LAST TAP".to_string(),
        Readout::TapsLabel => "TAPS LEFT".to_string(),
        Readout::TapsLeft => session.remaining().to_string(),
    }
}

/// The colour of the readout. The taps cell turns coral for the last tap.
fn ink(readout: Readout, session: &Session) -> Color {
    match readout {
        Readout::TapsLabel | Readout::TapsLeft if last_tap(session) => theme::CORAL,
        Readout::TapsLabel => theme::DIM,
        Readout::Number | Readout::Par | Readout::TapsLeft => theme::CREAM,
    }
}
```

- `pips` makes one `Pip` per tap of the allowance. `used` is how many taps are gone, chapter 4's `remaining` taken from the allowance. The first `used` pips are spent, the ones after them up to par are filled, and the rest are rings.
- `last_tap` is true while the board is still being played and exactly one tap is left.
- `readout` turns a `Readout` into its text, with `par` and `remaining` from chapter 4. The first `TapsLabel` arm has a guard, so the label says LAST TAP while `last_tap` is true. Rust tries the arms from the top, so the arm with the guard has to come before the one without.
- `ink` picks the text's colour in the same way. `Readout::TapsLabel | Readout::TapsLeft` matches either variant, so both texts of the taps cell turn coral for the last tap.

Replace the plugin, so the panel gets painted too:

```rust
pub fn plugin(app: &mut App) {
    app.add_systems(Startup, spawn_hud).add_systems(
        Update,
        (paint_readouts, paint_meter, paint_status).run_if(resource_changed::<Game>),
    );
}
```

`run_if` on a tuple of systems gives them one run condition, which Bevy checks once per frame for all three.

Now spawn the panel. Add this at the start of `spawn_hud`, above the status line:

```rust
    commands.spawn((
        Node {
            width: percent(100),
            flex_direction: FlexDirection::Column,
            align_items: AlignItems::Center,
            row_gap: px(12),
            padding: UiRect::vertical(px(14)),
            border_radius: BorderRadius::all(px(24)),
            ..page::area(Area::Stats)
        },
        BackgroundColor(theme::NAVY_RAISED),
        ChildOf(*page),
        children![
            (
                Node {
                    display: Display::Grid,
                    grid_template_columns: RepeatedGridTrack::px(3, page::THIRD),
                    column_gap: px(page::BUTTON_GAP),
                    ..default()
                },
                children![
                    stat(
                        theme::label("BOARD", theme::SMALL, theme::DIM, &fonts),
                        (Readout::Number, value(&fonts)),
                    ),
                    stat(
                        theme::label("PAR", theme::SMALL, theme::DIM, &fonts),
                        (Readout::Par, value(&fonts)),
                    ),
                    stat(
                        (
                            Readout::TapsLabel,
                            theme::label("", theme::SMALL, theme::DIM, &fonts)
                        ),
                        (Readout::TapsLeft, value(&fonts)),
                    ),
                ],
            ),
            (
                Meter,
                Node {
                    column_gap: px(5),
                    ..default()
                },
            ),
        ],
    ));
```

- The panel is a column of two rows, 12 pixels apart: the three numbers, then the meter. `align_items: AlignItems::Center` centres both across the panel.
- `width: percent(100)` fills the page's column, so the panel is as wide as the board. `UiRect::vertical(px(14))` puts 14 pixels of padding above and below, and none at the sides.
- `..page::area(Area::Stats)` puts the panel in row 1, and the `Stats` warning is gone.
- `children!` from chapter 6 works at any depth. The panel holds a grid and the meter, and the grid holds three cells.
- The grid has three columns of `THIRD`, with `BUTTON_GAP` between them.
- `stat` makes one cell from a label and a value. The labels BOARD and PAR never change, so they're plain `label`s. The taps cell's label does change, so it gets `Readout::TapsLabel` too.
- The meter starts as an empty row of nodes 5 pixels apart. `paint_meter` fills it.

The panel uses three functions that don't exist yet. Add them above `fn paint_status`:

```rust
/// One cell of the panel: a small label over a large value.
fn stat(label: impl Bundle, value: impl Bundle) -> impl Bundle {
    (
        Node {
            flex_direction: FlexDirection::Column,
            align_items: AlignItems::Center,
            ..default()
        },
        children![label, value],
    )
}

fn value(fonts: &Fonts) -> impl Bundle {
    theme::label("", 34.0, theme::CREAM, fonts)
}

fn paint_readouts(game: Res<Game>, mut texts: Query<(&Readout, &mut Text, &mut TextColor)>) {
    let session = game.session();
    for (kind, mut text, mut color) in &mut texts {
        text.0 = readout(*kind, session);
        color.0 = ink(*kind, session);
    }
}

/// Makes the pips anew. There are only a few, so that's simpler than
/// keeping track of which ones changed.
fn paint_meter(game: Res<Game>, meter: Single<Entity, With<Meter>>, mut commands: Commands) {
    commands.entity(*meter).despawn_related::<Children>();
    for pip in pips(game.session()) {
        let (fill, border) = match pip {
            Pip::Spent => (theme::NAVY_RAISED, theme::NAVY_LINE),
            Pip::Par => (theme::LIME, theme::LIME),
            Pip::Spare => (Color::NONE, theme::LIME),
        };
        commands.entity(*meter).with_child((
            Node {
                width: px(12),
                height: px(12),
                border: UiRect::all(px(2)),
                border_radius: BorderRadius::all(px(6)),
                ..default()
            },
            BackgroundColor(fill),
            BorderColor::all(border),
        ));
    }
}
```

- `stat` takes two bundles and returns one: a column with the two as its children. Its parameters are `impl Bundle` too, so it takes any bundle, with a `Readout` or without.
- `value` makes the large text of a number, cream and 34 pixels high. It starts empty, and `paint_readouts` writes it.
- `paint_readouts` works like `paint_tiles`. For every text with a `Readout`, it asks `readout` and `ink` what to show, and shows it. `*kind` copies the `Readout` out of the query, which `Copy` allows.
- `paint_meter` doesn't change the pips it has. `despawn_related::<Children>()` despawns every child of the meter, and `with_child` spawns one new child per pip. Both are commands, like `spawn`.
- A pip is a node 12 pixels square, with a border 2 pixels wide. A `border_radius` of half its size makes it round. `BorderColor::all` gives all four sides one colour, so a spare pip, lime around no fill, is a ring.

Run `cargo run`:

![Board 1 at the start, with the panel above it. The panel shows BOARD 1, PAR 3 and TAPS LEFT 3, each a small dim label over a large cream number. Under the numbers sit three small filled lime pips. Eight tiles on the right side of the board show 2s and 3s, as in chapter 6.](images/08-panel.png)

The build has no warnings left, because every row has its node. Tap the last tile of the first row, and then of the second. After each tap, one more pip goes dark, from the left. With one tap left, the taps cell turns coral and its label says LAST TAP, as in the picture at the start of the chapter. Tap the last tile of the fourth row. The board is cleared, the taps cell says TAPS LEFT 0 in cream again, all three pips are dark, and the status line says BOARD CLEARED.

> ![Pip, surprised](images/pip-surprised.svg)
>
> **Pip:** Three numbers, three pips and a line of text, and the session is still the only place any of them are kept!

## Test what the panel says

What the panel shows comes from four functions: `pips`, `readout`, `ink` and `status`. Each takes a session, returns a value, and does nothing else. A function like that is a **pure function**: the same input always gives the same output, and it changes nothing around it. Pure functions are the easiest code to test. A test needs no window and no Bevy. It makes a session, calls the function and checks the answer.

`assert_eq!` compares two values, and prints both when they differ. For a `Pip` it needs `PartialEq` to compare and `Debug` to print, the traits `Board` derived in chapter 2. Add this line right above `enum Pip`, below its doc comment:

```rust
#[derive(Debug, PartialEq)]
```

Then add the tests at the end of `hud.rs`:

```rust
#[cfg(test)]
mod tests {
    use super::*;
    use plus_out_core::{MINIMUM_TAP_COUNT, Puzzle};

    /// Board 1 from seed 0, the board the game starts with.
    fn board_one() -> Session {
        Session::new(Puzzle::generate_with_tap_count(1, MINIMUM_TAP_COUNT, 0))
    }

    #[test]
    fn a_new_board_has_all_its_taps() {
        let session = board_one();
        assert_eq!(readout(Readout::TapsLeft, &session), "3");
        assert_eq!(pips(&session), vec![Pip::Par, Pip::Par, Pip::Par]);
        assert_eq!(status(&session).0, "");
    }

    #[test]
    fn pips_are_spent_from_the_left() {
        let mut session = board_one();
        session.tap(0);
        assert_eq!(pips(&session), vec![Pip::Spent, Pip::Par, Pip::Par]);
    }

    #[test]
    fn the_taps_cell_turns_coral_for_the_last_tap() {
        let mut session = board_one();
        session.tap(0);
        session.tap(0);
        assert_eq!(readout(Readout::TapsLabel, &session), "LAST TAP");
        assert_eq!(ink(Readout::TapsLeft, &session), theme::CORAL);
    }

    #[test]
    fn the_status_line_says_how_it_ended() {
        let mut lost = board_one();
        for _ in 0..3 {
            lost.tap(0);
        }
        assert_eq!(status(&lost), ("OUT OF TAPS", theme::CORAL));

        let mut won = board_one();
        for tap in won.puzzle().solution.clone() {
            won.tap(tap);
        }
        assert_eq!(status(&won), ("BOARD CLEARED", theme::LIME));
    }
}
```

- `board_one` makes the same board 1 as `Game::default`. The tests make their own, so they keep working when you change the game's board, as you will in Make it yours.
- `use super::*;` brings in everything from `hud.rs`, the private functions too, as in chapter 3.
- The tests tap cell 0, the top left tile, because they only need taps to be used. Any tap uses one.
- `won.puzzle().solution` is the list of taps that clears the board, from chapter 3. `clone()` copies it first, because `won` can't lend out its own solution while it's being tapped.

Run `cargo test`:

```text
running 4 tests
test hud::tests::a_new_board_has_all_its_taps ... ok
test hud::tests::pips_are_spent_from_the_left ... ok
test hud::tests::the_taps_cell_turns_coral_for_the_last_tap ... ok
test hud::tests::the_status_line_says_how_it_ended ... ok

test result: ok. 4 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

These are the game's first tests. The rules' 32 tests from chapters 1 to 4 run after them, and still pass. The four tests run in parallel, so they may finish in another order on your machine.

> ![Pip, calm](images/pip-calm.svg)
>
> **Pip:** No window opened, and it took no time at all. When the panel shows something odd, these tests tell you whether the words are wrong or only the drawing.

<details class="deeper">
<summary>Go deeper: what does impl Bundle hide?</summary>

`label` returns a tuple of four components, `(Text, TextFont, TextColor, Pickable)`. You could write that type instead of `impl Bundle`, and it would work. For `stat` that's harder. Its tuple holds a `Node` and the value that `children!` makes, whose type is a `SpawnRelatedBundle` with the types of both children inside it. Every caller with other children gets another type.

With `impl Bundle` the compiler still knows each exact type, and checks it. Only the code that calls the function doesn't see it: it may use the value as a bundle, and nothing else.

In a parameter, as in `stat(label: impl Bundle, value: impl Bundle)`, `impl Bundle` means the function takes any bundle. Rust makes a separate copy of `stat` for each combination of types it's called with, so the code runs as fast as if you had written each copy yourself.

The Rust book explains both uses in [its chapter on traits](https://doc.rust-lang.org/book/ch10-02-traits.html), and Bevy's docs list what a [`Bundle`](https://docs.rs/bevy/0.20.1/bevy/ecs/bundle/trait.Bundle.html) can be.

</details>

## Tidy up

Run the two tools again:

```bash
cargo fmt
cargo clippy
```

Neither should find anything to fix. `cargo test` now gives the game's four tests first, and the rules' 32 after them:

```text
test result: ok. 4 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
test result: ok. 32 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
```

Commit your work:

```bash
git add .
git commit -m "Show the state"
```

## Make it yours

Two small challenges to try on your own. Chapter 9 works the same with or without them.

1. **Taps to spare.** Board 1 has no spare taps, so its meter never shows a ring. Start the game with the busier board from chapter 6's challenges, built from 8 taps. How many rings does its meter show, and why?
2. **A perfect clear.** When a clear earns all three stars, make the status line say PERFECT CLEAR instead of BOARD CLEARED. Chapter 4's `Session::stars` knows the stars. Then run `cargo test`. What happens?

<details>
<summary>Show the answers</summary>

1. In `game.rs`, change the tap count in `Game::default` from `MINIMUM_TAP_COUNT` to 8, as in chapter 6:

   ```rust
               session: Session::new(Puzzle::generate_with_tap_count(1, 8, 0)),
   ```

   This time, also take `MINIMUM_TAP_COUNT` out of the `use` line, so Rust doesn't warn that it's unused:

   ```rust
   use plus_out_core::{Puzzle, Session};
   ```

   Run the game:

   ![A board that needs 8 taps, with the panel above it: BOARD 1, PAR 8 and TAPS LEFT 10. Under the numbers sit ten pips: eight filled lime ones and two lime rings. Sixteen of the 25 tiles show 1s, 2s and 3s.](images/08-spare.png)

   Two rings. A board that needs 8 taps gets 2 taps of slack from chapter 3's `slack_for_minimum`, so its allowance is 10 and its par is 8. The first eight pips are filled, and the last two are rings. The tests still pass, because they make their own board 1.

2. In `status`, replace the arm for `Status::Won` with a `match` on the stars:

   ```rust
           Status::Won => match session.stars() {
               Some(stars) if stars.count() == 3 => ("PERFECT CLEAR", theme::LIME),
               _ => ("BOARD CLEARED", theme::LIME),
           },
   ```

   `stars()` is `Some` for a won board, and chapter 4's `count()` says how many of the three stars it earned. A `match` can sit inside an arm of another `match`. Now `cargo test` fails:

   ```text
   test hud::tests::the_status_line_says_how_it_ended ... FAILED
   ...
   assertion `left == right` failed
     left: ("PERFECT CLEAR", Srgba(Srgba { red: 0.7764706, green: 1.0, blue: 0.18039216, alpha: 1.0 }))
    right: ("BOARD CLEARED", Srgba(Srgba { red: 0.7764706, green: 1.0, blue: 0.18039216, alpha: 1.0 }))
   ```

   `left` is what `status` returned, and `right` is what the test expected. The colour is lime both times, written as fractions: C6, FF and 2E in hexadecimal, each divided by 255. The test clears board 1 with its solution: no undo, no hint and the fewest taps. That's a perfect clear, so the test was right to complain. It still expects the old words, so change its last line:

   ```rust
           assert_eq!(status(&won), ("PERFECT CLEAR", theme::LIME));
   ```

   Now all four tests pass. A test that fails after a change isn't always a bug in the code. Sometimes the test checks the old behaviour, and you decide which one is right.

Put both changes back afterwards, so your game matches the next chapter.

</details>

## Recap

- A resource that implements FromWorld makes itself from the `World`, so `Fonts` can load the font with the asset server. `init_resource` makes it while the app is built, before any system asks for it.
- A bundle is a group of components you spawn together, and a tuple of bundles is a bundle too. `theme::label` returns one, so every text in the game is made in one place.
- impl Trait, such as `impl Bundle`, names a trait instead of a type. As a return type it hides a long type, and as a parameter it takes any type with the trait.
- When a system asks for a resource that doesn't exist, Bevy stops the game with an error. `Option<Res<...>>` is for a resource that may be missing on purpose.
- The page is a grid of one column. `Area`'s variants have discriminants 0, 1 and 2, and `area()` turns each into a grid row, so the order of the variants is the order on the page.
- The status line and the panel are painted from `Game`, with the same run condition as the tiles. The meter's pips are despawned and spawned anew after every change.
- `pips`, `readout`, `ink` and `status` are pure functions, so tests can check what the panel says without a window.

The finished code for this chapter is in [`steps/08-show-the-state`](https://github.com/JohannesCleve/plus-out-bevy/tree/main/tutorial/steps/08-show-the-state). If something behaves differently on your machine, compare your files with those.

> ![Pip, wink](images/pip-wink.svg)
>
> **Pip:** The game tells you everything now, but a wrong tap is forever, and a lost board means closing the window. In the next chapter you get buttons: undo, a hint and a fresh start.
