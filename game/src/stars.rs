//! Stars, wherever they show. The card of three on the cleared board after
//! a win, with the NEW BEST capsule and the line about the next tier under
//! them, the total in the top bar, and the small stars on the boards screen.
//!
//! The reveal starts on a winning `Tapped`, so a win loaded from disk shows
//! its stars at once and plays nothing. A boards cell gets its stars as it
//! appears, from `On<Add<BoardCell>>`.
//!
//! Hides: the star picture, the reveal timing, the words under the stars.

use bevy::prelude::*;
use plus_out_core::{Stars, Status};

use crate::animation::{Grow, Pop};
use crate::boards::BoardCell;
use crate::buttons::Look;
use crate::game::{Game, Tapped};
use crate::page::{self, Area, Page};
use crate::sound::{Cue, Play};
use crate::theme::{self, Fonts};

// The iOS app's timing, in seconds. The first star waits for the board's
// flash and the win chime.
const FIRST_STAR: f32 = 0.7;
const AFTER_EARNED: f32 = 0.38;
const AFTER_MISSED: f32 = 0.15;

const CARD_STAR: f32 = 40.0;
/// The width of each star's column on the card, so the three stand evenly
/// apart whatever their captions say.
const CARD_COLUMN: f32 = 110.0;
/// One size for every win, so nothing on the card moves when NEW BEST
/// comes in. It holds the stars, NEW BEST and the longest line about the
/// next tier, "LEGEND 99 opens with 15 more stars here". No tier ever
/// needs more than 15, because the board before it was cleared.
const CARD_WIDTH: f32 = 384.0;
const CARD_HEIGHT: f32 = 200.0;
const TOTAL_STAR: f32 = 16.0;
const CELL_STAR: f32 = 8.0;

/// The star picture. An image, because the font has no star.
#[derive(Resource)]
struct StarIcon(Handle<Image>);

impl FromWorld for StarIcon {
    fn from_world(world: &mut World) -> StarIcon {
        StarIcon(world.resource::<AssetServer>().load("images/star.png"))
    }
}

/// The card over the board. It waits for the first star, so it does not
/// hide the board's flash.
#[derive(Component)]
struct Card;

#[derive(Component)]
struct Star {
    place: usize,
}

/// One component for every text here, so one query writes them all without
/// two queries asking for the same `Text`.
#[derive(Component, Clone, Copy, Debug, PartialEq, Eq)]
enum Words {
    Caption(usize),
    Gate,
    Total,
}

#[derive(Component)]
struct NewBest;

#[derive(Component)]
struct Reveal {
    timer: Timer,
    shown: usize,
}

fn earned(place: usize, stars: Stars) -> bool {
    match place {
        1 => true,
        2 => stars.no_undo,
        _ => stars.par,
    }
}

fn lit(place: usize, stars: Stars, reveal: Option<&Reveal>) -> bool {
    earned(place, stars) && reveal.is_none_or(|reveal| place <= reveal.shown)
}

fn new_best_shows(game: &Game, reveal: Option<&Reveal>) -> bool {
    game.new_best() && reveal.is_some_and(|reveal| reveal.shown == 3)
}

fn words(words: Words, game: &Game) -> String {
    let session = game.session();
    match words {
        Words::Caption(1) => "CLEARED".to_string(),
        Words::Caption(2) => "NO UNDO".to_string(),
        Words::Caption(_) if session.hints_used() > 0 => "HINT USED".to_string(),
        Words::Caption(_) => format!("PAR {}", session.puzzle().par()),
        Words::Gate => gate(game),
        Words::Total => game.book().total_stars().to_string(),
    }
}

fn gate(game: &Game) -> String {
    let won = game.session().status() == Status::Won;
    let Some(tier) = game.locked_tier().filter(|_| won) else {
        return String::new();
    };
    let needed = game.book().stars_needed_to_unlock(tier);
    let stars = if needed == 1 { "star" } else { "stars" };
    format!("{} opens with {needed} more {stars} here", tier.name())
}

/// The first paint starts from an empty text, so a total loaded from disk
/// does not pop.
fn grew(old: &str, new: &str) -> bool {
    match (old.parse::<usize>(), new.parse::<usize>()) {
        (Ok(old), Ok(new)) => new > old,
        _ => false,
    }
}

