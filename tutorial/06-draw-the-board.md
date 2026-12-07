---
title: Draw the board
chapter: 6
part: Bevy draws the game
description: Draw the 25 tiles from the rules crate, with Bevy's UI nodes, a font and the game's colours.
endsWith: A game window that draws board 1 from the rules crate as 25 raised tiles, in the game's colours and font
minutes: 60
rust: 1.100.1
bevy: 0.20.1
checked: 2026-12-06
step: steps/06-draw-the-board
---

# 6. Draw the board

> ![Pip, happy](images/pip-happy.svg)
>
> **Pip:** Last time you opened a window. This time something moves in! The rules crate already knows board 1 by heart, so let's put it on the screen.

So far the game crate and the rules crate don't know about each other. In this chapter the game starts to use the rules, keeps a playing session in a resource, and draws its board with Bevy's user interface. The board comes together in stages, and you see each one in the window. First comes a panel of 25 plain tiles, then the numbers from the rules, then the game's colours, and last its own font. This is where the chapter ends:

![Board 1 of Plus Out: a dark panel of 5 by 5 rounded tiles. Most are empty navy sockets. Down the right side, raised coral tiles show the numbers 2 and 3 in a round, bold font.](images/06-board.png)

**You will end with** a game window that draws board 1 from the rules crate as 25 raised tiles, in the game's colours and font.

## The rules come along

The game crate needs the rules crate as a dependency. Open `game/Cargo.toml` and add this line below the one for Bevy:

```toml
plus_out_core = { path = "../core" }
```

Bevy comes from crates.io, but the rules crate is on your own machine. `path` says where: in the `core` folder, one level up from `game`. Cargo builds it together with the game, so every change you make to the rules is in the game's next build.

The game keeps its playing session in a resource. Make a new file, `game/src/game.rs`:

```rust
//! The game on the table. Holds the rules session, and is the only module
//! that can change it.

use bevy::prelude::*;
use plus_out_core::{MINIMUM_TAP_COUNT, Puzzle, Session};

/// All rules state of the running game. Its field is private, so no other
/// module can change it.
#[derive(Resource)]
pub struct Game {
    session: Session,
}

impl Default for Game {
    /// Board 1 from seed 0, so every reader of the tutorial sees the same board.
    fn default() -> Game {
        Game {
            session: Session::new(Puzzle::generate_with_tap_count(1, MINIMUM_TAP_COUNT, 0)),
        }
    }
}

impl Game {
    pub fn session(&self) -> &Session {
        &self.session
    }
}

pub fn plugin(app: &mut App) {
    app.init_resource::<Game>();
}
```

- `#[derive(Resource)]` makes `Game` a resource, like `ClearColor` in chapter 5. The app holds exactly one, and any system can ask for it.
- Its only field is private, like the fields of `Session` in chapter 4, so only this module can change the session. Other modules read it through `session()`, which hands out a reference.
- `impl Default for Game` gives `Game` its starting value: a session on board 1, built from seed 0. Everyone who follows this series gets the same board, so yours looks exactly like the pictures.
- `plugin` is the module's plugin. A plugin doesn't have to be a struct. Any function that takes `&mut App` is one, and Bevy calls it when you add it to the app.
- `app.init_resource::<Game>()` adds the resource, made with `Game::default()`. `init_resource` is generic, and `::<Game>` after its name says which type it's for, because nothing else in the line tells it.

Then open `game/src/main.rs`. Add this line below the `use` line at the top:

```rust
mod game;
```

And add this one below the line with `.insert_resource`:

```rust
        .add_plugins(game::plugin)
```

`mod game;` makes `game.rs` part of the crate, just as `lib.rs` lists the modules of the rules crate. Run `cargo build`. It works, with two warnings:

```text
warning: field `session` is never read
  --> game/src/game.rs:11:5
warning: method `session` is never used
  --> game/src/game.rs:24:12
```

Nothing reads the session yet. The board will, so leave the warnings for now.

### Why not make Session itself a resource?

