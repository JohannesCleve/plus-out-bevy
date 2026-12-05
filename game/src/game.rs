//! The game on the table. Owns the rules session and is the only module
//! that can change it. The same goes for the progress book, the record of
//! every cleared board.
//!
//! Everyone else:
//!   - asks for a change with `commands.trigger(Action::..)`,
//!   - asks `game.allows(action)` to know whether a button should be live,
//!   - reads state from `Res<Game>`, in systems that run when
//!     `resource_changed::<Game>` is true.
//!
//! `apply` also announces two moments as events: `Tapped` after every tap
//! it accepted, and `Dealt` when a different board comes onto the table.
//!
//! Hides:
//!   - what the player may do right now,
//!   - how long a hint stays valid,
//!   - recording wins, and the star gate in front of each tier,
//!   - parking the frontier board while a cleared board is replayed,
//!   - how a seed makes a puzzle.

use bevy::prelude::*;
use plus_out_core::{CELL_COUNT, Hint, ProgressBook, Puzzle, Session, Status, TapOutcome, Tier};

/// A request to change the game. The whole write interface of this module.
///
/// A request the game does not allow right now (a tap after the win, an
/// undo with no history) changes nothing. `Game::allows` says which those are.
#[derive(Event, Clone, Copy, Debug, PartialEq, Eq)]
pub enum Action {
    /// Tap the cell with this index (row * 5 + column).
    Tap(usize),
    Undo,
    Hint,
    /// Start the board on the table again. Also "retry" and "try again".
    Restart,
    /// After a win: go to the frontier board. Refused while its tier is locked.
    NextBoard,
    /// Bring this board to the table: a replay of a cleared board, or the frontier.
    Play(u32),
}

/// A tap was accepted.
///
/// `self.0.status` says whether this tap won or lost the board. When it is
/// `Won`, the win is already in the book by the time any observer runs.
#[derive(Event, Clone, Debug, PartialEq, Eq)]
pub struct Tapped(pub TapOutcome);

/// A different board came onto the table. Not sent for a restart.
#[derive(Event, Clone, Copy, Debug, PartialEq, Eq)]
pub struct Dealt {
    /// `Some` when the player walked from the last board of one tier straight
    /// into the first board of the next.
    pub new_tier: Option<Tier>,
}

/// All rules state of the running game. Its fields are private, so no
/// other module can change it.
///
/// Invariant: `hint` is `Some` only while the session is being played, and
/// only for the exact position it was asked for.
///
/// Invariant: a won `session` is always recorded in `book`.
///
/// Invariant: `parked` is `Some` only while the table holds a board that is
/// not the frontier. The parked session is the unfinished frontier board.
///
/// Invariant: the board on the table is the frontier board, or a cleared
/// board played from the puzzle the book holds for it.
#[derive(Resource)]
pub struct Game {
    session: Session,
    /// Makes every board that is not in the book yet.
    seed: u64,
    parked: Option<Session>,
    book: ProgressBook,
    hint: Option<Hint>,
    /// Written only by a winning tap. `new_best()` reads it only while the
    /// board is won, so a value left from an earlier board is never seen.
    new_best: bool,
}

impl Default for Game {
    /// Seed 0, so every reader of the tutorial sees the same boards.
    fn default() -> Game {
        Game::new(0)
    }
}

impl Game {
    /// Board 1 on the table.
    pub fn new(seed: u64) -> Game {
        Game {
            session: Session::new(Puzzle::generate(1, seed)),
            seed,
            parked: None,
            book: ProgressBook::new(),
            hint: None,
            new_best: false,
        }
    }

    /// A saved game put back together. `None` when the parts break one of
    /// the invariants above, which the rules crate cannot see while it checks
    /// each part alone.
    ///
    /// A win that comes back this way is not news, so `new_best()` is false.
    pub fn from_parts(
        seed: u64,
        session: Session,
        parked: Option<Session>,
        book: ProgressBook,
    ) -> Option<Game> {
        let number = session.puzzle().number;
        let frontier = book.frontier();
        let from_the_book = book
            .record_for(number)
            .is_some_and(|record| record.puzzle == *session.puzzle());
        if number != frontier && !from_the_book {
            return None;
        }
        if let Some(stars) = session.stars() {
            let held = book
                .best_for(number)
                .is_some_and(|best| best.union(stars) == best);
            if !held {
                return None;
            }
        }
        if let Some(parked) = &parked {
            let unfinished_frontier =
                parked.puzzle().number == frontier && parked.status() != Status::Won;
            if number == frontier || !unfinished_frontier {
                return None;
            }
        }
        Some(Game {
            session,
            seed,
            parked,
            book,
            hint: None,
            new_best: false,
        })
    }

