"""Replays tutorial chapter 10 from chapter 9's step folder, in the chapter's order.

Every snippet the chapter shows is applied here as an edit, every command the
chapter runs is run here, and its output is saved to OUT/NN-name.txt, with the
work folder's path written as /path/to/plus_out and the home folder as ~.
Each stage's source files are kept in OUT/snapshots/, for the chapter check.

Every run of the game moves and clicks a virtual mouse and presses keys, with
drive.rs from this folder copied into the game for that run. The top bar
makes the page taller again, so the window is 560 by 820 points, and pictures
are 1120 by 1640 pixels. To click the right tiles, the replay asks the reader's
own rules for each board's solution, with a small program that it writes into
core/examples for a moment and removes again.

Cargo works offline and uses the step folder's Cargo.lock, so nothing is
downloaded. The build folder target/tutorial-replay is shared with the other
replays, so Bevy compiles once.

With --write-step, the reader's finished project is copied to
steps/10-the-boards-screen. Without it, the reader's files must equal that folder's.

Usage: python3 -I replay_10.py REPO OUT [--write-step]
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

REPO = pathlib.Path(sys.argv[1])
OUT = pathlib.Path(sys.argv[2])
WRITE_STEP = "--write-step" in sys.argv
WORK = OUT / "plus_out"
STEP = REPO / "tutorial/steps/10-the-boards-screen"
TARGET = REPO / "target/tutorial-replay"
DRIVE_RS = pathlib.Path(__file__).resolve().parent / "drive.rs"
shutil.rmtree(OUT, ignore_errors=True)
# shutil.copy gives every file a new timestamp. The build folder is shared, so a
# file that kept its old one could look older than another chapter's build of
# the same crate, and Cargo would run that build instead of this chapter's code.
shutil.copytree(REPO / "tutorial/steps/09-buttons-and-keys", WORK, ignore=shutil.ignore_patterns("target"),
                copy_function=shutil.copy)
TARGET.mkdir(exist_ok=True)
os.symlink(TARGET, WORK / "target")
subprocess.run(["git", "init", "-q"], cwd=WORK, check=True)
SRC = WORK / "game/src"
CORE = WORK / "core/src"
LIB, TIER, PUZZLE, PROGRESS, SESSION = (CORE / f"{name}.rs" for name in ["lib", "tier", "puzzle", "progress", "session"])
MAIN, GAME, PAGE, KEYS, BUTTONS, SCREENS, BOARDS, BANNER = (
    SRC / f"{name}.rs" for name in ["main", "game", "page", "keys", "buttons", "screens", "boards", "banner"])
ENV = dict(os.environ, CARGO_NET_OFFLINE="true")
runs = 0


def save(name, text):
    global runs
    runs += 1
    text = re.sub(r"\x1b\[[0-9;]*m", "", text)  # Bevy colours its log lines
    text = text.replace(str(WORK), "/path/to/plus_out").replace(str(pathlib.Path.home()), "~")
    (OUT / f"{runs:02d}-{name}.txt").write_text(text)


def edit(path, anchor, new, before=False):
    text = path.read_text()
    assert text.count(anchor) == 1, f"anchor not unique in {path.name}: {anchor!r}"
    path.write_text(text.replace(anchor, new + anchor if before else anchor + new))


def replace(path, old, new):
    text = path.read_text()
    assert text.count(old) == 1, f"not unique in {path.name}: {old!r}"
    path.write_text(text.replace(old, new))


def run(name, *command):
    start = time.monotonic()
    done = subprocess.run(command, cwd=WORK, capture_output=True, text=True, env=ENV)
    save(name, done.stdout + done.stderr + f"\n[replay: exit {done.returncode}, {time.monotonic() - start:.1f} s]\n")
    return done.returncode


def snapshot(name):
    """Keeps a copy of every source file as it stands, for the chapter check."""
    folder = OUT / "snapshots" / name
    folder.mkdir(parents=True)
    for path in SRC.glob("*.rs"):
        shutil.copy(path, folder / path.name)
    for path in CORE.glob("*.rs"):
        shutil.copy(path, folder / f"core-{path.name}")


def formatted():
    """Every snippet is written the way `cargo fmt` would write it."""
    done = subprocess.run(["cargo", "fmt", "--check"], cwd=WORK, capture_output=True, text=True, env=ENV)
    assert done.returncode == 0, done.stdout


def play(name, script):
    """Runs the game with `cargo run`, as the reader does, with the virtual mouse
    and keyboard following `script` (see drive.rs). Saves what the game printed.
    A `shot NAME` step saves OUT/NAME.png."""
    kept = MAIN.read_text()
    shutil.copy(DRIVE_RS, SRC / "drive.rs")
    MAIN.write_text(kept.replace("use bevy::prelude::*;\n", "use bevy::prelude::*;\n\nmod drive;\n", 1)
                    .replace("        .add_systems(Startup, spawn_camera)\n",
                             "        .add_plugins(drive::plugin)\n        .add_systems(Startup, spawn_camera)\n"))
    try:
        assert subprocess.run(["cargo", "build", "-q"], cwd=WORK, env=ENV).returncode == 0
        env = dict(ENV, DRIVE=script, SHOT_DIR=str(OUT.resolve()), WINDOW="560x820")
        done = subprocess.run(["cargo", "run"], cwd=WORK, env=env, capture_output=True, text=True, timeout=120)
        save(name, done.stdout + done.stderr + f"\n[replay: exit {done.returncode}]\n")
    finally:
        MAIN.write_text(kept)
        (SRC / "drive.rs").unlink()




def solutions(last):
    """The solution of every board up to `last`, from the reader's rules as they
    stand. A small program, written for this and removed again, prints them."""
    examples = WORK / "core/examples"
    examples.mkdir()
    (examples / "solutions.rs").write_text(SOLUTIONS_RS)
    try:
        done = subprocess.run(["cargo", "run", "-q", "-p", "plus_out_core", "--example", "solutions", "--", str(last)],
                              cwd=WORK, capture_output=True, text=True, env=ENV, check=True)
    finally:
        shutil.rmtree(examples)
    found = {}
    for line in done.stdout.splitlines():
        number, taps = line.split(" ", 1)
        found[int(number)] = json.loads(taps)
    return found


SOLUTIONS_RS = """use plus_out_core::Puzzle;

