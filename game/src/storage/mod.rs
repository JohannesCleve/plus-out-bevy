//! Where the save text lives, and the only place the desktop build and the
//! browser build differ.
//!
//! Three functions, the same on both:
//!
//!     pub fn load() -> Option<String>   // the saved text, or None when there is none or it cannot be read
//!     pub fn save(text: &str)           // replace the saved text; a failure is logged, never fatal
//!     pub fn fresh_seed() -> u64        // a seed for a player with no save
//!
//! No Bevy type, no serde type and no game type crosses this line.
//!
//! `fresh_seed` lives here because the source of randomness differs per
//! platform. The clock that seeds the desktop build panics in a browser.

#[cfg(not(target_arch = "wasm32"))]
mod native;
#[cfg(not(target_arch = "wasm32"))]
pub use native::{fresh_seed, load, save};

#[cfg(target_arch = "wasm32")]
mod web;
#[cfg(target_arch = "wasm32")]
pub use web::{fresh_seed, load, save};