Because the game crate isn't allowed to. A resource needs the `Resource` trait, and Rust lets a crate implement a trait for a type only when that crate defines the trait or the type. That's the **orphan rule**. `Resource` belongs to Bevy and `Session` to the rules crate, so the game crate owns neither of them. The rules crate could derive `Resource` itself, but then it would depend on Bevy, and chapter 5 kept it free of windows on purpose. A struct of the game's own, around the session, solves it. It's also a home for more state later, such as the boards you've cleared.

## A page and a board

Bevy can draw a game in more than one way: with sprites in a 2D world, with 3D models, or with its user interface. Plus Out is a grid of tiles and buttons, so it's built from the user interface, UI for short.

A UI is a tree of boxes called **nodes**. Each node is an entity with a `Node` component, which says how big the box is and how it lays out the boxes inside it. Its colour and its text are components of their own. The game's UI starts with three kinds of node: a page that fills the window, a board on the page, and 25 tiles on the board.

First, the colours. Several modules use them, so they get a module of their own. Make `game/src/theme.rs`:

```rust
//! The game's colours, in one place.

use bevy::prelude::*;

pub const NAVY: Color = Color::srgb_u8(0x0B, 0x15, 0x30);
pub const NAVY_RAISED: Color = Color::srgb_u8(0x16, 0x24, 0x4A);
pub const CREAM: Color = Color::srgb_u8(0xF7, 0xEC, 0xD6);
```

`pub const` makes each colour a constant that other modules can use, such as `theme::NAVY`. These are the first three. The others arrive later in the chapter, each with the first code that uses it, because Rust warns about a constant that nothing uses.

Next, the page. Make `game/src/page.rs`:

```rust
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
```

- `Page` is a struct with no fields, and a component. A component like this is called a **marker component**. It holds no data, but it marks its entity, so that systems can find it.
- `commands.spawn((Page, Node { ... }))` spawns one entity with two components. `spawn` takes them in parentheses, separated by commas. A group of values like that is a **tuple**, and the values in it can have different types. You met one in chapter 5 already: `(960, 840)`, the window's size.
- `percent(100)` makes the page as wide and as tall as the window.
- A node lays out its children with **flexbox**, unless you ask for something else. Flexbox puts them in a row, from left to right. `justify_content` places them along the row and `align_items` across it, so `Center` for both puts the board in the middle of the window.
- `PreStartup` is a schedule that runs once, just before `Startup`. A question further down explains why the page needs it.

Now the board. Make `game/src/board.rs`:

```rust
//! The 25 tiles of the board.

use bevy::prelude::*;
use plus_out_core::CELL_COUNT;

use crate::page::Page;
use crate::theme;

const TILE: f32 = 76.0;
const GAP: f32 = 8.0;

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, spawn_board);
}

fn spawn_board(mut commands: Commands, page: Single<Entity, With<Page>>) {
    let board = commands
        .spawn((
            Node {
                display: Display::Grid,
                grid_template_columns: RepeatedGridTrack::px(5, TILE),
                row_gap: px(GAP),
                column_gap: px(GAP),
                padding: UiRect::all(px(16)),
                border_radius: BorderRadius::all(px(28)),
                ..default()
            },
            BackgroundColor(theme::NAVY_RAISED),
            ChildOf(*page),
        ))
        .id();
    for _ in 0..CELL_COUNT {
        commands.spawn((
            Node {
                width: px(TILE),
                height: px(TILE),
                border_radius: BorderRadius::all(px(16)),
                ..default()
            },
            BackgroundColor(theme::CREAM),
            ChildOf(board),
        ));
    }
}
```

