//! What a button is and how it looks.
//!
//! This is the "buttons" module: `bevy::ui_widgets`, `Hovered` and `Pressed`
//! appear here and nowhere else. A module that needs a button writes
//!
//!     commands.spawn((buttons::pill("UNDO", Look::Quiet, &fonts), MyMarker));
//!
//! and listens with `fn on_press(press: On<Activate>, mine: Query<&MyMarker>)`,
//! looking up `press.entity`. To switch a button off it inserts `Disabled`;
//! Bevy then stops sending `Activate` for it.
//!
//! Hides: the headless button widget, hover and press tracking, the colours
//! of every button state.

use bevy::picking::hover::Hovered;
use bevy::prelude::*;
use bevy::ui::Pressed;
use bevy::ui_widgets::Button;

use crate::theme::{self, Fonts};

/// Sent to a button when it is clicked. Read the button from `.entity`.
pub use bevy::ui_widgets::Activate;

/// Insert on a button to grey it out and stop it from activating.
pub use bevy::ui::InteractionDisabled as Disabled;

/// Which of the two button looks a pill has. Replace the component to change it.
#[derive(Component, Clone, Copy, Debug, PartialEq, Eq)]
pub enum Look {
    /// Filled lime: the one thing to do next.
    Primary,
    /// Outlined: everything else.
    Quiet,
}

/// A rounded button with a text on it.
pub fn pill(text: &str, look: Look, fonts: &Fonts) -> impl Bundle {
    (
        plain(),
        look,
        Node {
            padding: UiRect::axes(px(20), px(10)),
            border: UiRect::all(px(2)),
            border_radius: BorderRadius::all(px(22)),
            justify_content: JustifyContent::Center,
            align_items: AlignItems::Center,
            ..default()
        },
        BorderColor::all(theme::NAVY_LINE),
        BackgroundColor(Color::NONE),
        children![theme::label(text, 16.0, theme::CREAM, fonts)],
    )
}

/// A clickable thing with no look of its own. The caller adds the `Node`
/// and the colours.
pub fn plain() -> impl Bundle {
    (Button, Hovered::default())
}

pub fn plugin(app: &mut App) {
    app.add_systems(Update, paint_pills);
}

/// Colours every pill from its look and its state. Runs every frame, as the
/// Bevy button example does; a few buttons make that cheap.
fn paint_pills(
    pills: Query<(Entity, &Look, &Hovered, Has<Pressed>, &Children)>,
    disabled: Query<(), With<Disabled>>,
    mut faces: Query<(&mut BackgroundColor, &mut BorderColor)>,
    mut labels: Query<&mut TextColor>,
) {
    for (pill, look, hovered, pressed, children) in &pills {
        let (new_fill, new_border, ink) = if disabled.contains(pill) {
            (Color::NONE, theme::NAVY_RAISED, theme::NAVY_LINE)
        } else {
            match look {
                Look::Primary if pressed => (theme::LIME.darker(0.15), theme::LIME, theme::NAVY),
                Look::Primary if hovered.get() => {
                    (theme::LIME.lighter(0.1), theme::LIME, theme::NAVY)
                }
                Look::Primary => (theme::LIME, theme::LIME, theme::NAVY),
                Look::Quiet if pressed => (theme::NAVY_LINE, theme::NAVY_LINE, theme::CREAM),
                Look::Quiet if hovered.get() => {
                    (theme::NAVY_RAISED, theme::NAVY_LINE, theme::CREAM)
                }
                Look::Quiet => (Color::NONE, theme::NAVY_LINE, theme::CREAM),
            }
        };
        if let Ok((mut fill, mut border)) = faces.get_mut(pill) {
            fill.0 = new_fill;
            border.set_all(new_border);
        }
        for child in children.iter() {
            if let Ok(mut color) = labels.get_mut(child) {
                color.0 = ink;
            }
        }
    }
}
