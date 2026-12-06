---
title: Buttons and keys
chapter: 9
part: Bevy draws the game
description: Take back a tap, ask for a hint, start again and move on to the next board, with keys and with a row of buttons.
endsWith: A game with UNDO, HINT and RESTART buttons under the board and a key for each, a lime ring around the hinted tile, RETRY after a lost board and NEXT BOARD after a win
minutes: 60
rust: 1.100.1
bevy: 0.20.1
checked: 2026-12-06
step: steps/09-buttons-and-keys
---

# 9. Buttons and keys

> ![Pip, happy](images/pip-happy.svg)
>
> **Pip:** Welcome back! Last time the game learned to talk. Today it learns to listen: take back a tap, ask for a hint, start again, and move on once you've won.

In this chapter the player gets a say. First the rules learn when an undo would work, and the game learns four new actions. Keys come next, so you can undo and start again from the keyboard straight away. Then a hint shows on the board, as a lime ring around the tile to tap. Last, a row of buttons under the board does what the keys do, and greys out or hides each button when it has nothing to do. This is where the chapter ends:

![Board 1 after a tap on its top right tile and a click on HINT. The last tile of the second row, a 3, has a lime ring around it. Under the board a note says: Tap the ringed tile. Par star lost. Under the note sit three buttons side by side: UNDO, HINT greyed out, and RESTART. The panel above the board shows TAPS LEFT 2, with one dark pip and two lime ones.](images/09-hint.png)

**You will end with** a game with UNDO, HINT and RESTART buttons under the board and a key for each, a lime ring around the hinted tile, RETRY after a lost board and NEXT BOARD after a win.

## Can it undo?

The game will grey out its UNDO button when an undo would do nothing. Whether an undo would work is a question for the rules, so the answer goes in `core`. Chapter 4's second challenge asked for exactly this method. If you solved it, you have it already, and you can go straight to the test run below.

Open `core/src/session.rs` and add this method below `tap`:

```rust
    /// True when `undo` would take back a tap.
    pub fn can_undo(&self) -> bool {
        !self.history.is_empty() && self.status() != Status::Won
    }
```

And this test at the end of the `tests` module:

```rust
    #[test]
    fn undo_is_possible_only_when_it_would_work() {
        let mut session = Session::new(small_puzzle());
        assert!(!session.can_undo());
        session.tap(0);
        assert!(session.can_undo());
        session.tap(12);
        session.tap(24);
        assert!(!session.can_undo());
    }
```

`can_undo` asks the two questions `undo` asks, and changes nothing: is there a tap in the history, and is the board not won yet? The test taps `small_puzzle`'s solution from chapter 4, so after the third tap the board is won, and an undo is refused.

`cargo test` takes part of a test's name, and runs only the tests whose names contain it:

```bash
cargo test undo_is_possible
```

```text
running 0 tests

test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 4 filtered out; finished in 0.00s
...
running 1 test
test session::tests::undo_is_possible_only_when_it_would_work ... ok

test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 32 filtered out; finished in 0.00s
```

The game's four tests come first, and none of their names match. Then the rules run the one test that does, and leave out the other 32.

## Four new actions

The game changes only through `Action`, as chapter 7 set up. A click on a tile triggers `Action::Tap`, and `apply` in `game.rs` carries it out. Undo, hint, restart and the next board become four more variants, so every key and every button can take the same road.

Replace all of `game.rs` with this:

```rust
//! The game on the table. Holds the rules session, and is the only module
//! that can change it.

use bevy::prelude::*;
use plus_out_core::{Hint, MINIMUM_TAP_COUNT, Puzzle, Session, Status};

/// A request to change the game.
#[derive(Event, Clone, Copy)]
pub enum Action {
    /// Tap the cell with this index (row * 5 + column).
    Tap(usize),
    /// Take back the last tap.
    Undo,
    /// Ask which cell to tap next. Costs the par star.
    Hint,
    /// Take back every tap.
    Restart,
    /// After a win, put the next board on the table.
    NextBoard,
}

/// All rules state of the running game. Its fields are private, so no other
/// module can change them.
#[derive(Resource)]
pub struct Game {
    session: Session,
    /// The answer to the last hint request, until the board changes.
    hint: Option<Hint>,
}

impl Default for Game {
    /// Board 1 from seed 0, so every reader of the tutorial sees the same board.
    fn default() -> Game {
        Game {
            session: Session::new(board(1)),
            hint: None,
        }
    }
}

/// Board `number` from seed 0. Every board is built from as few taps as board 1.
fn board(number: u32) -> Puzzle {
    Puzzle::generate_with_tap_count(number, MINIMUM_TAP_COUNT, 0)
}

impl Game {
    pub fn session(&self) -> &Session {
        &self.session
    }

    pub fn hint(&self) -> Option<Hint> {
        self.hint
    }

    /// Whether `action` would change the game right now.
    pub fn allows(&self, action: Action) -> bool {
        let status = self.session.status();
        match action {
            Action::Tap(_) => status == Status::Playing,
            // A restart takes back every tap, so it works whenever undo does.
            Action::Undo | Action::Restart => self.session.can_undo(),
            Action::Hint => status == Status::Playing && self.hint.is_none(),
            Action::NextBoard => status == Status::Won,
        }
    }

    /// Carries out `action`. Every change clears the hint, and a hint
    /// request then sets a new one.
    fn change(&mut self, action: Action) {
        self.hint = None;
        match action {
            Action::Tap(index) => {
                self.session.tap(index);
            }
            Action::Undo => {
                self.session.undo();
            }
            Action::Hint => self.hint = self.session.request_hint(),
            Action::Restart => self.session.restart(),
            Action::NextBoard => {
                let next = self.session.puzzle().number + 1;
                self.session = Session::new(board(next));
            }
        }
    }
}

pub fn plugin(app: &mut App) {
    app.init_resource::<Game>().add_observer(apply);
}

/// Carries out a request, if the game allows it. The only code that changes
/// the game.
fn apply(action: On<Action>, mut game: ResMut<Game>) {
    // `allows` only reads, so asking doesn't mark `Game` as changed. A
    // refused request changes nothing, and nothing gets painted again.
    if game.allows(*action) {
        game.change(*action);
    }
}
```

