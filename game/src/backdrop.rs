//! Backdrop. A field of slowly drifting light behind the page, in the
//! colours of the tier being played.
//!
//! This is the "shader and material" module. `Material2d`, `AsBindGroup`,
//! `ShaderType` and the WESL file appear here and nowhere else. The shader
//! is `assets/shaders/backdrop.wesl`, a port of the iOS app's
//! `ChapterField.metal`.
//!
//! Nothing else in the game needs to know it is there. The palette and the
//! life of the backdrop, which grows with the stars earned in the tier, are
//! state read from `Game`. Ripples are moments. This module listens for
//! `Tapped` and hands the shader a reaction at the tapped tile.
//!
//! Hides: the uniform layout, the shader clock, the tier palettes, how a
//! tile's place on screen becomes a point in the shader.

use bevy::prelude::*;
use bevy::reflect::TypePath;
use bevy::render::render_resource::{AsBindGroup, ShaderType};
use bevy::shader::ShaderRef;
use bevy::sprite_render::{Material2d, Material2dPlugin};
use bevy::window::PrimaryWindow;
use plus_out_core::{BOARDS_PER_TIER, ProgressBook, Status, TapOutcome, Tier};

use crate::board::{GAP, TILE, Tile};
use crate::game::{Game, Tapped};

const REACTIONS: usize = 8;

const TAP: f32 = 1.0;
const CLEAR: f32 = 2.0;

const MOST_STARS: usize = BOARDS_PER_TIER as usize * 3;

#[derive(Component)]
struct Backdrop;

#[derive(Asset, TypePath, AsBindGroup, Debug, Clone, Default)]
struct BackdropMaterial {
    #[uniform(0)]
    params: Params,
    oldest: usize,
}

/// Must match `struct Params` in backdrop.wesl field for field.
#[derive(Debug, Clone, Default, ShaderType)]
struct Params {
    top: Vec4,
    bottom: Vec4,
    glow_a: Vec4,
    glow_b: Vec4,
    life: f32,
    scale_factor: f32,
    cell_pitch: f32,
    reactions: [Vec4; REACTIONS],
}

impl Material2d for BackdropMaterial {
    fn fragment_shader() -> ShaderRef {
        "shaders/backdrop.wesl".into()
    }
}

#[derive(Clone, Copy, Debug, PartialEq)]
struct Palette {
    top: Vec4,
    bottom: Vec4,
    glow_a: Vec4,
    glow_b: Vec4,
}

const fn colours(top: u32, bottom: u32, glow_a: u32, glow_b: u32) -> Palette {
    Palette {
        top: srgb(top),
        bottom: srgb(bottom),
        glow_a: srgb(glow_a),
        glow_b: srgb(glow_b),
    }
}

const fn srgb(hex: u32) -> Vec4 {
    Vec4::new(
        ((hex >> 16) & 0xFF) as f32 / 255.0,
        ((hex >> 8) & 0xFF) as f32 / 255.0,
        (hex & 0xFF) as f32 / 255.0,
        1.0,
    )
}

const PALETTES: [(&str, Palette); 10] = [
    ("TIDE", colours(0x0B2C3C, 0x04111C, 0x2FB5B0, 0x2A6FB0)),
    ("DEEP", colours(0x0B1B40, 0x030817, 0x2F7BE0, 0x1FA0C8)),
    ("DUSK", colours(0x171B4C, 0x06071C, 0x5A6BF0, 0x9A6AD8)),
    ("SLATE", colours(0x181F30, 0x070A12, 0x7F9CC8, 0x3A5A8A)),
    ("MOON", colours(0x1B1A3A, 0x080817, 0xA88BE0, 0x5A70C8)),
    ("PLUM", colours(0x25112F, 0x0B0512, 0xB050B8, 0x6A3AC0)),
    ("WINE", colours(0x2A0D25, 0x0C040C, 0xD04A8A, 0x8A3AB0)),
    ("JADE", colours(0x0A2A25, 0x03100D, 0x2FC09A, 0x2A8AB0)),
    ("VOID", colours(0x0B0D1E, 0x010207, 0xBFC8FF, 0x5060C0)),
    ("AURORA", colours(0x0C1F2F, 0x030A12, 0x3FE0B0, 0x9A70FF)),
];

fn palette(tier: Tier) -> Palette {
    PALETTES[tier.index as usize % PALETTES.len()].1
}