    pub fn session(&self) -> &Session {
        &self.session
    }

    /// Every cleared board and its best stars.
    pub fn book(&self) -> &ProgressBook {
        &self.book
    }

    /// The hint to show right now, if any.
    pub fn hint(&self) -> Option<Hint> {
        self.hint
    }

    pub fn seed(&self) -> u64 {
        self.seed
    }

    pub fn parked(&self) -> Option<&Session> {
        self.parked.as_ref()
    }

    /// Whether the win on the table earned a star this board did not have.
    pub fn new_best(&self) -> bool {
        self.new_best && self.session.status() == Status::Won
    }

    /// The tier the player must earn stars for before `NextBoard` works.
    ///
    /// `None` when nothing is locked, and also while the frontier board is on
    /// the table: a board once dealt stays playable.
    /// The same holds while it is parked.
    pub fn locked_tier(&self) -> Option<Tier> {
        if self.session.puzzle().number == self.book.frontier() {
            return None;
        }
        if self.parked.is_some() {
            return None;
        }
        self.book.locked_frontier_tier()
    }

    /// Whether `action` would change the game right now.
    ///
    /// The one statement of what the player may do. `apply` refuses whatever
    /// this refuses, and `controls.rs` greys its buttons out from the same
    /// answer, so a button can never offer what the game would turn down.
    /// `boards.rs` does the same for the cells of the boards screen.
    pub fn allows(&self, action: Action) -> bool {
        let playing = self.session.status() == Status::Playing;
        match action {
            Action::Tap(index) => playing && index < CELL_COUNT,
            Action::Undo => self.session.can_undo(),
            Action::Hint => playing && !matches!(self.hint, Some(Hint::Tap(_))),
            Action::Restart => !self.session.history().is_empty(),
            Action::NextBoard => {
                self.session.status() == Status::Won && self.locked_tier().is_none()
            }
            Action::Play(number) => {
                let cleared = self.book.record_for(number).is_some();
                let open = number == self.book.frontier() && self.locked_tier().is_none();
                number != self.session.puzzle().number && (cleared || open)
            }
        }
    }

    // Private from here. `apply` is the only caller, and it has asked
    // `allows` first, so these do not check again.

    /// The only way a win gets into the book.
    fn tap(&mut self, index: usize) -> Option<TapOutcome> {
        self.hint = None;
        let outcome = self.session.tap(index);
        if self.session.status() == Status::Won {
            self.new_best = self.book.record(&self.session);
        }
        outcome
    }

    fn undo(&mut self) {
        self.hint = None;
        self.session.undo();
    }

    /// `Hint::OffTrack` is kept too, so `hint.rs` can show the note.
    fn request_hint(&mut self) {
        self.hint = self.session.request_hint();
    }

    fn restart(&mut self) {
        self.hint = None;
        self.session.restart();
    }

    /// Deals the frontier board. `new_tier` is set when that walks from the
    /// last board of one tier into the first board of the next.
    fn next_board(&mut self) -> Dealt {
        let from = self.session.puzzle().number;
        let to = self.book.frontier();
        self.deal(to);
        let tier = Tier::for_board(to);
        let walked_in = from + 1 == to && tier != Tier::for_board(from);
        Dealt {
            new_tier: if walked_in { Some(tier) } else { None },
        }
    }

    fn play(&mut self, number: u32) -> Dealt {
        self.deal(number);
        Dealt { new_tier: None }
    }

    /// Puts board `number` on the table: the parked session if it is that
    /// board, the puzzle from the book for a replay, or else a new puzzle.
    /// An unfinished frontier board that leaves the table is parked.
    fn deal(&mut self, number: u32) {
        let unparked = self
            .parked
            .take_if(|parked| parked.puzzle().number == number);
        let next = if let Some(session) = unparked {
            session
        } else if let Some(record) = self.book.record_for(number) {
            Session::new(record.puzzle.clone())
        } else {
            Session::new(Puzzle::generate(number, self.seed))
        };
        let leaving = std::mem::replace(&mut self.session, next);
        // The frontier board is never won: a win moves the frontier on.
        if leaving.puzzle().number == self.book.frontier() {
            self.parked = Some(leaving);
        }
        self.hint = None;
    }
}

