//! Stars. A card over the board shows the three stars a win earned, and
//! the top bar counts every star in the book.
//!
//! A winning tap lights the card's stars one at a time. A win that is put
//! in place without a tap, such as one loaded from a save, shows them all
//! at once.

use bevy::prelude::*;
use plus_out_core::{Stars, Status};

use crate::animation::{Grow, Pop};
use crate::game::{Game, Tapped};
use crate::page::{self, Area, Page};
use crate::theme::{self, Fonts};

// How long the reveal waits, in seconds. The first star waits for the
// board's ripple and the win's chime. A missed star doesn't light, so the
// next one comes sooner.
const FIRST_STAR: f32 = 0.7;
const AFTER_EARNED: f32 = 0.38;
const AFTER_MISSED: f32 = 0.15;

/// The size of a star on the card.
const CARD_STAR: f32 = 40.0;
/// The width of each star's column on the card, so the three stand evenly
/// apart whatever their captions say.
const CARD_COLUMN: f32 = 110.0;
/// The size of the star beside the total.
const TOTAL_STAR: f32 = 16.0;

/// The words under the three stars, in order.
const CAPTIONS: [&str; 3] = ["CLEARED", "NO UNDO", "PAR"];

/// The card over the board.
#[derive(Component)]
struct Card;

/// One of the card's stars. `place` counts from 1: the clear itself, no
/// undo, and par.
#[derive(Component)]
struct Star {
    place: usize,
}

/// The word under the star at `place`.
#[derive(Component)]
struct Caption {
    place: usize,
}

/// The star total in the top bar. Remembers the number it shows, so that a
/// new number can tell whether it grew.
#[derive(Component, Default)]
struct Total {
    shown: Option<usize>,
}

/// On the card while its stars light one at a time.
#[derive(Component)]
struct Reveal {
    /// Runs down to the next star's turn.
    timer: Timer,
    /// How many stars have had their turn, from 0 to 3.
    shown: usize,
}

/// Whether `stars` holds the star at `place`.
fn earned(place: usize, stars: Stars) -> bool {
    match place {
        1 => true,
        2 => stars.no_undo,
        _ => stars.par,
    }
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, spawn_stars)
        .add_systems(
            Update,
            (
                (step_reveal, paint_card).chain(),
                paint_total.run_if(resource_changed::<Game>),
            ),
        )
        .add_observer(on_tapped);
}

fn spawn_stars(
    mut commands: Commands,
    page: Single<Entity, With<Page>>,
    assets: Res<AssetServer>,
    fonts: Res<Fonts>,
) {
    // A picture, because the font has no star. White, so a colour on the
    // node tints it.
    let star = assets.load("images/star.png");
    // In the board's row, so it lies over the board without moving any row.
    commands.spawn((
        Card,
        Node {
            display: Display::Grid,
            grid_template_columns: RepeatedGridTrack::px(3, CARD_COLUMN),
            align_self: AlignSelf::Center,
            padding: UiRect::all(px(24)),
            border: UiRect::all(px(2)),
            border_radius: BorderRadius::all(px(24)),
            ..page::area(Area::Board)
        },
        BackgroundColor(theme::NAVY_RAISED),
        BorderColor::all(theme::NAVY_LINE),
        // Above the tiles, whichever of the two was spawned first.
        ZIndex(1),
        Visibility::Hidden,
        ChildOf(*page),
        children![
            star_and_caption(1, &star, &fonts),
            star_and_caption(2, &star, &fonts),
            star_and_caption(3, &star, &fonts),
        ],
    ));
    // The middle third of the top bar, between BOARDS and SOUND. Filled and
    // with no outline, so it reads as a count, not a button.
    commands.spawn((
        page::third(Area::TopBar, JustifySelf::Center),
        ChildOf(*page),
        children![(
            Node {
                justify_content: JustifyContent::Center,
                align_items: AlignItems::Center,
                column_gap: px(6),
                border_radius: BorderRadius::all(px(22)),
                ..default()
            },
            BackgroundColor(theme::NAVY_RAISED),
            children![
                (
                    ImageNode::new(star).with_color(theme::LIME),
                    Node {
                        width: px(TOTAL_STAR),
                        height: px(TOTAL_STAR),
                        ..default()
                    },
                ),
                (
                    Total::default(),
                    theme::label("", 18.0, theme::LIME, &fonts)
                ),
            ],
        )],
    ));
}

