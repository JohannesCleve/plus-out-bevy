//! Colours, the font, and the one way to make a piece of text.
//!
//! This is the "text and fonts" module: `TextFont`, `FontSize` and the font
//! handle appear here and nowhere else. Other modules call `label()` and
//! later write `text.0` and `color.0` on the entity it made.

use bevy::prelude::*;

// Each colour arrives with the first code that uses it, so no step of the
// tutorial compiles with an unused constant.
pub const NAVY: Color = Color::srgb_u8(0x0B, 0x15, 0x30);
pub const NAVY_RAISED: Color = Color::srgb_u8(0x16, 0x24, 0x4A);
pub const NAVY_LINE: Color = Color::srgb_u8(0x3D, 0x4F, 0x7F);
pub const CREAM: Color = Color::srgb_u8(0xF7, 0xEC, 0xD6);
pub const CORAL: Color = Color::srgb_u8(0xFF, 0x8D, 0x75);
pub const CORAL_DEEP: Color = Color::srgb_u8(0xD2, 0x38, 0x1F);
pub const LIME: Color = Color::srgb_u8(0xC6, 0xFF, 0x2E);
/// Light enough for 4.5 to 1 contrast where the backdrop glows brightest.
pub const DIM: Color = Color::srgb_u8(0xB0, 0xBC, 0xDD);
pub const INK_ON_DEEP: Color = Color::srgb_u8(0xFF, 0xF8, 0xEA);

/// The smallest size for words the player reads: labels, captions and notes.
/// Below it, the heavy capitals blur together on a desktop screen.
pub const SMALL: f32 = 16.0;
/// Words on a small coloured tag, such as NEW BEST.
pub const TAG: f32 = 13.0;

/// Fredoka is a variable font: one file holds every weight from 300 to 700.
/// All text in the game uses the heaviest.
const WEIGHT: FontWeight = FontWeight::BOLD;

/// The font every text uses. A handle, so text shows up once the file has loaded.
#[derive(Resource)]
pub struct Fonts {
    rounded: Handle<Font>,
}

impl FromWorld for Fonts {
    fn from_world(world: &mut World) -> Fonts {
        Fonts {
            rounded: world
                .resource::<AssetServer>()
                .load("fonts/Fredoka-Variable.ttf"),
        }
    }
}

/// A piece of text in the game's font.
///
/// The pointer passes through it, so text on a tile or a button never steals
/// the hover or the click from its parent.
pub fn label(text: &str, size: f32, color: Color, fonts: &Fonts) -> impl Bundle {
    (
        Text::new(text),
        TextFont {
            font: fonts.rounded.clone().into(),
            font_size: FontSize::Px(size),
            weight: WEIGHT,
            ..default()
        },
        TextColor(color),
        Pickable::IGNORE,
    )
}

pub fn plugin(app: &mut App) {
    // At build time, not in a startup system, so every `Startup` system can ask for `Res<Fonts>`.
    app.init_resource::<Fonts>();
}