/// The single writer. Every change to `Game` in the whole crate happens here.
fn apply(action: On<Action>, mut game: ResMut<Game>, mut commands: Commands) {
    // Asking only reads `game`. Bevy marks a resource as changed when it is
    // borrowed mutably, so a refused request repaints nothing.
    if !game.allows(*action) {
        return;
    }
    match *action {
        Action::Tap(index) => {
            if let Some(outcome) = game.tap(index) {
                commands.trigger(Tapped(outcome));
            }
        }
        Action::Undo => game.undo(),
        Action::Hint => game.request_hint(),
        Action::Restart => game.restart(),
        Action::NextBoard => commands.trigger(game.next_board()),
        Action::Play(number) => commands.trigger(game.play(number)),
    }
}

pub fn plugin(app: &mut App) {
    app.init_resource::<Game>().add_observer(apply);
}

/// Plays requests through the real `apply`, the way the running game does.
#[cfg(test)]
pub mod testing {
    use super::*;

    /// A world with a fresh `Game` and the `apply` observer, and nothing else.
    pub fn table() -> World {
        let mut world = World::new();
        world.insert_resource(Game::default());
        world.add_observer(apply);
        world
    }

    /// Sends one request, then runs what the observers queued, such as
    /// `Dealt`. In the running game Bevy does that second step itself,
    /// because a request arrives there as a command.
    pub fn send(world: &mut World, action: Action) {
        world.trigger(action);
        world.flush();
    }

    /// The game after sending `actions` one by one.
    pub fn after(actions: &[Action]) -> Game {
        let mut world = table();
        for &action in actions {
            world.trigger(action);
        }
        world
            .remove_resource::<Game>()
            .expect("the table holds a game")
    }

    /// Taps that clear the board a fresh game starts on.
    pub fn winning_taps() -> Vec<Action> {
        let puzzle = Game::default().session().puzzle().clone();
        puzzle.solution.into_iter().map(Action::Tap).collect()
    }

    /// Taps that never clear that board, until the allowance runs out.
    pub fn failing_taps() -> Vec<Action> {
        let mut session = Game::default().session().clone();
        let mut taps = Vec::new();
        while session.status() == Status::Playing {
            let Some(index) = (0..CELL_COUNT).find(|&index| {
                let mut trial = session.clone();
                trial.tap(index);
                trial.status() != Status::Won
            }) else {
                break;
            };
            session.tap(index);
            taps.push(Action::Tap(index));
        }
        taps
    }

    /// Clears the board on the table and earns `stars`, from 1 to 3.
    /// A hint costs the par star and an undo the no-undo star.
    pub fn clear(world: &mut World, stars: usize) {
        if stars < 3 {
            send(world, Action::Hint);
        }
        if stars < 2 {
            let session = world.resource::<Game>().session().clone();
            let wasted = (0..CELL_COUNT)
                .find(|&index| {
                    let mut trial = session.clone();
                    trial.tap(index);
                    trial.status() != Status::Won
                })
                .expect("some tap does not clear the board");
            send(world, Action::Tap(wasted));
            send(world, Action::Undo);
        }
        let solution = world.resource::<Game>().session().puzzle().solution.clone();
        for index in solution {
            send(world, Action::Tap(index));
        }
    }

