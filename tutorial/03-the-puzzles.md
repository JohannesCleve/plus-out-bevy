---
title: The puzzles
chapter: 3
part: Rust and the rules
description: Make puzzles from a seed, with a small random number generator, a solver that finds the fewest taps that clear a board, and a tap allowance for each puzzle.
endsWith: A rules crate that builds puzzles from a seed, each with its shortest solution and a tap allowance, and 20 passing tests
minutes: 45
rust: 1.100.1
bevy: 0.20.1
checked: 2026-12-06
step: steps/03-the-puzzles
---

# 3. The puzzles

> ![Pip, happy](images/pip-happy.svg)
>
> **Pip:** Your board taps like the real thing. Now it needs something worth tapping. Today we make puzzles, as many as you like, and every one of them can be cleared.

A puzzle needs three things: a board to start from, a way to clear it, and the number of taps the player gets. In this chapter you write the code that makes all three. Along the way you meet random numbers that come out the same every time, and a solver that finds the fewest taps in a blink.

**You will end with** a rules crate that builds puzzles from a single number, each with its shortest solution and a tap allowance, and 20 passing tests.

## Build a puzzle backwards

The obvious way to make a puzzle is to put random numbers on the board. That almost never works. I tried 20,000 random boards, and only 1,246 of them could be cleared at all, about 1 in 16. The rest are stuck forever, whatever you tap.

So we build puzzles backwards. Start from a clear board and tap a few cells *backwards*, taking 1 away instead of adding it. Then tapping those same cells forwards puts every cell back to 0. A puzzle made this way can always be cleared, because we know a way to clear it.

> ![Pip, thinking](images/pip-thinking.svg)
>
> **Pip:** It's like hiding a path in a maze by walking it first. You know the way out, because you walked in.

Open `core/src/board.rs` and add this method at the end of `impl Board`, below `tap`:

```rust
    /// A tap backwards. Subtracts 1 (mod 4) from the plus-shaped group.
    pub fn untap(&mut self, index: usize) {
        for i in Board::group(index) {
            self.cells[i] = (self.cells[i] + MODULUS - 1) % MODULUS;
        }
    }
```

Adding 3 and taking the remainder by 4 is the same as taking 1 away, with the wrap-around: 2 becomes 1, 1 becomes 0, and 0 becomes 3. Add two tests at the end of the `tests` module:

```rust
    #[test]
    fn untap_turns_a_clear_plus_into_3s() {
        let mut board = Board::new();
        board.untap(12);
        for index in Board::group(12) {
            assert_eq!(board.cell(index), 3);
        }
        assert_eq!(board.non_zero_count(), 5);
    }

    #[test]
    fn untap_undoes_tap() {
        let mut start = Board::new();
        for index in [3, 12, 12, 20] {
            start.tap(index);
        }
        for index in 0..CELL_COUNT {
            let mut board = start;
            board.tap(index);
            board.untap(index);
            assert_eq!(board, start);
        }
    }
```

The first test untaps the middle of a clear board and checks the plus of 3s it leaves. The second taps and untaps every cell of a busy board and checks that nothing changed. Run `cargo test`, and all ten tests pass:

```text
test result: ok. 10 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

### Why not just subtract 1?

> ![Pip, oops](images/pip-oops.svg)
>
> **Pip:** That's what I wrote first. Go on, try it. Change the line in `untap` to `(self.cells[i] - 1) % MODULUS`.

Run `cargo test`:

```text
thread 'board::tests::untap_turns_a_clear_plus_into_3s' (1262813) panicked at core/src/board.rs:69:29:
attempt to subtract with overflow
```

A cell is a `u8`, which can't be negative. On a clear board, `0 - 1` has no answer, so the test panics, just like the missing top-row check in chapter 2. Adding `MODULUS - 1` keeps every number at zero or above. Put the line back before you go on.

## Random numbers you can repeat

Which cells should a puzzle tap backwards? Random ones, so every puzzle is different. But board 7 should be the same board every time you play it, and the same for everyone. That sounds like a contradiction, but it isn't.

A computer can't roll dice. It makes numbers that only look random, by running a formula over and over. Each number comes from the one before, and the first comes from a number you choose, called the **seed**. The same seed always gives the same numbers. So a puzzle only needs its seed to be built again, exactly as it was.

Create a file called `core/src/rng.rs`, short for random number generator:

```rust
/// A small random number generator that always gives the same numbers for
/// the same seed, so a puzzle can be built again from its seed.
pub struct SplitMix64 {
    state: u64,
}

