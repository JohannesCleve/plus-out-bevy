//! The game's colours and font, and the one way to make a piece of text.

use bevy::prelude::*;

pub const NAVY: Color = Color::srgb_u8(0x0B, 0x15, 0x30);
pub const NAVY_RAISED: Color = Color::srgb_u8(0x16, 0x24, 0x4A);
pub const NAVY_LINE: Color = Color::srgb_u8(0x3D, 0x4F, 0x7F);
pub const CREAM: Color = Color::srgb_u8(0xF7, 0xEC, 0xD6);
pub const CORAL: Color = Color::srgb_u8(0xFF, 0x8D, 0x75);
pub const CORAL_DEEP: Color = Color::srgb_u8(0xD2, 0x38, 0x1F);
pub const INK_ON_DEEP: Color = Color::srgb_u8(0xFF, 0xF8, 0xEA);
pub const LIME: Color = Color::srgb_u8(0xC6, 0xFF, 0x2E);
pub const DIM: Color = Color::srgb_u8(0xB0, 0xBC, 0xDD);

/// The size of small print, such as the labels over the numbers.
pub const SMALL: f32 = 16.0;

/// The font every text uses.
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

/// A piece of text in the game's font. The pointer passes through it, so a
/// text on a tile never takes the hover or the click from the tile.
pub fn label(text: &str, size: f32, color: Color, fonts: &Fonts) -> impl Bundle {
    (
        Text::new(text),
        TextFont {
            font: fonts.rounded.clone().into(),
            font_size: FontSize::Px(size),
            weight: FontWeight::BOLD,
            ..default()
        },
        TextColor(color),
        Pickable::IGNORE,
    )
}

pub fn plugin(app: &mut App) {
    // While the app is being built, so every `Startup` system finds it.
    app.init_resource::<Fonts>();
}
