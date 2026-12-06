//! The game on the table. Holds the rules session, and is the only module
//! that can change it.

use bevy::prelude::*;
use plus_out_core::{Hint, ProgressBook, Puzzle, Session, Status, Tier};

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
    /// After a win, put the first board that isn't cleared yet on the table.
    NextBoard,
    /// Put this board on the table: a cleared one, or the next to clear.
    Play(u32),
}

/// A different board came onto the table.
#[derive(Event, Clone, Copy)]
pub struct Dealt {
    /// `Some` when the player went from the last board of one tier straight
    /// on to the first board of the next.
    pub new_tier: Option<Tier>,
}

/// The game allowed a tap on the tile at `index`, and made it.
#[derive(Event, Clone, Copy)]
pub struct Tapped {
    pub index: usize,
}

/// All rules state of the running game. Its fields are private, so no other
/// module can change them.
#[derive(Resource)]
pub struct Game {
    session: Session,
    /// The answer to the last hint request, until the board changes.
    hint: Option<Hint>,
    /// Every cleared board and its best stars.
    book: ProgressBook,
}

impl Default for Game {
    /// Board 1 from seed 0, so every reader of the tutorial sees the same board.
    fn default() -> Game {
        Game {
            session: Session::new(board(1)),
            hint: None,
            book: ProgressBook::default(),
        }
    }
}

/// Board `number` from seed 0, as hard as the difficulty ramp makes it.
fn board(number: u32) -> Puzzle {
    Puzzle::generate(number, 0)
}

impl Game {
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

    pub fn session(&self) -> &Session {
        &self.session
    }

    pub fn hint(&self) -> Option<Hint> {
        self.hint
    }

    pub fn book(&self) -> &ProgressBook {
        &self.book
    }

    /// Whether `action` would change the game right now.
    pub fn allows(&self, action: Action) -> bool {
        let status = self.session.status();
        // Whether the tier of the first board that isn't cleared yet is open.
        let frontier_open = self.book.locked_frontier_tier().is_none();
        match action {
            Action::Tap(_) => status == Status::Playing,
            // A restart takes back every tap, so it works whenever undo does.
            Action::Undo | Action::Restart => self.session.can_undo(),
            Action::Hint => status == Status::Playing && self.hint.is_none(),
            Action::NextBoard => status == Status::Won && frontier_open,
            Action::Play(number) => {
                let cleared = self.book.best_for(number).is_some();
                let next = number == self.book.frontier() && frontier_open;
                number != self.session.puzzle().number && (cleared || next)
            }
        }
    }

    /// Carries out `action`. Every change clears the hint, and a hint
    /// request then sets a new one.
    fn change(&mut self, action: Action) {
        self.hint = None;
        match action {
            Action::Tap(index) => {
                self.session.tap(index);
                // Only a win goes in the book, so every other tap changes nothing.
                self.book.record(&self.session);
            }
            Action::Undo => {
                self.session.undo();
            }
            Action::Hint => self.hint = self.session.request_hint(),
            Action::Restart => self.session.restart(),
            Action::NextBoard => self.session = Session::new(board(self.book.frontier())),
            Action::Play(number) => self.session = Session::new(board(number)),
        }
    }
}

pub fn plugin(app: &mut App) {
    app.init_resource::<Game>().add_observer(apply);
}

/// Carries out a request, if the game allows it. The only code that changes
/// the game. Triggers `Tapped` after a tap, and `Dealt` when the change puts
/// a different board on the table.
fn apply(action: On<Action>, mut game: ResMut<Game>, mut commands: Commands) {
    // `allows` only reads, so asking doesn't mark `Game` as changed. A
    // refused request changes nothing, and nothing gets painted again.
    if !game.allows(*action) {
        return;
    }
    let before = game.session().puzzle().number;
    game.change(*action);
    if let Action::Tap(index) = *action {
        commands.trigger(Tapped { index });
    }
    let after = game.session().puzzle().number;
    if after != before {
        let tier = Tier::for_board(after);
        let walked_in = after == before + 1 && tier != Tier::for_board(before);
        commands.trigger(Dealt {
            new_tier: walked_in.then_some(tier),
        });
    }
}

#[cfg(test)]
pub mod testing {
    use super::*;

    /// A world with a new game in it, and `apply` to change it.
    pub fn table() -> World {
        let mut world = World::new();
        world.init_resource::<Game>();
        world.add_observer(apply);
        world
    }

    /// Sends one request, then runs what the observers queued, such as
    /// `Tapped`. In the running game Bevy does that second step itself.
    pub fn send(world: &mut World, action: Action) {
        world.trigger(action);
        world.flush();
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
}

#[cfg(test)]
mod tests {
    use super::testing::{after, cleared_up_to};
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
}
