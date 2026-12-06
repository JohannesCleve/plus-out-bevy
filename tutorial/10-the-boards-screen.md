---
title: The boards screen
chapter: 10
part: Bevy draws the game
description: Group the boards into tiers that open with stars, greet each new tier with a banner, and add a second screen that shows every board.
endsWith: A game whose boards grow harder in tiers of fifteen, a progress book that keeps the best stars of every board, a boards screen that plays any cleared board again, and a banner for each new tier
minutes: 60
rust: 1.100.1
bevy: 0.20.1
checked: 2026-12-06
step: steps/10-the-boards-screen
---

# 10. The boards screen

> ![Pip, happy](images/pip-happy.svg)
>
> **Pip:** Welcome back! Last time the game learned to listen. Today it learns to remember: every board you clear goes in a book, the boards grow harder tier by tier, and a second screen shows how far you've come.

In this chapter the game gets a memory. First the rules learn about tiers, groups of fifteen boards, and the boards grow harder from one tier to the next. Then a progress book keeps the best stars of every board you clear, and a tier opens only once the tier before it holds enough stars. The game writes every win into the book. Last, a second screen shows the boards of a tier and plays any cleared board again, and a banner greets each new tier. This is where the chapter ends:

![The boards screen after clearing boards 1, 2 and 3. At the top, between a < and a > button, the heading says TIDE · STARS 8 / 45. Below it are fifteen rounded buttons in three rows of five, numbered 1 to 15. Buttons 1, 2 and 3 have a cream number and an outline. Button 4 is filled lime. Buttons 5 to 15 are greyed out. Under the rows, a wide CLOSE button.](images/10-boards.png)

**You will end with** a game whose boards grow harder in tiers of fifteen, a progress book that keeps the best stars of every board, a boards screen that plays any cleared board again, and a banner for each new tier.

## Tiers

A tier is fifteen boards in a row: boards 1 to 15 are the first tier, 16 to 30 the second, and so on. Each tier has a name, and the boards in it are about as hard as each other. Tiers are part of the rules, so they go in `core`.

Make a new file, `core/src/tier.rs`:

```rust
use std::ops::RangeInclusive;

/// How many boards make up one tier.
pub const BOARDS_PER_TIER: u32 = 15;

/// The names of the first ten tiers, from calm to intense.
const NAMES: [&str; 10] = [
    "TIDE", "DEEP", "DUSK", "SLATE", "MOON", "PLUM", "WINE", "JADE", "VOID", "AURORA",
];

/// A group of fifteen boards in a row. Each tier is a little harder than
/// the one before, and entering a new one is a milestone.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Tier {
    /// Counts from 0.
    pub index: u32,
}

impl Tier {
    /// The tier that holds board `number`. Board 0 counts as the first tier.
    pub fn for_board(number: u32) -> Tier {
        Tier {
            index: number.saturating_sub(1) / BOARDS_PER_TIER,
        }
    }

    /// Counts from 1, as the player sees it.
    pub fn number(&self) -> u32 {
        self.index + 1
    }

    pub fn name(&self) -> String {
        let index = self.index as usize;
        if index < NAMES.len() {
            NAMES[index].to_string()
        } else {
            format!("LEGEND {}", index - NAMES.len() + 1)
        }
    }

    /// The numbers of the tier's boards, first and last included.
    pub fn boards(&self) -> RangeInclusive<u32> {
        let first = self.index * BOARDS_PER_TIER + 1;
        first..=first + BOARDS_PER_TIER - 1
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn fifteen_boards_make_a_tier() {
        assert_eq!(Tier::for_board(1).index, 0);
        assert_eq!(Tier::for_board(15).index, 0);
        assert_eq!(Tier::for_board(16).index, 1);
        assert_eq!(Tier::for_board(0).index, 0);
    }

    #[test]
    fn names_and_boards() {
        assert_eq!(Tier::for_board(1).name(), "TIDE");
        assert_eq!(Tier::for_board(16).name(), "DEEP");
        assert_eq!(Tier::for_board(16).boards(), 16..=30);
        assert_eq!(Tier::for_board(151).name(), "LEGEND 1");
    }

    #[test]
    fn every_board_is_in_its_own_tier() {
        for number in 1..=300 {
            assert!(Tier::for_board(number).boards().contains(&number));
        }
    }
}
```

- `BOARDS_PER_TIER` is the one place that says how long a tier is. Everything else about tiers works it out from this constant.
- `NAMES` is an array of ten names, from calm to intense. `&str` is a string slice, like the text you give `label`.
- `Tier` holds one number, its index, which counts from 0 like a cell index. `number()` counts from 1, the way the player sees it, so the second tier is tier 2.
- `for_board` divides by `BOARDS_PER_TIER`. Integer division drops the remainder, as `index / SIZE` gives a cell's row in chapter 2, so boards 1 to 15 land in tier 0 and boards 16 to 30 in tier 1. The board's number first goes down by one, because board 15 is the last of its tier and board 16 the first of the next.
- `saturating_sub(1)` takes 1 away, but never goes below 0. A plain `0 - 1` on a `u32` has no answer, and a debug build panics. This is **saturating arithmetic**: when a result would fall off the end of the type, it stops at the end instead. So board 0, which doesn't exist, counts as the first tier, and nothing panics.
- `name()` looks up the tier's name. After the tenth tier the names run out, and `format!` builds one instead: `format!` works like `println!`, but gives back the text as a `String` instead of printing it. The eleventh tier is LEGEND 1.
- `boards()` gives back a **range**: `first..=last` stands for every number from `first` to `last`, both included. Chapter 3's tests loop over `1..=60`, and a range is a value of its own too, with the type `RangeInclusive<u32>`. The first line of the file brings that type in from the standard library.
- The tests check where one tier ends and the next begins, the names, and that each of the first 300 boards lies in its own tier's range. `contains` asks a range whether it holds a number.

Open `core/src/lib.rs`. Add the module below `mod solver;`:

```rust
mod tier;
```

And share the tier with the game, below the last `pub use` line:

```rust
pub use tier::{BOARDS_PER_TIER, Tier};
```

Run the tier's tests:

```bash
cargo test tier
```

```text
running 0 tests

test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 10 filtered out; finished in 0.00s
...
running 3 tests
test tier::tests::fifteen_boards_make_a_tier ... ok
test tier::tests::every_board_is_in_its_own_tier ... ok
test tier::tests::names_and_boards ... ok

test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 33 filtered out; finished in 0.00s
```

## Harder boards

Every board so far is built from three taps. Now each tier gets harder over its fifteen boards, and its last board is its hardest. The next tier starts a little lower than that, and climbs higher:

![A chart of how many taps build each of the first 75 boards, in five bands, one for each tier: TIDE, DEEP, DUSK, SLATE and MOON. A lime line climbs through each band and drops at the start of the next. TIDE climbs from 3 taps on board 1 to 5 on board 15. DEEP starts at 4 on board 16 and climbs to 7. DUSK climbs from 6 to 8, SLATE from 7 to 9 and MOON from 8 to 10 on board 75.](images/10-ramp.svg)

This climb, worked out for any board, is called a difficulty ramp. Open `core/src/puzzle.rs`, and bring in the tiers below the `use` line for the solver:

```rust
use crate::tier::{BOARDS_PER_TIER, Tier};
```

Add the two ends of each tier's climb above `ATTEMPTS`:

```rust
/// The tap count of the first and of the last board in each of the first
/// ten tiers.
const TIER_START: [usize; 10] = [3, 4, 6, 7, 8, 9, 10, 11, 12, 13];
const TIER_END: [usize; 10] = [5, 7, 8, 9, 10, 11, 12, 13, 14, 15];
```

In `impl Puzzle`, add a way to build a board from its number alone, above `generate_with_tap_count`:

```rust
    /// Builds board `number` from `seed`, as hard as the difficulty ramp
    /// says that board should be.
    pub fn generate(number: u32, seed: u64) -> Puzzle {
        Puzzle::generate_with_tap_count(number, tap_count_for_board(number), seed)
    }
```

Add the ramp below `slack_for_minimum`, at the end of the code above the tests:

```rust
/// How many taps build board `number`. Within a tier the count climbs from
/// the tier's start to its end, and the next tier starts a little lower.
/// Every tier after the tenth climbs like the tenth.
pub fn tap_count_for_board(number: u32) -> usize {
    let tier = (Tier::for_board(number).index as usize).min(TIER_START.len() - 1);
    let step = (number.saturating_sub(1) % BOARDS_PER_TIER) as usize;
    let last_step = BOARDS_PER_TIER as usize - 1;
    let (start, end) = (TIER_START[tier], TIER_END[tier]);
    if step == last_step {
        return end;
    }
    let climb = (end - start) as f64 * step as f64 / (last_step - 1) as f64;
    start + climb.round() as usize
}
```

And two tests in the `tests` module, above `slack_is_exact_for_small_boards_and_grows_gently`:

```rust
    #[test]
    fn the_ramp_climbs_through_each_tier() {
        assert_eq!(tap_count_for_board(1), 3);
        assert_eq!(tap_count_for_board(8), 4);
        assert_eq!(tap_count_for_board(15), 5);
        assert_eq!(tap_count_for_board(16), 4);
        assert_eq!(tap_count_for_board(30), 7);
        assert_eq!(tap_count_for_board(1000), 14);
    }

    #[test]
    fn board_one_is_as_small_as_a_board_can_be() {
        let generated = Puzzle::generate(1, 0);
        assert_eq!(generated, Puzzle::generate_with_tap_count(1, 3, 0));
    }
```

- `TIER_START` and `TIER_END` say how many taps build the first and the last board of each of the first ten tiers. The first tier climbs from 3 to 5, the second from 4 to 7.
- `generate` asks the ramp how many taps board `number` needs, and builds it with chapter 3's `generate_with_tap_count`.
- `tap_count_for_board` finds the tier's index, and `min` keeps it inside the two arrays: every tier after the tenth climbs like the tenth. `step` is the board's place in its tier, from 0 to 14. `%` gives the remainder of the division, as it gives a cell's column in chapter 2.
- `let (start, end) = (...)` takes a tuple apart into two variables at once.
- The last board of a tier needs `end` taps. The other fourteen climb in a straight line from `start` towards `end`. Integer division would throw the fractions away, so the sum is done with `f64`, Rust's type for numbers with a fractional part, such as 1.5. Each number is cast to it with `as`, as in chapter 3. `round()` goes to the nearest whole number, and `as usize` turns it back into a count.
- `board_one_is_as_small_as_a_board_can_be` checks that board 1 is the same board as before, built from three taps. Every picture of board 1 in this series still holds.

Open `core/src/lib.rs` again, and share the ramp:

```rust
pub use puzzle::{MINIMUM_TAP_COUNT, Puzzle, slack_for_minimum, tap_count_for_board};
```

The game uses the ramp straight away. In `game/src/game.rs`, the `use` line for `plus_out_core` no longer needs `MINIMUM_TAP_COUNT`:

```rust
use plus_out_core::{Hint, Puzzle, Session, Status};
```

And `board` asks for a board by its number:

```rust
/// Board `number` from seed 0, as hard as the difficulty ramp makes it.
fn board(number: u32) -> Puzzle {
    Puzzle::generate(number, 0)
}
```

Run the puzzle's tests:

```bash
cargo test puzzle
```

```text
...
running 5 tests
test puzzle::tests::the_ramp_climbs_through_each_tier ... ok
test puzzle::tests::slack_is_exact_for_small_boards_and_grows_gently ... ok
test puzzle::tests::board_one_is_as_small_as_a_board_can_be ... ok
test puzzle::tests::the_same_seed_builds_the_same_puzzle ... ok
test puzzle::tests::every_puzzle_can_be_cleared_within_its_allowance ... ok

test result: ok. 5 passed; 0 failed; 0 ignored; 0 measured; 33 filtered out; finished in 0.01s
```

> ![Pip, surprised](images/pip-surprised.svg)
>
> **Pip:** Board 150, the last of the tenth tier, takes fifteen taps to build! By then you'll be glad of every hint.

## The progress book

The game should remember which boards you've cleared, and how well. A board earns its stars on each attempt, and it keeps every star it ever earned: one attempt without an undo and another in the fewest taps add up to all three stars. Chapter 4's `Stars` needs a way to put two sets of stars together.

Open `core/src/session.rs`, and add this method to `impl Stars`, below `count`:

```rust
    /// Every star that either `self` or `other` holds.
    pub fn union(self, other: Stars) -> Stars {
        Stars {
            no_undo: self.no_undo || other.no_undo,
            par: self.par || other.par,
        }
    }
```

`union` gives back every star that either value holds. `||` is true when either side is.

Now the book itself. Make a new file, `core/src/progress.rs`:

```rust
use std::collections::BTreeMap;

use crate::session::{Session, Stars};
use crate::tier::{BOARDS_PER_TIER, Tier};

/// Stars from the tier before that open a tier: two per board on average,
/// or two thirds of all the stars that tier holds.
pub const STARS_TO_UNLOCK: usize = BOARDS_PER_TIER as usize * 2;

/// Every cleared board, with the best stars it ever earned.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct ProgressBook {
    /// The best stars of each cleared board, by board number.
    best: BTreeMap<u32, Stars>,
}

impl ProgressBook {
    /// Writes a won session into the book. A board keeps every star it ever
    /// earned, so a worse attempt takes nothing away. A session that isn't
    /// won changes nothing.
    pub fn record(&mut self, session: &Session) {
        let Some(earned) = session.stars() else {
            return;
        };
        let number = session.puzzle().number;
        let best = match self.best.get(&number) {
            Some(old) => old.union(earned),
            None => earned,
        };
        self.best.insert(number, best);
    }

    /// The best stars of board `number`, or `None` if it was never cleared.
    pub fn best_for(&self, number: u32) -> Option<Stars> {
        self.best.get(&number).copied()
    }

    /// The first board that isn't cleared yet: the one after the highest
    /// cleared board.
    pub fn frontier(&self) -> u32 {
        match self.best.last_key_value() {
            Some((number, _)) => number + 1,
            None => 1,
        }
    }

    /// The best stars of all the boards in `tier`, added up.
    pub fn stars_in(&self, tier: Tier) -> usize {
        let mut total = 0;
        for (_, stars) in self.best.range(tier.boards()) {
            total += stars.count();
        }
        total
    }

    /// The first tier is always open. Every other tier opens once the tier
    /// before it holds `STARS_TO_UNLOCK` stars.
    pub fn is_unlocked(&self, tier: Tier) -> bool {
        tier.index == 0 || self.stars_in(previous(tier)) >= STARS_TO_UNLOCK
    }

    /// How many more stars the tier before `tier` needs, to open it.
    pub fn stars_needed_to_unlock(&self, tier: Tier) -> usize {
        if self.is_unlocked(tier) {
            0
        } else {
            STARS_TO_UNLOCK - self.stars_in(previous(tier))
        }
    }

    /// The tier of the frontier board, while that tier is still locked.
    pub fn locked_frontier_tier(&self) -> Option<Tier> {
        let tier = Tier::for_board(self.frontier());
        if self.is_unlocked(tier) {
            None
        } else {
            Some(tier)
        }
    }
}

/// The tier before `tier`. Never called for the first tier.
fn previous(tier: Tier) -> Tier {
    Tier {
        index: tier.index - 1,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::puzzle::Puzzle;

    /// Board `number`, cleared with its solution. A hint costs the par star,
    /// and an undo the no-undo star.
    fn won(number: u32, hint: bool, undo: bool) -> Session {
        let puzzle = Puzzle::generate(number, 0);
        let mut session = Session::new(puzzle.clone());
        if hint {
            session.request_hint();
        }
        if undo {
            session.tap(puzzle.solution[0]);
            session.undo();
        }
        for &index in &puzzle.solution {
            session.tap(index);
        }
        session
    }

    #[test]
    fn stars_from_two_attempts_add_up() {
        let mut book = ProgressBook::default();
        book.record(&won(1, true, false));
        book.record(&won(1, false, true));
        assert_eq!(book.best_for(1).unwrap().count(), 3);
        assert_eq!(book.best_for(2), None);
    }

    #[test]
    fn the_frontier_is_after_the_highest_cleared_board() {
        let mut book = ProgressBook::default();
        assert_eq!(book.frontier(), 1);
        book.record(&won(1, false, false));
        book.record(&won(2, false, false));
        book.record(&Session::new(Puzzle::generate(3, 0)));
        assert_eq!(book.frontier(), 3);
    }

    #[test]
    fn the_second_tier_opens_with_thirty_stars() {
        let deep = Tier { index: 1 };
        let mut book = ProgressBook::default();
        for number in 1..=15 {
            book.record(&won(number, true, true));
        }
        assert_eq!(book.locked_frontier_tier(), Some(deep));
        assert_eq!(book.stars_needed_to_unlock(deep), 15);
        for number in 1..=15 {
            book.record(&won(number, true, false));
        }
        assert!(book.is_unlocked(deep));
        assert_eq!(book.locked_frontier_tier(), None);
    }
}
```

- `STARS_TO_UNLOCK` is 30: two stars a board on average, or two thirds of the 45 stars a tier holds. `as usize` turns the `u32` into a count.
- `ProgressBook` holds a **map**: a collection of values, each found by its own key. The key here is a board's number, and the value is that board's best stars. Rust's `BTreeMap` keeps its keys in order, from the smallest to the largest, and the book needs that order twice.
- `#[derive(Default)]` gives the book a `default()` that starts it empty.
- `record` does nothing unless the session is won. Otherwise `get` looks up the board's old stars. It gives back an `Option`, `None` for a board that was never cleared. `insert` puts the new best in, in place of the old one.
- `best_for` gives back a board's stars. `get` lends a reference into the map, and `copied()` turns `Option<&Stars>` into `Option<Stars>`, which works because `Stars` is `Copy`.
- `frontier` is the first board not cleared yet. `last_key_value` gives back the entry with the largest key, so the frontier is one more than the highest cleared board. An empty book has no last entry, and its frontier is board 1.
- `stars_in` adds up the stars of one tier. `range(tier.boards())` visits only the entries whose keys lie in the tier's range, in order. Each entry is a tuple of a key and a value, and `_` leaves the key out. This is the second place the order matters.
- `is_unlocked` lets the first tier through, and asks the tier before for the others. `||` looks at its right side only when the left side is false. That's called **short-circuit evaluation**, and it's what keeps this line safe: for the first tier, `previous(tier)` would work out `0 - 1`, but it never runs.
- `stars_needed_to_unlock` says how many stars are still missing, and `locked_frontier_tier` says which tier the next board is in, while that tier is still locked.
- The tests make won sessions with `won`, which can ask for a hint first, to lose the par star, and take back a tap, to lose the no-undo star. `stars_from_two_attempts_add_up` is the reason for `union`: neither attempt earns three stars, but together they do.

> ![Pip, thinking](images/pip-thinking.svg)
>
> **Pip:** A map is like the index at the back of a book. Look up a word, and it tells you the page. Here you look up a board's number, and it tells you the stars.

In `core/src/lib.rs`, add the module below `mod board;`:

```rust
mod progress;
```

And the `pub use` line below the one for the board:

```rust
pub use progress::{ProgressBook, STARS_TO_UNLOCK};
```

Run the book's tests:

```bash
cargo test progress
```

```text
...
running 3 tests
test progress::tests::stars_from_two_attempts_add_up ... ok
test progress::tests::the_frontier_is_after_the_highest_cleared_board ... ok
test progress::tests::the_second_tier_opens_with_thirty_stars ... ok

test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 38 filtered out; finished in 0.01s
```