impl SplitMix64 {
    pub fn new(seed: u64) -> SplitMix64 {
        SplitMix64 { state: seed }
    }

    /// The next number, anywhere from 0 to `u64::MAX`.
    pub fn next_u64(&mut self) -> u64 {
        self.state = self.state.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.state;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn same_seed_gives_the_same_numbers() {
        let mut a = SplitMix64::new(42);
        let mut b = SplitMix64::new(42);
        for _ in 0..100 {
            assert_eq!(a.next_u64(), b.next_u64());
        }
    }

    #[test]
    fn matches_the_published_numbers() {
        let mut rng = SplitMix64::new(0);
        assert_eq!(rng.next_u64(), 0xE220_A839_7B1D_CDAF);
        assert_eq!(rng.next_u64(), 0x6E78_9E6A_A1B9_65F4);
    }
}
```

SplitMix64 is a well-known generator, small enough to write out in full. Here's what's new in it:

- `u64` is a whole number from 0 up to 18,446,744,073,709,551,615, which Rust calls `u64::MAX`. The generator keeps one of them in `state` and changes it on every call, which is why `next_u64` takes `&mut self`.
- `0x9E37_79B9_7F4A_7C15` is a number written in hexadecimal, base 16, which is what the `0x` says. The underscores only make it easier to read, like spaces in a phone number.
- `^` and `>>` work on the bits of a number. Together with the multiplications, they stir the bits of `state` so well that each result looks unrelated to the one before. You don't need to follow the stirring to use it.
- `wrapping_add` and `wrapping_mul` add and multiply, and when the result goes past `u64::MAX` it wraps around and counts on from 0.

The second test compares the first two numbers for seed 0 with the ones SplitMix64's reference code gives. If they match, your generator is SplitMix64, not something that only looks like it.

Now tell the crate about the new module. `core/src/lib.rs` becomes:

```rust
//! The rules of Plus Out. The board is 5x5 and holds values 0 to 3. A tap
//! adds 1 (mod 4) to a cell and its orthogonal neighbours. The goal is to
//! clear the board within a tap allowance.

mod board;
mod rng;

pub use board::{Board, CELL_COUNT, MODULUS, SIZE};
pub use rng::SplitMix64;
```

Run `cargo test`, and twelve tests pass:

```text
test rng::tests::matches_the_published_numbers ... ok
test rng::tests::same_seed_gives_the_same_numbers ... ok

test result: ok. 12 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

The game needs smaller numbers than `u64::MAX`, such as a cell index from 0 to 24. The remainder after dividing by 25 gives exactly that. So you might write this, inside `impl SplitMix64`, below `next_u64`:

```rust
    /// A number from 0 up to, but not including, `bound`.
    pub fn below(&mut self, bound: usize) -> usize {
        self.next_u64() % bound
    }
```

Run `cargo build`. Rust refuses, with three errors. These are the first two:

```text
error[E0308]: mismatched types
  --> core/src/rng.rs:23:27
   |
23 |         self.next_u64() % bound
   |                           ^^^^^ expected `u64`, found `usize`

error[E0308]: mismatched types
  --> core/src/rng.rs:23:9
   |
22 |     pub fn below(&mut self, bound: usize) -> usize {
   |                                              ----- expected `usize` because of return type
23 |         self.next_u64() % bound
   |         ^^^^^^^^^^^^^^^^^^^^^^^ expected `usize`, found `u64`
```

This is the rule from chapter 1: Rust never mixes number types on its own. `next_u64` gives a `u64`, but `bound` and the result are `usize`. You have to convert them yourself, with a **cast**. `bound as u64` turns `bound` into a `u64`, and `as usize` turns the remainder back. Replace `below` with this, and add a second method below it:

```rust
    /// A number from 0 up to, but not including, `bound`.
    pub fn below(&mut self, bound: usize) -> usize {
        (self.next_u64() % bound as u64) as usize
    }

    /// Puts `items` in a random order.
    pub fn shuffle(&mut self, items: &mut [usize]) {
        for i in (1..items.len()).rev() {
            let j = self.below(i + 1);
            items.swap(i, j);
        }
    }
```

`shuffle` is the Fisher-Yates shuffle, a well-known way to give every order the same chance. It walks from the last item to the second, and swaps each one with a random item at or before it.

Its argument, `&mut [usize]`, is a **slice**: a borrowed run of items that sit side by side, in an array or in a vector. A slice doesn't care which of the two it came from, so `shuffle` works on both. `items.len()` is how many items the slice holds, `(1..items.len()).rev()` counts the range backwards, and `swap` trades two items.

Add two tests below the first two:

```rust
    #[test]
    fn below_stays_under_the_bound() {
        let mut rng = SplitMix64::new(1);
        for bound in 1..30 {
            for _ in 0..50 {
                assert!(rng.below(bound) < bound);
            }
        }
    }

    #[test]
    fn shuffle_keeps_every_item() {
        let mut rng = SplitMix64::new(2);
        let mut items: Vec<usize> = (0..25).collect();
        rng.shuffle(&mut items);
        assert_ne!(items, (0..25).collect::<Vec<usize>>());
        items.sort();
        assert_eq!(items, (0..25).collect::<Vec<usize>>());
    }
```

`(0..25).collect()` turns the range into a vector holding 0 to 24. Rust needs to know what to collect into. The first time, the type on the variable says so. The second time, `::<Vec<usize>>` says it in place. The test checks that the shuffle changed the order, then sorts the items and checks that all 25 are still there. `assert_ne!` is the opposite of `assert_eq!`. It passes when the two values differ.

Run `cargo test`, and fourteen tests pass.

### Why wrapping_add and not +?

Try it. Change `self.state.wrapping_add(0x9E37_79B9_7F4A_7C15)` to `self.state + 0x9E37_79B9_7F4A_7C15` and run `cargo test`:

```text
test rng::tests::matches_the_published_numbers ... FAILED
test rng::tests::shuffle_keeps_every_item ... FAILED
test rng::tests::below_stays_under_the_bound ... FAILED
test rng::tests::same_seed_gives_the_same_numbers ... FAILED

...

thread 'rng::tests::matches_the_published_numbers' (1270043) panicked at core/src/rng.rs:14:22:
attempt to add with overflow
```

All four tests that use the generator fail. The constant is bigger than half of `u64::MAX`, so the second call already goes past the top. In chapter 2, an overflow was a bug, and the panic caught it. Here wrapping around is exactly what the formula needs. `wrapping_add` says so on purpose, so the reader and the compiler both know it isn't a mistake. Put `wrapping_add` back.

### Why not use a library for random numbers?

Rust has good crates for random numbers. But a crate is free to change how it makes its numbers in a new version, and then every seed would build different boards. Your saved games would suddenly hold other puzzles. Twenty lines that never change keep board 7 the same forever.

## The fewest taps

A puzzle built from six backward taps can always be cleared in six taps. But sometimes there's a shorter way. The game has to know the true minimum, because it decides how many taps the player gets.

The plain way to find it is **brute force**: try every possibility and keep the best. Each cell can be tapped 0, 1, 2 or 3 times. Four taps change nothing, as you proved in chapter 2. That's 4 choices for each of 25 cells, 1,125,899,906,842,624 combinations in all. At a billion tries a second, one board would take 13 days.

> ![Pip, surprised](images/pip-surprised.svg)
>
> **Pip:** Thirteen days for one puzzle! There's a trick that needs only 1,024 tries. It's my favourite part of the whole series.

The trick works row by row:

![Three 5 by 5 boards. First, the solver chooses how often to tap each cell of the top row, which can be done in 1024 ways. Second, it fills in the rows below one at a time, because each cell of the row above can only still be changed by the tap directly below it. Third, it checks that the last row ends up all 0.](images/03-row-by-row.svg)

1. Choose how often to tap each cell of the top row.
2. Look at a cell in the top row. Its own taps and its neighbours' taps in the top row are decided, and there's no row above it. Only one tap can still change it: the one directly below it. So that tap is forced. It must bring the cell to 0. Do this for the whole top row, and the second row's taps are decided. Then the second row forces the third, and so on down.
3. Nothing below the last row can fix it. If the last row ends up all 0, these taps clear the board. If not, this top row doesn't work.

The top row has 4 choices for each of its 5 cells, which is 1,024 ways. Every way to clear the board starts with one of them, and everything below follows from it. So trying all 1,024 finds every solution, and the one with the fewest taps is the true minimum. This idea is known as **light chasing**, from an older puzzle with lights that it solves the same way.

Create a file called `core/src/solver.rs`:

```rust
use crate::board::{Board, CELL_COUNT, SIZE};

/// Every way to tap the top row: 4 choices for each of its 5 cells.
const TOP_ROWS: usize = 4 * 4 * 4 * 4 * 4;

/// A shortest list of taps that clears `start`, in cell index order, or
/// `None` if no list of taps clears it.
pub fn minimum_solution(start: &Board) -> Option<Vec<usize>> {
    let mut best: Option<[u8; CELL_COUNT]> = None;
    let mut best_sum = usize::MAX;

    for top in 0..TOP_ROWS {
        // How many times to tap each cell, 0 to 3.
        let mut taps = [0u8; CELL_COUNT];
        let mut rest = top;
        for tap in &mut taps[..SIZE] {
            *tap = (rest % 4) as u8;
            rest /= 4;
        }

        for row in 0..SIZE - 1 {
            for column in 0..SIZE {
                let value = partial(start, &taps, row, column);
                taps[(row + 1) * SIZE + column] = ((4 - value % 4) % 4) as u8;
            }
        }

        let mut last_row_clear = true;
        for column in 0..SIZE {
            if !partial(start, &taps, SIZE - 1, column).is_multiple_of(4) {
                last_row_clear = false;
            }
        }
        if !last_row_clear {
            continue;
        }

        let mut sum = 0;
        for count in taps {
            sum += count as usize;
        }
        if sum < best_sum {
            best_sum = sum;
            best = Some(taps);
        }
    }

    let best = best?;
    let mut solution = Vec::new();
    for (cell, count) in best.into_iter().enumerate() {
        for _ in 0..count {
            solution.push(cell);
        }
    }
    Some(solution)
}
```

That's the longest function so far, so let's take it in parts:

- `use crate::board::{...}` brings in names from the `board` module. `crate` means the root of this crate, so the path works from any file in it.
- `minimum_solution` borrows the board it solves, `&Board`, because it only reads it. It's a plain function, not a method, because it belongs to the solver, not to the board.
- The return type is `Option<Vec<usize>>`. An **Option** holds either `Some(value)` or `None`, nothing. Rust has no empty value that sneaks into any variable, so a function that might have no answer says so in its type. A random board may have no solution at all, and then the answer is `None`.
- `best` keeps the taps of the best solution so far, and starts as `None`. `best_sum` starts at `usize::MAX`, the largest `usize`, so the first solution found always beats it.
- Each `top` from 0 to 1023 stands for one way to tap the top row. Its digits in base 4 are the five tap counts: `rest % 4` is the last digit, and `rest /= 4` drops it.
- `&mut taps[..SIZE]` is a slice of the first five counts, the top row. The loop hands you a reference to each count in turn, and `*tap = ...` writes through it. The `*` is a **dereference**: it means the value the reference points at, not the reference itself.
- The two loops in the middle fill in the rows below, as in step 2. `partial` adds up everything that has touched a cell so far, and `(4 - value % 4) % 4` is how many taps bring it to the next multiple of 4. A cell at 3 needs 1 tap, and a cell at 0 needs none.
- The last row is checked with `is_multiple_of(4)`. If any cell isn't 0 (mod 4), `continue` skips straight to the next top row.
- `let best = best?;` takes the taps out of `best`. If `best` is still `None`, the `?` makes the whole function return `None` right there.
- `enumerate` pairs each count with its position, so `(cell, count)` is the cell index and how often to tap it. The last loop writes each cell into the solution that many times.

The function calls `partial`, which you write next. Add it at the bottom of `solver.rs`:

```rust

/// The value of cell (row, column) after every tap except the one in the
/// row below.
fn partial(start: &Board, taps: &[u8; CELL_COUNT], row: usize, column: usize) -> u32 {
    let index = row * SIZE + column;
    let mut value = start.cell(index) as u32 + taps[index] as u32;
    if column > 0 {
        value += taps[index - 1] as u32;
    }
    if column < SIZE - 1 {
        value += taps[index + 1] as u32;
    }
    if row > 0 {
        value += taps[index - SIZE] as u32;
    }
    value
}
```

It starts from the cell's value on the board and adds the taps on the cell itself, on its left and right neighbours, and on the cell above, with the same edge checks as `group`. It leaves out the cell below on purpose. That's the tap the solver is about to decide. The sum is a `u32`, a larger type, so there's no need to think about overflow at all. `partial` has no `pub`, so only `solver.rs` can use it.

Then the tests, at the very bottom:

```rust

#[cfg(test)]
mod tests {
    use super::*;
    use crate::rng::SplitMix64;

    #[test]
    fn a_clear_board_needs_no_taps() {
        assert_eq!(minimum_solution(&Board::new()), Some(Vec::new()));
    }

    #[test]
    fn one_tap_backwards_needs_one_tap() {
        let mut board = Board::new();
        board.untap(12);
        assert_eq!(minimum_solution(&board), Some(vec![12]));
    }

    #[test]
    fn solutions_clear_the_board_and_are_never_longer_than_the_taps() {
        let mut rng = SplitMix64::new(7);
        for tap_count in 1..=10 {
            let mut cells: Vec<usize> = (0..CELL_COUNT).collect();
            rng.shuffle(&mut cells);
            cells.truncate(tap_count);
            let mut board = Board::new();
            for cell in cells {
                board.untap(cell);
            }
            let solution = minimum_solution(&board).unwrap();
            assert!(solution.len() <= tap_count);
            for cell in solution {
                board.tap(cell);
            }
            assert!(board.is_clear());
        }
    }
}
```

The last test builds boards from 1 to 10 backward taps, on random cells. `truncate` keeps the first `tap_count` items of the shuffled vector and drops the rest. `unwrap()` takes the value out of a `Some`, and panics if there's a `None` instead. That's fine in a test, where a panic is a failure you want to hear about. The test then checks that the solution is no longer than the taps that built the board, and that it really clears it.

Register the module in `lib.rs`. Add `mod solver;` below `mod rng;`, and this line at the end:

```rust
pub use solver::minimum_solution;
```

Run `cargo test`:

```text
test solver::tests::a_clear_board_needs_no_taps ... ok
test solver::tests::one_tap_backwards_needs_one_tap ... ok
test solver::tests::solutions_clear_the_board_and_are_never_longer_than_the_taps ... ok

test result: ok. 17 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
```

<details class="deeper">
<summary>Go deeper: why can only 1 in 16 boards be cleared?</summary>

Four taps on one cell change nothing. It turns out a 5x5 board has other tap patterns that change nothing too, spread over many cells. Counting "no taps at all", there are exactly 16 such patterns, if you count each cell's taps from 0 to 3.

Add one of them to any solution, and you get another solution. So every board that can be cleared has exactly 16 ways to clear it, and the solver finds all 16 among its 1,024 top rows. I checked: on every board I tried, exactly 16 top rows worked. The solver keeps the one with the fewest taps.

The same count works the other way round. There are 4^25 tap patterns, but each reachable board is made by 16 of them, so only one board in 16 can be reached from a clear board at all. That matches the 1,246 out of 20,000 at the start of this chapter.

</details>

## A puzzle

Now put it together. Create a file called `core/src/puzzle.rs`:

```rust
use crate::board::{Board, CELL_COUNT};
use crate::rng::SplitMix64;
use crate::solver::minimum_solution;

/// No puzzle can be cleared in fewer taps than this.
pub const MINIMUM_TAP_COUNT: usize = 3;

/// How many boards to try before settling for the best one so far.
const ATTEMPTS: usize = 2000;

/// One board to play. It holds where the board starts, a shortest way to
/// clear it, and how many taps the player gets.
#[derive(Clone, Debug, PartialEq)]
pub struct Puzzle {
    pub number: u32,
    pub start: Board,
    /// Taps that clear `start`, as few as possible.
    pub solution: Vec<usize>,
    pub allowance: usize,
}
```

A `Puzzle` holds the board's number in the game, the board it starts from, a shortest solution, and its allowance, the number of taps the player gets. This time the fields are `pub`. A puzzle is made once and then only read, and the game reads its fields all over the place. The board inside still looks after its own cells.

`Puzzle` derives `Clone` but not `Copy`. It holds a `Vec`, and as you saw in chapter 2's last Go deeper box, a type that owns a vector can't be copied bit for bit. `Clone` lets you ask for a full copy when you need one.

Below the struct, add the code that makes puzzles:

```rust

impl Puzzle {
    /// Builds board `number` from `seed` by tapping `tap_count` cells
    /// backwards on a clear board. The solver then finds the fewest taps
    /// that clear it, which may be fewer than `tap_count`.
    pub fn generate_with_tap_count(number: u32, tap_count: usize, seed: u64) -> Puzzle {
        let mut rng = SplitMix64::new(seed ^ (number as u64).wrapping_mul(0xD6E8_FEB8_6659_FD93));
        let tap_count = tap_count.max(1);
        let mut fallback: Option<Puzzle> = None;
        let mut fallback_minimum = 0;

        for _ in 0..ATTEMPTS {
            let mut taps: Vec<usize> = (0..CELL_COUNT).collect();
            rng.shuffle(&mut taps);
            taps.truncate(tap_count);

            let mut board = Board::new();
            for tap in taps {
                board.untap(tap);
            }
            if board.is_clear() || board.non_zero_count() < (2 * tap_count).min(8) {
                continue;
            }

            let solution =
                minimum_solution(&board).expect("taps built this board, so taps clear it");
            let minimum = solution.len();
            let puzzle = Puzzle {
                number,
                start: board,
                solution,
                allowance: minimum + slack_for_minimum(minimum),
            };

            if minimum >= MINIMUM_TAP_COUNT.max(tap_count - 1) {
                return puzzle;
            }
            if minimum > fallback_minimum {
                fallback_minimum = minimum;
                fallback = Some(puzzle);
            }
        }

        match fallback {
            Some(puzzle) => puzzle,
            None => Puzzle::generate_with_tap_count(number, tap_count, seed.wrapping_add(1)),
        }
    }

    /// Replays the stored solution from the start board.
    pub fn solution_clears_board(&self) -> bool {
        let mut board = self.start;
        for &tap in &self.solution {
            board.tap(tap);
        }
        board.is_clear()
    }
}
```

`generate_with_tap_count` tries up to 2,000 boards and returns the first good one:

- The generator's seed mixes in the board number. `number as u64` casts it, and `^` combines its bits with the seed's. Without this, every board number would get the same numbers from the same seed.
- `let tap_count = tap_count.max(1);` makes a new variable with the same name as the argument. From here on, `tap_count` is at least 1, because no board can be built from zero taps.
- Each attempt collects the 25 cell indexes, shuffles them, and keeps the first `tap_count`. Those are the cells it untaps. `for tap in taps` uses the vector up, which is fine, because nothing needs it afterwards.
- Some boards get skipped: a clear one, or one where the taps overlap so much that hardly any cells are left to play with.
- `minimum_solution` can't return `None` here, because taps built this board. `expect` takes the value out like `unwrap`, and if it ever finds `None` after all, its panic message says which promise was broken.
- A board is good when its minimum is close to what was asked for, at most one tap short, and never under 3. A board that turned out much easier than planned goes on trying.
- The easier boards aren't thrown away. The best one so far is kept in `fallback`, in case none of the 2,000 is good.

`match` is new. It compares a value with a list of patterns and runs the first arm that fits. Here, if there's `Some(puzzle)` in `fallback`, that puzzle is the answer. If there's `None`, the function calls itself with the next seed and starts again. A function that calls itself is called **recursion**. The second call almost never happens, because 2,000 attempts are plenty.

`solution_clears_board` replays the stored solution. `&self.solution` borrows the vector, because the puzzle keeps it. The `&` in `for &tap` copies each number out of the reference the loop hands you.

The allowance is the minimum plus a little slack. Add the function that decides how much, below `impl Puzzle`:

```rust

/// Extra taps on top of the fewest possible. Boards that need 4 taps or
/// fewer get none. Longer ones get a little room, because nobody finds the
/// shortest way through a 10-tap board by eye.
pub fn slack_for_minimum(minimum: usize) -> usize {
    if minimum <= 4 { 0 } else { (minimum - 2) / 3 }
}
```

`if` can give back a value, just like a function's last expression. Here it's 0 for boards of up to 4 taps, then 1 extra tap for 5 to 7, 2 for 8 to 10, and so on. Finally, the tests, at the bottom of the file:

```rust

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_same_seed_builds_the_same_puzzle() {
        let a = Puzzle::generate_with_tap_count(8, 6, 1234);
        let b = Puzzle::generate_with_tap_count(8, 6, 1234);
        let c = Puzzle::generate_with_tap_count(8, 6, 1235);
        assert_eq!(a, b);
        assert_ne!(a, c);
    }

    #[test]
    fn every_puzzle_can_be_cleared_within_its_allowance() {
        let mut rng = SplitMix64::new(99);
        for number in 1..=60 {
            let tap_count = 3 + (number as usize % 8);
            let puzzle = Puzzle::generate_with_tap_count(number, tap_count, rng.next_u64());
            assert!(puzzle.solution_clears_board());
            let minimum = minimum_solution(&puzzle.start).unwrap().len();
            assert_eq!(puzzle.solution.len(), minimum);
            assert!(minimum >= MINIMUM_TAP_COUNT);
            assert!(minimum <= tap_count);
            assert_eq!(puzzle.allowance, minimum + slack_for_minimum(minimum));
        }
    }

    #[test]
    fn slack_is_exact_for_small_boards_and_grows_gently() {
        let expected = [0, 0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4];
        for (i, slack) in expected.into_iter().enumerate() {
            assert_eq!(slack_for_minimum(i + 1), slack);
        }
    }
}
```

The first test is the promise from the start of the chapter: the same seed gives the same puzzle, and another seed gives another. The second builds 60 puzzles of 3 to 10 taps and checks everything a puzzle promises. The third checks the slack for minimums 1 to 15.

Last, register the module. `core/src/lib.rs` now ends like this:

```rust
mod board;
mod puzzle;
mod rng;
mod solver;

pub use board::{Board, CELL_COUNT, MODULUS, SIZE};
pub use puzzle::{MINIMUM_TAP_COUNT, Puzzle, slack_for_minimum};
pub use rng::SplitMix64;
pub use solver::minimum_solution;
```

Run `cargo test`:

```text
test puzzle::tests::slack_is_exact_for_small_boards_and_grows_gently ... ok
test puzzle::tests::the_same_seed_builds_the_same_puzzle ... ok
test puzzle::tests::every_puzzle_can_be_cleared_within_its_allowance ... ok

test result: ok. 20 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.08s
```

Twenty tests, and the slowest of them built 60 puzzles. On my machine the whole run took less than a tenth of a second.

> ![Pip, proud](images/pip-proud.svg)
>
> **Pip:** Sixty puzzles, every one solved, and not a single quadrillion tries. You've built the heart of the game.

## Tidy up

Run the two tools again:

```bash
cargo fmt
cargo clippy
```

`cargo fmt` tidies up any spacing that differs from the chapter, and `cargo clippy` only reports that it finished. Commit your work:

```bash
git add .
git commit -m "Build puzzles that can always be cleared"
```

## Make it yours

Two small challenges to try on your own. Chapter 4 works the same with or without them.

1. **Two taps on one cell.** Untap cell 12 twice on a clear board. What will `minimum_solution` return? Decide first, then write a test that checks it.
2. **See a puzzle.** Write a test that builds board 1 with 3 taps from seed 7 and prints its 25 cells as five rows, then its solution and allowance. `println!` prints a line and `print!` prints without ending the line. `cargo test` hides what tests print, unless you run `cargo test print_a_puzzle -- --nocapture`.

<details>
<summary>Show the answers</summary>

1. Two taps on cell 12, because the cells of its plus all hold 2:

   ```rust
   #[test]
   fn two_taps_on_one_cell() {
       let mut board = Board::new();
       board.untap(12);
       board.untap(12);
       assert_eq!(minimum_solution(&board), Some(vec![12, 12]));
   }
   ```

2. Put this in the `tests` module of `puzzle.rs`. It needs `SIZE`, which `puzzle.rs` doesn't use yet, so add `use crate::board::SIZE;` below `use super::*;`.

   ```rust
   #[test]
   fn print_a_puzzle() {
       let puzzle = Puzzle::generate_with_tap_count(1, 3, 7);
       for row in 0..SIZE {
           for column in 0..SIZE {
               print!("{} ", puzzle.start.cell(row * SIZE + column));
           }
           println!();
       }
       println!("solution {:?}, allowance {}", puzzle.solution, puzzle.allowance);
   }
   ```

   Each `{}` in the text is replaced by the next value after it, and `{:?}` prints a value the `Debug` way, which works for a whole vector. Run `cargo test print_a_puzzle -- --nocapture`:

   ```text
   running 1 test
   3 0 0 0 0 
   3 3 0 0 0 
   3 0 3 0 3 
   0 3 3 2 3 
   0 0 3 0 3 
   solution [5, 17, 19], allowance 3
   test puzzle::tests::print_a_puzzle ... ok
   ```

