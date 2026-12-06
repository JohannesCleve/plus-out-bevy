---
title: A playing session
chapter: 4
part: Rust and the rules
description: Play one puzzle by the rules, with taps left, undo, hints, a win or a loss, and the stars a clear earns.
endsWith: A rules crate that plays one puzzle by its rules, with undo, hints, a win or a loss and up to three stars, and 32 passing tests
minutes: 45
rust: 1.100.1
bevy: 0.20.1
checked: 2026-12-06
step: steps/04-a-playing-session
---

# 4. A playing session

> ![Pip, happy](images/pip-happy.svg)
>
> **Pip:** You can make puzzles now, as many as you like. Today you get to play one. Taps run out, mistakes can be taken back, and a good clear earns stars.

Each board in Plus Out is played in attempts. In an attempt, the player taps until the board is clear or the taps run out. Along the way they can take a tap back, ask for a hint or start again. In this chapter you write the code that keeps those rules, in a type called `Session`. It's the last piece of the rules crate before Bevy draws anything.

**You will end with** a rules crate that plays one puzzle by its rules, with taps left, undo, hints, a win or a loss and up to three stars, and 32 passing tests.

## Playing, won or failed

An attempt is always in one of three states:

![Three boxes in a row: Failed, Playing and Won. Every attempt starts in Playing, where the player can tap, undo and ask for a hint. When the board is clear, Playing becomes Won, which earns 1 to 3 stars. When the last tap leaves the board unclear, Playing becomes Failed. Undo takes Failed back to Playing. Restart takes any attempt back to Playing, with every tap.](images/04-status.svg)

While it's being played, every tap uses up one of the taps left. If a tap clears the board, the attempt is won. If the last tap leaves the board unclear, the attempt has failed. A failed attempt isn't over for good, though. Undo gives back the last tap, and restart begins again from the start.

Three states, and always exactly one of them. Rust has a type for that. Create a file called `core/src/session.rs`:

```rust
use crate::board::{Board, CELL_COUNT};
use crate::puzzle::Puzzle;

/// Where an attempt at a puzzle stands.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Status {
    Playing,
    Won,
    Failed,
}

/// One attempt at a puzzle: the puzzle, the taps made so far, and the board
/// they lead to.
#[derive(Clone, Debug, PartialEq)]
pub struct Session {
    puzzle: Puzzle,
    history: Vec<usize>,
    board: Board,
}
```

`Status` is an **enum**, short for enumeration. Its value is always one item from a fixed list, here `Playing`, `Won` or `Failed`. Each item in the list is called a **variant**, and you name one through its enum, as in `Status::Won`. A `Status` can't be anything else, and it can't be two of them at once. It derives the same four traits as `Board`, so it copies freely and two statuses can be compared with `==` and `!=`.

`Session` is the attempt itself. It holds the puzzle, the taps made so far in `history`, in the order they were made, and the board those taps lead to. Unlike `Puzzle`'s fields, these have no `pub`. That's on purpose. The board must always be the puzzle's start board with every tap in `history` played on it. A promise like that, which has to stay true whatever happens, is called an **invariant**. If other code could change the board directly, or push a tap onto `history` without playing it, the promise would break. With private fields, only the session's own methods can change them, so only those few methods have to keep the promise.

Add the first methods below the struct:

```rust
impl Session {
    pub fn new(puzzle: Puzzle) -> Session {
        let board = puzzle.start;
        Session {
            puzzle,
            history: Vec::new(),
            board,
        }
    }

    pub fn puzzle(&self) -> &Puzzle {
        &self.puzzle
    }

    pub fn board(&self) -> &Board {
        &self.board
    }
}
```