pub fn plugin(app: &mut App) {
    app.init_resource::<StarIcon>()
        .add_systems(Startup, spawn_stars)
        .add_systems(Update, (step_reveal, (paint_stars, paint_new_best)).chain())
        .add_observer(on_tapped)
        .add_observer(star_cell);
}

fn spawn_stars(
    mut commands: Commands,
    page: Single<Entity, With<Page>>,
    icon: Res<StarIcon>,
    fonts: Res<Fonts>,
) {
    // In the board's row, so it lies over the board without moving any row.
    commands.spawn((
        Card,
        Node {
            width: px(CARD_WIDTH),
            height: px(CARD_HEIGHT),
            flex_direction: FlexDirection::Column,
            // A card with less to say keeps its words in the middle.
            justify_content: JustifyContent::Center,
            align_items: AlignItems::Center,
            align_self: AlignSelf::Center,
            row_gap: px(14),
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
            (
                Node {
                    display: Display::Grid,
                    grid_template_columns: RepeatedGridTrack::px(3, CARD_COLUMN),
                    ..default()
                },
                children![
                    star_and_caption(1, &icon, &fonts),
                    star_and_caption(2, &icon, &fonts),
                    star_and_caption(3, &icon, &fonts),
                ],
            ),
            (
                NewBest,
                Node {
                    display: Display::None,
                    padding: UiRect::axes(px(10), px(3)),
                    border_radius: BorderRadius::all(px(11)),
                    ..default()
                },
                BackgroundColor(theme::LIME),
                children![theme::label("NEW BEST", theme::TAG, theme::NAVY, &fonts)],
            ),
            (
                Words::Gate,
                theme::label("", theme::SMALL, theme::LIME, &fonts)
            ),
        ],
    ));
    // The middle third of the top bar, between BOARDS and SOUND. Filled and
    // with no outline, so it reads as a count, not a button. It stretches to
    // the buttons' height.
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
                    ImageNode::new(icon.0.clone()).with_color(theme::LIME),
                    Node {
                        width: px(TOTAL_STAR),
                        height: px(TOTAL_STAR),
                        ..default()
                    },
                ),
                (Words::Total, theme::label("", 18.0, theme::LIME, &fonts)),
            ],
        )],
    ));
}

fn star_and_caption(place: usize, icon: &StarIcon, fonts: &Fonts) -> impl Bundle {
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
                ImageNode::new(icon.0.clone()).with_color(theme::NAVY_LINE),
                Node {
                    width: px(CARD_STAR),
                    height: px(CARD_STAR),
                    ..default()
                },
            ),
            (
                Words::Caption(place),
                theme::label("", theme::SMALL, theme::CREAM, fonts)
            ),
        ],
    )
}

fn on_tapped(tapped: On<Tapped>, card: Single<Entity, With<Card>>, mut commands: Commands) {
    if tapped.0.status == Status::Won {
        commands.entity(*card).insert(Reveal {
            timer: Timer::from_seconds(FIRST_STAR, TimerMode::Once),
            shown: 0,
        });
    }
}

fn step_reveal(
    time: Res<Time>,
    game: Res<Game>,
    mut cards: Query<(Entity, &mut Reveal)>,
    stars: Query<(Entity, &Star)>,
    mut commands: Commands,
) {
    for (card, mut reveal) in &mut cards {
        // TRY AGAIN can end the win halfway through.
        let Some(won) = game.session().stars() else {
            commands.entity(card).remove::<Reveal>();
            continue;
        };
        if !reveal.timer.tick(time.delta()).just_finished() {
            continue;
        }
        if reveal.shown == 3 {
            if won.count() == 3 {
                commands.trigger(Play(Cue::Perfect));
            }
            continue;
        }
        reveal.shown += 1;
        let place = reveal.shown;
        if place == 1 {
            commands.entity(card).insert(Grow::from(0.9));
        }
        let pause = if earned(place, won) {
            for (star, _) in stars.iter().filter(|(_, star)| star.place == place) {
                commands.entity(star).insert(Grow::from(0.85));
            }
            commands.trigger(Play(Cue::Star(place)));
            AFTER_EARNED
        } else {
            AFTER_MISSED
        };
        reveal.timer = Timer::from_seconds(pause, TimerMode::Once);
    }
}