- `TILE` and `GAP` are sizes in pixels. A tile is 76 pixels square, with 8 pixels between two tiles. `px` turns a number into a size in pixels, the kind of value the fields of `Node` take.
- `Single<Entity, With<Page>>` asks Bevy for exactly one entity. `Entity` means the system wants the entity's ID, and `With<Page>` means only an entity that has a `Page` component. If there were no page, or two, Bevy would skip the system. `*page` is a dereference, as in chapter 3: it's the ID that the `Single` holds.
- The board's node is a **grid**: `Display::Grid` with five columns, each `TILE` wide. `row_gap` and `column_gap` keep the tiles apart, `padding` leaves room inside the board's edge, on all four sides, and `border_radius` rounds its corners.
- `.id()` hands back the ID of the entity that `spawn` makes, so the tiles can name the board.
- `ChildOf(*page)` makes the board a **child** of the page, and `ChildOf(board)` makes each tile a child of the board. A child sits inside its parent, and the parent's node lays it out. Bevy keeps track the other way round too: it gives the board a `Children` component that lists its 25 tiles.
- `for _ in 0..CELL_COUNT` runs 25 times. `_` stands for the number the loop counts with, which this loop doesn't need.

A grid fills its cells from left to right, one row after the other. That's row-major order, the same order as the cell indexes of the rules from chapter 1. Spawn the tiles in the order of their indexes, and each one lands in its place without any maths.

Last, replace `game/src/main.rs` with this:

```rust
use bevy::prelude::*;

mod board;
mod game;
mod page;
mod theme;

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
        .insert_resource(ClearColor(theme::NAVY))
        .add_plugins((page::plugin, game::plugin, board::plugin))
        .add_systems(Startup, spawn_camera)
        .run();
}

/// One camera draws everything the game shows.
fn spawn_camera(mut commands: Commands) {
    commands.spawn(Camera2d);
}
```

There are three new `mod` lines, the clear colour comes from `theme` now, and the plugins of `page` and `board` join the one of `game`. `add_plugins` takes several plugins at once as a tuple. Run `cargo run`:

![A dark navy window with a raised panel in the middle, holding 5 by 5 plain cream tiles with rounded corners](images/06-plain-board.png)

The two warnings are still there, because the tiles don't look at the session yet. That comes next.

> ![Pip, surprised](images/pip-surprised.svg)
>
> **Pip:** Twenty-five tiles, and you never said where a single one goes. The grid did all the work!

### Why does the page spawn in PreStartup?

> ![Pip, curious](images/pip-curious.svg)
>
> **Pip:** Find out! In `page.rs`, change `PreStartup` to `Startup`, and run the game.

The window stays empty, and the log doesn't say why. Now both systems run in `Startup`, and the systems of one schedule can even run at the same time. As chapter 5 showed, `Commands` doesn't spawn anything straight away. Bevy applies the commands of a schedule after its systems have run. So when `spawn_board` asks for the page, the page doesn't exist yet. `Single` finds no entity, and Bevy quietly skips the system. With `PreStartup`, the page is spawned before `Startup` begins. Put `PreStartup` back.

## Numbers from the rules

Now the tiles learn what to show. Replace `game/src/board.rs` with this:

```rust
//! The 25 tiles of the board. Spawns them once, and paints them from `Game`.

use bevy::prelude::*;
use plus_out_core::CELL_COUNT;

use crate::game::Game;
use crate::page::Page;
use crate::theme;

const TILE: f32 = 76.0;
const GAP: f32 = 8.0;

/// The digit on a tile. Knows which cell it shows, but never stores the value.
#[derive(Component)]
struct Digit {
    index: usize,
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, spawn_board)
        .add_systems(Update, paint_tiles.run_if(resource_changed::<Game>));
}

fn spawn_board(mut commands: Commands, page: Single<Entity, With<Page>>) {
    let board = commands
        .spawn((
            Node {
                display: Display::Grid,
                grid_template_columns: RepeatedGridTrack::px(5, TILE),
                row_gap: px(GAP),
                column_gap: px(GAP),
                padding: UiRect::all(px(16)),
                border_radius: BorderRadius::all(px(28)),
                ..default()
            },
            BackgroundColor(theme::NAVY_RAISED),
            ChildOf(*page),
        ))
        .id();
    for index in 0..CELL_COUNT {
        commands.spawn((
            Node {
                width: px(TILE),
                height: px(TILE),
                border_radius: BorderRadius::all(px(16)),
                justify_content: JustifyContent::Center,
                align_items: AlignItems::Center,
                ..default()
            },
            BackgroundColor(theme::CREAM),
            ChildOf(board),
            children![(
                Digit { index },
                Text::new(""),
                TextFont {
                    font_size: FontSize::Px(40.0),
                    ..default()
                },
                TextColor(theme::NAVY),
            )],
        ));
    }
}

/// Writes every cell's value on its tile. An empty cell shows no digit.
fn paint_tiles(game: Res<Game>, mut digits: Query<(&Digit, &mut Text)>) {
    let board = game.session().board();
    for (digit, mut text) in &mut digits {
        let value = board.cell(digit.index);
        text.0 = if value == 0 {
            String::new()
        } else {
            value.to_string()
        };
    }
}
```

