//! Saving and resuming. Knows what is saved and when. Where the text is
//! kept is up to `storage`.
//!
//! The game saves after every change, so there is no "save on quit" to get
//! wrong, and nothing is lost when the window is closed.

use bevy::prelude::*;
use plus_out_core::{ProgressBook, Session};
use serde::{Deserialize, Serialize};

use crate::game::Game;
use crate::sound::Sound;
use crate::storage;

/// Bump this when `SaveFile` changes shape. A save of another version
/// starts a new game.
const VERSION: u32 = 1;

/// Everything the game keeps from one run to the next.
#[derive(Serialize, Deserialize)]
struct SaveFile {
    version: u32,
    session: Session,
    book: ProgressBook,
    sound: bool,
}

/// The game and the sound switch, as JSON text.
fn save_text(game: &Game, sound: &Sound) -> String {
    let file = SaveFile {
        version: VERSION,
        session: game.session().clone(),
        book: game.book().clone(),
        sound: sound.is_on(),
    };
    serde_json::to_string(&file).expect("a save holds only numbers, lists and flags")
}

/// The game and the sound switch from a save's text. `None` when the text
/// isn't a save of this version, or holds a game that can't be.
fn resume(text: &str) -> Option<(Game, Sound)> {
    let file: SaveFile = serde_json::from_str(text).ok()?;
    if file.version != VERSION {
        return None;
    }
    let game = Game::resume(file.session, file.book)?;
    Some((game, Sound::new(file.sound)))
}

/// What the game starts with: the saved game, or a new one when there's no
/// save or it can't be read.
fn start(saved: Option<String>) -> (Game, Sound) {
    if let Some(text) = saved {
        if let Some(resumed) = resume(&text) {
            return resumed;
        }
        warn!("the save could not be read, so a new game starts");
    }
    (Game::default(), Sound::default())
}

/// Puts the saved game in place before the app runs. `game` and `sound`
/// add theirs with `init_resource`, which leaves a resource that's already
/// there alone, so the order of the plugins doesn't matter.
pub fn plugin(app: &mut App) {
    let (game, sound) = start(storage::load());
    app.insert_resource(game)
        .insert_resource(sound)
        .add_systems(Update, save_when_changed);
}

/// Saves when the game or the sound switch changed. Not every change to
/// `Game` changes what is saved: the hint isn't saved, for one. So a new
/// text is written only when it differs from the last one.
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
    use plus_out_core::Puzzle;

    use super::*;
    use crate::game::testing::cleared_up_to;

    /// That `started` is a new game: board 1 with no taps, an empty book,
    /// and sound on.
    fn assert_new_game(started: &(Game, Sound)) {
        let (game, sound) = started;
        let new = Game::default();
        assert_eq!(game.session(), new.session());
        assert_eq!(game.book(), new.book());
        assert!(sound.is_on());
    }

    #[test]
    fn a_saved_game_comes_back_as_it_was() {
        // Three boards cleared, each with a hint.
        let game = cleared_up_to(3, 2);
        let (resumed, sound) = start(Some(save_text(&game, &Sound::new(false))));
        assert_eq!(resumed.session(), game.session());
        assert_eq!(resumed.book(), game.book());
        assert!(!sound.is_on());
    }

    #[test]
    fn a_save_of_another_version_starts_a_new_game() {
        let text = save_text(&cleared_up_to(2, 3), &Sound::new(false));
        let other = text.replacen(r#""version":1"#, r#""version":2"#, 1);
        assert_ne!(other, text);
        assert_new_game(&start(Some(other)));
    }

    #[test]
    fn text_that_is_not_a_save_starts_a_new_game() {
        let text = save_text(&cleared_up_to(2, 3), &Sound::new(false));
        let cut = &text[..text.len() / 2];
        for garbage in ["", "not a save", "{}", cut] {
            assert_new_game(&start(Some(garbage.to_string())));
        }
    }

    #[test]
    fn no_save_starts_a_new_game() {
        assert_new_game(&start(None));
    }

    /// A save of `session` and `book`, put together by hand.
    fn save_of(session: Session, book: ProgressBook) -> String {
        let file = SaveFile {
            version: VERSION,
            session,
            book,
            sound: true,
        };
        serde_json::to_string(&file).unwrap()
    }

    fn board(number: u32) -> Session {
        Session::new(Puzzle::generate(number, 0))
    }

    #[test]
    fn a_board_the_book_does_not_allow_starts_a_new_game() {
        let book = cleared_up_to(2, 3).book().clone();
        // A cleared board, and the next board to clear, come back.
        assert!(resume(&save_of(board(1), book.clone())).is_some());
        assert!(resume(&save_of(board(3), book.clone())).is_some());
        // Any board past that can only come from a broken save.
        assert_new_game(&start(Some(save_of(board(4), book))));
        assert_new_game(&start(Some(save_of(board(2), ProgressBook::default()))));
    }
}
