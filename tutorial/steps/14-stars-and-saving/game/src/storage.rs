//! Where the save text lives: one file in the player's preferences folder.
//!
//!     macOS    ~/Library/Preferences/plus_out/save.json
//!     Linux    ~/.config/plus_out/save.json
//!     Windows  the local app-data folder, then plus_out\save.json

use std::path::{Path, PathBuf};

use bevy::platform::dirs::preferences_dir;
use bevy::prelude::*;

/// Where the save goes, or `None` on a system with no preferences folder.
fn path() -> Option<PathBuf> {
    Some(preferences_dir()?.join("plus_out").join("save.json"))
}

/// The saved text, or `None` when there's no save, or it can't be read.
pub fn load() -> Option<String> {
    std::fs::read_to_string(path()?).ok()
}

/// Replaces the saved text. A save that fails is worth a warning, but not
/// worth stopping the game for.
pub fn save(text: &str) {
    let Some(path) = path() else {
        warn!("there is no preferences folder, so the game is not saved");
        return;
    };
    if let Err(error) = write(&path, text) {
        warn!("the game could not be saved to {}: {error}", path.display());
    }
}

/// Writes the text to a temporary file first, then renames it over the
/// save. A rename replaces the file in one step, so a crash halfway through
/// the write leaves the old save as it was.
fn write(path: &Path, text: &str) -> std::io::Result<()> {
    if let Some(folder) = path.parent() {
        std::fs::create_dir_all(folder)?;
    }
    let temporary = path.with_extension("json.tmp");
    std::fs::write(&temporary, text)?;
    std::fs::rename(&temporary, path)
}

#[cfg(test)]
mod tests {
    use super::*;

    /// An empty folder of the test's own, never the real preferences folder.
    fn test_folder(name: &str) -> PathBuf {
        let folder = format!("plus_out_{name}_{}", std::process::id());
        let folder = std::env::temp_dir().join(folder);
        // Whatever a failed run left behind.
        let _ = std::fs::remove_dir_all(&folder);
        folder
    }

    #[test]
    fn a_write_makes_the_folder_and_replaces_the_save_whole() {
        let folder = test_folder("replace");
        let path = folder.join("plus_out").join("save.json");

        write(&path, "first").unwrap();
        write(&path, "second").unwrap();

        assert_eq!(std::fs::read_to_string(&path).unwrap(), "second");
        let mut names = Vec::new();
        for entry in std::fs::read_dir(path.parent().unwrap()).unwrap() {
            names.push(entry.unwrap().file_name());
        }
        assert_eq!(names, ["save.json"], "no temporary file is left behind");
        std::fs::remove_dir_all(&folder).unwrap();
    }

    #[test]
    fn a_write_that_fails_leaves_the_old_save_as_it_was() {
        let folder = test_folder("fail");
        let path = folder.join("save.json");
        write(&path, "first").unwrap();
        // A folder where the temporary file should go makes the write fail.
        std::fs::create_dir(folder.join("save.json.tmp")).unwrap();

        assert!(write(&path, "second").is_err());
        assert_eq!(std::fs::read_to_string(&path).unwrap(), "first");
        std::fs::remove_dir_all(&folder).unwrap();
    }
}
