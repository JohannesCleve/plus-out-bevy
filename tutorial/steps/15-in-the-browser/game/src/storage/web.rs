//! The browser half: one key in the page's local storage.

use bevy::prelude::*;

/// The name the save goes under.
const KEY: &str = "plus_out.save";

/// The page's local storage, or `None` when the browser refuses it, as it
/// does when the player blocks the data of sites.
fn storage() -> Option<web_sys::Storage> {
    web_sys::window()?.local_storage().ok()?
}

/// The saved text, or `None` when there's no save.
pub fn load() -> Option<String> {
    storage()?.get_item(KEY).ok()?
}

/// Replaces the saved text.
pub fn save(text: &str) {
    let kept = storage().is_some_and(|storage| storage.set_item(KEY, text).is_ok());
    if !kept {
        warn_once!("the browser did not keep the save, so the game will not resume");
    }
}
