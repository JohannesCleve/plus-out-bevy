//! The browser. One key in localStorage.
//!
//! A browser can refuse storage when site data is blocked.

use bevy::log::warn_once;

const KEY: &str = "plus_out.save";

fn storage() -> Option<web_sys::Storage> {
    web_sys::window()?.local_storage().ok()?
}

pub fn load() -> Option<String> {
    storage()?.get_item(KEY).ok()?
}

pub fn save(text: &str) {
    let kept = storage().is_some_and(|storage| storage.set_item(KEY, text).is_ok());
    if !kept {
        warn_once!("the browser did not keep the save, so this game will not resume");
    }
}

pub fn fresh_seed() -> u64 {
    // 2^53, because `Math.random` gives the 53 bits an f64 holds.
    (js_sys::Math::random() * 9_007_199_254_740_992.0) as u64
}