- `new` takes the puzzle as `puzzle: Puzzle`, without a `&`. So the puzzle isn't borrowed. It moves into the session, like the board that moved in chapter 2. From then on the session owns the puzzle, and the code that called `new` can't use it any more. Every value in Rust has exactly one owner at a time, and when the owner goes away, the value goes with it. This rule is called **ownership**. It's how Rust knows exactly when to free a value's memory, without you writing code to do it.
- `let board = puzzle.start;` copies the start board out before the puzzle moves. A `Board` is `Copy`, so nothing moves out of `puzzle`.
- `puzzle,` and `board,` are short for `puzzle: puzzle` and `board: board`. When a variable has the same name as the field it fills, you can write the name once.
- `puzzle` and `board` let other code read those two fields. Each returns a reference, `&Puzzle` or `&Board`, so the caller can look but can't change anything.

Tell the crate about the new module, as in chapter 3. In `core/src/lib.rs`, add `mod session;` between `mod rng;` and `mod solver;`, and this line below `pub use rng::SplitMix64;`:

```rust
pub use session::{Session, Status};
```

Run `cargo build`. It compiles, with one warning:

```text
warning: unused import: `CELL_COUNT`
 --> core/src/session.rs:1:27
  |
1 | use crate::board::{Board, CELL_COUNT};
  |                           ^^^^^^^^^^
```

Nothing uses `CELL_COUNT` yet. The next section does.

## Tap until it's over

Add three more methods inside `impl Session`, below `board`:

```rust
    /// Taps left. `tap` refuses a tap once this reaches 0, so the
    /// subtraction never goes below zero.
    pub fn remaining(&self) -> usize {
        self.puzzle.allowance - self.history.len()
    }

    /// A win is checked first, so clearing the board on the last tap wins.
    pub fn status(&self) -> Status {
        if self.board.is_clear() {
            Status::Won
        } else if self.remaining() == 0 {
            Status::Failed
        } else {
            Status::Playing
        }
    }

    /// Taps a cell. Returns false, and changes nothing, unless the game is
    /// still being played and `index` is a cell on the board.
    pub fn tap(&mut self, index: usize) -> bool {
        if self.status() != Status::Playing || index >= CELL_COUNT {
            return false;
        }
        self.board.tap(index);
        self.history.push(index);
        true
    }
```

- `remaining` is the allowance minus the taps made so far. A `usize` can't go below zero, just like the `u8` cells in chapter 3. Here the subtraction is safe, because `tap` refuses a tap once none are left, so `history` never grows longer than the allowance.
- `status` works out the state from the board and the taps left, every time you ask. Nothing stores it, so it can never disagree with them.
- `tap` returns a `bool`, `true` if the tap counted and `false` if it was refused. `||` means or. A tap is refused once the game is over, and for a cell that isn't on the board. `Board::tap` panics on cell 25, because asking a board for a cell it doesn't have is a bug. The session is where the player's taps come in, so it turns a bad cell into a refusal instead of a crash.

Now the tests. Add a `tests` module at the bottom of `session.rs`:

```rust
#[cfg(test)]
mod tests {
    use super::*;

    fn board_from_untaps(taps: &[usize]) -> Board {
        let mut board = Board::new();
        for &tap in taps {
            board.untap(tap);
        }
        board
    }

    /// Cleared by tapping 0, 12 and 24, with exactly 3 taps allowed.
    fn small_puzzle() -> Puzzle {
        Puzzle {
            number: 1,
            start: board_from_untaps(&[0, 12, 24]),
            solution: vec![0, 12, 24],
            allowance: 3,
        }
    }

    #[test]
    fn clearing_on_the_last_tap_wins() {
        let mut session = Session::new(small_puzzle());
        session.tap(0);
        session.tap(12);
        assert_eq!(session.status(), Status::Playing);
        assert_eq!(session.remaining(), 1);
        assert!(session.tap(24));
        assert_eq!(session.status(), Status::Won);
        assert_eq!(session.remaining(), 0);
    }

    #[test]
    fn running_out_of_taps_fails_and_stops_the_taps() {
        let mut session = Session::new(small_puzzle());
        for cell in [1, 2, 3] {
            session.tap(cell);
        }
        assert_eq!(session.status(), Status::Failed);
        assert!(!session.tap(0));
        assert_eq!(session.history.len(), 3);
    }

    #[test]
    fn a_tap_outside_the_board_is_refused() {
        let mut session = Session::new(small_puzzle());
        assert!(!session.tap(CELL_COUNT));
        assert!(session.history.is_empty());
        assert_eq!(session.remaining(), 3);
    }
}
```