- `Digit` is a component of your own, with one field: the index of the cell it shows. The loop names its number `index` now and hands it to the digit. A digit never stores the value, which always comes from the rules.
- `children![...]` spawns the entities in its list as children of the entity being spawned. Each tile gets one child, its digit, made from the tuple of components inside.
- The digit's `Text` holds what it shows, empty for now. `TextFont` sets its size, 40 pixels, and `TextColor` its colour. The font itself is left to `..default()`, which picks a font built into Bevy.
- `justify_content` and `align_items` centre the digit on its tile, the same way the page centres the board.
- `paint_tiles` is a new system. `Res<Game>` lets it read the `Game` resource.
- `Query<(&Digit, &mut Text)>` asks for every entity that has both a `Digit` and a `Text`. A **query** is how a system finds the entities it works on, by the components they have. `&` means the system only reads that component, and `&mut` that it changes it.
- `for (digit, mut text) in &mut digits` goes through the 25 digits one by one. Each comes as a tuple of its two components, and `text` is `mut` because the system writes to it.
- `text.0` is the string the text shows. `value.to_string()` turns the number into a string, and `String::new()` makes an empty one. The `if` gives back one of the two, as in chapter 3, so an empty cell shows nothing.
- `.run_if(resource_changed::<Game>)` gives `paint_tiles` a **run condition**: Bevy runs it only on frames when `Game` has changed. A resource that was just added counts as changed, so it runs on the first frame. Until you can tap, in chapter 7, that's the only one.

Run `cargo run`:

![The same panel of 25 cream tiles. Eight tiles down the right side now show the numbers 2 and 3 in a thin font, and the rest are blank.](images/06-numbers.png)

That's board 1, straight from the rules: 2s and 3s down the right side, and every other cell empty. The warnings are gone, because `paint_tiles` reads the session.

### Why paint the tiles in a separate system?

Because the board is going to change. The tiles keep no copy of it. Each one knows only which cell it shows, and `paint_tiles` reads the value from the rules. The rules are the **single source of truth**: everything on the screen is worked out from them, so the screen and the rules can never disagree. In chapter 7 a tap changes the session, `Game` counts as changed, and `paint_tiles` paints the tiles again. No other code has to know about it.

<details class="deeper">
<summary>Go deeper: why do & and &mut matter to Bevy?</summary>

They're promises. Before a schedule runs for the first time, Bevy reads the parameters of all its systems: `&` and `&mut` in each query, and `Res` and `ResMut` for each resource. Two systems where neither changes anything the other uses can then run at the same time, on different cores of your processor. Otherwise Bevy runs them one after the other. It's Rust's borrowing rule, applied between systems.

Queries are fast too, because entities with the same components share a table, with each component's values side by side in memory. The guide How Bevy thinks explains both, in [Why it's fast, and why it's safe](https://johannescleve.com/guides/how-bevy-thinks/#why-its-fast-and-why-its-safe).

</details>

## The game's colours

On plain cream tiles you have to read every number to see the board. In the finished game an empty cell is a dark socket, and each other value has a colour of its own. First, add the three new colours to `theme.rs`, below `CREAM`:

```rust
pub const CORAL: Color = Color::srgb_u8(0xFF, 0x8D, 0x75);
pub const CORAL_DEEP: Color = Color::srgb_u8(0xD2, 0x38, 0x1F);
pub const INK_ON_DEEP: Color = Color::srgb_u8(0xFF, 0xF8, 0xEA);
```

Then add these lines to `board.rs`, below the `Digit` struct:

```rust
/// One cell of the board. `index` is row * 5 + column, the index the rules use.
#[derive(Component)]
struct Tile {
    index: usize,
}

/// How a cell of a given value is drawn.
struct Look {
    face: Color,
    /// The raised lower edge, drawn as a hard shadow.
    edge: Color,
    ink: Color,
}

/// 0 is an empty socket, 1 cream, 2 coral, 3 deep coral.
fn look(value: u8) -> Look {
    match value {
        0 => Look {
            face: theme::NAVY,
            edge: Color::NONE,
            ink: theme::NAVY,
        },
        1 => Look {
            face: theme::CREAM,
            edge: lip(theme::CREAM),
            ink: theme::NAVY,
        },
        2 => Look {
            face: theme::CORAL,
            edge: lip(theme::CORAL),
            ink: theme::NAVY,
        },
        _ => Look {
            face: theme::CORAL_DEEP,
            edge: lip(theme::CORAL_DEEP),
            ink: theme::INK_ON_DEEP,
        },
    }
}

/// The lower lip of a raised tile: its face under 40% black.
fn lip(face: Color) -> Color {
    face.mix(&Color::BLACK, 0.4)
}
```

- `Tile` marks a tile with the index of its cell, as `Digit` does for a digit.
- `Look` gathers the three colours of one value: the tile's face, the edge below it, and the ink of its digit.
- `look` picks a `Look` with a `match` on the value. `_` covers every value not listed above it, which can only be 3.
- A 0 is an empty socket: a navy hole in the board, with no edge, and ink as navy as its face.
- `lip` mixes 40% black into a colour, which makes a darker shade of it.

In `spawn_board`, replace the start of the `for` loop, from the `for` line down to `ChildOf(board),`, with this:

```rust
    // The colours are left empty here. `paint_tiles` runs on the first
    // frame, because a resource that was just added counts as changed.
    for index in 0..CELL_COUNT {
        commands.spawn((
            Tile { index },
            Node {
                width: px(TILE),
                height: px(TILE),
                border_radius: BorderRadius::all(px(16)),
                justify_content: JustifyContent::Center,
                align_items: AlignItems::Center,
                ..default()
            },
            BackgroundColor(Color::NONE),
            BoxShadow::new(Color::NONE, px(0), px(6), px(0), px(0)),
            ChildOf(board),
```

Each tile now gets a `Tile` component, and two colours that stay see-through, `Color::NONE`, until `paint_tiles` sets them. `BoxShadow::new` gives the tile a shadow: a copy of its shape in another colour, behind it. Its four sizes say how far the shadow moves right and down, how much it grows, and how blurry it is. Six pixels down, with no growth and no blur, it's a hard edge below the tile, which makes the tile look raised.

Last, replace `paint_tiles` with this:

```rust
/// Paints every tile from the rules: its face, its edge and its digit.
fn paint_tiles(
    game: Res<Game>,
    mut tiles: Query<(&Tile, &mut BackgroundColor, &mut BoxShadow)>,
    mut digits: Query<(&Digit, &mut Text, &mut TextColor)>,
) {
    let board = game.session().board();
    for (tile, mut face, mut shadow) in &mut tiles {
        let look = look(board.cell(tile.index));
        face.0 = look.face;
        if let Some(edge) = shadow.0.first_mut() {
            edge.color = look.edge;
        }
    }
    for (digit, mut text, mut color) in &mut digits {
        let value = board.cell(digit.index);
        text.0 = if value == 0 {
            String::new()
        } else {
            value.to_string()
        };
        color.0 = look(value).ink;
    }
}
```

