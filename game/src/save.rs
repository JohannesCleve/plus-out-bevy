//! Saving and resuming. Knows what is saved and when. Where the text is kept
//! is up to `storage`.
//!
//! At startup, this module puts the saved `Game` and `Sound` into the app
//! before any system runs. Their own modules use `init_resource`, which keeps
//! a value that is already there, so the order of the plugins does not
//! matter.
//!
//! Saving after every change means there is no "save on exit" to get wrong,
//! on the desktop or in a browser tab that is simply closed.
//!
//! Hides: the save format, its version, serde.

use bevy::prelude::*;
use plus_out_core::{ProgressBook, Session};
use serde::{Deserialize, Serialize};

use crate::game::Game;
use crate::sound::Sound;
use crate::storage;

/// Bump when `SaveFile` changes shape. A save of another version starts a
/// new player.
const VERSION: u32 = 1;

#[derive(Serialize, Deserialize)]
struct SaveFile {
    version: u32,
    seed: u64,
    session: Session,
    parked: Option<Session>,
    progress: ProgressBook,
    sound: bool,
}

fn save_text(game: &Game, sound: &Sound) -> String {
    let file = SaveFile {
        version: VERSION,
        seed: game.seed(),
        session: game.session().clone(),
        parked: game.parked().cloned(),
        progress: game.book().clone(),
        sound: sound.is_on(),
    };
    serde_json::to_string(&file).expect("a save holds only numbers, lists and flags")
}

fn resume(text: &str) -> Option<(Game, Sound)> {
    // serde runs the rules crate's own checks on `Session` and `ProgressBook`
    // while it reads.
    let file: SaveFile = serde_json::from_str(text).ok()?;
    if file.version != VERSION {
        return None;
    }
    let game = Game::from_parts(file.seed, file.session, file.parked, file.progress)?;
    Some((game, Sound::new(file.sound)))
}

fn start(saved: Option<String>) -> (Game, Sound) {
    if let Some(text) = saved {
        if let Some(resumed) = resume(&text) {
            return resumed;
        }
        warn!("the save could not be read, so a new game starts");
    }
    (Game::new(storage::fresh_seed()), Sound::default())
}

pub fn plugin(app: &mut App) {
    let (game, sound) = start(storage::load());
    app.insert_resource(game)
        .insert_resource(sound)
        .add_systems(Update, save_when_changed);
}

fn save_when_changed(game: Res<Game>, sound: Res<Sound>, mut written: Local<String>) {
    if !game.is_changed() && !sound.is_changed() {
        return;
    }
    let text = save_text(&game, &sound);
    if text != *written {
        storage::save(&text);
        *written = text;
    }
}

#[cfg(test)]
mod tests {
    use plus_out_core::{Puzzle, Status};

    use super::*;
    use crate::game::{Action, testing};

    fn replay_beside_a_parked_board() -> Game {
        let mut world = testing::table();
        world.insert_resource(Game::new(7));
        testing::clear(&mut world, 2);
        testing::send(&mut world, Action::NextBoard);
        testing::send(&mut world, Action::Tap(0));
        testing::send(&mut world, Action::Play(1));
        testing::clear(&mut world, 3);
        world
            .remove_resource::<Game>()
            .expect("the table holds a game")
    }

    fn assert_new_player(started: &(Game, Sound)) {
        let (game, sound) = started;
        assert_eq!(game.session().puzzle().number, 1);
        assert!(game.session().history().is_empty());
        assert_eq!(game.parked(), None);
        assert!(game.book().records().is_empty());
        assert!(sound.is_on());
    }

    #[test]
    fn a_saved_game_comes_back_as_it_was() {
        let game = replay_beside_a_parked_board();
        assert_eq!(game.session().status(), Status::Won);
        assert!(game.new_best(), "the replay earned the par star");
        assert!(game.parked().is_some());

        let (resumed, sound) = start(Some(save_text(&game, &Sound::new(false))));
        assert_eq!(resumed.session(), game.session());
        assert_eq!(resumed.parked(), game.parked());
        assert_eq!(resumed.book(), game.book());
        assert_eq!(resumed.seed(), 7);
        assert!(!sound.is_on());
        assert!(!resumed.new_best(), "a win from disk is not news");
    }

    #[test]
    fn the_save_names_its_version() {
        let text = save_text(&Game::new(7), &Sound::default());
        assert!(text.starts_with(r#"{"version":1,"seed":7,"#), "{text}");
    }

    #[test]
    fn another_version_loads_as_a_new_player() {
        let text = save_text(&replay_beside_a_parked_board(), &Sound::new(false));
        let other = text.replacen(r#""version":1"#, r#""version":2"#, 1);
        assert_ne!(other, text);
        assert_new_player(&start(Some(other)));
    }

    #[test]
    fn garbage_loads_as_a_new_player() {
        let text = save_text(&replay_beside_a_parked_board(), &Sound::new(false));
        let cut = text[..text.len() / 2].to_string();
        for garbage in ["", "not a save", "{}", cut.as_str()] {
            assert_new_player(&start(Some(garbage.to_string())));
        }
    }

    #[test]
    fn no_save_starts_a_new_player_with_a_seed_of_their_own() {
        let started = start(None);
        assert_new_player(&started);
        assert_ne!(
            started.0.seed(),
            Game::default().seed(),
            "not the tutorial's seed"
        );
    }

    fn save_of(session: Session, parked: Option<Session>, progress: ProgressBook) -> String {
        let file = SaveFile {
            version: VERSION,
            seed: 0,
            session,
            parked,
            progress,
            sound: false,
        };
        serde_json::to_string(&file).unwrap()
    }

    fn board(number: u32) -> Session {
        Session::new(Puzzle::generate(number, 0))
    }

    #[test]
    fn parts_that_break_an_invariant_load_as_a_new_player() {
        let won = testing::after(&testing::winning_taps());
        let won_with_an_undo = {
            let mut world = testing::table();
            testing::clear(&mut world, 1);
            world.remove_resource::<Game>().unwrap()
        };
        let mut started = board(1);
        started.tap(0);
        let mut won_two = board(2);
        for index in won_two.puzzle().solution.clone() {
            won_two.tap(index);
        }
        let cases = [
            (
                "a won board the book does not hold",
                save_of(won.session().clone(), None, ProgressBook::new()),
            ),
            (
                "a won board with more stars than the book",
                save_of(won.session().clone(), None, won_with_an_undo.book().clone()),
            ),
            (
                "a parked board while the frontier is on the table",
                save_of(board(1), Some(started.clone()), ProgressBook::new()),
            ),
            (
                "a parked board that is not the frontier",
                save_of(won.session().clone(), Some(board(3)), won.book().clone()),
            ),
            (
                "a won parked board",
                save_of(won.session().clone(), Some(won_two), won.book().clone()),
            ),
            (
                "a board beyond the frontier",
                save_of(board(2), None, ProgressBook::new()),
            ),
            (
                "a replay of a puzzle the book does not hold",
                save_of(
                    Session::new(Puzzle::generate(1, 9)),
                    None,
                    won.book().clone(),
                ),
            ),
        ];
        for (label, text) in cases {
            assert!(resume(&text).is_none(), "{label}");
            assert_new_player(&start(Some(text)));
        }
    }

    #[test]
    fn parts_that_fit_together_load() {
        let won = testing::after(&testing::winning_taps());
        let cases = [
            save_of(board(1), None, ProgressBook::new()),
            save_of(won.session().clone(), None, won.book().clone()),
            save_of(board(1), Some(board(2)), won.book().clone()),
        ];
        for text in cases {
            assert!(resume(&text).is_some(), "{text}");
        }
    }
}