/// Runs every frame, because the reveal moves on while `Game` stays the same.
/// Writes only what differs, so an unchanged text is not laid out again.
fn paint_stars(
    game: Res<Game>,
    card: Single<(&mut Visibility, Option<&Reveal>), With<Card>>,
    mut stars: Query<(&Star, &mut ImageNode)>,
    mut texts: Query<(Entity, &Words, &mut Text, &mut TextColor, &mut Node)>,
    mut commands: Commands,
) {
    let won = game.session().stars();
    let (mut visibility, reveal) = card.into_inner();
    let first_star_out = reveal.is_none_or(|reveal| reveal.shown >= 1);
    visibility.set_if_neq(if won.is_some() && first_star_out {
        Visibility::Inherited
    } else {
        Visibility::Hidden
    });

    for (star, mut image) in &mut stars {
        let color = match won {
            Some(stars) if lit(star.place, stars, reveal) => theme::LIME,
            _ => theme::NAVY_LINE,
        };
        if image.color != color {
            image.color = color;
        }
    }

    for (entity, kind, mut text, mut ink, mut node) in &mut texts {
        if let (Words::Caption(place), Some(stars)) = (*kind, won) {
            let color = if earned(place, stars) {
                theme::CREAM
            } else {
                theme::DIM
            };
            ink.set_if_neq(TextColor(color));
        }
        let new = words(*kind, &game);
        if *kind == Words::Gate {
            // Gone, not just empty, so the card keeps no gap for it.
            let display = if new.is_empty() {
                Display::None
            } else {
                Display::Flex
            };
            if node.display != display {
                node.display = display;
            }
        }
        if text.0 == new {
            continue;
        }
        if *kind == Words::Total && grew(&text.0, &new) {
            commands.entity(entity).insert(Pop::new(1.3));
        }
        text.0 = new;
    }
}

/// Its place is kept from the first star, and it shows with the third, so
/// the words under it do not move when it comes in.
fn paint_new_best(
    game: Res<Game>,
    reveal: Single<Option<&Reveal>, With<Card>>,
    capsule: Single<(&mut Node, &mut Visibility), With<NewBest>>,
) {
    let (mut node, mut visibility) = capsule.into_inner();
    let display = if game.new_best() {
        Display::Flex
    } else {
        Display::None
    };
    if node.display != display {
        node.display = display;
    }
    visibility.set_if_neq(if new_best_shows(&game, *reveal) {
        Visibility::Inherited
    } else {
        Visibility::Hidden
    });
}

/// The stars fill from the left, as a rating does.
fn star_cell(
    add: On<Add<BoardCell>>,
    cells: Query<(&BoardCell, &Look)>,
    game: Res<Game>,
    icon: Res<StarIcon>,
    mut commands: Commands,
) {
    let Ok((cell, look)) = cells.get(add.entity) else {
        return;
    };
    let Some(best) = game.book().best_for(cell.number) else {
        return;
    };
    // A lime cell needs dark stars.
    let (on, off) = match look {
        Look::Primary => (theme::NAVY, theme::NAVY.with_alpha(0.3)),
        Look::Quiet => (theme::LIME, theme::NAVY_LINE),
    };
    let count = best.count();
    let star = |position: usize| {
        (
            ImageNode::new(icon.0.clone()).with_color(if position <= count { on } else { off }),
            Node {
                width: px(CELL_STAR),
                height: px(CELL_STAR),
                ..default()
            },
            Pickable::IGNORE,
        )
    };
    commands.entity(add.entity).with_child((
        Node {
            position_type: PositionType::Absolute,
            left: px(0),
            right: px(0),
            bottom: px(3),
            justify_content: JustifyContent::Center,
            column_gap: px(2),
            ..default()
        },
        Pickable::IGNORE,
        children![star(1), star(2), star(3)],
    ));
}

#[cfg(test)]
mod tests {
    use std::time::Duration;

    use bevy::ecs::system::RunSystemOnce;
    use plus_out_core::CELL_COUNT;

    use super::*;
    use crate::game::{Action, testing};

    #[derive(Resource, Default)]
    struct Heard(Vec<Cue>);

    fn hear(play: On<Play>, mut heard: ResMut<Heard>) {
        heard.0.push(play.0);
    }