## Wins go in the book

The game keeps the book next to the session, and only `apply` changes either. Two new things come with it: a request to play any board, and an event for the moment a different board comes onto the table.

In `game/src/game.rs`, change the `use` line for `plus_out_core` to this:

```rust
use plus_out_core::{Hint, ProgressBook, Puzzle, Session, Status, Tier};
```

Replace the `NextBoard` variant of `Action`, with its comment, by these lines:

```rust
    /// After a win, put the first board that isn't cleared yet on the table.
    NextBoard,
    /// Put this board on the table: a cleared one, or the next to clear.
    Play(u32),
```

And add an event below the `Action` enum:

```rust
/// A different board came onto the table.
#[derive(Event, Clone, Copy)]
pub struct Dealt {
    /// `Some` when the player went from the last board of one tier straight
    /// on to the first board of the next.
    pub new_tier: Option<Tier>,
}
```

- `NextBoard` now means the first board that isn't cleared yet, the frontier. After you play a cleared board again, NEXT BOARD takes you back there.
- `Play(u32)` asks for any board by its number. The game allows the boards in the book, and the frontier.
- `Dealt` is an event, like `Action`, for the moment a new board comes onto the table. Its `new_tier` says whether the player has just walked into a new tier. Nothing listens to it yet. Later in this chapter, it closes the boards screen and brings up the banner.

Add the book to `Game`, below the `hint` field:

```rust
    /// Every cleared board and its best stars.
    book: ProgressBook,
```

Start it empty in `default`, below `hint: None,`:

```rust
            book: ProgressBook::default(),
```

Let other modules read it, below the `hint` method:

```rust
    pub fn book(&self) -> &ProgressBook {
        &self.book
    }
```

In `allows`, add this line below `let status`:

```rust
        // Whether the tier of the first board that isn't cleared yet is open.
        let frontier_open = self.book.locked_frontier_tier().is_none();
```

And replace the arm for `Action::NextBoard` with these two arms:

```rust
            Action::NextBoard => status == Status::Won && frontier_open,
            Action::Play(number) => {
                let cleared = self.book.best_for(number).is_some();
                let next = number == self.book.frontier() && frontier_open;
                number != self.session.puzzle().number && (cleared || next)
            }
```

- `frontier_open` asks the book whether the frontier's tier is open. It's worked out once, before the `match`, because two arms need it.
- The next board waits for a win, and now for an open tier as well.
- `Play` allows a board in the book, or the frontier while its tier is open, but never the board that's on the table already.

In `change`, write each win into the book:

```rust
            Action::Tap(index) => {
                self.session.tap(index);
                // Only a win goes in the book, so every other tap changes nothing.
                self.book.record(&self.session);
            }
```

And replace the `NextBoard` arm with these two:

```rust
            Action::NextBoard => self.session = Session::new(board(self.book.frontier())),
            Action::Play(number) => self.session = Session::new(board(number)),
```

- `record` does nothing until the tap wins the board, so it can run after every tap. This is the only line that writes into the book.
- Both arms build the board with `board`. The same number and seed always build the same puzzle, so a cleared board comes back exactly as it was the first time.

Last, replace `apply` with this:

```rust
/// Carries out a request, if the game allows it. The only code that changes
/// the game. Triggers `Dealt` when that puts a different board on the table.
fn apply(action: On<Action>, mut game: ResMut<Game>, mut commands: Commands) {
    // `allows` only reads, so asking doesn't mark `Game` as changed. A
    // refused request changes nothing, and nothing gets painted again.
    if !game.allows(*action) {
        return;
    }
    let before = game.session().puzzle().number;
    game.change(*action);
    let after = game.session().puzzle().number;
    if after != before {
        let tier = Tier::for_board(after);
        let walked_in = after == before + 1 && tier != Tier::for_board(before);
        commands.trigger(Dealt {
            new_tier: walked_in.then_some(tier),
        });
    }
}
```

- `apply` notes the board's number before and after the change. If the number changed, a different board came onto the table, and `apply` triggers `Dealt`.
- `walked_in` is true when the new board comes right after the old one and lies in a different tier: the player has gone on from the last board of a tier into the first of the next.
- `then_some(tier)` gives `Some(tier)` when the `bool` is true, and `None` when it's false.

Run `cargo build`:

```text
warning: variant `Play` is never constructed
...
warning: field `new_tier` is never read
...
warning: method `book` is never used
...
warning: `plus_out` (bin "plus_out") generated 3 warnings
```

Nothing plays a board yet, reads the book or listens to `Dealt`. The next sections will, so leave the warnings for now.

The tests can check the book already. In the `testing` module at the end of `game.rs`, replace `after` with these three functions:

```rust
    /// A world with a new game in it, and `apply` to change it.
    fn table() -> World {
        let mut world = World::new();
        world.init_resource::<Game>();
        world.add_observer(apply);
        world
    }

    /// The game after `actions`, each sent to `apply` as a click would.
    pub fn after(actions: &[Action]) -> Game {
        let mut world = table();
        for &action in actions {
            world.trigger(action);
        }
        world.remove_resource::<Game>().unwrap()
    }

    /// The game after clearing boards 1 to `last` with their solutions, one
    /// after another. Each board earns `stars`, from 1 to 3: a hint costs
    /// the par star, and an undo the no-undo star.
    pub fn cleared_up_to(last: u32, stars: usize) -> Game {
        let mut world = table();
        for number in 1..=last {
            if number > 1 {
                world.trigger(Action::NextBoard);
            }
            let solution = world.resource::<Game>().session().puzzle().solution.clone();
            if stars < 3 {
                world.trigger(Action::Hint);
            }
            if stars < 2 {
                world.trigger(Action::Tap(solution[0]));
                world.trigger(Action::Undo);
            }
            for index in solution {
                world.trigger(Action::Tap(index));
            }
        }
        world.remove_resource::<Game>().unwrap()
    }
```

In the `tests` module, bring in the new helper:

```rust
    use super::testing::{after, cleared_up_to};
```

And add these tests at the end of it:

```rust
    #[test]
    fn a_win_goes_in_the_book() {
        let game = cleared_up_to(2, 3);
        assert_eq!(game.book().frontier(), 3);
        assert_eq!(game.book().best_for(2).unwrap().count(), 3);
    }

    #[test]
    fn play_offers_cleared_boards_and_the_next_one() {
        let game = cleared_up_to(2, 3);
        assert!(game.allows(Action::Play(1)));
        assert!(!game.allows(Action::Play(2)));
        assert!(game.allows(Action::Play(3)));
        assert!(!game.allows(Action::Play(4)));
    }

    #[test]
    fn too_few_stars_keep_the_next_tier_locked() {
        let game = cleared_up_to(15, 1);
        assert!(!game.allows(Action::NextBoard));
        assert!(!game.allows(Action::Play(16)));
        let game = cleared_up_to(15, 2);
        assert!(game.allows(Action::NextBoard));
    }
```

- `table` is the start of `after` from chapter 9, moved into a function of its own, because `cleared_up_to` starts the same way. It has no `pub`, so only the code in `testing` can use it.
- `cleared_up_to` clears boards one after another, the way a player would, with NEXT BOARD between them. Each `Puzzle` holds its own solution, so the helper reads it from the board on the table. To earn fewer stars, it asks for a hint, or taps the first tile of the solution and takes that tap back.
- Two stars on each of the fifteen boards are exactly the thirty that open the second tier, and one star on each is not enough. `too_few_stars_keep_the_next_tier_locked` checks both.

Run the game's tests:

```bash
cargo test -p plus_out
```

```text
running 13 tests
...
test game::tests::play_offers_cleared_boards_and_the_next_one ... ok
...
test game::tests::a_win_goes_in_the_book ... ok
...
test game::tests::too_few_stars_keep_the_next_tier_locked ... ok

test result: ok. 13 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
```

## A second screen

The boards screen covers the whole window, and the board waits underneath until it closes. Which screen is in front is a **state**: a value Bevy keeps as a resource, and changes only between two frames. A system can be set to run in one state only, and entities can be spawned when a state begins and despawned when it ends.

Make a new file, `game/src/screens.rs`:

```rust
//! Which screen is in front, and every way to change it. `NextState` is
//! written here and nowhere else.

use bevy::prelude::*;

use crate::buttons::Activate;
use crate::game::Dealt;

/// The two screens of the game.
#[derive(States, Debug, Clone, Copy, Default, PartialEq, Eq, Hash)]
pub enum Screen {
    /// The board. Its entities are spawned once, and live for the whole run.
    #[default]
    Playing,
    /// The boards screen, drawn over the board.
    Boards,
}

/// Put this on a button to make it change the screen.
#[derive(Component, Clone, Copy)]
pub struct GoTo(pub Screen);

pub fn plugin(app: &mut App) {
    app.init_state::<Screen>()
        .add_observer(go_to)
        .add_observer(play_after_deal)
        .add_systems(Update, press_key);
}

fn go_to(click: On<Activate>, buttons: Query<&GoTo>, mut next: ResMut<NextState<Screen>>) {
    let Ok(go_to) = buttons.get(click.event_target()) else {
        return;
    };
    next.set_if_different(go_to.0);
}

/// A board chosen on the boards screen closes it.
fn play_after_deal(_dealt: On<Dealt>, mut next: ResMut<NextState<Screen>>) {
    next.set_if_different(Screen::Playing);
}

/// B goes back and forth between the two screens. Escape closes the boards
/// screen.
fn press_key(
    keys: Res<ButtonInput<KeyCode>>,
    screen: Res<State<Screen>>,
    mut next: ResMut<NextState<Screen>>,
) {
    match screen.get() {
        Screen::Playing => {
            if keys.just_pressed(KeyCode::KeyB) {
                next.set_if_different(Screen::Boards);
            }
        }
        Screen::Boards => {
            if keys.any_just_pressed([KeyCode::KeyB, KeyCode::Escape]) {
                next.set_if_different(Screen::Playing);
            }
        }
    }
}
```

- `Screen` is an enum with one variant for each screen. `#[derive(States)]` makes it a state, and `#[default]` marks the screen the game starts on. A state needs the other derives too, so Bevy can copy, compare and print it.
- `init_state` adds two resources: `State<Screen>`, the screen in front now, and `NextState<Screen>`, where to go next. A system never changes `State` itself. It writes `NextState`, and before the next frame's `Update`, Bevy changes the state.
- `GoTo` is a component for buttons. A button with `GoTo(Screen::Boards)` opens the boards screen, and one with `GoTo(Screen::Playing)` closes it. `go_to` observes `Activate`, like `click_control` in chapter 9, and writes the button's screen into `NextState`.
- `set_if_different` asks for a change only when the screen is a different one. A question near the end of this chapter shows why that matters.
- `play_after_deal` observes `Dealt`. A board chosen on the boards screen comes onto the table, so the screen closes. The name `_dealt` starts with `_`, because the observer only needs to know that a board was dealt.
- `press_key` reads `State<Screen>` and asks which screen is in front with `get()`. B opens the boards screen from the board, and B or Escape closes it again.

Open `main.rs`. Add the module below `mod page;`:

```rust
mod screens;
```

And its plugin on a new line, below the one for the buttons and the controls:

```rust
        .add_plugins(screens::plugin)
```

The keys from chapter 9 should work only on the board. A hint for a board you can't see would be no use. In `keys.rs`, give `press_key` a run condition:

```rust
    app.add_systems(Update, press_key.run_if(in_state(Screen::Playing)));
```

And bring in the `Screen`, below the `use` line for the game:

```rust
use crate::screens::Screen;
```

`in_state(Screen::Playing)` is a run condition, like `resource_changed` in chapter 8. It lets the system run only while the board is the screen in front. Run `cargo build`. It gives the same three warnings as before, because nothing opens the boards screen yet.

## The boards screen

The way in is a BOARDS button at the top left of the page. The page needs a row above the panel for it. In `page.rs`, add a row at the start of `Area`:

```rust
pub enum Area {
    TopBar,
    Stats,
```

And a slot for one button, above `plugin`:

```rust
/// A slot one third of the page wide, at one `side` of its row. A button in
/// it is as wide as each of the three buttons under the board.
pub fn third(area: Area, side: JustifySelf) -> Node {
    Node {
        display: Display::Grid,
        grid_template_columns: RepeatedGridTrack::px(1, THIRD),
        justify_self: side,
        ..self::area(area)
    }
}
```

- The new row is first in the enum, so it's first on the page, and every other row moves down one. `area()` counts the rows from the enum, so nothing else changes.
- `third` makes a slot one third of the page wide, at one side of its row. A button in it is exactly as wide as UNDO under the board. `..self::area(area)` fills in the rest of the node from `area()`. `self::` says that `area` here means the function in this module, not the parameter with the same name.

Then make a new file, `game/src/boards.rs`:

```rust
//! The boards screen: the fifteen boards of one tier, and buttons to turn
//! to the other tiers. Everything it shows comes from `Game`.

use bevy::prelude::*;
use plus_out_core::{BOARDS_PER_TIER, Tier};

use crate::buttons::{self, Activate, Disabled, Look};
use crate::game::{Action, Game};
use crate::page::{self, Area, Page};
use crate::screens::{GoTo, Screen};
use crate::theme::{self, Fonts};

/// One board on the sheet.
#[derive(Component)]
struct BoardCell {
    number: u32,
}

/// The tier the sheet shows. Set to the tier of the board on the table
/// each time the screen opens.
#[derive(Resource, Default)]
struct Shown {
    tier: u32,
}

/// A button that turns the sheet to the tier before (-1) or after (+1).
#[derive(Component)]
struct Turn(i32);

/// The node that holds the fifteen cells.
#[derive(Component)]
struct Cells;

/// The line above the cells that names the tier.
#[derive(Component)]
struct Heading;

/// How a cell looks, and what a click on it does.
#[derive(Clone, Copy, Debug, PartialEq)]
enum CellState {
    /// On the table right now. A click only closes the screen.
    Current,
    Cleared,
    /// The next board to clear.
    Open,
    /// Not open yet.
    Closed,
}

fn cell_state(number: u32, game: &Game) -> CellState {
    if number == game.session().puzzle().number {
        CellState::Current
    } else if !game.allows(Action::Play(number)) {
        CellState::Closed
    } else if game.book().best_for(number).is_some() {
        CellState::Cleared
    } else {
        CellState::Open
    }
}

/// "TIDE · STARS 12 / 45", or what it takes to open a locked tier.
fn heading(tier: Tier, game: &Game) -> String {
    let book = game.book();
    if !book.is_unlocked(tier) {
        let needed = book.stars_needed_to_unlock(tier);
        return format!("{} · OPENS WITH {needed} MORE STARS", tier.name());
    }
    let most = BOARDS_PER_TIER * 3;
    format!("{} · STARS {} / {most}", tier.name(), book.stars_in(tier))
}

pub fn plugin(app: &mut App) {
    app.init_resource::<Shown>()
        .add_systems(Startup, spawn_open_button)
        .add_systems(OnEnter(Screen::Boards), open)
        .add_systems(Update, fill.run_if(in_state(Screen::Boards)))
        .add_observer(click_cell)
        .add_observer(click_turn);
}

/// The way in: a button at the left of the top bar.
fn spawn_open_button(mut commands: Commands, page: Single<Entity, With<Page>>, fonts: Res<Fonts>) {
    commands.spawn((
        page::third(Area::TopBar, JustifySelf::Start),
        ChildOf(*page),
        children![(
            GoTo(Screen::Boards),
            buttons::pill("BOARDS", Look::Quiet, &fonts)
        )],
    ));
}

/// Spawns the sheet, with no cells yet. `fill` writes the heading and
/// spawns the cells.
fn open(mut commands: Commands, game: Res<Game>, mut shown: ResMut<Shown>, fonts: Res<Fonts>) {
    shown.tier = Tier::for_board(game.session().puzzle().number).index;
    commands.spawn((
        DespawnOnExit(Screen::Boards),
        Node {
            position_type: PositionType::Absolute,
            width: percent(100),
            height: percent(100),
            justify_content: JustifyContent::Center,
            align_items: AlignItems::Center,
            ..default()
        },
        BackgroundColor(theme::NAVY),
        GlobalZIndex(10),
        children![(
            Node {
                width: px(page::WIDTH),
                flex_direction: FlexDirection::Column,
                row_gap: px(24),
                ..default()
            },
            children![
                (
                    Node {
                        justify_content: JustifyContent::SpaceBetween,
                        align_items: AlignItems::Center,
                        ..default()
                    },
                    children![
                        (Turn(-1), buttons::pill("<", Look::Quiet, &fonts)),
                        (
                            Heading,
                            theme::label("", theme::SMALL, theme::CREAM, &fonts)
                        ),
                        (Turn(1), buttons::pill(">", Look::Quiet, &fonts)),
                    ],
                ),
                (
                    Cells,
                    Node {
                        display: Display::Grid,
                        grid_template_columns: RepeatedGridTrack::fr(5, 1.0),
                        row_gap: px(page::BUTTON_GAP),
                        column_gap: px(page::BUTTON_GAP),
                        ..default()
                    },
                ),
                (
                    GoTo(Screen::Playing),
                    buttons::pill("CLOSE", Look::Quiet, &fonts)
                ),
            ],
        )],
    ));
}

/// Writes the heading and spawns the cells of the shown tier anew, when the
/// game or the shown tier changed.
fn fill(
    game: Res<Game>,
    shown: Res<Shown>,
    cells: Single<Entity, With<Cells>>,
    mut heading_text: Single<&mut Text, With<Heading>>,
    fonts: Res<Fonts>,
    mut commands: Commands,
) {
    if !game.is_changed() && !shown.is_changed() {
        return;
    }
    let tier = Tier { index: shown.tier };
    heading_text.0 = heading(tier, &game);

    commands.entity(*cells).despawn_related::<Children>();
    for number in tier.boards() {
        let state = cell_state(number, &game);
        let look = match state {
            CellState::Current | CellState::Open => Look::Primary,
            CellState::Cleared | CellState::Closed => Look::Quiet,
        };
        let mut cell = commands.spawn((
            BoardCell { number },
            buttons::pill(&number.to_string(), look, &fonts),
            ChildOf(*cells),
        ));
        match state {
            CellState::Current => {
                cell.insert(GoTo(Screen::Playing));
            }
            CellState::Closed => {
                cell.insert(Disabled);
            }
            CellState::Cleared | CellState::Open => {}
        }
    }
}

/// The game refuses to play the board that's already on the table. That
/// cell has a `GoTo`, which closes the screen instead.
fn click_cell(click: On<Activate>, cells: Query<&BoardCell>, mut commands: Commands) {
    let Ok(cell) = cells.get(click.event_target()) else {
        return;
    };
    commands.trigger(Action::Play(cell.number));
}

/// Turns the sheet, from the first tier up to the one with the next board
/// to clear.
fn click_turn(click: On<Activate>, turns: Query<&Turn>, game: Res<Game>, mut shown: ResMut<Shown>) {
    let Ok(turn) = turns.get(click.event_target()) else {
        return;
    };
    let last = Tier::for_board(game.book().frontier()).index;
    shown.tier = shown.tier.saturating_add_signed(turn.0).min(last);
}
```