- `board_from_untaps` builds a board backwards from a list of taps, the way chapter 3 builds puzzles.
- `small_puzzle` makes a `Puzzle` by hand, with every field written out. That works because `Puzzle`'s fields are `pub`. Its board clears with taps on 0, 12 and 24, and it allows exactly 3 taps, so every tap counts.
- `assert!(session.tap(24))` checks that the tap counted, and `assert!(!session.tap(0))` checks that it was refused. `!` means not.
- The tests read `session.history`, a private field. They're allowed to, because the `tests` module sits inside `session.rs`. A private field is private to its module, and to the modules inside that one.

Run `cargo test`, and 23 tests pass:

```text
test session::tests::a_tap_outside_the_board_is_refused ... ok
test session::tests::clearing_on_the_last_tap_wins ... ok
test session::tests::running_out_of_taps_fails_and_stops_the_taps ... ok

test result: ok. 23 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.08s
```

### Why check for a win first?

> ![Pip, oops](images/pip-oops.svg)
>
> **Pip:** Swap the checks and see. In `status`, look at the taps left first:

```rust
        if self.remaining() == 0 {
            Status::Failed
        } else if self.board.is_clear() {
            Status::Won
        } else {
```

Run `cargo test`:

```text
---- session::tests::clearing_on_the_last_tap_wins stdout ----

thread 'session::tests::clearing_on_the_last_tap_wins' (1345702) panicked at core/src/session.rs:98:9:
assertion `left == right` failed
  left: Failed
 right: Won
```

The last tap cleared the board, and it was also the last tap allowed. So both checks are true at once, and the first one decides. A player who clears the board with their last tap has won, so the win has to come first. The test caught it. Put the checks back in their first order.

## Undo and restart

A wrong tap shouldn't cost the whole attempt. Undo takes back the last tap, and the player gets that tap to spend again. It also counts how often it was used, because one of the stars depends on that.

Add a field to `Session`, below `history`:

```rust
    undos_used: usize,
```

Run `cargo build`:

```text
error[E0063]: missing field `undos_used` in initializer of `Session`
  --> core/src/session.rs:25:9
   |
25 |         Session {
   |         ^^^^^^^ missing `undos_used`
```

Rust won't make a struct with a field left out. No default fills it in quietly, so a new field can't be forgotten in any place that makes a `Session`. In `new`, add `undos_used: 0,` below `history: Vec::new(),`. Then add two methods below `tap`:

```rust
    /// Takes back the last tap. Returns false, and counts nothing, when
    /// there's no tap to take back or the board is already won.
    pub fn undo(&mut self) -> bool {
        if self.status() == Status::Won {
            return false;
        }
        let Some(last) = self.history.pop() else {
            return false;
        };
        self.board.untap(last);
        self.undos_used += 1;
        true
    }

    /// Back to the start of the puzzle with every tap, as a new attempt.
    pub fn restart(&mut self) {
        self.history.clear();
        self.board = self.puzzle.start;
        self.undos_used = 0;
    }
```

- `undo` refuses once the board is won, because a win is final. A loss isn't. On a failed attempt, undo gives back the last tap, and play goes on.
- `self.history.pop()` takes the last item off the vector. The vector might be empty, so `pop` returns an `Option`, `Some` with the item or `None`.
- `let Some(last) = ... else` is a `let` with a **pattern**. A pattern describes the shape a value should have, here `Some` with something inside, and names the parts, here `last`. If the value fits, `last` holds the tap and the method goes on. If it doesn't, because `history` was empty, the `else` block runs instead, and it has to leave, here with `return false`.
- `self.board.untap(last)` plays the tap backwards. You wrote `untap` in chapter 3 to build puzzles, and now it's undo as well.
- `restart` empties the history, puts the start board back and resets the count. The puzzle stays the same.