- `Action` has four new variants. None of them needs a value: there's only one last tap to take back, and only one next board.
- `Game` gets a second field, `hint`. Chapter 4's `request_hint` answers with an `Option<Hint>`, and the game keeps that answer, so the board can show it until something changes.
- `board(number)` builds board `number` from seed 0. Chapter 3 mixes the number into the seed, so board 2 is a different board from board 1. For now every board is built from `MINIMUM_TAP_COUNT` taps, as small as board 1. Chapter 10 makes them grow.
- `hint()` lets other modules read the hint, the way `session()` lets them read the session. Neither lets them change it.
- `allows` says whether an action would change the game right now. A tap needs a board that's still being played. An undo needs `can_undo`. A restart takes back every tap, so it works exactly when an undo does, and the two share an arm with `|`, like the arms of `ink` in chapter 8. A hint needs a board in play with no hint on it yet, and the next board waits for a win.
- `change` carries an action out. It has no `pub`, so only code in `game.rs` can call it. It clears the hint first, because every change makes the old hint wrong, and then the `Action::Hint` arm sets the new one.
- The `NextBoard` arm reads the number of the board on the table, and puts a new session in place of the old one, for the board after it.
- `apply` asks `allows` before it changes anything, for the reason chapter 7's `release` checks before it writes: change detection counts every write through `ResMut`. `allows` takes `&self`, so asking it only reads. A refused action leaves `Game` unchanged, and no painting system runs for nothing.

Run `cargo build`:

```text
warning: variants `Undo`, `Hint`, `Restart`, and `NextBoard` are never constructed
...
warning: method `hint` is never used
```

Nothing sends the new actions yet, and nothing reads the hint. The next two sections will, so leave the warnings for now.

### Why the braces around tap?

> ![Pip, curious](images/pip-curious.svg)
>
> **Pip:** Why do the `Tap` and `Undo` arms put braces and a semicolon around a single call? Replace the `Tap` arm's three lines with `Action::Tap(index) => self.session.tap(index),` and run `cargo build`!

```text
error[E0308]: `match` arms have incompatible types
  --> game/src/game.rs:74:17
   |
71 | /         match action {
72 | |             Action::Tap(index) => self.session.tap(index),
   | |                                   ----------------------- this is found to be of type `bool`
73 | |             Action::Undo => {
74 | |                 self.session.undo();
   | |                 ^^^^^^^^^^^^^^^^^^^-
   | |                 |                  |
   | |                 |                  help: consider removing this semicolon
   | |                 expected `bool`, found `()`
```

`tap` returns a `bool`, which says whether the tap counted. Without the braces, the `Tap` arm gives that `bool`. Every arm of a `match` has to give a value of the same type, even when nothing uses it, and Rust takes the type from the first arm. So it complains at the next one: the `Undo` block ends with a semicolon, and gives `()`, the empty value.

The help is worth reading closely. Removing that semicolon would make the `Undo` arm give `undo`'s `bool` as well. But the `Hint` arm after it is an assignment, which gives `()` too, so the help would only move the error. The real fix is in the first arm: the braces make a block, the semicolon throws the `bool` away, and the block gives `()` like every other arm. `undo` returns a `bool` too, so its arm has the braces for the same reason. Put the braces back.

## Keys

The quickest way to try the new actions is the keyboard. Make a new file, `game/src/keys.rs`:

```rust
//! The keyboard. Turns a key into an action.

use bevy::prelude::*;

use crate::game::Action;

pub fn plugin(app: &mut App) {
    app.add_systems(Update, press_key);
}

/// U or Z undoes, H asks for a hint, R restarts and N moves on to the next
/// board. `apply` refuses whatever the game doesn't allow right now.
fn press_key(keys: Res<ButtonInput<KeyCode>>, mut commands: Commands) {
    let action = if keys.any_just_pressed([KeyCode::KeyU, KeyCode::KeyZ]) {
        Action::Undo
    } else if keys.just_pressed(KeyCode::KeyH) {
        Action::Hint
    } else if keys.just_pressed(KeyCode::KeyR) {
        Action::Restart
    } else if keys.just_pressed(KeyCode::KeyN) {
        Action::NextBoard
    } else {
        return;
    };
    commands.trigger(action);
}
```

- `ButtonInput<KeyCode>` is a resource that Bevy keeps up to date with the keyboard. `just_pressed` is true only on the frame when a key goes down, so holding H asks for one hint, not sixty a second.
- `any_just_pressed` takes a list of keys, and is true when any of them just went down. U and Z both undo.
- `let action = if ...` picks one action, as `let color = if ...` picks a colour in chapter 7's `outline_plus`. The last `else` gives no action. It returns from the function, so the line after it runs only when one of the keys was pressed.
- `commands.trigger(action)` sends the action, as `click_tile` does in chapter 7. `keys.rs` doesn't check whether the action makes sense. N in the middle of a board triggers `Action::NextBoard`, and `apply` refuses it, because `allows` says no.