fn life(book: &ProgressBook, tier: Tier) -> f32 {
    book.stars_in(tier) as f32 / MOST_STARS as f32
}

fn push(material: &mut BackdropMaterial, reaction: Vec4) {
    material.params.reactions[material.oldest] = reaction;
    material.oldest = (material.oldest + 1) % REACTIONS;
}

fn reactions(outcome: &TapOutcome, centre: Vec2, now: f32) -> Vec<Vec4> {
    let mut list = vec![Vec4::new(centre.x, centre.y, now, TAP)];
    if outcome.status == Status::Won {
        list.push(Vec4::new(centre.x, centre.y, now, CLEAR));
    }
    list
}

pub fn plugin(app: &mut App) {
    app.add_plugins(Material2dPlugin::<BackdropMaterial>::default())
        .add_systems(Startup, spawn_backdrop)
        .add_systems(
            Update,
            (
                fit_backdrop,
                paint_backdrop.run_if(resource_changed::<Game>),
            ),
        )
        .add_observer(on_tapped);
}

fn spawn_backdrop(
    mut commands: Commands,
    mut meshes: ResMut<Assets<Mesh>>,
    mut materials: ResMut<Assets<BackdropMaterial>>,
) {
    commands.spawn((
        Backdrop,
        Mesh2d(meshes.add(Rectangle::new(1.0, 1.0))),
        MeshMaterial2d(materials.add(BackdropMaterial::default())),
    ));
}

fn fit_backdrop(
    window: Single<&Window, With<PrimaryWindow>>,
    mut backdrop: Single<&mut Transform, With<Backdrop>>,
) {
    let size = Vec3::new(window.width(), window.height(), 1.0);
    if backdrop.scale != size {
        backdrop.scale = size;
    }
}

fn paint_backdrop(
    game: Res<Game>,
    backdrop: Single<&MeshMaterial2d<BackdropMaterial>>,
    mut materials: ResMut<Assets<BackdropMaterial>>,
) {
    let Some(mut material) = materials.get_mut(&backdrop.0) else {
        return;
    };
    let tier = Tier::for_board(game.session().puzzle().number);
    let palette = palette(tier);
    let params = &mut material.params;
    params.top = palette.top;
    params.bottom = palette.bottom;
    params.glow_a = palette.glow_a;
    params.glow_b = palette.glow_b;
    params.life = life(game.book(), tier);
}

/// A tile's `UiGlobalTransform` holds its centre in physical pixels.
fn on_tapped(
    tapped: On<Tapped>,
    tiles: Query<(&Tile, &UiGlobalTransform, &ComputedNode)>,
    time: Res<Time>,
    backdrop: Single<&MeshMaterial2d<BackdropMaterial>>,
    mut materials: ResMut<Assets<BackdropMaterial>>,
) {
    let outcome = &tapped.0;
    let Some((_, transform, node)) = tiles.iter().find(|(tile, ..)| tile.index == outcome.index)
    else {
        return;
    };
    let Some(mut material) = materials.get_mut(&backdrop.0) else {
        return;
    };
    let scale_factor = node.inverse_scale_factor.recip();
    material.params.scale_factor = scale_factor;
    material.params.cell_pitch = (TILE + GAP) * scale_factor;
    // The shader's `globals.time` is this clock, wrapped.
    let now = time.elapsed_secs_wrapped();
    for reaction in reactions(outcome, transform.translation, now) {
        push(&mut material, reaction);
    }
}

#[cfg(test)]
mod tests {
    use std::time::Duration;

    use bevy::ecs::system::RunSystemOnce;
    use plus_out_core::{CELL_COUNT, SIZE};

    use super::*;
    use crate::game::{Action, testing};

    fn rgb(red: u8, green: u8, blue: u8) -> Vec3 {
        Vec3::new(f32::from(red), f32::from(green), f32::from(blue)) / 255.0
    }