/// One column of the card: a star over its caption.
fn star_and_caption(place: usize, star: &Handle<Image>, fonts: &Fonts) -> impl Bundle {
    (
        Node {
            flex_direction: FlexDirection::Column,
            align_items: AlignItems::Center,
            row_gap: px(8),
            ..default()
        },
        children![
            (
                Star { place },
                ImageNode::new(star.clone()).with_color(theme::NAVY_LINE),
                Node {
                    width: px(CARD_STAR),
                    height: px(CARD_STAR),
                    ..default()
                },
            ),
            (
                Caption { place },
                theme::label(CAPTIONS[place - 1], theme::SMALL, theme::CREAM, fonts)
            ),
        ],
    )
}

/// A winning tap starts the reveal. `apply` changes `Game` before it
/// triggers `Tapped`, so the win is already there.
fn on_tapped(
    _tapped: On<Tapped>,
    game: Res<Game>,
    card: Single<Entity, With<Card>>,
    mut commands: Commands,
) {
    if game.session().status() == Status::Won {
        commands.entity(*card).insert(Reveal {
            timer: Timer::from_seconds(FIRST_STAR, TimerMode::Once),
            shown: 0,
        });
    }
}

/// Gives the next star its turn when the timer runs out. An earned star
/// grows in as it lights. The reveal ends after the third star, or when a
/// new board ends the win halfway through.
fn step_reveal(
    time: Res<Time>,
    game: Res<Game>,
    mut cards: Query<(Entity, &mut Reveal)>,
    stars: Query<(Entity, &Star)>,
    mut commands: Commands,
) {
    for (card, mut reveal) in &mut cards {
        let Some(won) = game.session().stars() else {
            commands.entity(card).remove::<Reveal>();
            continue;
        };
        if !reveal.timer.tick(time.delta()).just_finished() {
            continue;
        }
        reveal.shown += 1;
        let place = reveal.shown;
        if place == 1 {
            commands.entity(card).insert(Grow::from(0.9));
        }
        let pause = if earned(place, won) {
            for (entity, star) in &stars {
                if star.place == place {
                    commands.entity(entity).insert(Grow::from(0.85));
                }
            }
            AFTER_EARNED
        } else {
            AFTER_MISSED
        };
        if place == 3 {
            commands.entity(card).remove::<Reveal>();
        } else {
            reveal.timer = Timer::from_seconds(pause, TimerMode::Once);
        }
    }
}

/// Shows the card while the board is won, and lights the stars that had
/// their turn. Runs every frame, because a reveal moves on while `Game`
/// stays the same, so it writes only what differs.
fn paint_card(
    game: Res<Game>,
    card: Single<(&mut Visibility, Option<&Reveal>), With<Card>>,
    mut stars: Query<(&Star, &mut ImageNode)>,
    mut captions: Query<(&Caption, &mut TextColor)>,
) {
    let (mut visibility, reveal) = card.into_inner();
    // With no reveal on the card, every star has had its turn.
    let shown = match reveal {
        Some(reveal) => reveal.shown,
        None => 3,
    };
    let won = game.session().stars();
    // The card waits for the first star, so it doesn't hide the board's
    // ripple.
    let visible = won.is_some() && shown >= 1;
    visibility.set_if_neq(if visible {
        Visibility::Inherited
    } else {
        Visibility::Hidden
    });
    let Some(won) = won else {
        return;
    };
    for (star, mut image) in &mut stars {
        let color = if earned(star.place, won) && star.place <= shown {
            theme::LIME
        } else {
            theme::NAVY_LINE
        };
        if image.color != color {
            image.color = color;
        }
    }
    for (caption, mut ink) in &mut captions {
        let color = if earned(caption.place, won) {
            theme::CREAM
        } else {
            theme::DIM
        };
        ink.set_if_neq(TextColor(color));
    }
}

/// Writes the total when it changed, and pops it when it grew.
fn paint_total(
    game: Res<Game>,
    total: Single<(Entity, &mut Total, &mut Text)>,
    mut commands: Commands,
) {
    let (entity, mut total, mut text) = total.into_inner();
    let new = game.book().total_stars();
    if total.shown == Some(new) {
        return;
    }
    let grew = match total.shown {
        Some(old) => new > old,
        // The first paint has nothing to compare with, so a total loaded
        // from a save just appears.
        None => false,
    };
    if grew {
        commands.entity(entity).insert(Pop::new(1.3));
    }
    total.shown = Some(new);
    text.0 = new.to_string();
}