fn main() {
    let last: u32 = std::env::args().nth(1).unwrap().parse().unwrap();
    for number in 1..=last {
        println!("{number} {:?}", Puzzle::generate(number, 0).solution);
    }
}
"""

# Where tile 0's middle is in the 560 by 820 window, and the rows of buttons.
TOP = 284
BUTTONS_Y = 752
OFF = "520 800"
# The BOARDS button at the left of the top bar.
BOARDS_BUTTON = "128 68"
# The middles of the cells on the boards screen.
CELL_X = [97, 189, 280, 371, 463]
CELL_Y = [354, 410, 466]


def at(index):
    """The middle of a tile, as `x y`."""
    row, column = divmod(index, 5)
    return f"{112 + 84 * column} {TOP + 84 * row}"


def click_at(start, where):
    """Script steps that move to `where` at time `start` and click there."""
    return f"{start:.2f} move {where}, {start + 0.1:.2f} press, {start + 0.2:.2f} release"


def clear(start, taps):
    """Script steps that tap `taps` from time `start`, and the time after them."""
    steps = []
    for tap in taps:
        steps.append(click_at(start, at(tap)))
        start += 0.35
    return ", ".join(steps), start


def cell(number):
    """The middle of a cell on the boards screen, for a board of the first tier."""
    row, column = divmod(number - 1, 5)
    return f"{CELL_X[column]} {CELL_Y[row]}"


# Tiers.
TIER_A = """use std::ops::RangeInclusive;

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
"""
MOD_TIER = "mod tier;\n"
USE_TIER = "pub use tier::{BOARDS_PER_TIER, Tier};\n"

# Harder boards.
USE_TIER_IN_PUZZLE = "use crate::tier::{BOARDS_PER_TIER, Tier};\n"
TIER_STARTS = """/// The tap count of the first and of the last board in each of the first
/// ten tiers.
const TIER_START: [usize; 10] = [3, 4, 6, 7, 8, 9, 10, 11, 12, 13];
const TIER_END: [usize; 10] = [5, 7, 8, 9, 10, 11, 12, 13, 14, 15];

"""
GENERATE = """    /// Builds board `number` from `seed`, as hard as the difficulty ramp
    /// says that board should be.
    pub fn generate(number: u32, seed: u64) -> Puzzle {
        Puzzle::generate_with_tap_count(number, tap_count_for_board(number), seed)
    }