Add four tests at the end of the `tests` module:

```rust
    #[test]
    fn undo_takes_back_the_last_tap() {
        let mut session = Session::new(small_puzzle());
        let start = *session.board();
        session.tap(7);
        let after_one = *session.board();
        session.tap(13);
        assert!(session.undo());
        assert_eq!(*session.board(), after_one);
        assert_eq!(session.remaining(), 2);
        assert!(session.undo());
        assert_eq!(*session.board(), start);
        assert!(!session.undo());
        assert_eq!(session.undos_used, 2);
    }

    #[test]
    fn undo_after_a_loss_plays_on() {
        let mut session = Session::new(small_puzzle());
        for cell in [1, 2, 3] {
            session.tap(cell);
        }
        assert!(session.undo());
        assert_eq!(session.status(), Status::Playing);
        assert_eq!(session.remaining(), 1);
    }

    #[test]
    fn a_won_board_stays_won() {
        let mut session = Session::new(small_puzzle());
        for cell in [0, 12, 24] {
            session.tap(cell);
        }
        assert!(!session.undo());
        assert_eq!(session.status(), Status::Won);
    }

    #[test]
    fn restart_begins_a_new_attempt() {
        let mut session = Session::new(small_puzzle());
        session.tap(5);
        session.undo();
        session.tap(6);
        session.restart();
        assert_eq!(*session.board(), session.puzzle().start);
        assert_eq!(session.remaining(), 3);
        assert_eq!(session.undos_used, 0);
    }
```

`board()` returns a reference, and the `*` in `*session.board()` is the dereference from chapter 3. It gives the board the reference points at. A `Board` is `Copy`, so `start` and `after_one` are copies to compare with later. Run `cargo test`, and 27 tests pass:

```text
test session::tests::a_won_board_stays_won ... ok
test session::tests::restart_begins_a_new_attempt ... ok
test session::tests::undo_after_a_loss_plays_on ... ok
test session::tests::undo_takes_back_the_last_tap ... ok

test result: ok. 27 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.08s
```

## Hints

A stuck player can ask for a hint. A hint shows the next tap of a shortest way to clear the board from where the player is now, and the solver from chapter 3 already finds that. One case needs care. After a few wrong taps, the board may need more taps than are left. Then no tap helps, and the honest hint is "undo first".

So a hint is one of two things, and one of them carries a cell. Add a second enum below `Status`:

```rust
/// What a hint shows.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Hint {
    /// The next tap of a shortest way to clear the board.
    Tap(usize),
    /// No clear can be reached in the taps left. Undo first.
    OffTrack,
}
```

A variant can hold values. `Hint::Tap(usize)` holds the cell to tap, so a hint at cell 12 is `Hint::Tap(12)`. `Hint::OffTrack` holds nothing.

Hints get counted too. Add `hints_used: usize,` to the struct below `undos_used`, `hints_used: 0,` to `new` below `undos_used: 0,`, and `self.hints_used = 0;` at the end of `restart`. The new method needs the solver, so add this line at the top of the file, below `use crate::puzzle::Puzzle;`:

```rust
use crate::solver::minimum_solution;
```

Then add the method below `restart`:

```rust
    /// Shows the next tap of a shortest way to clear the board from here.
    /// Only a hint that names a cell counts. Returns `None` once the game
    /// is over.
    pub fn request_hint(&mut self) -> Option<Hint> {
        if self.status() != Status::Playing {
            return None;
        }
        match minimum_solution(&self.board) {
            Some(solution) if solution.len() <= self.remaining() => {
                self.hints_used += 1;
                Some(Hint::Tap(solution[0]))
            }
            _ => Some(Hint::OffTrack),
        }
    }
```

