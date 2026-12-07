//! Where the save text lives. On the desktop it's a file, and in the browser
//! it's the page's local storage. Both halves have a `load` and a `save`, and
//! the compiler keeps only the half for the target it builds for.

#[cfg(not(target_arch = "wasm32"))]
mod native;
#[cfg(not(target_arch = "wasm32"))]
pub use native::{load, save};

#[cfg(target_arch = "wasm32")]
mod web;
#[cfg(target_arch = "wasm32")]
pub use web::{load, save};