    #[test]
    fn each_named_tier_has_its_own_palette_and_legends_go_round_again() {
        let tide = palette(Tier { index: 0 });
        assert_eq!(tide.top.truncate(), rgb(0x0B, 0x2C, 0x3C));
        assert_eq!(tide.bottom.truncate(), rgb(0x04, 0x11, 0x1C));
        assert_eq!(tide.glow_a.truncate(), rgb(0x2F, 0xB5, 0xB0));
        assert_eq!(tide.glow_b.truncate(), rgb(0x2A, 0x6F, 0xB0));
        let aurora = palette(Tier { index: 9 });
        assert_eq!(aurora.top.truncate(), rgb(0x0C, 0x1F, 0x2F));
        assert_eq!(aurora.glow_b.truncate(), rgb(0x9A, 0x70, 0xFF));

        for (index, (name, _)) in PALETTES.iter().enumerate() {
            assert_eq!(
                *name,
                Tier {
                    index: index as u32
                }
                .name()
            );
        }
        let named: Vec<Palette> = (0..10).map(|index| palette(Tier { index })).collect();
        for (i, a) in named.iter().enumerate() {
            for b in &named[i + 1..] {
                assert_ne!(a, b);
            }
        }
        assert_eq!(palette(Tier { index: 10 }), tide);
        assert_eq!(palette(Tier { index: 11 }), named[1]);
    }

    #[test]
    fn life_is_the_share_of_the_tiers_45_stars() {
        let mut world = testing::table();
        testing::clear(&mut world, 3);
        let book = world.resource::<Game>().book();
        assert_eq!(life(book, Tier { index: 0 }), 3.0 / 45.0);

        let mut world = testing::table();
        testing::clear_up_to(&mut world, 15, 3);
        let book = world.resource::<Game>().book();
        assert_eq!(life(book, Tier { index: 0 }), 1.0);
        assert_eq!(life(book, Tier { index: 1 }), 0.0);
    }

    fn starts(material: &BackdropMaterial) -> Vec<f32> {
        let mut starts: Vec<f32> = material
            .params
            .reactions
            .iter()
            .filter(|reaction| reaction.w != 0.0)
            .map(|reaction| reaction.z)
            .collect();
        starts.sort_by(f32::total_cmp);
        starts
    }

    fn push_started_at(material: &mut BackdropMaterial, start: f32) {
        push(material, Vec4::new(0.0, 0.0, start, TAP));
    }

    #[test]
    fn empty_slots_fill_first_then_the_oldest_reaction_goes() {
        let mut material = BackdropMaterial::default();
        for start in 1..=8 {
            push_started_at(&mut material, start as f32);
        }
        assert_eq!(starts(&material), [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0]);
        push_started_at(&mut material, 9.0);
        assert_eq!(starts(&material), [2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0]);
        push_started_at(&mut material, 10.0);
        assert_eq!(starts(&material), [3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0]);
    }

    #[test]
    fn the_oldest_reaction_goes_after_the_clock_wraps() {
        let mut material = BackdropMaterial::default();
        for start in 3592..=3599 {
            push_started_at(&mut material, start as f32);
        }
        push_started_at(&mut material, 1.0);
        push_started_at(&mut material, 2.0);
        assert_eq!(
            starts(&material),
            [1.0, 2.0, 3594.0, 3595.0, 3596.0, 3597.0, 3598.0, 3599.0]
        );
    }

    fn outcome(status: Status) -> TapOutcome {
        TapOutcome {
            index: 12,
            affected: vec![7, 11, 12, 13, 17],
            became_zero: Vec::new(),
            status,
        }
    }

    /// The shader does not care which slot holds which reaction.
    fn by_kind(mut reactions: Vec<Vec4>) -> Vec<Vec4> {
        reactions.sort_by(|a, b| a.w.total_cmp(&b.w));
        reactions
    }

    #[test]
    fn a_tap_sends_a_ripple_and_a_winning_tap_a_wave_as_well() {
        let at = Vec2::new(300.0, 400.0);
        let ripple = Vec4::new(300.0, 400.0, 7.5, TAP);
        let wave = Vec4::new(300.0, 400.0, 7.5, CLEAR);
        assert_eq!(reactions(&outcome(Status::Playing), at, 7.5), [ripple]);
        assert_eq!(reactions(&outcome(Status::Failed), at, 7.5), [ripple]);
        let won = reactions(&outcome(Status::Won), at, 7.5);
        assert_eq!(by_kind(won), [ripple, wave]);
    }

    #[test]
    fn the_shader_reads_the_same_numbers() {
        let shader = include_str!("../assets/shaders/backdrop.wesl");
        assert!(shader.contains(&format!("const REACTIONS: u32 = {REACTIONS}u;")));
        assert!(shader.contains(&format!("const TAP: f32 = {TAP:?};")));
        assert!(shader.contains(&format!("const CLEAR: f32 = {CLEAR:?};")));
    }

