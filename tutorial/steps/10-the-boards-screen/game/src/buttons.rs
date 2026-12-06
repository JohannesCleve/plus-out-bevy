//! What a button is and how it looks. The only module that knows Bevy's
//! button widget: the others spawn a `pill` and observe `Activate`.

use bevy::picking::hover::Hovered;
use bevy::prelude::*;
use bevy::ui::Pressed;
use bevy::ui_widgets::Button;

use crate::theme::{self, Fonts};

/// Triggered on a button when it's clicked.
pub use bevy::ui_widgets::Activate;

/// On a button, greys it out and stops it from activating.
pub use bevy::ui::InteractionDisabled as Disabled;

/// The two looks a button can have.
#[derive(Component, Clone, Copy)]
pub enum Look {
    /// Filled lime: the one thing to do next.
    Primary,
    /// Only an outline: everything else.
    Quiet,
}

/// A rounded button with a word on it.
pub fn pill(word: &str, look: Look, fonts: &Fonts) -> impl Bundle {
    (
        Button,
        Hovered::default(),
        look,
        Node {
            padding: UiRect::axes(px(20), px(10)),
            border: UiRect::all(px(2)),
            border_radius: BorderRadius::all(px(22)),
            justify_content: JustifyContent::Center,
            ..default()
        },
        children![theme::label(word, theme::SMALL, theme::CREAM, fonts)],
    )
}

/// A button that draws nothing at all. Whatever it's put on can be clicked.
pub fn plain() -> impl Bundle {
    (Button, Hovered::default())
}

/// The fill, the border and the word's colour of a pill.
fn colours(look: Look, hovered: bool, pressed: bool, disabled: bool) -> (Color, Color, Color) {
    match look {
        _ if disabled => (Color::NONE, theme::NAVY_RAISED, theme::NAVY_LINE),
        Look::Primary if pressed => (theme::LIME.darker(0.15), theme::LIME, theme::NAVY),
        Look::Primary if hovered => (theme::LIME.lighter(0.1), theme::LIME, theme::NAVY),
        Look::Primary => (theme::LIME, theme::LIME, theme::NAVY),
        Look::Quiet if pressed => (theme::NAVY_LINE, theme::NAVY_LINE, theme::CREAM),
        Look::Quiet if hovered => (theme::NAVY_RAISED, theme::NAVY_LINE, theme::CREAM),
        Look::Quiet => (Color::NONE, theme::NAVY_LINE, theme::CREAM),
    }
}

pub fn plugin(app: &mut App) {
    app.add_systems(Update, paint_pills);
}

/// Paints every pill on every frame, as Bevy's own button example does.
/// For a handful of buttons that costs next to nothing.
fn paint_pills(
    pills: Query<(Entity, &Look, &Hovered, Has<Pressed>, &Children)>,
    disabled: Query<(), With<Disabled>>,
    mut faces: Query<(&mut BackgroundColor, &mut BorderColor)>,
    mut words: Query<&mut TextColor>,
) {
    for (pill, look, hovered, pressed, children) in &pills {
        let (fill, border, ink) = colours(*look, hovered.get(), pressed, disabled.contains(pill));
        if let Ok((mut face, mut edge)) = faces.get_mut(pill) {
            face.0 = fill;
            edge.set_all(border);
        }
        for child in children.iter() {
            if let Ok(mut color) = words.get_mut(child) {
                color.0 = ink;
            }
        }
    }
}