#[cfg(test)]
mod tests {
    use std::time::Duration;

    use bevy::ecs::system::RunSystemOnce;

    use super::*;
    use crate::game::Action;
    use crate::game::testing::{cleared_up_to, send, table};

    /// A table with the card, its stars and captions, the total, and the
    /// observer that starts a reveal.
    fn stars_table() -> World {
        let mut world = table();
        world.init_resource::<Time>();
        world.add_observer(on_tapped);
        world.spawn((Card, Visibility::Hidden));
        for place in 1..=3 {
            world.spawn((Star { place }, ImageNode::default()));
            world.spawn((Caption { place }, Text::default()));
        }
        world.spawn((Total::default(), Text::default()));
        world
    }

    /// Moves the clock on by `seconds`, then runs the card's two systems,
    /// as one frame of the running game would.
    fn frame(world: &mut World, seconds: f32) {
        world
            .resource_mut::<Time>()
            .advance_by(Duration::from_secs_f32(seconds));
        world.run_system_once(step_reveal).unwrap();
        world.run_system_once(paint_card).unwrap();
    }

    /// Clears the board on the table with its solution, tap by tap, as a
    /// player would.
    fn clear_live(world: &mut World) {
        let solution = world.resource::<Game>().session().puzzle().solution.clone();
        for index in solution {
            send(world, Action::Tap(index));
        }
    }

    fn card_shows(world: &mut World) -> bool {
        let mut card = world.query_filtered::<&Visibility, With<Card>>();
        *card.single(world).unwrap() == Visibility::Inherited
    }

    fn revealing(world: &mut World) -> bool {
        let mut reveals = world.query::<&Reveal>();
        reveals.iter(world).count() > 0
    }

    /// The places of the lit stars.
    fn lit(world: &mut World) -> Vec<usize> {
        let mut stars = world.query::<(&Star, &ImageNode)>();
        let mut places: Vec<usize> = stars
            .iter(world)
            .filter(|(_, image)| image.color == theme::LIME)
            .map(|(star, _)| star.place)
            .collect();
        places.sort();
        places
    }

    #[test]
    fn a_winning_tap_lights_the_stars_one_at_a_time() {
        let mut world = stars_table();
        clear_live(&mut world);
        assert!(revealing(&mut world));

        frame(&mut world, 0.65);
        assert!(!card_shows(&mut world), "the card waits for the first star");
        frame(&mut world, 0.06);
        assert!(card_shows(&mut world));
        assert_eq!(lit(&mut world), [1]);
        frame(&mut world, 0.33);
        assert_eq!(lit(&mut world), [1]);
        frame(&mut world, 0.06);
        assert_eq!(lit(&mut world), [1, 2]);
        frame(&mut world, 0.39);
        assert_eq!(lit(&mut world), [1, 2, 3]);
        assert!(!revealing(&mut world));
    }

    #[test]
    fn a_win_put_in_place_without_a_tap_shows_its_stars_at_once() {
        let mut world = stars_table();
        // A hint costs the par star, the third.
        world.insert_resource(cleared_up_to(1, 2));

        frame(&mut world, 0.0);
        assert!(card_shows(&mut world));
        assert_eq!(lit(&mut world), [1, 2]);
        assert!(!revealing(&mut world));
    }

    /// What the total says, and whether it's popping.
    fn total(world: &mut World) -> (String, bool) {
        world.run_system_once(paint_total).unwrap();
        let mut totals = world.query_filtered::<(&Text, Has<Pop>), With<Total>>();
        let (text, popping) = totals.single(world).unwrap();
        (text.0.clone(), popping)
    }

    #[test]
    fn the_total_counts_the_books_stars_and_pops_only_when_it_grows() {
        let mut world = stars_table();
        // As if loaded from a save: two boards with two stars each.
        world.insert_resource(cleared_up_to(2, 2));
        assert_eq!(total(&mut world), ("4".to_string(), false));

        send(&mut world, Action::NextBoard);
        assert_eq!(total(&mut world), ("4".to_string(), false));

        clear_live(&mut world);
        assert_eq!(total(&mut world), ("7".to_string(), true));
    }
}