- `BoardCell` marks the button for one board, and remembers which board it is.
- `Shown` is a resource that remembers which tier the screen shows. It isn't part of the game's rules, so it lives here, not in `Game`.
- `Turn` marks the two buttons that turn to another tier, `Cells` the node that holds the cells, and `Heading` the line at the top.
- `cell_state` decides how a cell looks, from `Game` alone. A cell can be played exactly when `allows` says `Play` would work, so the screen can never offer a board the game would refuse.
- `heading` names the tier and adds up its stars, or says how many stars the tier before still needs. `{needed}` puts the variable `needed` straight into the text.
- `OnEnter(Screen::Boards)` is a schedule that runs once, each time the boards screen comes in front. `open` runs there.
- `open` sets `Shown` to the tier of the board on the table, and spawns the sheet: a node as big as the window, with a navy background, so the board underneath is hidden. `GlobalZIndex(10)` draws it over every node without one, whatever their place in the tree.
- `DespawnOnExit(Screen::Boards)` is a component that tells Bevy to despawn the entity, with all its children, when the boards screen leaves the front. Nothing has to clean up after the sheet.
- The sheet is as wide as the page, so its buttons line up with the buttons of the board. The cells go in a grid with five equal columns: `RepeatedGridTrack::fr(5, 1.0)` makes five tracks of one share each.
- `fill` runs every frame while the boards screen is in front, but does its work only when the game or the shown tier changed. `is_changed` asks a resource whether it changed since this system last ran, the question behind `resource_changed`. It despawns the old cells with `despawn_related::<Children>()`, and spawns fifteen new ones.
- The board on the table and the frontier are lime. A click on the current board only closes the screen, so its cell gets a `GoTo`. The cells nobody can play get `Disabled`, from chapter 9.
- `click_cell` asks the game to play the cell's board. When the game allows it, `apply` triggers `Dealt`, and `play_after_deal` closes the screen.
- `click_turn` turns the sheet by one tier. `saturating_add_signed` adds a signed number to an unsigned one, with saturating arithmetic again: below the first tier it stays at 0. `min(last)` stops at the tier of the frontier, the last one with a board you can play.

Open `main.rs`. Add the module below `mod board;`:

```rust
mod boards;
```

And give the screens' line a second plugin:

```rust
        .add_plugins((screens::plugin, boards::plugin))
```

Run `cargo build`. One warning is left, for the banner:

```text
warning: field `new_tier` is never read
  --> game/src/game.rs:29:9
...
warning: `plus_out` (bin "plus_out") generated 1 warning
```

Now `cargo run`:

![Board 1 at the start, with a new BOARDS button at the top left, above the panel. The panel shows BOARD 1, PAR 3 and TAPS LEFT 3, with three lime pips. Eight tiles in the two right columns show numbers: five 3s and three 2s. Under the board are UNDO, HINT and RESTART.](images/10-top-bar.png)

Clear board 1 with the three taps from chapter 7, and press N. Board 2 is the same board as in chapter 9. Clear it with hints: press H, tap the tile with the ring, and do the same for the next tap. Press N. Board 3 is cleared by the fourth tile of the top row, and the second and the fourth tile of the row below. Clear it, press N, and on board 4, click BOARDS. You get the picture at the start of this chapter. The hints cost board 2 its par star, so the tier holds 8 of its 45 stars. Boards 1 to 3 are in the book, board 4 is on the table, and nothing after it is open yet.

Click 2. The screen closes, and board 2 is back on the table for a better try. Press B, and the boards screen opens again with two lime cells: 2, the board on the table, and 4, the frontier. Press Escape to close it.

Two tests check what the cells and the heading show. Add this at the end of `boards.rs`:

```rust
#[cfg(test)]
mod tests {
    use super::*;
    use crate::game::testing::cleared_up_to;

    #[test]
    fn after_clearing_board_one() {
        let game = cleared_up_to(1, 3);
        assert_eq!(cell_state(1, &game), CellState::Current);
        assert_eq!(cell_state(2, &game), CellState::Open);
        assert_eq!(cell_state(3, &game), CellState::Closed);
        assert_eq!(heading(Tier { index: 0 }, &game), "TIDE · STARS 3 / 45");
    }

    #[test]
    fn a_locked_tier_says_what_opens_it() {
        let game = cleared_up_to(15, 1);
        assert_eq!(cell_state(14, &game), CellState::Cleared);
        assert_eq!(cell_state(16, &game), CellState::Closed);
        assert_eq!(
            heading(Tier { index: 1 }, &game),
            "DEEP · OPENS WITH 15 MORE STARS"
        );
    }
}
```

Run them:

```bash
cargo test boards::
```

```text
running 2 tests
test boards::tests::after_clearing_board_one ... ok
test boards::tests::a_locked_tier_says_what_opens_it ... ok

test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 13 filtered out; finished in 0.00s

running 0 tests

test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 41 filtered out; finished in 0.00s
```

The two colons after `boards` match only the tests in the `boards` module. Without them, `cargo test` would also run every test with "boards" anywhere in its name.

### What does init_state do?

> ![Pip, oops](images/pip-oops.svg)
>
> **Pip:** I once wrote a whole screen and forgot to tell Bevy about its state. In `screens.rs`, delete `.init_state::<Screen>()`, keep the `app` in front of it, and run the game.

The build is fine, but the window closes right away:

```text
...
Encountered an error in system `<Enable the debug feature to see the name>`: Parameter `<Enable the debug feature to see the name>` failed validation: Resource does not exist
If this is an expected state, wrap the parameter in `Option<T>` and handle `None` when it happens, or wrap the parameter in `If<T>` to skip the system when it happens.
```

The compiler can't know which resources will exist, so this mistake shows up only when the game runs. Without `init_state`, there's no `State<Screen>` and no `NextState<Screen>`. The first system that asks for one, `press_key` in `screens.rs`, finds nothing, and Bevy stops the game.

The message can't name the system or its parameter, because the names are left out of a build without Bevy's `debug` feature, to keep it small. But it says what went wrong: a resource that doesn't exist. Its last line offers two ways out for a resource that may really be missing: an `Option<T>` parameter, or an `If<T>` that skips the system. Here the resource should exist, so put `.init_state::<Screen>()` back.

## A banner for a new tier

A new tier deserves a moment. The banner says which tier you've reached, covers the window for a few seconds, and goes away by itself, or sooner with a click.

The whole banner can be clicked. In `buttons.rs`, add this function above `colours`:

```rust
/// A button that draws nothing at all. Whatever it's put on can be clicked.
pub fn plain() -> impl Bundle {
    (Button, Hovered::default())
}
```

`plain` is a button with no look at all: no `Look`, so `paint_pills` never paints it, and no word on it.

Then make a new file, `game/src/banner.rs`:

```rust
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
struct Banner {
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
```

- `Banner` is a component that holds a **timer**: a clock that counts up to a set time. `Timer::from_seconds(SHOWN_FOR, TimerMode::Once)` runs once for 2.6 seconds and then stops. `TimerMode::Repeating` would start over each time.
- `show_banner` observes `Dealt`, and does nothing unless the player walked into a new tier. `let ... else` returns early, as in `click_control`.
- `plain()` makes the banner a button, so a click on it triggers `Activate`, and `click_banner` despawns it.
- `DespawnOnExit(Screen::Playing)` takes the banner away when the boards screen opens.
- `with_alpha(0.8)` gives the navy background some see-through, so the new board shows faintly behind the name. `GlobalZIndex(30)` puts the banner in front of everything else.
- `time_out` moves each timer on. `Time` is a resource that knows how long ago the last frame was, and `delta()` gives that time. `tick` adds it to the timer, and `is_finished` is true once the timer has run its 2.6 seconds.

Open `main.rs`. Add the module above `mod board;`:

```rust
mod banner;
```

And give the screens' line its third plugin:

```rust
        .add_plugins((screens::plugin, boards::plugin, banner::plugin))
```

The build has no warnings left. To see the banner, you'd clear all fifteen boards of the first tier. Make the tiers short for a moment instead. In `tier.rs`, change the constant to 3:

```rust
pub const BOARDS_PER_TIER: u32 = 3;
```

Run `cargo run`, clear boards 1, 2 and 3, and press N. With tiers of three, boards 2 and 3 are the hardest of their tier, and need five taps each. H helps: two stars on each board are exactly the six that open the next tier now.

![The banner over board 4, the first board of the second tier while a tier is three boards long. The board and its panel show faintly through a dark layer. In the middle, small pale letters say TIER 2, and large lime letters below them say DEEP.](images/10-banner.png)

Every number that depends on the length of a tier followed the constant: where the tiers start, the ramp, and the stars that open the next tier.

> ![Pip, proud](images/pip-proud.svg)
>
> **Pip:** A new tier, with its own name and a banner that takes itself away. That's a real milestone!

### Why set_if_different?

> ![Pip, curious](images/pip-curious.svg)
>
> **Pip:** In `play_after_deal`, change `set_if_different` to `set`, run the game, and walk into the second tier again. Where did the banner go?

The banner comes up for a single frame, and goes. `set` always asks for a change, even to the screen that's in front already, and Bevy carries it out: it ends `Playing`, and starts `Playing` again. Ending a state despawns every entity with its `DespawnOnExit`, and the banner has `DespawnOnExit(Screen::Playing)`. NEXT BOARD triggers `Dealt` while the board is in front, so `set` throws away the banner that the same `Dealt` just spawned. `set_if_different` asks for nothing when the screen is the same. Put `set_if_different` back, and the constant in `tier.rs` back to 15.

## Tidy up

Run the two tools again:

```bash
cargo fmt
cargo clippy
```

Neither should find anything to fix. `cargo test` now gives the game's 15 tests first, and the rules' 41 after them:

```text
test result: ok. 15 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
test result: ok. 41 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
```

Commit your work:

```bash
git add .
git commit -m "The boards screen"
```

## Make it yours

Two small challenges to try on your own. Chapter 11 works the same with or without them.

1. **Tiers of ten.** Which tests fail when `BOARDS_PER_TIER` is 10? Guess first, then run `cargo test --no-fail-fast`, which runs every test even after one fails.
2. **Escape for the banner.** Let Escape take the banner away, like a click.

<details>
<summary>Show the answers</summary>

1. Six tests fail, two in the game and four in the rules:

   ```text
   failures:
       boards::tests::a_locked_tier_says_what_opens_it
       boards::tests::after_clearing_board_one

   test result: FAILED. 13 passed; 2 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
   ...
   failures:
       progress::tests::the_second_tier_opens_with_thirty_stars
       puzzle::tests::the_ramp_climbs_through_each_tier
       tier::tests::fifteen_boards_make_a_tier
       tier::tests::names_and_boards

   test result: FAILED. 37 passed; 4 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.02s
   ```

   Not one line of the game's code needs to change. The tier boundaries, the ramp and the stars that open a tier all follow the constant, as the banner showed. What fails is the numbers written into the tests: board 16 as the first board of the second tier, 45 stars in a tier, and 15 more stars still needed. `a_locked_tier_says_what_opens_it`, for example, clears boards with one star each. With tiers of ten, ten stars don't open the second tier, so NEXT BOARD stops working after board 10, and board 14 is never cleared. Put the 15 back.

2. In `banner.rs`, add a system at the end of the file:

   ```rust
   /// Escape takes the banner away, like a click.
   fn skip_banner(
       keys: Res<ButtonInput<KeyCode>>,
       banners: Query<Entity, With<Banner>>,
       mut commands: Commands,
   ) {
       if keys.just_pressed(KeyCode::Escape) {
           for banner in &banners {
               commands.entity(banner).despawn();
           }
       }
   }
   ```

   And run it along with `time_out`:

   ```rust
           .add_systems(Update, (time_out, skip_banner));
   ```

   `(time_out, skip_banner)` adds both systems in one call. To try it, make the tiers three boards long again, walk into the second tier and press Escape. Put the 15 back afterwards.

</details>

## Recap

- A range such as `first..=last` is a value that stands for every number between its ends. `contains` asks whether it holds a number.
- Saturating arithmetic stops at the end of a type instead of running past it, as `saturating_sub` stops at 0.
- The difficulty ramp works out how many taps build each board, from the board's tier and its place in it.
- A map finds each value by its key. A `BTreeMap` keeps its keys in order, so it can give back its last entry or the entries in a range.
- Short-circuit evaluation means `||` looks at its right side only when the left side is false.
- Only `apply` changes `Game`, and the book with it. `Dealt` tells the rest of the game when a different board comes onto the table.
- A state is a value Bevy changes between two frames. `NextState` asks for a change, `OnEnter` runs systems when a state begins, `DespawnOnExit` cleans up when it ends, and `in_state` lets a system run in one state only.
- A timer counts up to a set time, moved on by the time between frames from `Time`.

The finished code for this chapter is in [`steps/10-the-boards-screen`](https://github.com/JohannesCleve/plus-out-bevy/tree/main/tutorial/steps/10-the-boards-screen). If something behaves differently on your machine, compare your files with those.

> ![Pip, wink](images/pip-wink.svg)
>
> **Pip:** Everything in the game happens in a blink: a tapped tile jumps to its new number, and the banner just appears. In the next chapter, things start to move.