   Cell 18 holds a 2 because the plus of cell 17 and the plus of cell 19 both cover it.

</details>

## Recap

- A puzzle is built backwards: untap a few cells of a clear board, and tapping them forwards clears it again. A board built this way can always be cleared.
- `SplitMix64` makes numbers that look random but come from a seed, so the same seed always builds the same puzzle. `wrapping_add` wraps around on purpose, and a cast with `as` converts between number types.
- A slice, such as `&mut [usize]`, borrows a run of items from an array or a vector.
- Light chasing finds the fewest taps by trying all 1,024 top rows, because the top row forces every tap below it. Brute force would need more than a quadrillion tries.
- An `Option` holds `Some(value)` or `None`. `?` returns early on `None`, `unwrap` and `expect` panic on it, and `match` handles each case.
- `Puzzle::generate_with_tap_count` makes a puzzle with its shortest solution and an allowance of the minimum plus a little slack.

The finished code for this chapter is in [`steps/03-the-puzzles`](https://github.com/JohannesCleve/plus-out-bevy/tree/main/tutorial/steps/03-the-puzzles). If something behaves differently on your machine, compare your files with those.

> ![Pip, wink](images/pip-wink.svg)
>
> **Pip:** You can make puzzles now, but nobody can play one yet. In the next chapter a player gets a puzzle and a tap allowance, with undo, hints, a win or a loss, and stars for doing it well.
