//! The desktop. One JSON file in the user's preferences folder.
//!
//!     macOS    ~/Library/Preferences/plus_out/save.json
//!     Linux    $XDG_CONFIG_HOME or ~/.config, then plus_out/save.json
//!     Windows  the local app-data folder, then plus_out\save.json

use std::path::{Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};

use bevy::log::warn;
use bevy::platform::dirs::preferences_dir;

fn path() -> Option<PathBuf> {
    Some(preferences_dir()?.join("plus_out").join("save.json"))
}

pub fn load() -> Option<String> {
    std::fs::read_to_string(path()?).ok()
}

pub fn save(text: &str) {
    let Some(path) = path() else {
        warn!("there is no preferences folder, so the game is not saved");
        return;
    };
    if let Err(error) = write(&path, text) {
        warn!("the game could not be saved to {}: {error}", path.display());
    }
}

/// A rename replaces the file in one step, so a crash mid-write keeps the old save.
fn write(path: &Path, text: &str) -> std::io::Result<()> {
    if let Some(folder) = path.parent() {
        std::fs::create_dir_all(folder)?;
    }
    let temporary = path.with_extension("json.tmp");
    std::fs::write(&temporary, text)?;
    std::fs::rename(&temporary, path)
}

/// The clock is enough, because a seed only has to differ between players.
pub fn fresh_seed() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map_or(0, |since| since.as_nanos() as u64)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_write_makes_the_folder_and_replaces_the_save_whole() {
        let folder = std::env::temp_dir().join(format!("plus_out_test_{}", std::process::id()));
        let path = folder.join("plus_out").join("save.json");

        write(&path, "first").expect("the first write");
        write(&path, "second").expect("the second write");

        assert_eq!(
            std::fs::read_to_string(&path).ok().as_deref(),
            Some("second")
        );
        let mut names: Vec<String> = std::fs::read_dir(path.parent().unwrap())
            .unwrap()
            .map(|entry| entry.unwrap().file_name().to_string_lossy().into_owned())
            .collect();
        names.sort();
        assert_eq!(names, ["save.json"], "no temporary file is left behind");
        std::fs::remove_dir_all(&folder).expect("the test cleans up");
    }
}