"""
RAMP = """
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
"""
RAMP_TESTS = """    #[test]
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

"""
USE_PUZZLE_OLD = "pub use puzzle::{MINIMUM_TAP_COUNT, Puzzle, slack_for_minimum};\n"
USE_PUZZLE_NEW = "pub use puzzle::{MINIMUM_TAP_COUNT, Puzzle, slack_for_minimum, tap_count_for_board};\n"
USE_CORE_9 = "use plus_out_core::{Hint, MINIMUM_TAP_COUNT, Puzzle, Session, Status};\n"
USE_CORE_B = "use plus_out_core::{Hint, Puzzle, Session, Status};\n"
BOARD_OLD = """/// Board `number` from seed 0. Every board is built from as few taps as board 1.
fn board(number: u32) -> Puzzle {
    Puzzle::generate_with_tap_count(number, MINIMUM_TAP_COUNT, 0)
}
"""
BOARD_NEW = """/// Board `number` from seed 0, as hard as the difficulty ramp makes it.
fn board(number: u32) -> Puzzle {
    Puzzle::generate(number, 0)
}
"""

# The progress book.
UNION = """
    /// Every star that either `self` or `other` holds.
    pub fn union(self, other: Stars) -> Stars {
        Stars {
            no_undo: self.no_undo || other.no_undo,
            par: self.par || other.par,
        }
    }
"""
PROGRESS_C = """use std::collections::BTreeMap;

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
"""
MOD_PROGRESS = "mod progress;\n"
USE_PROGRESS = "pub use progress::{ProgressBook, STARS_TO_UNLOCK};\n"

# Wins go in the book.
USE_CORE_D = "use plus_out_core::{Hint, ProgressBook, Puzzle, Session, Status, Tier};\n"
NEXT_BOARD_OLD = """    /// After a win, put the next board on the table.
    NextBoard,
"""
NEXT_BOARD_NEW = """    /// After a win, put the first board that isn't cleared yet on the table.
    NextBoard,
    /// Put this board on the table: a cleared one, or the next to clear.
    Play(u32),
"""
DEALT = """
/// A different board came onto the table.
#[derive(Event, Clone, Copy)]
pub struct Dealt {
    /// `Some` when the player went from the last board of one tier straight
    /// on to the first board of the next.
    pub new_tier: Option<Tier>,
}
"""
BOOK_FIELD = """    /// Every cleared board and its best stars.
    book: ProgressBook,
"""
BOOK_DEFAULT = "            book: ProgressBook::default(),\n"
BOOK_GETTER = """
    pub fn book(&self) -> &ProgressBook {
        &self.book
    }
"""
FRONTIER_OPEN = """        // Whether the tier of the first board that isn't cleared yet is open.
        let frontier_open = self.book.locked_frontier_tier().is_none();
"""
ALLOWS_NEXT_OLD = "            Action::NextBoard => status == Status::Won,\n"
ALLOWS_NEXT_NEW = """            Action::NextBoard => status == Status::Won && frontier_open,
            Action::Play(number) => {
                let cleared = self.book.best_for(number).is_some();
                let next = number == self.book.frontier() && frontier_open;
                number != self.session.puzzle().number && (cleared || next)
            }
"""
TAP_OLD = """            Action::Tap(index) => {
                self.session.tap(index);
            }
"""
TAP_NEW = """            Action::Tap(index) => {
                self.session.tap(index);
                // Only a win goes in the book, so every other tap changes nothing.
                self.book.record(&self.session);
            }
"""
CHANGE_NEXT_OLD = """            Action::NextBoard => {
                let next = self.session.puzzle().number + 1;
                self.session = Session::new(board(next));
            }
"""
CHANGE_NEXT_NEW = """            Action::NextBoard => self.session = Session::new(board(self.book.frontier())),
            Action::Play(number) => self.session = Session::new(board(number)),
"""
APPLY_OLD = """/// Carries out a request, if the game allows it. The only code that changes
/// the game.
fn apply(action: On<Action>, mut game: ResMut<Game>) {
    // `allows` only reads, so asking doesn't mark `Game` as changed. A
    // refused request changes nothing, and nothing gets painted again.
    if game.allows(*action) {
        game.change(*action);
    }
}
"""
APPLY_NEW = """/// Carries out a request, if the game allows it. The only code that changes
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
"""
AFTER_OLD = """    /// The game after `actions`, each sent to `apply` as a click would.
    pub fn after(actions: &[Action]) -> Game {
        let mut world = World::new();
        world.init_resource::<Game>();
        world.add_observer(apply);
        for &action in actions {
            world.trigger(action);
        }
        world.remove_resource::<Game>().unwrap()
    }