You met `match` in chapter 3. Here is what it does in full. A **match** compares a value with a list of patterns, from the top, and runs the first arm whose pattern fits. This one looks at the solver's answer:

- The first pattern is `Some(solution)`, followed by `if` and a condition. That condition is called a guard, and the arm fits only if it's true as well. So this arm runs when the board can be cleared in no more taps than are left. It counts the hint and returns the solution's first tap.
- `solution[0]` can't fail. The game is still being played, so the board isn't clear, and its shortest solution has at least one tap.
- `_` is a pattern that fits anything, so the last arm catches everything else and answers `OffTrack`. An off-track hint isn't counted, because it gives nothing away.

Add `Hint` to the session line in `lib.rs`, so it reads `pub use session::{Hint, Session, Status};`. Then add two tests at the end of the `tests` module:

```rust
    #[test]
    fn following_the_hints_clears_the_board() {
        let mut session = Session::new(small_puzzle());
        while session.status() == Status::Playing {
            let Some(Hint::Tap(cell)) = session.request_hint() else {
                panic!("no tap to hint at while playing");
            };
            session.tap(cell);
        }
        assert_eq!(session.status(), Status::Won);
        assert_eq!(session.hints_used, 3);
        assert_eq!(session.request_hint(), None);
    }

    #[test]
    fn an_off_track_hint_is_free() {
        let mut session = Session::new(small_puzzle());
        session.tap(1);
        assert_eq!(session.request_hint(), Some(Hint::OffTrack));
        assert_eq!(session.hints_used, 0);
    }
```

- `while` repeats its block for as long as its condition is true.
- Patterns can be nested. `Some(Hint::Tap(cell))` fits a `Some` that holds a `Hint::Tap`, and names the cell inside. If a hint during play is anything else, `panic!` fails the test with that message.
- The second test taps cell 1, which isn't part of the solution. Clearing the board now takes more than the 2 taps that are left, so the hint is `OffTrack`, and `hints_used` stays 0.

Run `cargo test`, and 29 tests pass:

```text
test session::tests::an_off_track_hint_is_free ... ok
test session::tests::following_the_hints_clears_the_board ... ok

test result: ok. 29 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.07s
```

### What if a case is missing?

> ![Pip, curious](images/pip-curious.svg)
>
> **Pip:** Rust checks every `match` for you. Delete the `_ => Some(Hint::OffTrack),` line and run `cargo build`.

```text
error[E0004]: non-exhaustive patterns: `None` not covered
   --> core/src/session.rs:110:15
    |
110 |         match minimum_solution(&self.board) {
    |               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ pattern `None` not covered
```

A `match` has to cover every value its input could have. Without the last arm, nothing handles `None`, a board with no solution at all, so Rust refuses to build. In a real game that can't even happen, because a tap never turns a board that can be cleared into one that can't. But the solver's type says `None` is possible, so the code has to say what to do with it. Rust also never counts an arm with a guard as covering anything, because it can't know in advance whether the condition will be true. Put the line back.

The rest of the error message shows where `Option` comes from. It's defined in Rust's own library, and leaving out its comments, it looks like this:

```rust
pub enum Option<T> {
    None,
    Some(T),
}
```

`Option` is an enum too, with two variants, and `Some` holds a value, just like `Hint::Tap`. The `<T>` makes it **generic**. `T` stands for a type that's filled in wherever the enum is used. `Option<Vec<usize>>` may hold a vector, and `Option<Hint>` may hold a hint. One definition serves every type.

## Stars

A cleared board earns up to three stars:

1. One for clearing it within the allowance.
2. One for clearing it without an undo.
3. One for par, which means clearing it in the fewest taps possible, without a hint.

The fewest taps is the length of the puzzle's solution, because every puzzle from chapter 3 stores a shortest one. Open `core/src/puzzle.rs` and add this method at the end of `impl Puzzle`, below `solution_clears_board`:

```rust
    /// The tap count that earns the par star: the length of the stored
    /// solution, which is the fewest taps that clear the board.
    pub fn par(&self) -> usize {
        self.solution.len()
    }
```