Open `main.rs`. Add the module below `mod input;`:

```rust
mod keys;
```

And its plugin on a new line, below the one for `hud::plugin`:

```rust
        .add_plugins(keys::plugin)
```

Run `cargo build`. One warning is left, for the hint:

```text
warning: method `hint` is never used
```

Now `cargo run`. Tap the top left tile, and press U: the tap is taken back, and the panel says TAPS LEFT 3 again. Clear the board with the three taps from chapter 7, on the last tile of the first, the second and the fourth row, and press N:

![Board 2 at the start. The panel shows BOARD 2, PAR 3 and TAPS LEFT 3, with three lime pips. Ten tiles in the middle and lower half of the board show numbers: four 2s and six 3s.](images/09-board-two.png)

Board 2 is a new puzzle, built from three taps like board 1. Lose it on purpose: tap one tile three times, until the line under the board says OUT OF TAPS. Press N, and nothing happens, because the board isn't won. Press R, and the board starts again with all three taps back.

> ![Pip, proud](images/pip-proud.svg)
>
> **Pip:** Four keys, and a wrong tap isn't forever any more!

### What about other keyboards?

`KeyCode` names a key by its place on the keyboard, not by the letter printed on it. `KeyCode::KeyZ` is the key where a US keyboard has its Z. On a French or Belgian keyboard that key says W, and on a German one it says Y. U, H, R and N sit in the same places on all three, so only the second undo key moves. For many games the place is what matters: the four keys for walking stay in a square on any keyboard. When the letter matters more, Bevy also keeps a `ButtonInput<Key>`, which knows what each key types.

## The hint on the board

Press H now, and nothing seems to happen. The game asks the rules for a hint and keeps the answer, but nothing shows it yet. A new module will: a lime ring around the tile to tap, and a note under the board.

Make a new file, `game/src/hint.rs`:

```rust
//! How a hint shows: a lime ring around the tile to tap, and a note under
//! the board. `Game` keeps the hint, so this module only paints it.

use bevy::prelude::*;
use plus_out_core::Hint;

use crate::board::Tile;
use crate::game::Game;
use crate::page::{self, Area, Page};
use crate::theme::{self, Fonts};

/// The ring around the hinted tile.
#[derive(Component)]
struct HintRing;

/// The note under the board that says what the hint means.
#[derive(Component)]
struct Note;

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, spawn_note)
        .add_systems(Update, show_hint.run_if(resource_changed::<Game>));
}

/// The note shares its row with the status line. Only one of the two ever
/// has words, because a hint exists only while the board is being played.
fn spawn_note(mut commands: Commands, page: Single<Entity, With<Page>>, fonts: Res<Fonts>) {
    commands.spawn((
        Note,
        theme::label("", theme::SMALL, theme::DIM, &fonts),
        page::area(Area::Status),
        ChildOf(*page),
    ));
}

fn show_hint(
    game: Res<Game>,
    tiles: Query<(Entity, &Tile)>,
    rings: Query<Entity, With<HintRing>>,
    mut note: Single<&mut Text, With<Note>>,
    mut commands: Commands,
) {
    let (target, words) = match game.hint() {
        Some(Hint::Tap(index)) => (Some(index), "Tap the ringed tile. Par star lost."),
        Some(Hint::OffTrack) => (None, "Too far off course for a hint. Undo a few taps."),
        None => (None, ""),
    };
    note.0 = words.to_string();
    for ring in &rings {
        commands.entity(ring).despawn();
    }
    for (entity, tile) in &tiles {
        if Some(tile.index) == target {
            commands.entity(entity).with_child((
                HintRing,
                Pickable::IGNORE,
                Node {
                    position_type: PositionType::Absolute,
                    width: percent(100),
                    height: percent(100),
                    border: UiRect::all(px(5)),
                    border_radius: BorderRadius::all(px(16)),
                    ..default()
                },
                BorderColor::all(theme::LIME),
            ));
        }
    }
}
```

- `HintRing` marks the ring, and `Note` marks the note.
- `spawn_note` puts the note in the `Status` row, which already holds the status line. Only one of the two ever has words: the status line speaks once the board has ended, and a hint exists only while the board is being played.
- `show_hint` runs when `Game` changes, like the painters in `hud.rs`. The `match` turns the hint into the index of a tile and the words of the note. `Hint::OffTrack` is chapter 4's answer for a board that can no longer be cleared with the taps left. It gets a note, but no ring.
- `note` is a `Single` of one component, so `note.0` reaches the text straight through it, without the `into_inner()` that chapter 8's `paint_status` needed for two.
- The old rings go first, like the pips in `paint_meter`. Then the loop looks for the tile whose index is the target. `Some(tile.index) == target` compares two `Option`s, and is true only when `target` holds this tile's index. That tile gets a new ring as its child.
- The ring is a node with `PositionType::Absolute`. An absolute node takes no space in its parent's layout, so the tile's digit stays where it is. A width and height of 100 percent make the ring exactly as big as the tile, and its border, 5 pixels wide, is all you see of it. Its corners are rounded by 16 pixels, as the tile's are.
- `Pickable::IGNORE` lets clicks pass through the ring to the tile, as `label` does for the digits.

Open `main.rs`. Add the module below `mod game;`:

```rust
mod hint;
```

Then give the keys' line a second plugin:

```rust
        .add_plugins((keys::plugin, hint::plugin))
```

The build has no warnings left. Run `cargo run`, and press H:

![Board 1 right after H, with the panel and the board pushed over to the left of the window. The top right tile, a 2, has a lime ring around it. To the right of the board, in a narrow column, the note Tap the ringed tile. Par star lost. breaks over three lines.](images/09-squeezed.png)

> ![Pip, surprised](images/pip-surprised.svg)
>
> **Pip:** The ring is right, but the whole page jumped to the left! And the note is squeezed into a strip beside the board.

The page is a grid with one column, and `area()` gives each node a row. It never says which column. A grid that has to place a node without a column puts it in the first free cell of its row. The status line already fills the one cell of the `Status` row, so the grid makes a second column, just for the note. The grid is now wider than the board, and centring the whole grid pushes the board to the left. In the narrow window of the picture, the note even breaks over three lines.

The fix is to put every node in column 1. Two nodes in the same cell of a grid lie on top of each other, and that's what the status line and the note need. In `page.rs`, add these lines to `area()`, below `grid_row`:

```rust
        // One column for every node, so two nodes in one row lie on top of
        // each other, instead of making the grid grow a second column.
        grid_column: GridPlacement::start(1),
```

`GridPlacement::start(1)` is the same placement as for the rows, along the other direction. Run `cargo run` again and press H. The board stays in the middle, the note sits under it, and the top right tile has the ring. Tap that tile: the ring and the note disappear, because every change clears the hint. Press H again, and the ring moves to the last tile of the second row, the next tap of the solution.

## What a button is

Now the buttons. Bevy 0.20 has a **widget** for them: a component that comes with behaviour already attached. Bevy's `Button`, from `bevy::ui_widgets`, watches the pointer for you. It notes when a button is pressed, and when the press ends in a click on the same button, it triggers an event called `Activate` on it. A button that has the keyboard's focus activates on Enter or Space too. The widget draws nothing. What a button looks like is up to you.

Make a new file, `game/src/buttons.rs`:

```rust
//! What a button is and how it looks. The only module that knows Bevy's
//! button widget: the others spawn a `pill` and observe `Activate`.

use bevy::picking::hover::Hovered;
use bevy::prelude::*;
use bevy::ui::Pressed;
use bevy::ui_widgets::Button;

use crate::theme::{self, Fonts};

/// Triggered on a button when it's clicked.
pub use bevy::ui_widgets::Activate;

/// On a button, greys it out and stops it from activating.
pub use bevy::ui::InteractionDisabled as Disabled;

/// The two looks a button can have.
#[derive(Component, Clone, Copy)]
pub enum Look {
    /// Filled lime: the one thing to do next.
    Primary,
    /// Only an outline: everything else.
    Quiet,
}

/// A rounded button with a word on it.
pub fn pill(word: &str, look: Look, fonts: &Fonts) -> impl Bundle {
    (
        Button,
        Hovered::default(),
        look,
        Node {
            padding: UiRect::axes(px(20), px(10)),
            border: UiRect::all(px(2)),
            border_radius: BorderRadius::all(px(22)),
            justify_content: JustifyContent::Center,
            ..default()
        },
        children![theme::label(word, theme::SMALL, theme::CREAM, fonts)],
    )
}

/// The fill, the border and the word's colour of a pill.
fn colours(look: Look, hovered: bool, pressed: bool, disabled: bool) -> (Color, Color, Color) {
    match look {
        _ if disabled => (Color::NONE, theme::NAVY_RAISED, theme::NAVY_LINE),
        Look::Primary if pressed => (theme::LIME.darker(0.15), theme::LIME, theme::NAVY),
        Look::Primary if hovered => (theme::LIME.lighter(0.1), theme::LIME, theme::NAVY),
        Look::Primary => (theme::LIME, theme::LIME, theme::NAVY),
        Look::Quiet if pressed => (theme::NAVY_LINE, theme::NAVY_LINE, theme::CREAM),
        Look::Quiet if hovered => (theme::NAVY_RAISED, theme::NAVY_LINE, theme::CREAM),
        Look::Quiet => (Color::NONE, theme::NAVY_LINE, theme::CREAM),
    }
}

pub fn plugin(app: &mut App) {
    app.add_systems(Update, paint_pills);
}

/// Paints every pill on every frame, as Bevy's own button example does.
/// For a handful of buttons that costs next to nothing.
fn paint_pills(
    pills: Query<(Entity, &Look, &Hovered, Has<Pressed>, &Children)>,
    disabled: Query<(), With<Disabled>>,
    mut faces: Query<(&mut BackgroundColor, &mut BorderColor)>,
    mut words: Query<&mut TextColor>,
) {
    for (pill, look, hovered, pressed, children) in &pills {
        let (fill, border, ink) = colours(*look, hovered.get(), pressed, disabled.contains(pill));
        if let Ok((mut face, mut edge)) = faces.get_mut(pill) {
            face.0 = fill;
            edge.set_all(border);
        }
        for child in children.iter() {
            if let Ok(mut color) = words.get_mut(child) {
                color.0 = ink;
            }
        }
    }
}
```