    /// Clears boards 1 to `last` one after another, each earning `stars`.
    /// The won board `last` stays on the table.
    pub fn clear_up_to(world: &mut World, last: u32, stars: usize) {
        clear(world, stars);
        for _ in 1..last {
            send(world, Action::NextBoard);
            clear(world, stars);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::testing::{after, clear, clear_up_to, failing_taps, send, table, winning_taps};
    use super::*;

    #[test]
    fn refuses_a_tap_after_the_win() {
        let game = after(&winning_taps());
        assert_eq!(game.session().status(), Status::Won);
        assert!(!game.allows(Action::Tap(0)));
    }

    #[test]
    fn refuses_an_undo_on_a_fresh_board() {
        assert!(!Game::default().allows(Action::Undo));
    }

    #[test]
    fn refuses_an_undo_after_the_win() {
        let game = after(&winning_taps());
        assert!(!game.session().history().is_empty());
        assert!(!game.allows(Action::Undo));
    }

    #[test]
    fn accepts_an_undo_after_failing() {
        let game = after(&failing_taps());
        assert_eq!(game.session().status(), Status::Failed);
        assert!(game.allows(Action::Undo));
    }

    #[test]
    fn refuses_a_hint_while_a_tap_hint_is_showing() {
        let game = after(&[Action::Hint]);
        assert!(matches!(game.hint(), Some(Hint::Tap(_))));
        assert!(!game.allows(Action::Hint));
    }

    #[test]
    fn a_tap_clears_the_hint() {
        let hinted = after(&[Action::Hint]);
        let Some(Hint::Tap(index)) = hinted.hint() else {
            panic!("a fresh board has a hint to give");
        };
        let game = after(&[Action::Hint, Action::Tap(index)]);
        assert_eq!(game.session().history(), [index]);
        assert_eq!(game.hint(), None);
    }

    #[test]
    fn a_refused_request_leaves_the_game_untouched() {
        let mut world = table();
        for action in winning_taps() {
            world.trigger(action);
        }
        let before = world.resource::<Game>().session().clone();
        let changed = world.resource_ref::<Game>().last_changed();
        // A later tick, so a write below could not hide behind the last tap's.
        world.increment_change_tick();

        world.trigger(Action::Undo);
        world.trigger(Action::Tap(0));
        world.trigger(Action::Hint);

        assert_eq!(*world.resource::<Game>().session(), before);
        assert_eq!(world.resource::<Game>().hint(), None);
        assert_eq!(world.resource_ref::<Game>().last_changed(), changed);
    }

    /// Every `Dealt` the table announced, in order.
    #[derive(Resource, Default)]
    struct Heard(Vec<Dealt>);

    fn hear(dealt: On<Dealt>, mut heard: ResMut<Heard>) {
        heard.0.push(*dealt);
    }

    /// A table with a second observer that writes down every `Dealt`.
    fn listening_table() -> World {
        let mut world = table();
        world.init_resource::<Heard>();
        world.add_observer(hear);
        world
    }

    #[test]
    fn new_best_is_news_only_for_a_win_that_earned_a_star() {
        let mut world = table();
        clear(&mut world, 2);
        assert!(world.resource::<Game>().new_best(), "a first clear");

        send(&mut world, Action::Restart);
        assert!(!world.resource::<Game>().new_best(), "nothing is won");

        clear(&mut world, 1);
        assert!(!world.resource::<Game>().new_best(), "one star after two");

        send(&mut world, Action::Restart);
        clear(&mut world, 3);
        assert!(world.resource::<Game>().new_best(), "the par star is new");
    }

    #[test]
    fn refuses_next_board_before_a_win() {
        assert!(!Game::default().allows(Action::NextBoard));
        assert!(!after(&[Action::Tap(0)]).allows(Action::NextBoard));
        assert!(!after(&failing_taps()).allows(Action::NextBoard));
    }

    #[test]
    fn the_winning_tap_records_the_board_once() {
        let mut world = table();
        let mut taps = winning_taps();
        let last = taps.pop().expect("a board takes at least one tap");
        for tap in taps {
            send(&mut world, tap);
        }
        assert!(world.resource::<Game>().book.records().is_empty());

        send(&mut world, last);
        let game = world.resource::<Game>();
        assert_eq!(game.book.records().len(), 1);
        assert_eq!(game.book.best_for(1), game.session().stars());
        assert_eq!(game.book.frontier(), 2);
    }

    #[test]
    fn next_board_after_board_one_deals_board_two() {
        let mut world = listening_table();
        clear(&mut world, 3);
        send(&mut world, Action::NextBoard);

        let game = world.resource::<Game>();
        assert_eq!(game.session().puzzle().number, 2);
        assert!(game.session().history().is_empty());
        assert_eq!(world.resource::<Heard>().0, [Dealt { new_tier: None }]);
    }

    #[test]
    fn walking_into_tier_two_with_enough_stars_names_it() {
        let mut world = listening_table();
        clear_up_to(&mut world, 15, 3);
        assert_eq!(world.resource::<Game>().locked_tier(), None);
        send(&mut world, Action::NextBoard);

        assert_eq!(world.resource::<Game>().session().puzzle().number, 16);
        let heard = &world.resource::<Heard>().0;
        assert_eq!(heard.len(), 15);
        assert!(heard[..14].iter().all(|dealt| dealt.new_tier.is_none()));
        assert_eq!(heard[14].new_tier, Some(Tier { index: 1 }));
        assert_eq!(heard[14].new_tier.map(|tier| tier.number()), Some(2));
    }

    #[test]
    fn too_few_stars_keep_tier_two_locked() {
        let mut world = listening_table();
        clear_up_to(&mut world, 15, 1);
        let game = world.resource::<Game>();
        assert_eq!(game.session().status(), Status::Won);
        assert_eq!(game.locked_tier(), Some(Tier { index: 1 }));
        assert!(!game.allows(Action::NextBoard));

        send(&mut world, Action::NextBoard);
        assert_eq!(world.resource::<Game>().session().puzzle().number, 15);
        assert_eq!(world.resource::<Heard>().0.len(), 14);
    }

    /// Board 16 on the table with only 15 stars in tier 1. No request reaches
    /// this, because a tier never closes once it is open. It stands for a
    /// board that was dealt under rules that have changed since.
    fn frontier_dealt_before_the_gate() -> World {
        let mut world = table();
        clear_up_to(&mut world, 15, 1);
        world.resource_mut::<Game>().session = Session::new(Puzzle::generate(16, 0));
        world
    }

    #[test]
    fn the_frontier_board_on_the_table_is_never_locked() {
        let world = frontier_dealt_before_the_gate();
        let game = world.resource::<Game>();
        assert!(!game.book.is_unlocked(Tier { index: 1 }));
        assert_eq!(game.locked_tier(), None);
    }

    #[test]
    fn the_parked_frontier_is_never_locked() {
        let mut world = frontier_dealt_before_the_gate();
        send(&mut world, Action::Play(3));
        let game = world.resource::<Game>();
        assert_eq!(game.session().puzzle().number, 3);
        assert!(game.parked.is_some());
        assert_eq!(game.locked_tier(), None);
        assert!(game.allows(Action::Play(16)));

        send(&mut world, Action::Play(16));
        assert_eq!(world.resource::<Game>().session().puzzle().number, 16);
    }

    #[test]
    fn refuses_play_beyond_the_frontier() {
        assert!(!Game::default().allows(Action::Play(2)));
        let game = after(&winning_taps());
        assert!(game.allows(Action::Play(2)));
        assert!(!game.allows(Action::Play(3)));
    }

    #[test]
    fn refuses_play_of_the_board_on_the_table() {
        assert!(!Game::default().allows(Action::Play(1)));
        assert!(!after(&winning_taps()).allows(Action::Play(1)));
    }

    #[test]
    fn refuses_play_of_the_frontier_behind_a_locked_tier() {
        let mut world = table();
        clear_up_to(&mut world, 15, 1);
        let game = world.resource::<Game>();
        assert_eq!(game.book.frontier(), 16);
        assert!(!game.allows(Action::Play(16)));
        assert!(game.allows(Action::Play(14)));
    }

    #[test]
    fn a_replay_is_the_puzzle_in_the_book() {
        let mut world = table();
        clear(&mut world, 3);
        let cleared = world.resource::<Game>().session().puzzle().clone();
        // Another seed makes another board 1, as a change to the generator would.
        world.resource_mut::<Game>().seed = 1;
        assert_ne!(Puzzle::generate(1, 1), cleared);

        send(&mut world, Action::NextBoard);
        send(&mut world, Action::Play(1));
        assert_eq!(world.resource::<Game>().session().puzzle(), &cleared);
    }

    /// Board 2 on the table with one tap made, after clearing board 1.
    fn one_tap_into_board_two() -> World {
        let mut world = listening_table();
        clear(&mut world, 3);
        send(&mut world, Action::NextBoard);
        send(&mut world, Action::Tap(0));
        world
    }

    #[test]
    fn a_replay_parks_the_frontier_and_play_brings_it_back() {
        let mut world = one_tap_into_board_two();
        let unfinished = world.resource::<Game>().session().clone();

        send(&mut world, Action::Play(1));
        let game = world.resource::<Game>();
        assert_eq!(game.session().puzzle(), &game.book.records()[&1].puzzle);
        assert!(game.session().history().is_empty());
        assert_eq!(game.parked.as_ref(), Some(&unfinished));

        send(&mut world, Action::Play(2));
        let game = world.resource::<Game>();
        assert_eq!(game.session(), &unfinished);
        assert_eq!(game.parked, None);
        let heard = &world.resource::<Heard>().0;
        assert_eq!(heard[1..], [Dealt { new_tier: None }; 2]);
    }

    #[test]
    fn next_board_after_a_replay_brings_the_parked_board_back() {
        let mut world = one_tap_into_board_two();
        let unfinished = world.resource::<Game>().session().clone();

        send(&mut world, Action::Play(1));
        clear(&mut world, 3);
        send(&mut world, Action::NextBoard);
        let game = world.resource::<Game>();
        assert_eq!(game.session(), &unfinished);
        assert_eq!(game.parked, None);
    }

    #[test]
    fn a_replay_of_a_replay_keeps_the_parked_board() {
        let mut world = listening_table();
        clear_up_to(&mut world, 2, 3);
        send(&mut world, Action::NextBoard);
        send(&mut world, Action::Tap(0));
        let unfinished = world.resource::<Game>().session().clone();

        send(&mut world, Action::Play(1));
        send(&mut world, Action::Play(2));
        let game = world.resource::<Game>();
        assert_eq!(game.session().puzzle().number, 2);
        assert_eq!(game.parked.as_ref(), Some(&unfinished));
    }
}