    fn stars_table() -> World {
        let mut world = testing::table();
        world.insert_resource(Time::<()>::default());
        world.insert_resource(StarIcon(Handle::default()));
        world.init_resource::<Heard>();
        world.add_observer(hear);
        world.add_observer(on_tapped);
        world.spawn((Card, Node::default(), Visibility::Hidden));
        for place in 1..=3 {
            world.spawn((Star { place }, ImageNode::default()));
            world.spawn((Words::Caption(place), Text::default()));
        }
        world.spawn((
            NewBest,
            Node {
                display: Display::None,
                ..default()
            },
            Visibility::Hidden,
        ));
        world.spawn((Words::Gate, Text::default()));
        world.spawn((Words::Total, Text::default()));
        world
    }

    fn frame(world: &mut World, seconds: f32) -> (Vec<usize>, Vec<Cue>) {
        world
            .resource_mut::<Time>()
            .advance_by(Duration::from_secs_f32(seconds));
        world
            .run_system_once(step_reveal)
            .expect("step_reveal runs");
        world
            .run_system_once(paint_stars)
            .expect("paint_stars runs");
        world
            .run_system_once(paint_new_best)
            .expect("paint_new_best runs");
        (lit_places(world), world.resource::<Heard>().0.clone())
    }

    fn lit_places(world: &mut World) -> Vec<usize> {
        let mut stars = world.query::<(&Star, &ImageNode)>();
        let mut places: Vec<usize> = stars
            .iter(world)
            .filter(|(_, image)| image.color == theme::LIME)
            .map(|(star, _)| star.place)
            .collect();
        places.sort();
        places
    }

    fn card_shows(world: &mut World) -> bool {
        let mut card = world.query_filtered::<&Visibility, With<Card>>();
        *card.single(world).unwrap() == Visibility::Inherited
    }

    fn revealing(world: &mut World) -> bool {
        let mut reveals = world.query::<&Reveal>();
        reveals.iter(world).count() == 1
    }

    fn capsule_shows(world: &mut World) -> bool {
        let mut capsule = world.query_filtered::<&Visibility, With<NewBest>>();
        *capsule.single(world).unwrap() == Visibility::Inherited
    }

    /// Laid out, seen or not.
    fn capsule_has_its_place(world: &mut World) -> bool {
        let mut capsule = world.query_filtered::<&Node, With<NewBest>>();
        capsule.single(world).unwrap().display == Display::Flex
    }

    fn text(world: &mut World, which: Words) -> (String, Color) {
        let mut texts = world.query::<(&Words, &Text, &TextColor)>();
        let (_, text, ink) = texts
            .iter(world)
            .find(|(words, ..)| **words == which)
            .unwrap();
        (text.0.clone(), ink.0)
    }

    fn grows(world: &mut World) -> Vec<usize> {
        let mut stars = world.query_filtered::<&Star, With<Grow>>();
        let mut places: Vec<usize> = stars.iter(world).map(|star| star.place).collect();
        places.sort();
        places
    }

    fn finish_reveal(world: &mut World) {
        for _ in 0..5 {
            frame(world, 1.0);
        }
    }

    fn clear_with_an_undo(world: &mut World) {
        let session = world.resource::<Game>().session().clone();
        let wasted = (0..CELL_COUNT)
            .find(|&index| !session.puzzle().solution.contains(&index))
            .unwrap();
        testing::send(world, Action::Tap(wasted));
        testing::send(world, Action::Undo);
        for index in session.puzzle().solution.clone() {
            testing::send(world, Action::Tap(index));
        }
        let stars = world.resource::<Game>().session().stars().unwrap();
        assert!(!stars.no_undo && stars.par);
    }

    // The times below are the iOS app's. The first star comes 0.7 seconds
    // after the winning tap, the next 0.38 after an earned star and 0.15
    // after a missed one.