Back in `session.rs`, add the stars below the `Hint` enum:

```rust
/// The stars a cleared board earns. Holding a `Stars` at all means the board
/// was cleared within its allowance, which is the first star.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Stars {
    /// Cleared without an undo.
    pub no_undo: bool,
    /// Cleared in the fewest taps, without a hint.
    pub par: bool,
}

impl Stars {
    /// From 1 to 3.
    pub fn count(&self) -> usize {
        let mut count = 1;
        if self.no_undo {
            count += 1;
        }
        if self.par {
            count += 1;
        }
        count
    }
}
```

`Stars` has no field for the first star. Holding a `Stars` at all means the board was cleared, so the first star is always there, and `count` starts at 1. Add the method that hands out stars at the end of `impl Session`, below `request_hint`:

```rust
    /// The stars this attempt earned, or `None` until the board is cleared.
    pub fn stars(&self) -> Option<Stars> {
        if self.status() != Status::Won {
            return None;
        }
        Some(Stars {
            no_undo: self.undos_used == 0,
            par: self.hints_used == 0 && self.history.len() <= self.puzzle.par(),
        })
    }
```

An attempt that isn't won has no stars at all, so `stars` returns `None`, not a `Stars` with both fields false. `&&` means and, so the par star needs both: no hint, and no more taps than par. Add `Stars` to the session line in `lib.rs`, which now ends like this:

```rust
mod board;
mod puzzle;
mod rng;
mod session;
mod solver;

pub use board::{Board, CELL_COUNT, MODULUS, SIZE};
pub use puzzle::{MINIMUM_TAP_COUNT, Puzzle, slack_for_minimum};
pub use rng::SplitMix64;
pub use session::{Hint, Session, Stars, Status};
pub use solver::minimum_solution;
```

Last, the tests, at the end of the `tests` module:

```rust
    /// The same board as `small_puzzle`, with 7 taps allowed.
    fn roomy_puzzle() -> Puzzle {
        Puzzle {
            allowance: 7,
            ..small_puzzle()
        }
    }

    #[test]
    fn a_clean_clear_in_the_fewest_taps_earns_three_stars() {
        let mut session = Session::new(roomy_puzzle());
        session.tap(0);
        session.tap(12);
        assert_eq!(session.stars(), None);
        session.tap(24);
        let stars = session.stars().unwrap();
        assert!(stars.no_undo && stars.par);
        assert_eq!(stars.count(), 3);
    }

    #[test]
    fn extra_taps_lose_only_the_par_star() {
        let mut session = Session::new(roomy_puzzle());
        for cell in [20, 20, 20, 20, 0, 12, 24] {
            session.tap(cell);
        }
        let expected = Stars {
            no_undo: true,
            par: false,
        };
        assert_eq!(session.stars(), Some(expected));
    }

    #[test]
    fn an_undo_loses_only_the_no_undo_star() {
        let mut session = Session::new(roomy_puzzle());
        session.tap(5);
        session.undo();
        for cell in [0, 12, 24] {
            session.tap(cell);
        }
        let expected = Stars {
            no_undo: false,
            par: true,
        };
        assert_eq!(session.stars(), Some(expected));
    }
```

- `roomy_puzzle` is `small_puzzle` with 7 taps allowed. `..small_puzzle()` fills in every field you didn't write with the matching field of another value of the same struct.
- Four taps on cell 20 change nothing, as you proved in chapter 2, but they still use up four taps. The board is cleared in 7 taps where 3 would do, so only the par star is lost.
- A tap on cell 5, taken back with undo, costs the no-undo star. The clear itself still takes only 3 taps, so par stays.

Run `cargo test`:

```text
test session::tests::a_clean_clear_in_the_fewest_taps_earns_three_stars ... ok
test session::tests::an_undo_loses_only_the_no_undo_star ... ok
test session::tests::extra_taps_lose_only_the_par_star ... ok

test result: ok. 32 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.07s
```