    fn centre(index: usize) -> Vec2 {
        let column = (index % SIZE) as f32;
        let row = (index / SIZE) as f32;
        Vec2::new(200.0 + 168.0 * column, 300.0 + 168.0 * row)
    }

    fn add_backdrop(world: &mut World) -> Handle<BackdropMaterial> {
        world.init_resource::<Time>();
        world.init_resource::<Assets<BackdropMaterial>>();
        let material = world
            .resource_mut::<Assets<BackdropMaterial>>()
            .add(BackdropMaterial::default());
        world.spawn((Backdrop, MeshMaterial2d(material.clone())));
        for index in 0..CELL_COUNT {
            world.spawn((
                Tile { index },
                UiGlobalTransform::from_translation(centre(index)),
                ComputedNode {
                    inverse_scale_factor: 0.5,
                    ..default()
                },
            ));
        }
        world.add_observer(on_tapped);
        material
    }

    fn params(world: &World, material: &Handle<BackdropMaterial>) -> Params {
        let materials = world.resource::<Assets<BackdropMaterial>>();
        materials
            .get(material)
            .expect("the material lives")
            .params
            .clone()
    }

    fn shown(params: &Params) -> Vec<Vec4> {
        let reactions = params.reactions.iter().copied();
        by_kind(reactions.filter(|reaction| reaction.w != 0.0).collect())
    }

    #[test]
    fn a_tap_ripples_from_the_centre_of_the_tapped_tile() {
        let mut world = testing::table();
        let material = add_backdrop(&mut world);
        world
            .resource_mut::<Time>()
            .advance_to(Duration::from_secs(3600) + Duration::from_secs_f64(12.5));
        testing::send(&mut world, Action::Tap(7));
        assert_eq!(world.resource::<Game>().session().status(), Status::Playing);

        let params = params(&world, &material);
        assert_eq!(shown(&params), [Vec4::new(536.0, 468.0, 12.5, TAP)]);
        assert_eq!(params.scale_factor, 2.0);
        assert_eq!(params.cell_pitch, 168.0);
    }

    #[test]
    fn a_winning_tap_also_sends_a_wave_from_the_same_tile() {
        let mut world = testing::table();
        let mut taps = testing::winning_taps();
        let Some(Action::Tap(last)) = taps.pop() else {
            panic!("the winning taps end with a tap");
        };
        for tap in taps {
            testing::send(&mut world, tap);
        }
        let material = add_backdrop(&mut world);
        world
            .resource_mut::<Time>()
            .advance_by(Duration::from_secs(2));
        testing::send(&mut world, Action::Tap(last));
        assert_eq!(world.resource::<Game>().session().status(), Status::Won);

        let at = centre(last);
        assert_eq!(
            shown(&params(&world, &material)),
            [
                Vec4::new(at.x, at.y, 2.0, TAP),
                Vec4::new(at.x, at.y, 2.0, CLEAR)
            ]
        );
    }

    #[test]
    fn the_palette_and_life_follow_the_board_on_the_table() {
        let mut world = testing::table();
        testing::clear_up_to(&mut world, 15, 3);
        let material = add_backdrop(&mut world);
        world.run_system_once(paint_backdrop).unwrap();
        let tide = params(&world, &material);
        assert_eq!(tide.top.truncate(), rgb(0x0B, 0x2C, 0x3C));
        assert_eq!(tide.life, 1.0);

        testing::send(&mut world, Action::NextBoard);
        assert_eq!(world.resource::<Game>().session().puzzle().number, 16);
        world.run_system_once(paint_backdrop).unwrap();
        let deep = params(&world, &material);
        assert_eq!(deep.top.truncate(), rgb(0x0B, 0x1B, 0x40));
        assert_eq!(deep.bottom.truncate(), rgb(0x03, 0x08, 0x17));
        assert_eq!(deep.glow_a.truncate(), rgb(0x2F, 0x7B, 0xE0));
        assert_eq!(deep.glow_b.truncate(), rgb(0x1F, 0xA0, 0xC8));
        assert_eq!(deep.life, 0.0);

        testing::send(&mut world, Action::Play(3));
        world.run_system_once(paint_backdrop).unwrap();
        let replay = params(&world, &material);
        assert_eq!(replay.top.truncate(), rgb(0x0B, 0x2C, 0x3C));
        assert_eq!(replay.life, 1.0);
    }
}