- `pub use` re-exports `Activate`, as `lib.rs` re-exports the board's constants in chapter 1. The other modules use `buttons::Activate`, and only `buttons.rs` knows it comes from `bevy::ui_widgets`. If Bevy moves its buttons again, only this file changes.
- `as Disabled` gives the re-export a shorter name. Bevy's `InteractionDisabled` is a marker component: on a button, it stops the button from activating.
- `Look` is a component with two variants: the lime button for the one thing to do next, and the outlined button for everything else.
- `pill` returns the bundle for one button. `Button` makes it a button. `Hovered` is a component from Bevy's picking, which holds `true` while the pointer is over the entity. The child is the button's word, made with `label` from chapter 8.
- `UiRect::axes(px(20), px(10))` pads the word with 20 pixels at the sides and 10 above and below. A `border_radius` of 22 pixels rounds the ends into a pill.
- The bundle has no `BackgroundColor` and no `BorderColor`, but `paint_pills` changes both. A component can name other components it needs, and Bevy adds those, with their default values, whenever the first one is spawned without them. Each of those is a **required component**. `Node` requires both colours, which start transparent.
- `colours` is a pure function, like the panel's functions in chapter 8. It works out the fill, the border and the word's colour from the look and the state. A disabled pill looks dim whatever its look, so its arm comes first, with `_` and a guard. A pressed pill is a little darker than at rest, and a hovered one a little lighter, with `darker` and `lighter` from Bevy's `Color`.
- `paint_pills` has no run condition, so it runs on every frame. The pointer can move onto a button on any frame, and painting a few buttons costs next to nothing. Bevy's own button example works the same way.
- `Has<Pressed>` is `true` for a pill that has Bevy's `Pressed` marker, which the widget inserts while the button is held down. `Query<(), With<Disabled>>` fetches no data at all, only the filter, and `disabled.contains(pill)` asks whether the pill has `Disabled`.
- One query could hold all of this, but a query of seven parts is more than `cargo clippy` likes: it warns that the type is too complex. So the work is split over four small queries. The first reads each pill, the second says whether it's disabled, and the last two paint its face and its word.

Open `main.rs`. Add the module below `mod board;`:

```rust
mod buttons;
```

And the plugin on a new line, below the keys and the hint:

```rust
        .add_plugins(buttons::plugin)
```

Run `cargo build`:

```text
warning: unused import: `bevy::ui_widgets::Activate`
...
warning: variants `Primary` and `Quiet` are never constructed
...
warning: function `pill` is never used
```

Nothing spawns a pill yet, and nothing observes `Activate`. The build also suggests `cargo fix`, which would delete the `pub use` line. Don't run it: the next section needs that line.

### Why not the prelude's Button?

> ![Pip, oops](images/pip-oops.svg)
>
> **Pip:** I once forgot the line `use bevy::ui_widgets::Button;`, and the error puzzled me for a while. Delete it, and run `cargo build`.

```text
error[E0423]: cannot find value `Button` in this scope
  --> game/src/buttons.rs:28:9
   |
28 |         Button,
   |         ^^^^^^ not found in this scope
   |
   = note: a type alias named `Button` exists in another namespace
```

Before 0.20, Bevy's prelude had a `Button` of its own, an older and simpler kind that the widget replaces. Bevy doesn't remove a name in one go. First it marks the name **deprecated**: the name still works for a while, but every use of it gives a warning, and the warning names what to use instead. To mark the old `Button`, Bevy turned it into a **type alias**, a second name for an existing type, written with the keyword `type`.

Rust keeps the names of types apart from the names of values, in two namespaces. A struct with no fields, like `Button`, has its name in both: `Button` is a type, and on its own it's also the struct's one value. That value is what `pill` puts in its bundle. An alias names only the type. So Rust finds no value called `Button`, and the note says that it did find a type alias by that name. Put the `use` line back.

## The row of buttons

The buttons get a row of their own, under the status line. In `page.rs`, add a fourth area to `Area`:

```rust
pub enum Area {
    Stats,
    Board,
    Status,
    Controls,
}
```

Then make a new file, `game/src/controls.rs`:

```rust
//! The row of buttons under the board. Which buttons show is worked out
//! from `Game` by one pure function, `shown`.

use bevy::prelude::*;
use plus_out_core::Status;

use crate::buttons::{Activate, Disabled, Look, pill};
use crate::game::{Action, Game};
use crate::page::{self, Area, Page};
use crate::theme::Fonts;

/// One button of the row. All are spawned once, and `shown` decides which
/// are on the page.
#[derive(Component, Clone, Copy)]
enum Control {
    Undo,
    Hint,
    Restart,
    /// Restart, offered after a lost board.
    Retry,
    Next,
}

/// What a control asks the game to do.
fn action(control: Control) -> Action {
    match control {
        Control::Undo => Action::Undo,
        Control::Hint => Action::Hint,
        Control::Restart | Control::Retry => Action::Restart,
        Control::Next => Action::NextBoard,
    }
}

/// `None`: not on the page. `Some(false)`: on the page, but greyed out.
/// `Some(true)`: ready to press.
fn shown(control: Control, game: &Game) -> Option<bool> {
    let status = game.session().status();
    let visible = match control {
        Control::Undo => status != Status::Won,
        Control::Hint | Control::Restart => status == Status::Playing,
        Control::Retry => status == Status::Failed,
        Control::Next => status == Status::Won,
    };
    if visible {
        Some(game.allows(action(control)))
    } else {
        None
    }
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, spawn_controls)
        .add_systems(Update, paint_controls.run_if(resource_changed::<Game>))
        .add_observer(click_control);
}

fn spawn_controls(mut commands: Commands, page: Single<Entity, With<Page>>, fonts: Res<Fonts>) {
    commands.spawn((
        Node {
            display: Display::Grid,
            width: percent(100),
            // One equal column for each button on the page. A hidden button
            // takes no column, so two buttons share the row in halves.
            grid_auto_flow: GridAutoFlow::Column,
            grid_auto_columns: vec![GridTrack::fr(1.0)],
            column_gap: px(page::BUTTON_GAP),
            ..page::area(Area::Controls)
        },
        ChildOf(*page),
        children![
            (Control::Undo, pill("UNDO", Look::Quiet, &fonts)),
            (Control::Hint, pill("HINT", Look::Quiet, &fonts)),
            (Control::Restart, pill("RESTART", Look::Quiet, &fonts)),
            (Control::Retry, pill("RETRY", Look::Primary, &fonts)),
            (Control::Next, pill("NEXT BOARD", Look::Primary, &fonts)),
        ],
    ));
}

/// Shows, hides and greys out the buttons.
fn paint_controls(
    game: Res<Game>,
    mut controls: Query<(Entity, &Control, &mut Node)>,
    mut commands: Commands,
) {
    for (entity, control, mut node) in &mut controls {
        match shown(*control, &game) {
            None => node.display = Display::None,
            Some(ready) => {
                node.display = Display::Flex;
                if ready {
                    commands.entity(entity).remove::<Disabled>();
                } else {
                    commands.entity(entity).insert(Disabled);
                }
            }
        }
    }
}

fn click_control(click: On<Activate>, controls: Query<&Control>, mut commands: Commands) {
    let Ok(control) = controls.get(click.event_target()) else {
        return;
    };
    commands.trigger(action(*control));
}
```