    #[test]
    fn a_live_three_star_win_lights_the_stars_in_order_with_their_notes() {
        let mut world = stars_table();
        testing::clear(&mut world, 3);
        assert!(revealing(&mut world));

        assert_eq!(frame(&mut world, 0.65), (vec![], vec![]));
        assert!(!card_shows(&mut world), "the card waits for the first star");
        assert_eq!(frame(&mut world, 0.06), (vec![1], vec![Cue::Star(1)]));
        assert!(card_shows(&mut world));
        assert_eq!(grows(&mut world), [1]);
        assert_eq!(frame(&mut world, 0.33), (vec![1], vec![Cue::Star(1)]));
        let two = vec![Cue::Star(1), Cue::Star(2)];
        assert_eq!(frame(&mut world, 0.06), (vec![1, 2], two.clone()));
        assert_eq!(frame(&mut world, 0.33), (vec![1, 2], two));
        let three = vec![Cue::Star(1), Cue::Star(2), Cue::Star(3)];
        assert_eq!(frame(&mut world, 0.06), (vec![1, 2, 3], three.clone()));
        assert_eq!(grows(&mut world), [1, 2, 3]);
        assert_eq!(frame(&mut world, 0.33), (vec![1, 2, 3], three.clone()));
        let perfect = [three, vec![Cue::Perfect]].concat();
        assert_eq!(frame(&mut world, 0.06), (vec![1, 2, 3], perfect.clone()));
        finish_reveal(&mut world);
        assert_eq!(world.resource::<Heard>().0, perfect, "nothing plays twice");
    }

    #[test]
    fn a_two_star_win_skips_the_note_for_the_star_it_missed() {
        let mut world = stars_table();
        clear_with_an_undo(&mut world);

        assert_eq!(frame(&mut world, 0.71), (vec![1], vec![Cue::Star(1)]));
        assert_eq!(frame(&mut world, 0.33), (vec![1], vec![Cue::Star(1)]));
        assert_eq!(frame(&mut world, 0.06), (vec![1], vec![Cue::Star(1)]));
        assert_eq!(frame(&mut world, 0.10), (vec![1], vec![Cue::Star(1)]));
        let two = vec![Cue::Star(1), Cue::Star(3)];
        assert_eq!(frame(&mut world, 0.06), (vec![1, 3], two.clone()));
        assert_eq!(grows(&mut world), [1, 3]);
        finish_reveal(&mut world);
        assert_eq!(world.resource::<Heard>().0, two, "no Perfect");
        assert_eq!(text(&mut world, Words::Caption(1)).1, theme::CREAM);
        assert_eq!(text(&mut world, Words::Caption(2)).1, theme::DIM);
        assert_eq!(text(&mut world, Words::Caption(3)).1, theme::CREAM);
    }

    #[test]
    fn a_win_put_in_place_without_a_tap_shows_every_star_at_once_and_plays_nothing() {
        let mut world = stars_table();
        world.insert_resource(testing::after(&testing::winning_taps()));

        assert_eq!(frame(&mut world, 0.0), (vec![1, 2, 3], vec![]));
        assert!(card_shows(&mut world));
        assert!(!revealing(&mut world));
        finish_reveal(&mut world);
        assert!(world.resource::<Heard>().0.is_empty());
        assert!(!capsule_shows(&mut world));
        assert!(grows(&mut world).is_empty());
    }

    #[test]
    fn try_again_halfway_through_ends_the_reveal() {
        let mut world = stars_table();
        testing::clear(&mut world, 2);
        assert_eq!(frame(&mut world, 0.71), (vec![1], vec![Cue::Star(1)]));

        testing::send(&mut world, Action::Restart);
        assert_eq!(frame(&mut world, 0.39), (vec![], vec![Cue::Star(1)]));
        assert!(!revealing(&mut world));
        assert!(!card_shows(&mut world));
        finish_reveal(&mut world);
        assert_eq!(world.resource::<Heard>().0, [Cue::Star(1)]);
    }

    #[test]
    fn new_best_shows_after_a_live_reveal_that_beat_the_record() {
        let mut world = stars_table();
        testing::clear(&mut world, 3);
        frame(&mut world, 0.71);
        assert!(
            capsule_has_its_place(&mut world),
            "kept from the first star, so nothing moves when it shows"
        );
        frame(&mut world, 0.39);
        assert!(!capsule_shows(&mut world), "not before the third star");
        frame(&mut world, 0.39);
        assert!(capsule_shows(&mut world));
        finish_reveal(&mut world);
        assert!(capsule_shows(&mut world), "it stays");

        testing::send(&mut world, Action::NextBoard);
        frame(&mut world, 0.0);
        assert!(!capsule_shows(&mut world), "a new board hides it");
    }