- A second query finds the tiles, with their `BackgroundColor` and `BoxShadow`. `face.0` is the tile's background colour.
- A `BoxShadow` can hold several shadows, in a vector. `first_mut()` gives the first one, but as an `Option`, because a vector can be empty. `if let Some(edge) = ...` runs its block only when there is one. It works like a `match` with a single arm.
- `color.0` is the digit's colour, the ink for its value.

Run the game again:

![Board 1 in colour. Most tiles are dark navy sockets. Down the right side, raised deep coral tiles show 3 in pale ink, and lighter coral tiles show 2 in navy.](images/06-colours.png)

These are all the entities that draw the board now, with their components:

![A tree of four entities. The page has the components Page and Node. Its child, the board, has Node, BackgroundColor and ChildOf pointing at the page. The board has 25 children, the tiles, each with Tile, Node, BackgroundColor, BoxShadow and ChildOf pointing at the board. Each tile has one child, its digit, with Digit, Text, TextFont, TextColor and ChildOf pointing at the tile. Page, Tile and Digit are the components the game defines.](images/06-entity-tree.svg)

> ![Pip, happy](images/pip-happy.svg)
>
> **Pip:** Now that's Plus Out! One thing left. Those numbers deserve a rounder font.

## The game's font

Fonts, pictures and sounds are **assets**: files that the game loads while it runs. Bevy looks for them in a folder called `assets`, next to the game's `Cargo.toml`.