> ![Pip, proud](images/pip-proud.svg)
>
> **Pip:** Thirty-two tests, and every rule of playing a board is in them. Winning, losing, undo, hints and stars all behave exactly as the game says.

<details class="deeper">
<summary>Go deeper: why Option&lt;Stars&gt; and not a number from 0 to 3?</summary>

A number would be shorter, but it could hold values that make no sense, such as 7. Three `bool`s, one for each star, could say "not cleared, but par", which can't happen either.

`Option<Stars>` can only hold what the game allows. An attempt that isn't won holds `None`. A won attempt holds 1 to 3 stars, and says which ones. When a type can't hold a wrong value, no code ever has to check for one.

The game needs to know which stars a clear earned, not just how many. A later chapter keeps each board's best result, and a player may earn the no-undo star on one clear and the par star on another.

</details>

## Tidy up

Run the two tools again:

```bash
cargo fmt
cargo clippy
```

`cargo fmt` tidies up any spacing that differs from the chapter, and `cargo clippy` only reports that it finished. Commit your work:

```bash
git add .
git commit -m "Play a puzzle with undo, hints and stars"
```

## Make it yours

Two small challenges to try on your own. Chapter 5 works the same with or without them.

1. **Follow the hints.** Write a test that plays `roomy_puzzle` by asking for a hint and tapping it, until no hint is left. Which stars will it earn? Decide first, then check with `assert_eq!`. One tip: `while let` loops for as long as a pattern fits.
2. **Can it undo?** The game will grey out its Undo button when undo would do nothing. Write a method `can_undo` that returns `true` when `undo` would take back a tap, and a test for it.

<details>
<summary>Show the answers</summary>

1. Two stars. No undo was used, but the hints cost the par star, even though the clear took the fewest taps.

   ```rust
       #[test]
       fn following_the_hints_earns_two_stars() {
           let mut session = Session::new(roomy_puzzle());
           while let Some(Hint::Tap(cell)) = session.request_hint() {
               session.tap(cell);
           }
           let expected = Stars {
               no_undo: true,
               par: false,
           };
           assert_eq!(session.stars(), Some(expected));
       }
   ```

   The loop stops when `request_hint` returns `None`, once the board is won. `cargo test following_the_hints` runs every test whose name contains those words:

   ```text
   running 2 tests
   test session::tests::following_the_hints_clears_the_board ... ok
   test session::tests::following_the_hints_earns_two_stars ... ok
   ```

2. Undo works when there's a tap to take back and the board isn't won. Put this below `tap`:

   ```rust
       /// True when `undo` would take back a tap.
       pub fn can_undo(&self) -> bool {
           !self.history.is_empty() && self.status() != Status::Won
       }
   ```

   And a test, at the end of the `tests` module:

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

</details>

## Recap

- An enum holds one variant from a fixed list, and a variant can hold values, such as `Hint::Tap(12)`. `Option` is a generic enum from Rust's own library.
- `Session` keeps its fields private, so only its own methods can change them, and its invariant always holds: the board is the start board with every tap in the history played on it.
- `Session::new` takes ownership of its puzzle. Every value has exactly one owner.
- `status` is worked out each time it's asked for, and checks for a win before a loss.
- `undo` takes the last tap with `let ... else` and a pattern, and plays it backwards with `untap`.
- `match` runs the first arm whose pattern fits, a guard narrows an arm, and the arms must cover every possible value.
- A clear earns up to three stars: one for the clear, one for no undo and one for par.

The finished code for this chapter is in [`steps/04-a-playing-session`](https://github.com/JohannesCleve/plus-out-bevy/tree/main/tutorial/steps/04-a-playing-session). If something behaves differently on your machine, compare your files with those.

> ![Pip, wink](images/pip-wink.svg)
>
> **Pip:** That's the whole set of rules: puzzles, a solver and a way to play them, all of it tested. In the next chapter Bevy joins in, and the game gets a window of its own.