"""
AFTER_NEW = """    /// A world with a new game in it, and `apply` to change it.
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
"""
TESTS_USE_OLD = "    use super::testing::after;\n"
TESTS_USE_NEW = "    use super::testing::{after, cleared_up_to};\n"
BOOK_TESTS = """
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
"""

# A second screen.
SCREENS_E = """//! Which screen is in front, and every way to change it. `NextState` is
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
"""
MOD_SCREENS = "mod screens;\n"
PLUGIN_CONTROLS = "        .add_plugins((buttons::plugin, controls::plugin))\n"
PLUGIN_SCREENS = "        .add_plugins(screens::plugin)\n"
KEYS_PLUGIN_OLD = "    app.add_systems(Update, press_key);\n"
KEYS_PLUGIN_NEW = "    app.add_systems(Update, press_key.run_if(in_state(Screen::Playing)));\n"
USE_SCREEN = "use crate::screens::Screen;\n"
INIT_STATE = "    app.init_state::<Screen>()\n"

# The boards screen.
AREA_OLD = """pub enum Area {
    Stats,
"""
AREA_NEW = """pub enum Area {
    TopBar,
    Stats,
"""
THIRD = """/// A slot one third of the page wide, at one `side` of its row. A button in
/// it is as wide as each of the three buttons under the board.
pub fn third(area: Area, side: JustifySelf) -> Node {
    Node {
        display: Display::Grid,
        grid_template_columns: RepeatedGridTrack::px(1, THIRD),
        justify_self: side,
        ..self::area(area)
    }
}

"""
BOARDS_F = """//! The boards screen: the fifteen boards of one tier, and buttons to turn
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
"""
BOARDS_TESTS = """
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
"""
MOD_BOARDS = "mod boards;\n"
PLUGIN_SCREENS_BOARDS = "        .add_plugins((screens::plugin, boards::plugin))\n"

# A banner for a new tier.
PLAIN = """/// A button that draws nothing at all. Whatever it's put on can be clicked.
pub fn plain() -> impl Bundle {
    (Button, Hovered::default())
}

"""
BANNER_G = """//! The banner that greets a new tier, "TIER 2" over "DEEP". It comes up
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
"""
MOD_BANNER = "mod banner;\n"
PLUGIN_ALL_SCREENS = "        .add_plugins((screens::plugin, boards::plugin, banner::plugin))\n"
TIERS_OF_15 = "pub const BOARDS_PER_TIER: u32 = 15;\n"
TIERS_OF_3 = "pub const BOARDS_PER_TIER: u32 = 3;\n"
SET_IF_DIFFERENT = """fn play_after_deal(_dealt: On<Dealt>, mut next: ResMut<NextState<Screen>>) {
    next.set_if_different(Screen::Playing);
"""
SET = """fn play_after_deal(_dealt: On<Dealt>, mut next: ResMut<NextState<Screen>>) {
    next.set(Screen::Playing);
"""

# Make it yours.
TIERS_OF_10 = "pub const BOARDS_PER_TIER: u32 = 10;\n"
SKIP_PLUGIN_OLD = "        .add_systems(Update, time_out);\n"
SKIP_PLUGIN_NEW = "        .add_systems(Update, (time_out, skip_banner));\n"
SKIP_BANNER = """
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
"""


def add_test(path, test):
    """Adds `test` at the end of the `tests` module, which ends the file."""
    text = path.read_text()
    assert text.endswith("    }\n}\n")
    path.write_text(text[:-2] + test + "}\n")


# Tiers.
TIER.write_text(TIER_A)
edit(LIB, "mod solver;\n", MOD_TIER)
edit(LIB, "pub use solver::minimum_solution;\n", USE_TIER)
formatted()
run("test-tier", "cargo", "test", "tier")
snapshot("a-tier")

# Harder boards.
edit(PUZZLE, "use crate::solver::minimum_solution;\n", USE_TIER_IN_PUZZLE)
edit(PUZZLE, "/// How many boards to try before settling for the best one so far.\n", TIER_STARTS, before=True)
edit(PUZZLE, "    /// Builds board `number` from `seed` by tapping", GENERATE, before=True)
edit(PUZZLE, "    if minimum <= 4 { 0 } else { (minimum - 2) / 3 }\n}\n", RAMP)
edit(PUZZLE, "    #[test]\n    fn slack_is_exact", RAMP_TESTS, before=True)
replace(LIB, USE_PUZZLE_OLD, USE_PUZZLE_NEW)
replace(GAME, USE_CORE_9, USE_CORE_B)
replace(GAME, BOARD_OLD, BOARD_NEW)
formatted()
run("test-puzzle", "cargo", "test", "puzzle")
snapshot("b-ramp")

# The progress book.
edit(SESSION, "        count\n    }\n", UNION)
PROGRESS.write_text(PROGRESS_C)
edit(LIB, "mod board;\n", MOD_PROGRESS)
edit(LIB, "pub use board::{Board, CELL_COUNT, MODULUS, SIZE};\n", USE_PROGRESS)
formatted()
run("test-progress", "cargo", "test", "progress")
snapshot("c-progress")

# Wins go in the book.
replace(GAME, USE_CORE_B, USE_CORE_D)
replace(GAME, NEXT_BOARD_OLD, NEXT_BOARD_NEW)
edit(GAME, "    Play(u32),\n}\n", DEALT)
edit(GAME, "    hint: Option<Hint>,\n", BOOK_FIELD)
edit(GAME, "            hint: None,\n", BOOK_DEFAULT)
edit(GAME, "    pub fn hint(&self) -> Option<Hint> {\n        self.hint\n    }\n", BOOK_GETTER)
edit(GAME, "        let status = self.session.status();\n", FRONTIER_OPEN)
replace(GAME, ALLOWS_NEXT_OLD, ALLOWS_NEXT_NEW)
replace(GAME, TAP_OLD, TAP_NEW)
replace(GAME, CHANGE_NEXT_OLD, CHANGE_NEXT_NEW)
replace(GAME, APPLY_OLD, APPLY_NEW)
formatted()
run("build-book", "cargo", "build")
replace(GAME, AFTER_OLD, AFTER_NEW)
replace(GAME, TESTS_USE_OLD, TESTS_USE_NEW)
add_test(GAME, BOOK_TESTS)
formatted()
run("test-book", "cargo", "test", "-p", "plus_out")
snapshot("d-book")

# A second screen.
SCREENS.write_text(SCREENS_E)
edit(MAIN, "mod page;\n", MOD_SCREENS)
edit(MAIN, PLUGIN_CONTROLS, PLUGIN_SCREENS)
replace(KEYS, KEYS_PLUGIN_OLD, KEYS_PLUGIN_NEW)
edit(KEYS, "use crate::game::Action;\n", USE_SCREEN)
formatted()
run("build-screens", "cargo", "build")
snapshot("e-screens")

# The boards screen.
replace(PAGE, AREA_OLD, AREA_NEW)
edit(PAGE, "pub fn plugin(app: &mut App) {\n", THIRD, before=True)
BOARDS.write_text(BOARDS_F)
edit(MAIN, "mod board;\n", MOD_BOARDS)
replace(MAIN, PLUGIN_SCREENS, PLUGIN_SCREENS_BOARDS)
formatted()
run("build-boards", "cargo", "build")
snapshot("f-boards")
first = solutions(4)
taps1, t = clear(2.6, first[1])
script = [f"2 move {OFF}", "2.3 shot 10-top-bar", taps1, f"{t:.2f} key KeyN"]
script += [f"{t + 0.5:.2f} key KeyH"]
taps2, t = clear(t + 1, first[2])
script += [taps2, f"{t:.2f} key KeyN"]
taps3, t = clear(t + 0.5, first[3])
script += [taps3, f"{t:.2f} key KeyN", click_at(t + 0.6, BOARDS_BUTTON), f"{t + 1:.2f} move {OFF}",
           f"{t + 1.6:.2f} shot 10-boards", click_at(t + 2, cell(2)), f"{t + 2.4:.2f} move {OFF}",
           f"{t + 3:.2f} shot x-replay-two", f"{t + 3.3:.2f} key KeyB", f"{t + 4:.2f} shot x-boards-replay",
           f"{t + 4.3:.2f} key Escape", f"{t + 5:.2f} shot x-boards-closed", f"{t + 5.3:.2f} quit"]
play("play-boards", ", ".join(script))
BOARDS.write_text(BOARDS.read_text() + BOARDS_TESTS)
formatted()
run("test-boards", "cargo", "test", "boards::")
snapshot("g-boards-tests")
replace(SCREENS, INIT_STATE + "        .add_observer(go_to)", "    app\n        .add_observer(go_to)")
play("play-no-state", "3 quit")
replace(SCREENS, "    app\n        .add_observer(go_to)", INIT_STATE + "        .add_observer(go_to)")

# A banner for a new tier.
edit(BUTTONS, "/// The fill, the border", PLAIN, before=True)
BANNER.write_text(BANNER_G)
edit(MAIN, "mod board;\n", MOD_BANNER, before=True)
replace(MAIN, PLUGIN_SCREENS_BOARDS, PLUGIN_ALL_SCREENS)
formatted()
run("build-banner", "cargo", "build")
snapshot("h-banner")


def tier_of_three_script(name, end):
    """Clears the three boards of a tier of three and presses N, then `end`."""
    found = solutions(3)
    steps, t = [], 2.5
    for number in 1, 2, 3:
        taps, t = clear(t, found[number])
        steps += [taps, f"{t:.2f} key KeyN"]
        t += 0.5
    return ", ".join(steps + [end(t)])


replace(TIER, TIERS_OF_15, TIERS_OF_3)
play("play-banner", tier_of_three_script("banner", lambda t: f"{t - 0.2:.2f} shot 10-banner, "
                                         f"{t + 3:.2f} shot x-banner-gone, {t + 3.3:.2f} quit"))
replace(SCREENS, SET_IF_DIFFERENT, SET)
play("play-set", tier_of_three_script("set", lambda t: f"{t - 0.2:.2f} shot x-set, {t + 0.3:.2f} quit"))
replace(SCREENS, SET, SET_IF_DIFFERENT)
replace(TIER, TIERS_OF_3, TIERS_OF_15)

# Tidy up.
run("fmt-check", "cargo", "fmt", "--check")
run("clippy", "cargo", "clippy")
run("test", "cargo", "test")

FILES = ["Cargo.toml", "Cargo.lock", "core/src/lib.rs", "core/src/tier.rs", "core/src/puzzle.rs",
         "core/src/progress.rs", "core/src/session.rs", "game/Cargo.toml", "game/src/main.rs",
         "game/src/game.rs", "game/src/theme.rs", "game/src/page.rs", "game/src/board.rs", "game/src/input.rs",
         "game/src/hud.rs", "game/src/keys.rs", "game/src/hint.rs", "game/src/buttons.rs", "game/src/controls.rs",
         "game/src/screens.rs", "game/src/boards.rs", "game/src/banner.rs",
         "game/assets/fonts/Fredoka-Variable.ttf", "game/assets/fonts/OFL.txt"]
if WRITE_STEP:
    shutil.rmtree(STEP, ignore_errors=True)
    shutil.copytree(WORK, STEP, ignore=shutil.ignore_patterns("target", ".git"), symlinks=True)
    print("wrote", STEP)
for name in FILES:
    print(name, "matches the step folder:", (WORK / name).read_bytes() == (STEP / name).read_bytes())

# Make it yours, both answers, then put the files back.
replace(TIER, TIERS_OF_15, TIERS_OF_10)
run("challenge-tiers-of-ten", "cargo", "test", "--no-fail-fast")
replace(TIER, TIERS_OF_10, TIERS_OF_15)
kept_banner = BANNER.read_text()
replace(BANNER, SKIP_PLUGIN_OLD, SKIP_PLUGIN_NEW)
BANNER.write_text(BANNER.read_text() + SKIP_BANNER)
formatted()
run("challenge-skip-clippy", "cargo", "clippy")
replace(TIER, TIERS_OF_15, TIERS_OF_3)
play("play-skip", tier_of_three_script("skip", lambda t: f"{t + 0.3:.2f} key Escape, {t + 0.8:.2f} shot x-skipped, "
                                       f"{t + 1.1:.2f} quit"))
replace(TIER, TIERS_OF_3, TIERS_OF_15)
BANNER.write_text(kept_banner)