Plus Out uses Fredoka, a rounded font from [Google Fonts](https://fonts.google.com/specimen/Fredoka). Its licence, the SIL Open Font License, lets you ship the font with your game, as long as the licence goes with it. Make a folder `game/assets/fonts`, and put two files in it. You can download both from this chapter's step folder: the font, [`Fredoka-Variable.ttf`](https://github.com/JohannesCleve/plus-out-bevy/raw/main/tutorial/steps/06-draw-the-board/game/assets/fonts/Fredoka-Variable.ttf), and its licence, [`OFL.txt`](https://github.com/JohannesCleve/plus-out-bevy/raw/main/tutorial/steps/06-draw-the-board/game/assets/fonts/OFL.txt). The game's folder now looks like this:

```text
game/
├── Cargo.toml
├── assets/
│   └── fonts/
│       ├── Fredoka-Variable.ttf
│       └── OFL.txt
└── src/
```

In `board.rs`, replace the first line of `spawn_board` with these lines:

```rust
fn spawn_board(
    mut commands: Commands,
    page: Single<Entity, With<Page>>,
    asset_server: Res<AssetServer>,
) {
    let font: Handle<Font> = asset_server.load("fonts/Fredoka-Variable.ttf");
```

And replace the digit's `TextFont` with this one:

```rust
                TextFont {
                    font: font.clone().into(),
                    font_size: FontSize::Px(40.0),
                    weight: FontWeight::BOLD,
                    ..default()
                },
```

- `AssetServer` is the resource that loads assets. Its `load` starts to load the file, and returns straight away with a **handle**: a small value that stands for the asset. The file itself arrives a moment later, and the text shows up as soon as it has.
- `Handle<Font>` says what kind of asset the file is. Cloning a handle doesn't copy the font, so all 25 digits share one.
- The `font` field of `TextFont` can name a font in several ways, and a handle is one of them. `.into()` turns the handle into the type the field needs.
- Fredoka is a variable font, which means one file holds every weight from light to bold. `FontWeight::BOLD` picks bold.

Run the game one more time. The digits are round and bold now, just like in the picture at the start of the chapter.

> ![Pip, proud](images/pip-proud.svg)
>
> **Pip:** That's a real Plus Out board, and every number on it comes from rules you wrote yourself!

### What if Bevy can't find the font?

> ![Pip, oops](images/pip-oops.svg)
>
> **Pip:** Let's break it on purpose. Change the file name in `load` to `"fonts/Fredoka.ttf"`, and run the game.

The tiles keep their colours, but every digit is gone. The log says why:

```text
2026-12-06T10:28:05.641145Z ERROR bevy_asset::server: Path not found: /path/to/plus_out/game/assets/fonts/Fredoka.ttf
```

The game doesn't stop when a file is missing. Bevy logs the full path where it looked, and anything that needs the asset waits for it. When text, a picture or a sound doesn't show up, look for this line first. Put the right name back.

<details class="deeper">
<summary>Go deeper: how does Bevy lay out the UI?</summary>

Bevy hands the nodes to a crate called [Taffy](https://github.com/DioxusLabs/taffy), which works out where every box goes. Taffy follows the same rules as web pages, so flexbox and grids in Bevy work the way they do in CSS, the language that styles web pages. Many fields of `Node` are even named after CSS properties, such as `justify_content`, `align_items`, `grid_template_columns` and `row_gap`.

So a guide to CSS layout teaches Bevy layout too. MDN's guides to [flexbox](https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/CSS_layout/Flexbox) and [grids](https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/CSS_layout/Grids) are a good start. Where CSS writes `justify-content: center`, Bevy writes `justify_content: JustifyContent::Center`.

</details>

## Tidy up

Run the two tools again:

```bash
cargo fmt
cargo clippy
```

Neither should find anything to fix. `cargo test` now also builds the game crate, which has no tests yet. So you get two results, the game's first and then the 32 tests of the rules crate:

```text
test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
test result: ok. 32 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
```

Commit your work:

```bash
git add .
git commit -m "Draw the board"
```

## Make it yours

Two small challenges to try on your own. Chapter 7 works the same with or without them.

1. **A busier board.** `Game::default` asks for a board built from `MINIMUM_TAP_COUNT` taps, which is 3. Make it 8 instead, and run the game. What changes?
2. **Where each cell lives.** Write each cell's index on its tile, instead of its value. Which tiles can't you read, and why?

<details>
<summary>Show the answers</summary>

1. In `game.rs`, change the board to `Puzzle::generate_with_tap_count(1, 8, 0)`. Rust now warns about an unused import, because nothing uses `MINIMUM_TAP_COUNT` anymore. The board fills up:

   ![A busier board 1. Most tiles are raised now, with cream 1s, coral 2s and deep coral 3s, and only nine empty sockets, most of them on the left.](images/06-eight-taps.png)

   Eight taps cover far more cells than three, and where two of their plus signs overlap, a cell changes more than once. It's also the first board in this chapter with a 1 on it, so you get to see the cream tiles.

2. In `paint_tiles`, replace the five lines that set `text.0` with this one:

   ```rust
           text.0 = digit.index.to_string();
   ```

   The numbers run from 0 at the top left to 24 at the bottom right, row by row, which is row-major order once more. You can't read them on the empty sockets, because the ink of a 0 is the same navy as its face.

Put both changes back afterwards, so your board matches the pictures in the next chapter.

</details>

## Recap

- `path = "../core"` makes the rules crate a dependency of the game.
- `Game` is a resource that holds the session and keeps it private. The game needs a struct of its own for it, because of the orphan rule.
- A plugin can be a plain function that takes `&mut App`. The modules `game`, `page` and `board` each have one.
- The UI is a tree of nodes, built with `ChildOf` and `children!`. Flexbox centres the board, and a grid lays out its tiles in row-major order.
- A marker component lets a system find an entity, with `Single` when there's exactly one, or a `Query` when there are many.
- `paint_tiles` paints every tile from the rules, the single source of truth, and its run condition runs it only when `Game` changes.
- A font is an asset in the `assets` folder. `load` hands back a handle at once, and the file follows.

The finished code for this chapter is in [`steps/06-draw-the-board`](https://github.com/JohannesCleve/plus-out-bevy/tree/main/tutorial/steps/06-draw-the-board). If something behaves differently on your machine, compare your files with those.

> ![Pip, wink](images/pip-wink.svg)
>
> **Pip:** The board looks ready to play, but click a tile and nothing happens. In the next chapter your clicks become taps, and the board starts to answer.