    #[test]
    fn new_best_stays_hidden_after_a_replay_that_only_matched_the_record() {
        let mut world = stars_table();
        testing::clear(&mut world, 3);
        testing::send(&mut world, Action::NextBoard);
        testing::send(&mut world, Action::Play(1));
        testing::clear(&mut world, 3);

        assert!(revealing(&mut world));
        finish_reveal(&mut world);
        assert_eq!(lit_places(&mut world), [1, 2, 3]);
        assert!(!capsule_shows(&mut world));
    }

    #[test]
    fn the_captions_name_each_star() {
        let mut world = stars_table();
        testing::clear(&mut world, 3);
        frame(&mut world, 0.0);
        let par = world.resource::<Game>().session().puzzle().par();
        assert_eq!(text(&mut world, Words::Caption(1)).0, "CLEARED");
        assert_eq!(text(&mut world, Words::Caption(2)).0, "NO UNDO");
        assert_eq!(text(&mut world, Words::Caption(3)).0, format!("PAR {par}"));

        testing::send(&mut world, Action::Restart);
        testing::clear(&mut world, 2);
        frame(&mut world, 0.0);
        assert_eq!(text(&mut world, Words::Caption(3)).0, "HINT USED");
    }

    #[test]
    fn the_gate_line_counts_the_stars_the_next_tier_needs() {
        let mut world = testing::table();
        testing::clear_up_to(&mut world, 15, 1);
        assert_eq!(
            gate(world.resource::<Game>()),
            "DEEP opens with 15 more stars here"
        );

        testing::send(&mut world, Action::Play(3));
        assert_eq!(gate(world.resource::<Game>()), "", "only after a win");

        let mut world = testing::table();
        testing::clear_up_to(&mut world, 14, 2);
        testing::send(&mut world, Action::NextBoard);
        testing::clear(&mut world, 1);
        assert_eq!(
            gate(world.resource::<Game>()),
            "DEEP opens with 1 more star here"
        );

        let mut world = testing::table();
        testing::clear_up_to(&mut world, 15, 2);
        assert_eq!(gate(world.resource::<Game>()), "", "DEEP is open");
    }

    fn total(world: &mut World) -> (String, bool) {
        let mut texts = world.query::<(&Words, &Text, Has<Pop>)>();
        let (_, text, popping) = texts
            .iter(world)
            .find(|(words, ..)| **words == Words::Total)
            .unwrap();
        (text.0.clone(), popping)
    }

    #[test]
    fn the_total_pops_when_it_goes_up_but_not_when_it_is_loaded() {
        let mut world = stars_table();
        world.insert_resource(testing::after(&testing::winning_taps()));
        frame(&mut world, 0.0);
        assert_eq!(total(&mut world), ("3".to_string(), false));

        testing::send(&mut world, Action::NextBoard);
        testing::clear(&mut world, 2);
        frame(&mut world, 0.0);
        assert_eq!(total(&mut world), ("5".to_string(), true));
    }

    fn cells_table() -> World {
        let mut world = testing::table();
        world.insert_resource(StarIcon(Handle::default()));
        world.add_observer(star_cell);
        world
    }

    fn cell_stars(world: &mut World, look: Look) -> Vec<Color> {
        let cell = world
            .spawn((BoardCell { number: 1 }, look, Node::default()))
            .id();
        world.flush();
        let Some(children) = world.get::<Children>(cell) else {
            return Vec::new();
        };
        let rows: Vec<Entity> = children.iter().collect();
        let stars: Vec<Entity> = rows
            .iter()
            .flat_map(|&row| world.get::<Children>(row).unwrap().iter())
            .collect();
        stars
            .iter()
            .map(|&star| world.get::<ImageNode>(star).unwrap().color)
            .collect()
    }

    #[test]
    fn a_boards_cell_shows_the_best_stars_of_its_board() {
        let mut world = cells_table();
        clear_with_an_undo(&mut world);
        assert_eq!(
            cell_stars(&mut world, Look::Quiet),
            [theme::LIME, theme::LIME, theme::NAVY_LINE]
        );
        assert_eq!(
            cell_stars(&mut world, Look::Primary),
            [theme::NAVY, theme::NAVY, theme::NAVY.with_alpha(0.3)]
        );
    }

    #[test]
    fn a_boards_cell_for_a_board_never_cleared_has_no_stars() {
        let mut world = cells_table();
        assert!(cell_stars(&mut world, Look::Quiet).is_empty());
    }
}