- `Control` says which button an entity is, one variant per button. RETRY does what RESTART does, but it's lime and only shows after a lost board, so it gets its own variant.
- `action` turns a control into the action it triggers. RESTART and RETRY trigger the same one.
- `shown` decides how a control looks right now: not on the page, on the page but greyed out, or ready. `Option<bool>` has exactly those three values, `None`, `Some(false)` and `Some(true)`.
- Which buttons are on the page depends only on the status. UNDO stays until the board is won, HINT and RESTART show while it's played, RETRY after a loss and NEXT BOARD after a win. Whether a button on the page is ready is `allows`' answer for its action, so a button can never offer what `apply` would refuse.
- `spawn_controls` spawns all five buttons once, in a grid in the `Controls` row. `GridAutoFlow::Column` puts each button in a new column, and `grid_auto_columns` says how wide those columns are. `GridTrack::fr(1.0)` is one share of the free width, and every column gets one, so they're all as wide. Three buttons get a third each, 140 pixels, the `THIRD` from chapter 8, so they line up with the panel's columns.
- `pill` comes straight in with the `use` line, so each button fits on one line.
- `paint_controls` runs when `Game` changes. A hidden button gets `Display::None`, which takes it out of the layout altogether. It takes no column, and the visible buttons share the row. A visible button gets `Display::Flex` back, and `Disabled` is inserted or removed. Inserting a component that's already there only replaces it.
- `click_control` observes `Activate`, as `click_tile` observes `PointerClick` in chapter 7, and `event_target()` is the button that was clicked. A disabled or hidden button never activates, so the action it triggers is always one the game allows.

Open `main.rs`. Add the module below `mod buttons;`:

```rust
mod controls;
```

And replace the line with `buttons::plugin` with this one:

```rust
        .add_plugins((buttons::plugin, controls::plugin))
```

The build has no warnings. Run `cargo run`:

![Board 1 at the start, with three buttons under the board, side by side: UNDO, HINT and RESTART, each a rounded pill a third of the board's width. UNDO and RESTART are greyed out. HINT has a cream word and an outline. Eight tiles on the right side of the board show 2s and 3s.](images/09-buttons.png)

UNDO and RESTART start greyed out, because there's no tap to take back. Move the pointer over HINT, and it lights up a little. Tap the top right tile and click HINT, and you get the picture at the start of this chapter, with HINT greyed out while its hint is on the board. Click RESTART, and tap the top left tile until the taps run out:

![Board 1 after three taps on its top left tile. The panel says TAPS LEFT 0, with three dark pips, and under the board OUT OF TAPS is written in coral. The top left tile, the one right of it and the one under it are 3s. Under the status line sit two buttons, each half the board's width: UNDO, with an outline, and RETRY, filled lime.](images/09-lost.png)

HINT and RESTART have left the page, and the two buttons left share the row in halves. Click RETRY, and clear the board with its three taps:

![Board 1 cleared: all 25 tiles are empty sockets, and under the board BOARD CLEARED is written in lime. Under that, one lime button as wide as the board says NEXT BOARD.](images/09-won.png)

Only NEXT BOARD is left, and it fills the row. Click it for board 2. The keys work as before, and follow the same rules: N does nothing until NEXT BOARD is on the page, because both ask `allows`.

Every way into the game now ends in `apply`:

![On the left, three ways in. A click on a tile, in input.rs, triggers Action::Tap. A click on a button becomes an action in controls.rs when Bevy triggers Activate. The keys U, H, R and N become actions in keys.rs. Arrows lead from all three to one box in the middle: apply, which asks allows and then changes the game. Arrows lead from apply to four boxes on the right, which run when Game changes: paint_tiles in board.rs, the panel and status in hud.rs, show_hint in hint.rs and paint_controls in controls.rs. A refused action changes nothing, so nothing is painted again. The button clicks, the keys, apply, show_hint and paint_controls are the code this chapter adds.](images/09-one-road.svg)

The buttons, the keys and the board can't disagree, because only `apply` changes the game, and it asks `allows` every time.

## Test the buttons

`shown` is a pure function, so tests can check every button without a window. But it takes a `Game`, and `Game`'s fields are private, so a test in `controls.rs` can't put a game together halfway through a board. It can play one, though, through `apply`, the way the player does.

Add this at the end of `game.rs`:

```rust
#[cfg(test)]
pub mod testing {
    use super::*;

    /// The game after `actions`, each sent to `apply` as a click would.
    pub fn after(actions: &[Action]) -> Game {
        let mut world = World::new();
        world.init_resource::<Game>();
        world.add_observer(apply);
        for &action in actions {
            world.trigger(action);
        }
        world.remove_resource::<Game>().unwrap()
    }
}

#[cfg(test)]
mod tests {
    use super::testing::after;
    use super::*;

    #[test]
    fn a_tap_clears_the_hint() {
        assert!(after(&[Action::Hint]).hint().is_some());
        assert_eq!(after(&[Action::Hint, Action::Tap(4)]).hint(), None);
    }

    #[test]
    fn next_board_waits_for_a_win() {
        let game = after(&[Action::NextBoard]);
        assert_eq!(game.session().puzzle().number, 1);
        let game = after(&[
            Action::Tap(4),
            Action::Tap(9),
            Action::Tap(19),
            Action::NextBoard,
        ]);
        assert_eq!(game.session().puzzle().number, 2);
    }
}
```

- `testing` is a module inside `game.rs`, like `tests`. `#[cfg(test)]` builds it only for tests, and `pub` lets the tests of other modules use it.
- `after` makes a `World`, the place from chapter 5 where Bevy keeps every entity and resource, but on its own, without an `App`, a window or a schedule. It puts a `Game` in the world, adds `apply` as an observer, and triggers each action in turn. `world.trigger` runs the observers straight away.
- `remove_resource` takes the `Game` back out of the world. It returns an `Option`, because a world might not have the resource, and `unwrap()` takes the game out of the `Some`. This world always has it.
- Every action goes through the real `apply`, so a refused action is refused in the tests too. `next_board_waits_for_a_win` checks exactly that, and `a_tap_clears_the_hint` checks that a tap clears the hint.

Then add this at the end of `controls.rs`:

```rust
#[cfg(test)]
mod tests {
    use super::*;
    use crate::game::testing::after;

    const ALL: [Control; 5] = [
        Control::Undo,
        Control::Hint,
        Control::Restart,
        Control::Retry,
        Control::Next,
    ];

    /// How each control in `ALL` shows, in the same order.
    fn shown_all(game: &Game) -> [Option<bool>; 5] {
        ALL.map(|control| shown(control, game))
    }

    #[test]
    fn a_new_board_offers_a_hint() {
        let game = after(&[]);
        assert_eq!(
            shown_all(&game),
            [Some(false), Some(true), Some(false), None, None]
        );
    }

    #[test]
    fn a_hint_greys_itself_out() {
        let game = after(&[Action::Tap(4), Action::Hint]);
        assert_eq!(
            shown_all(&game),
            [Some(true), Some(false), Some(true), None, None]
        );
    }

    #[test]
    fn a_lost_board_offers_undo_and_retry() {
        let game = after(&[Action::Tap(0), Action::Tap(0), Action::Tap(0)]);
        assert_eq!(shown_all(&game), [Some(true), None, None, Some(true), None]);
    }

    #[test]
    fn a_won_board_offers_only_the_next_board() {
        let game = after(&[Action::Tap(4), Action::Tap(9), Action::Tap(19)]);
        assert_eq!(shown_all(&game), [None, None, None, None, Some(true)]);
    }
}
```

- `ALL` is an array of all five controls, in their order in the row.
- `shown_all` asks `shown` about every control, and returns the five answers in the same order. `|control| shown(control, game)` is a **closure**: a small function without a name, written right where it's needed. Between the bars is its parameter, and after them its body. Unlike a function, a closure can use the variables around it, here `game`.
- `ALL.map(...)` calls the closure once for each element, and returns a new array of the results: five controls in, five `Option<bool>`s out.
- Each test plays board 1 to one moment, and compares all five buttons at once. The lost board taps the top left tile three times, as chapter 8's tests do. The won board takes its solution: the last tiles of the first, the second and the fourth row.

Run `cargo test`:

```text
running 10 tests
test hud::tests::a_new_board_has_all_its_taps ... ok
test hud::tests::pips_are_spent_from_the_left ... ok
test hud::tests::the_status_line_says_how_it_ended ... ok
test hud::tests::the_taps_cell_turns_coral_for_the_last_tap ... ok
test controls::tests::a_won_board_offers_only_the_next_board ... ok
test controls::tests::a_lost_board_offers_undo_and_retry ... ok
test controls::tests::a_new_board_offers_a_hint ... ok
test controls::tests::a_hint_greys_itself_out ... ok
test game::tests::a_tap_clears_the_hint ... ok
test game::tests::next_board_waits_for_a_win ... ok

test result: ok. 10 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

> ![Pip, calm](images/pip-calm.svg)
>
> **Pip:** Every test played its own game, in a little world of its own, and none of them needed a window.

<details class="deeper">
<summary>Go deeper: what can a closure do that a function can't?</summary>

A function sees only its own parameters. A closure also sees the variables of the code around it, as `shown_all`'s closure sees `game`. That's called capturing. A closure captures each variable in the lightest way it can: by reference to read it, by mutable reference to change it, or by taking ownership of it when the keyword `move` stands before the bars.

What a closure captures decides how often it can be called. One that only reads, like the one here, can be called any number of times, and has the trait `Fn`. One that changes what it captured has `FnMut`, and one that gives away a value it owns can only be called once, so it has `FnOnce`. `map` asks for an `FnMut`, and every `Fn` closure is an `FnMut` too.

You'll meet closures in many places, such as `sort_by_key` and `find`, and Bevy even takes a closure as a system. The Rust book has [a chapter on closures](https://doc.rust-lang.org/book/ch13-01-closures.html).

</details>

## Tidy up

Run the two tools again:

```bash
cargo fmt
cargo clippy
```

Neither should find anything to fix. `cargo test` now gives the game's ten tests first, and the rules' 33 after them:

```text
test result: ok. 10 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
test result: ok. 33 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
```

Commit your work:

```bash
git add .
git commit -m "Buttons and keys"
```

## Make it yours

Two small challenges to try on your own. Chapter 10 works the same with or without them.

1. **Off course.** Find a first tap on board 1 after which a hint only says you're too far off course. Why does HINT grey out then, and what brings it back?
2. **Try again.** After a win that missed a star, offer a TRY AGAIN button beside NEXT BOARD, which plays the same board again. Chapter 4's `stars` knows how many stars a win earned.

<details>
<summary>Show the answers</summary>

1. Tap the top left tile, then press H. The note says: Too far off course for a hint. Undo a few taps. Board 1 needs three taps, and one of the three went on a tile that isn't in its solution. The two taps left can't clear the board any more, so `request_hint` answers `Hint::OffTrack`.

   HINT greys out because `Game` keeps `OffTrack` as its hint, like any other answer, and `allows` refuses a hint while one is kept. Asking again would only give the same answer. Press U, and the change clears the hint, so HINT is ready again. As chapter 4's rules say, an off-course hint costs no star.

2. First add a variant to `Control`, below `Retry`:

   ```rust
       /// Restart, offered after a win that missed a star.
       TryAgain,
   ```

   Run `cargo build`, and Rust lists every `match` that has no arm for it yet:

   ```text
   error[E0004]: non-exhaustive patterns: `controls::Control::TryAgain` not covered
     --> game/src/controls.rs:28:11
   ...
   error[E0004]: non-exhaustive patterns: `controls::Control::TryAgain` not covered
     --> game/src/controls.rs:40:25
   ```

   In `action`, TRY AGAIN restarts, like RESTART and RETRY:

   ```rust
           Control::Restart | Control::Retry | Control::TryAgain => Action::Restart,
   ```

   In `shown`, add this arm above the one for `Control::Next`:

   ```rust
           Control::TryAgain => game.session().stars().is_some_and(|s| s.count() < 3),
   ```

   `stars()` is `Some` only for a won board. `is_some_and` takes a closure, and is true when there's a value and the closure says yes to it. And in `spawn_controls`, add the button above NEXT BOARD:

   ```rust
               (Control::TryAgain, pill("TRY AGAIN", Look::Quiet, &fonts)),
   ```

   Run the game, tap the top right tile, press U, and clear the board. The undo cost a star, so TRY AGAIN is on the page, but it's greyed out. `shown` asks `allows`, and `allows` refuses a restart once the board is won. In `game.rs`, give the restart an arm of its own:

   ```rust
               Action::Undo => self.session.can_undo(),
               // A restart takes back every tap, and tries a won board again.
               Action::Restart => self.session.can_undo() || status == Status::Won,
   ```

   Now TRY AGAIN is ready:

   ![Board 1 cleared after an undo on the way. Under BOARD CLEARED sit two buttons side by side, each half the board's width: TRY AGAIN, with an outline, and NEXT BOARD, filled lime.](images/09-try-again.png)

   Click it, and board 1 starts again. R restarts a won board too now, because the key asks `allows` as well. The tests still pass, because `ALL` doesn't know about the new button.

Put the changes of the second answer back afterwards, so your game matches the next chapter.

</details>

## Recap

- `can_undo` asks the rules whether an undo would work, without changing anything.
- Every change to the game is an `Action`, and `apply` carries out only what `allows` allows. Asking first means a refused action doesn't count as a change.
- `ButtonInput<KeyCode>` tells a system which keys just went down. `KeyCode` names a key by its place on the keyboard.
- A grid puts a node without a column in the first free cell of its row, and adds a column if it must. With `grid_column` set to 1, two nodes in one row lie on top of each other.
- A widget is a component with behaviour attached. Bevy's `Button` triggers `Activate` when it's clicked, unless it has `Disabled`. It draws nothing, so `paint_pills` paints it on every frame.
- A required component is added by Bevy along with the component that needs it, such as the two colours of a `Node`.
- A deprecated name still works for a while, but warns. Bevy's old `Button` is now a type alias, which names a type but not a value.
- `shown` decides each button's look from `Game`, with `allows`, so the buttons, the keys and `apply` always agree.
- A test can make a `World` without an `App`, and play a game through the real `apply`. A closure is a function without a name, which can use the variables around it.

The finished code for this chapter is in [`steps/09-buttons-and-keys`](https://github.com/JohannesCleve/plus-out-bevy/tree/main/tutorial/steps/09-buttons-and-keys). If something behaves differently on your machine, compare your files with those.

> ![Pip, wink](images/pip-wink.svg)
>
> **Pip:** Board after board now, but every one is as small as board 1, and nothing shows how far you've come. In the next chapter the boards grow harder in tiers, and a second screen shows them all.
