"""Replays tutorial chapter 13 from chapter 12's step folder, in the chapter's order.

Every snippet the chapter shows is applied here as an edit, every command the
chapter runs is run here, and its output is saved to OUT/NN-name.txt, with the
work folder's path written as /path/to/plus_out and the home folder as ~.
Each stage's source files are kept in OUT/snapshots/, for the chapter check.

Every run of the game moves and clicks a virtual mouse and presses keys, with
drive.rs from this folder copied into the game for that run. The window is
960 by 820 points, as wide as the game opens and as tall as in chapter 10, so
the backdrop shows beside the page. Pictures are 1920 by 1640 pixels.
Every frame moves the game's clock on by exactly 1/60 of a second (FRAME in
drive.rs), as in chapter 11, so the shader's clock and every picture of
the moving backdrop come out the same in each run. The game plays its sounds
through the speakers while it runs.

Cargo works offline and uses the step folder's Cargo.lock, so nothing is
downloaded. The build folder target/tutorial-replay is shared with the other
replays, so Bevy compiles once.

With --write-step, the reader's finished project is copied to
steps/13-the-backdrop-shader. Without it, the reader's files must equal
that folder's.

Usage: python3 -I replay_13.py REPO OUT [--write-step]
"""
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

REPO = pathlib.Path(sys.argv[1])
OUT = pathlib.Path(sys.argv[2])
WRITE_STEP = "--write-step" in sys.argv
WORK = OUT / "plus_out"
STEP = REPO / "tutorial/steps/13-the-backdrop-shader"
TARGET = REPO / "target/tutorial-replay"
DRIVE_RS = pathlib.Path(__file__).resolve().parent / "drive.rs"
shutil.rmtree(OUT, ignore_errors=True)
# shutil.copy gives every file a new timestamp. The build folder is shared, so a
# file that kept its old one could look older than another chapter's build of
# the same crate, and Cargo would run that build instead of this chapter's code.
shutil.copytree(REPO / "tutorial/steps/12-sound", WORK, ignore=shutil.ignore_patterns("target"),
                copy_function=shutil.copy)
TARGET.mkdir(exist_ok=True)
os.symlink(TARGET, WORK / "target")
subprocess.run(["git", "init", "-q"], cwd=WORK, check=True)
SRC = WORK / "game/src"
CORE = WORK / "core/src"
MAIN, BOARD, BACKDROP = (SRC / f"{name}.rs" for name in ["main", "board", "backdrop"])
SHADER = WORK / "game/assets/shaders/backdrop.wesl"
ENV = dict(os.environ, CARGO_NET_OFFLINE="true")
runs = 0


def save(name, text):
    global runs
    runs += 1
    text = re.sub(r"\x1b\[[0-9;]*m", "", text)  # Bevy colours its log lines
    text = text.replace(str(WORK), "/path/to/plus_out").replace(str(pathlib.Path.home()), "~")
    (OUT / f"{runs:02d}-{name}.txt").write_text(text)


def edit(path, anchor, new, before=False):
    text = path.read_text()
    assert text.count(anchor) == 1, f"anchor not unique in {path.name}: {anchor!r}"
    path.write_text(text.replace(anchor, new + anchor if before else anchor + new))


def replace(path, old, new):
    text = path.read_text()
    assert text.count(old) == 1, f"not unique in {path.name}: {old!r}"
    path.write_text(text.replace(old, new))


def run(name, *command):
    start = time.monotonic()
    done = subprocess.run(command, cwd=WORK, capture_output=True, text=True, env=ENV)
    save(name, done.stdout + done.stderr + f"\n[replay: exit {done.returncode}, {time.monotonic() - start:.1f} s]\n")
    return done.returncode


def snapshot(name):
    """Keeps a copy of every source file as it stands, for the chapter check."""
    folder = OUT / "snapshots" / name
    folder.mkdir(parents=True)
    for path in SRC.glob("*.rs"):
        shutil.copy(path, folder / path.name)
    for path in CORE.glob("*.rs"):
        shutil.copy(path, folder / f"core-{path.name}")
    if SHADER.exists():
        shutil.copy(SHADER, folder / SHADER.name)


def formatted():
    """Every snippet is written the way `cargo fmt` would write it."""
    done = subprocess.run(["cargo", "fmt", "--check"], cwd=WORK, capture_output=True, text=True, env=ENV)
    assert done.returncode == 0, done.stdout


def play(name, script):
    """Runs the game with `cargo run`, as the reader does, with the virtual mouse
    and keyboard following `script` (see drive.rs). Saves what the game printed.
    A `shot NAME` step saves OUT/NAME.png."""
    kept = MAIN.read_text()
    shutil.copy(DRIVE_RS, SRC / "drive.rs")
    MAIN.write_text(kept.replace("use bevy::prelude::*;\n", "use bevy::prelude::*;\n\nmod drive;\n", 1)
                    .replace("        .add_systems(Startup, spawn_camera)\n",
                             "        .add_plugins(drive::plugin)\n        .add_systems(Startup, spawn_camera)\n"))
    try:
        assert subprocess.run(["cargo", "build", "-q"], cwd=WORK, env=ENV).returncode == 0
        env = dict(ENV, DRIVE=script, SHOT_DIR=str(OUT.resolve()), WINDOW="960x820", FRAME="0.0166667")
        done = subprocess.run(["cargo", "run"], cwd=WORK, env=env, capture_output=True, text=True, timeout=120)
        save(name, done.stdout + done.stderr + f"\n[replay: exit {done.returncode}]\n")
    finally:
        MAIN.write_text(kept)
        (SRC / "drive.rs").unlink()




# Where tile 0's middle is in the 960 by 820 window.
LEFT, TOP = 312, 284
OFF = "920 800"
# Board 1 is the same board as in chapter 7, and its solution taps these.
BOARD_1 = [4, 9, 19]


def at(index):
    """The middle of a tile, as `x y`."""
    row, column = divmod(index, 5)
    return f"{LEFT + 84 * column} {TOP + 84 * row}"


def taps(indices, start=2.5):
    """Script steps that tap each tile, 0.9 seconds apart. The pointer leaves
    the board after each tap."""
    steps = [f"2 move {OFF}"]
    for index in indices:
        steps += [f"{start:.2f} move {at(index)}", f"{start + 0.1:.2f} press", f"{start + 0.2:.2f} release",
                  f"{start + 0.22:.2f} move {OFF}"]
        start += 0.9
    return steps


def add_test(path, after, test):
    """Puts `test` into the tests module, after the line `after` ends."""
    edit(path, after, "\n" + test)


IDLE = f"2 move {OFF}, 2.5 shot {{}}, 3 quit"

# A canvas behind the board.
SHADER_A = """import bevy_sprite_render::mesh2d::{
    vertex_output::VertexOutput,
    view_bindings::view,
};
import bevy_render::color_operations::srgb_to_linear;

struct Params {
    top: vec4<f32>,
    bottom: vec4<f32>,
};

@group(constants::MATERIAL_BIND_GROUP) @binding(0) var<uniform> params: Params;

@fragment
fn fragment(mesh: VertexOutput) -> @location(0) vec4<f32> {
    let size = view.viewport.zw;
    let pixel = mesh.position.xy;
    let uv = pixel / size;
    let top = params.top.rgb;
    let bottom = params.bottom.rgb;

    // Base.
    var col = mix(top, bottom, smoothstep(0.0, 1.0, uv.y));

    // The colours above are sRGB, so the sum turns linear only here.
    return vec4<f32>(srgb_to_linear(col), 1.0);
}
"""

BACKDROP_A = """//! Backdrop. A field of slowly drifting light behind the page, in the
//! colours of the tier being played. A tap sends a ripple through it.

use bevy::prelude::*;
use bevy::reflect::TypePath;
use bevy::render::render_resource::{AsBindGroup, ShaderType};
use bevy::shader::ShaderRef;
use bevy::sprite_render::{Material2d, Material2dPlugin};
use bevy::window::PrimaryWindow;

/// The mesh the backdrop is drawn on.
#[derive(Component)]
struct Backdrop;

/// What the shader draws with.
#[derive(Asset, TypePath, AsBindGroup, Debug, Clone)]
struct BackdropMaterial {
    #[uniform(0)]
    params: Params,
}

/// Must match `struct Params` in backdrop.wesl field for field.
#[derive(Debug, Clone, ShaderType)]
struct Params {
    top: Vec4,
    bottom: Vec4,
}

impl Material2d for BackdropMaterial {
    fn fragment_shader() -> ShaderRef {
        "shaders/backdrop.wesl".into()
    }
}

/// A colour written as 0xRRGGBB, as four numbers from 0 to 1.
const fn srgb(hex: u32) -> Vec4 {
    Vec4::new(
        ((hex >> 16) & 0xFF) as f32 / 255.0,
        ((hex >> 8) & 0xFF) as f32 / 255.0,
        (hex & 0xFF) as f32 / 255.0,
        1.0,
    )
}

pub fn plugin(app: &mut App) {
    app.add_plugins(Material2dPlugin::<BackdropMaterial>::default())
        .add_systems(Startup, spawn_backdrop)
        .add_systems(Update, fit_backdrop);
}

fn spawn_backdrop(
    mut commands: Commands,
    mut meshes: ResMut<Assets<Mesh>>,
    mut materials: ResMut<Assets<BackdropMaterial>>,
) {
    let material = BackdropMaterial {
        params: Params {
            top: srgb(0x0B2C3C),
            bottom: srgb(0x04111C),
        },
    };
    commands.spawn((
        Backdrop,
        Mesh2d(meshes.add(Rectangle::new(1.0, 1.0))),
        MeshMaterial2d(materials.add(material)),
    ));
}

/// Stretches the mesh over the whole window.
fn fit_backdrop(
    window: Single<&Window, With<PrimaryWindow>>,
    mut backdrop: Single<&mut Transform, With<Backdrop>>,
) {
    let size = Vec3::new(window.width(), window.height(), 1.0);
    if backdrop.scale != size {
        backdrop.scale = size;
    }
}
"""

MOD_LINE = "mod backdrop;\n"
PLUGIN_LINE = "        .add_plugins(backdrop::plugin)\n"

SMOOTHSTEP = "smoothstep(0.0, 1.0, uv.y)"
TYPO = "smothstep(0.0, 1.0, uv.y)"

# Light that drifts.
IMPORT_A = """import bevy_sprite_render::mesh2d::{
    vertex_output::VertexOutput,
    view_bindings::view,
};
"""
IMPORT_B = """import bevy_sprite_render::mesh2d::{
    vertex_output::VertexOutput,
    view_bindings::view,
    view_bindings::globals,
};
"""
STRUCT_A = """struct Params {
    top: vec4<f32>,
    bottom: vec4<f32>,
};
"""
STRUCT_B = """struct Params {
    top: vec4<f32>,
    bottom: vec4<f32>,
    glow_a: vec4<f32>,
    glow_b: vec4<f32>,
};
"""
LETS_A = """    let uv = pixel / size;
    let top = params.top.rgb;
    let bottom = params.bottom.rgb;
"""
LETS_B = """    let uv = pixel / size;
    let aspect = size.x / size.y;
    let time = globals.time;
    let top = params.top.rgb;
    let bottom = params.bottom.rgb;
    let glow_a = params.glow_a.rgb;
    let glow_b = params.glow_b.rgb;
"""
LIGHTS = """    // Two lights.
    let a = vec2<f32>(0.28 + 0.14 * sin(time * 0.050), 0.24 + 0.08 * cos(time * 0.041));
    let b = vec2<f32>(0.74 + 0.12 * cos(time * 0.037), 0.78 + 0.07 * sin(time * 0.046));
    let da = vec2<f32>((uv.x - a.x) * aspect, uv.y - a.y);
    let db = vec2<f32>((uv.x - b.x) * aspect, uv.y - b.y);
    let light_a = exp(-dot(da, da) / 0.10);
    let light_b = exp(-dot(db, db) / 0.13);
    let k = 0.16;
    col += glow_a * light_a * k + glow_b * light_b * k * 0.85;

"""
RETURN_COMMENT = "    // The colours above are sRGB, so the sum turns linear only here.\n"

PARAMS_A = """struct Params {
    top: Vec4,
    bottom: Vec4,
}
"""
PARAMS_B = """struct Params {
    top: Vec4,
    bottom: Vec4,
    glow_a: Vec4,
    glow_b: Vec4,
}
"""
MATERIAL_A = """    let material = BackdropMaterial {
        params: Params {
            top: srgb(0x0B2C3C),
            bottom: srgb(0x04111C),
        },
    };
"""
MATERIAL_B = """    let material = BackdropMaterial {
        params: Params {
            top: srgb(0x0B2C3C),
            bottom: srgb(0x04111C),
            glow_a: srgb(0x2FB5B0),
            glow_b: srgb(0x2A6FB0),
        },
    };
"""

# Folds, sheen, edges and grain.
FOLDS = """    // Folds.
    var q = vec2<f32>(uv.x * aspect, uv.y) * 2.4;
    for (var i = 0; i < 3; i++) {
        let fi = f32(i);
        q += 0.34 * vec2<f32>(
            sin(q.y * 1.7 + time * 0.10 + fi * 1.3),
            cos(q.x * 1.5 - time * 0.08 + fi * 2.1),
        );
    }
    let n = 0.5 + 0.5 * sin(q.x * 1.3 + q.y * 0.9);

"""
LIGHT_LINES_A = """    let light_a = exp(-dot(da, da) / 0.10);
    let light_b = exp(-dot(db, db) / 0.13);
"""
LIGHT_LINES_B = """    let light_a = exp(-dot(da, da) / 0.10) * (0.55 + 0.7 * n);
    let light_b = exp(-dot(db, db) / 0.13) * (0.55 + 0.7 * (1.0 - n));
"""
SHEEN_EDGES_GRAIN = """    // Sheen.
    col += mix(glow_a, glow_b, uv.y) * pow(n, 4.0) * 0.03;

    // Edges.
    let edge = length(vec2<f32>((uv.x - 0.5) * aspect * 1.4, uv.y - 0.45));
    col *= mix(1.0, 0.72, smoothstep(0.35, 0.85, edge));

    // Grain.
    col += (field_hash(pixel) - 0.5) * (2.0 / 255.0);
"""
RETURN_A = "    return vec4<f32>(srgb_to_linear(col), 1.0);\n"
RETURN_B = "    return vec4<f32>(srgb_to_linear(max(col, vec3<f32>(0.0))), 1.0);\n"
FIELD_HASH = """fn field_hash(point: vec2<f32>) -> f32 {
    var p = fract(point * vec2<f32>(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}

"""

# A palette for each tier.
USE_TIER = """use plus_out_core::Tier;

use crate::game::Game;
"""
DERIVE_MATERIAL_A = "#[derive(Asset, TypePath, AsBindGroup, Debug, Clone)]\n"
DERIVE_MATERIAL_C = "#[derive(Asset, TypePath, AsBindGroup, Debug, Clone, Default)]\n"
DERIVE_PARAMS_A = "#[derive(Debug, Clone, ShaderType)]\n"
DERIVE_PARAMS_C = "#[derive(Debug, Clone, Default, ShaderType)]\n"
PALETTE_TYPE = """/// The four colours of a tier.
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

"""
PALETTES = """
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

/// The tiers after the tenth take the palettes from the start again.
fn palette(tier: Tier) -> Palette {
    PALETTES[tier.index as usize % PALETTES.len()].1
}
"""
PLUGIN_A = """pub fn plugin(app: &mut App) {
    app.add_plugins(Material2dPlugin::<BackdropMaterial>::default())
        .add_systems(Startup, spawn_backdrop)
        .add_systems(Update, fit_backdrop);
}
"""
PLUGIN_C = """pub fn plugin(app: &mut App) {
    app.add_plugins(Material2dPlugin::<BackdropMaterial>::default())
        .add_systems(Startup, spawn_backdrop)
        .add_systems(
            Update,
            (
                fit_backdrop,
                paint_backdrop.run_if(resource_changed::<Game>),
            ),
        );
}
"""
SPAWN_B = """fn spawn_backdrop(
    mut commands: Commands,
    mut meshes: ResMut<Assets<Mesh>>,
    mut materials: ResMut<Assets<BackdropMaterial>>,
) {
""" + MATERIAL_B + """    commands.spawn((
        Backdrop,
        Mesh2d(meshes.add(Rectangle::new(1.0, 1.0))),
        MeshMaterial2d(materials.add(material)),
    ));
}
"""
SPAWN_C = """fn spawn_backdrop(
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
"""
PAINT = """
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
}
"""
TESTS_C = """
#[cfg(test)]
mod tests {
    use super::*;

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
}
"""
PALETTE_LINE = "    let palette = palette(tier);\n"
PLUM_LINE = "    let palette = palette(Tier { index: 5 });\n"

# More stars, more light.
USE_TIER_D = "use plus_out_core::{BOARDS_PER_TIER, ProgressBook, Tier};\n"
MOST_STARS = """
/// The most stars a tier holds: three for each of its boards.
const MOST_STARS: usize = BOARDS_PER_TIER as usize * 3;
"""
LIFE_FIELD = "    life: f32,\n"
LIFE_FN = """
/// How alive the backdrop is: the share of the tier's stars earned so far.
fn life(book: &ProgressBook, tier: Tier) -> f32 {
    book.stars_in(tier) as f32 / MOST_STARS as f32
}
"""
PAINT_LIFE = "    params.life = life(game.book(), tier);\n"
USE_CLEARED = "    use crate::game::testing::cleared_up_to;\n"
TEST_LIFE = """    #[test]
    fn life_is_the_share_of_the_tiers_45_stars() {
        let game = cleared_up_to(1, 3);
        assert_eq!(life(game.book(), Tier { index: 0 }), 3.0 / 45.0);

        let game = cleared_up_to(15, 3);
        assert_eq!(life(game.book(), Tier { index: 0 }), 1.0);
        assert_eq!(life(game.book(), Tier { index: 1 }), 0.0);
    }
"""
SHADER_LIFE_FIELD = "    life: f32,\n"
SHADER_LIFE_LET = "    let life = params.life;\n"
K_B = "    let k = 0.16;\n"
K_D = "    let k = 0.16 + 0.14 * life;\n"
SHEEN_B = "    col += mix(glow_a, glow_b, uv.y) * pow(n, 4.0) * 0.03;\n"
SHEEN_D = "    col += mix(glow_a, glow_b, uv.y) * pow(n, 4.0) * (0.03 + 0.04 * life);\n"

# Reactions.
CONSTS_E = """
/// How many ripples the shader can show at once.
const REACTIONS: usize = 8;

/// The kinds of reaction. 0 marks an empty slot.
const TAP: f32 = 1.0;
const CLEAR: f32 = 2.0;
"""
USE_TIER_E = "use plus_out_core::{BOARDS_PER_TIER, ProgressBook, Status, Tier};\n"
OLDEST = """    /// The slot the next reaction goes into.
    oldest: usize,
"""
REACTION_FIELDS = """    scale_factor: f32,
    cell_pitch: f32,
    /// Each one is x, y, the time it started and its kind.
    reactions: [Vec4; REACTIONS],
"""
PUSH_REACTIONS = """
/// Puts `reaction` in the slot of the oldest one.
fn push(material: &mut BackdropMaterial, reaction: Vec4) {
    material.params.reactions[material.oldest] = reaction;
    material.oldest = (material.oldest + 1) % REACTIONS;
}

/// What a tap that left the board in `status` sends through the backdrop.
fn reactions(status: Status, centre: Vec2, now: f32) -> Vec<Vec4> {
    let mut list = vec![Vec4::new(centre.x, centre.y, now, TAP)];
    if status == Status::Won {
        list.push(Vec4::new(centre.x, centre.y, now, CLEAR));
    }
    list
}
"""
TESTS_E = """    fn starts(material: &BackdropMaterial) -> Vec<f32> {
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

    #[test]
    fn a_tap_sends_a_ripple_and_a_winning_tap_a_wave_as_well() {
        let at = Vec2::new(300.0, 400.0);
        let ripple = Vec4::new(300.0, 400.0, 7.5, TAP);
        let wave = Vec4::new(300.0, 400.0, 7.5, CLEAR);
        assert_eq!(reactions(Status::Playing, at, 7.5), [ripple]);
        assert_eq!(reactions(Status::Failed, at, 7.5), [ripple]);
        assert_eq!(reactions(Status::Won, at, 7.5), [ripple, wave]);
    }
"""
SHADER_REACTIONS_CONST = "const REACTIONS: u32 = 8u;\n\n"
SHADER_REACTION_FIELDS = """    scale_factor: f32,
    cell_pitch: f32,
    reactions: array<vec4<f32>, REACTIONS>,
"""
# The wrong rule for the oldest reaction, for the experiment.
PUSH_OLDEST_START = """fn push(material: &mut BackdropMaterial, reaction: Vec4) {
    material.params.reactions[material.oldest] = reaction;
    material.oldest = (material.oldest + 1) % REACTIONS;
}
"""
PUSH_SMALLEST_START = """fn push(material: &mut BackdropMaterial, reaction: Vec4) {
    let reactions = &mut material.params.reactions;
    let mut oldest = 0;
    for slot in 1..REACTIONS {
        if reactions[slot].z < reactions[oldest].z {
            oldest = slot;
        }
    }
    reactions[oldest] = reaction;
}
"""

# Ripples in the shader.
SHADER_CONSTS = """
const EMPTY: f32 = 0.0;
const TAP: f32 = 1.0;
const CLEAR: f32 = 2.0;

const RIPPLE_SECONDS: f32 = 2.6;
"""
SQUARE_SD_PLUS = """// pow(x, 2.0) is undefined for a negative x in WGSL.
fn square(x: f32) -> f32 {
    return x * x;
}

// The signed distance from `point` to a plus, after Inigo Quilez's sdCross.
fn sd_plus(point: vec2<f32>, reach: f32, half_width: f32) -> f32 {
    let b = vec2<f32>(reach, half_width);
    let folded = abs(point);
    let p = select(folded, folded.yx, folded.y > folded.x);
    let q = p - b;
    let k = max(q.y, q.x);
    let w = select(vec2<f32>(b.y - p.x, -k), q, k > 0.0);
    return sign(k) * length(max(w, vec2<f32>(0.0)));
}

"""
BOARD_ANSWERS = """    // The board answers.
    let light = mix(glow_a, vec3<f32>(1.0), 0.45);
    let scale_factor = params.scale_factor;
    let cell_pitch = params.cell_pitch;
    for (var i = 0u; i < REACTIONS; i++) {
        let reaction = params.reactions[i];
        let age = time - reaction.z;
        if reaction.w == EMPTY || age < 0.0 || age > RIPPLE_SECONDS {
            continue;
        }
        let d = pixel - reaction.xy;
        if reaction.w == TAP {
            let sd = sd_plus(d, cell_pitch * 1.5, cell_pitch * 0.5);
            let r = cell_pitch * 0.1 + age * 230.0 * scale_factor;
            let w = (5.0 + age * 24.0) * scale_factor;
            let fade = square(max(0.0, 1.0 - age / 1.4));
            let ring = exp(-square((sd - r) / w)) * fade * 0.42;
            // Echo.
            let echo = exp(-square((sd - r * 0.62) / (w * 1.3))) * fade * 0.16;
            col += light * (ring + echo);
        }
    }

"""
TEST_SHADER_NUMBERS = """    #[test]
    fn the_shader_reads_the_same_numbers() {
        let shader = include_str!("../assets/shaders/backdrop.wesl");
        assert!(shader.contains(&format!("const REACTIONS: u32 = {REACTIONS}u;")));
        assert!(shader.contains(&format!("const TAP: f32 = {TAP:?};")));
        assert!(shader.contains(&format!("const CLEAR: f32 = {CLEAR:?};")));
    }
"""
PUB_TILE = "pub const TILE: f32 = 76.0;\npub const GAP: f32 = 8.0;\n"
PRIVATE_TILE = "const TILE: f32 = 76.0;\nconst GAP: f32 = 8.0;\n"
USE_GAME_C = "use crate::game::Game;\n"
USE_BOARD_GAME = """use crate::board::{GAP, TILE, Tile};
use crate::game::{Game, Tapped};
"""
PLUGIN_E = """pub fn plugin(app: &mut App) {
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
"""
ON_TAPPED = """
/// A tile's `UiGlobalTransform` holds its centre in physical pixels.
fn on_tapped(
    tapped: On<Tapped>,
    game: Res<Game>,
    tiles: Query<(&Tile, &UiGlobalTransform, &ComputedNode)>,
    time: Res<Time>,
    backdrop: Single<&MeshMaterial2d<BackdropMaterial>>,
    mut materials: ResMut<Assets<BackdropMaterial>>,
) {
    let Some((_, transform, node)) = tiles.iter().find(|(tile, ..)| tile.index == tapped.index)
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
    for reaction in reactions(game.session().status(), transform.translation, now) {
        push(&mut material, reaction);
    }
}
"""

# A wave for a win.
LIFT_CONST = """// A clear's lift outlasts its wave.
const LIFT_SECONDS: f32 = 5.0;
"""
CLEAR_LIFT = """fn clear_lift(time: f32) -> f32 {
    var lift = 0.0;
    for (var i = 0u; i < REACTIONS; i++) {
        let reaction = params.reactions[i];
        let age = time - reaction.z;
        if reaction.w == CLEAR && age >= 0.0 && age < LIFT_SECONDS {
            let level = select(exp(-(age - 0.5) * 0.8), age / 0.5, age < 0.5);
            lift = max(lift, clamp(level, 0.0, 1.0));
        }
    }
    return lift;
}

"""
LIFT_LET = "    let lift = clear_lift(time);\n"
K_E = "    let k = 0.16 + 0.14 * life + 0.22 * lift;\n"
EDGES_B = "    col *= mix(1.0, 0.72, smoothstep(0.35, 0.85, edge));\n"
EDGES_LIFT = "    col += mix(glow_a, glow_b, 0.5) * lift * 0.05;\n"
RING_END = "            col += light * (ring + echo);\n        }\n"
ELSE_WAVE = """        } else {
            let r = age * 430.0 * scale_factor;
            let w = (36.0 + age * 70.0) * scale_factor;
            let fade = square(max(0.0, 1.0 - age / 2.4));
            let ring = exp(-square((length(d) - r) / w)) * fade * 0.32;
            col += mix(light, glow_b, 0.4) * ring;
        }
"""

# Test the backdrop.
USES_D = """    use super::*;
    use crate::game::testing::cleared_up_to;
"""
USES_F = """    use std::time::Duration;

    use bevy::ecs::system::RunSystemOnce;
    use plus_out_core::{CELL_COUNT, SIZE};

    use super::*;
    use crate::game::Action;
    use crate::game::testing::{cleared_up_to, send, table};
"""
TESTS_F = """    fn centre(index: usize) -> Vec2 {
        let column = (index % SIZE) as f32;
        let row = (index / SIZE) as f32;
        Vec2::new(200.0 + 168.0 * column, 300.0 + 168.0 * row)
    }

    /// Adds the backdrop and the 25 tiles to a table, at a scale factor of 2.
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
        materials.get(material).unwrap().params.clone()
    }

    fn shown(params: &Params) -> Vec<Vec4> {
        let reactions = params.reactions.iter().copied();
        reactions.filter(|reaction| reaction.w != 0.0).collect()
    }

    #[test]
    fn a_tap_ripples_from_the_centre_of_the_tapped_tile() {
        let mut world = table();
        let material = add_backdrop(&mut world);
        world
            .resource_mut::<Time>()
            .advance_by(Duration::from_secs_f64(12.5));
        send(&mut world, Action::Tap(7));

        let params = params(&world, &material);
        assert_eq!(shown(&params), [Vec4::new(536.0, 468.0, 12.5, TAP)]);
        assert_eq!(params.scale_factor, 2.0);
        assert_eq!(params.cell_pitch, 168.0);
    }

    #[test]
    fn the_palette_and_life_follow_the_board_on_the_table() {
        let mut world = table();
        world.insert_resource(cleared_up_to(15, 3));
        let material = add_backdrop(&mut world);
        world.run_system_once(paint_backdrop).unwrap();
        let tide = params(&world, &material);
        assert_eq!(tide.top.truncate(), rgb(0x0B, 0x2C, 0x3C));
        assert_eq!(tide.life, 1.0);

        send(&mut world, Action::NextBoard);
        world.run_system_once(paint_backdrop).unwrap();
        let deep = params(&world, &material);
        assert_eq!(deep.top.truncate(), rgb(0x0B, 0x1B, 0x40));
        assert_eq!(deep.life, 0.0);
    }
"""

# Make it yours.
TIDE_OLD = '    ("TIDE", colours(0x0B2C3C, 0x04111C, 0x2FB5B0, 0x2A6FB0)),\n'
TIDE_NEW = '    ("TIDE", colours(0x0B2C3C, 0x04111C, 0xF0A030, 0xD04A8A)),\n'
TIDE_TEST_OLD = """        assert_eq!(tide.glow_a.truncate(), rgb(0x2F, 0xB5, 0xB0));
        assert_eq!(tide.glow_b.truncate(), rgb(0x2A, 0x6F, 0xB0));
"""
TIDE_TEST_NEW = """        assert_eq!(tide.glow_a.truncate(), rgb(0xF0, 0xA0, 0x30));
        assert_eq!(tide.glow_b.truncate(), rgb(0xD0, 0x4A, 0x8A));
"""
SPEED_OLD = "            let r = cell_pitch * 0.1 + age * 230.0 * scale_factor;\n"
SPEED_NEW = "            let r = cell_pitch * 0.1 + age * 115.0 * scale_factor;\n"


# A canvas behind the board.
SHADER.parent.mkdir(parents=True)
SHADER.write_text(SHADER_A)
BACKDROP.write_text(BACKDROP_A)
edit(MAIN, "mod banner;\n", MOD_LINE, before=True)
edit(MAIN, "        .add_plugins(sound::plugin)\n", PLUGIN_LINE)
formatted()
run("build-canvas", "cargo", "build")
snapshot("a-canvas")
play("play-canvas", IDLE.format("13-gradient"))

replace(SHADER, SMOOTHSTEP, TYPO)
play("play-typo", IDLE.format("x-typo"))
replace(SHADER, TYPO, SMOOTHSTEP)

# Light that drifts. The shader first, so the two structs disagree for one run.
replace(SHADER, IMPORT_A, IMPORT_B)
replace(SHADER, STRUCT_A, STRUCT_B)
replace(SHADER, LETS_A, LETS_B)
edit(SHADER, RETURN_COMMENT, LIGHTS, before=True)
play("play-mismatch", IDLE.format("x-mismatch"))
replace(BACKDROP, PARAMS_A, PARAMS_B)
replace(BACKDROP, MATERIAL_A, MATERIAL_B)
formatted()
snapshot("b-lights")
play("play-lights", IDLE.format("x-two-lights"))

# Folds, sheen, edges and grain.
edit(SHADER, "    // Two lights.\n", FOLDS, before=True)
replace(SHADER, LIGHT_LINES_A, LIGHT_LINES_B)
edit(SHADER, RETURN_COMMENT, SHEEN_EDGES_GRAIN, before=True)
replace(SHADER, RETURN_A, RETURN_B)
edit(SHADER, "@fragment\n", FIELD_HASH, before=True)
snapshot("c-folds")
play("play-folds", IDLE.format("13-lights"))

# A palette for each tier.
edit(BACKDROP, "use bevy::window::PrimaryWindow;\n", "\n" + USE_TIER)
replace(BACKDROP, DERIVE_MATERIAL_A, DERIVE_MATERIAL_C)
replace(BACKDROP, DERIVE_PARAMS_A, DERIVE_PARAMS_C)
edit(BACKDROP, "/// A colour written as 0xRRGGBB", PALETTE_TYPE, before=True)
edit(BACKDROP, "        1.0,\n    )\n}\n", PALETTES)
replace(BACKDROP, PLUGIN_A, PLUGIN_C)
replace(BACKDROP, SPAWN_B, SPAWN_C)
edit(BACKDROP, "        backdrop.scale = size;\n    }\n}\n", PAINT + TESTS_C)
formatted()
run("test-palette", "cargo", "test", "backdrop")
run("build-palette", "cargo", "build")
snapshot("d-palette")
play("play-palette", IDLE.format("x-tide"))
replace(BACKDROP, PALETTE_LINE, PLUM_LINE)
play("play-plum", IDLE.format("13-plum"))
replace(BACKDROP, PLUM_LINE, PALETTE_LINE)

# More stars, more light.
replace(BACKDROP, "use plus_out_core::Tier;\n", USE_TIER_D)
edit(BACKDROP, "use crate::game::Game;\n", MOST_STARS)
replace(BACKDROP, "    glow_a: Vec4,\n    glow_b: Vec4,\n}\n\nimpl Material2d",
        "    glow_a: Vec4,\n    glow_b: Vec4,\n" + LIFE_FIELD + "}\n\nimpl Material2d")
edit(BACKDROP, "    PALETTES[tier.index as usize % PALETTES.len()].1\n}\n", LIFE_FN)
edit(BACKDROP, "    params.glow_b = palette.glow_b;\n", PAINT_LIFE)
edit(BACKDROP, "    use super::*;\n", USE_CLEARED)
add_test(BACKDROP, "        assert_eq!(palette(Tier { index: 11 }), named[1]);\n    }\n", TEST_LIFE)
edit(SHADER, "    glow_b: vec4<f32>,\n", SHADER_LIFE_FIELD)
edit(SHADER, "    let glow_b = params.glow_b.rgb;\n", SHADER_LIFE_LET)
replace(SHADER, K_B, K_D)
replace(SHADER, SHEEN_B, SHEEN_D)
formatted()
run("test-life", "cargo", "test", "backdrop")
snapshot("e-life")

# Reactions.
edit(BACKDROP, "\n/// The most stars a tier holds", CONSTS_E, before=True)
replace(BACKDROP, USE_TIER_D, USE_TIER_E)
edit(BACKDROP, "    params: Params,\n", OLDEST)
edit(BACKDROP, "    glow_b: Vec4,\n    life: f32,\n", REACTION_FIELDS)
edit(BACKDROP, "    book.stars_in(tier) as f32 / MOST_STARS as f32\n}\n", PUSH_REACTIONS)
add_test(BACKDROP, "        assert_eq!(life(game.book(), Tier { index: 1 }), 0.0);\n    }\n", TESTS_E)
edit(SHADER, "struct Params {\n", SHADER_REACTIONS_CONST, before=True)
edit(SHADER, "    life: f32,\n", SHADER_REACTION_FIELDS)
formatted()
run("test-reactions", "cargo", "test", "backdrop")
snapshot("f-reactions")
replace(BACKDROP, PUSH_OLDEST_START, PUSH_SMALLEST_START)
formatted()
run("test-smallest-start", "cargo", "test", "backdrop")
replace(BACKDROP, PUSH_SMALLEST_START, PUSH_OLDEST_START)

# Ripples in the shader.
edit(SHADER, "@binding(0) var<uniform> params: Params;\n", SHADER_CONSTS)
edit(SHADER, "fn field_hash(", SQUARE_SD_PLUS, before=True)
edit(SHADER, "    // Grain.\n", BOARD_ANSWERS, before=True)
add_test(BACKDROP, "        assert_eq!(reactions(Status::Won, at, 7.5), [ripple, wave]);\n    }\n",
         TEST_SHADER_NUMBERS)
formatted()
run("test-shader-numbers", "cargo", "test", "backdrop")
replace(BOARD, PRIVATE_TILE, PUB_TILE)
replace(BACKDROP, USE_GAME_C, USE_BOARD_GAME)
replace(BACKDROP, PLUGIN_C, PLUGIN_E)
edit(BACKDROP, "    params.life = life(game.book(), tier);\n}\n", ON_TAPPED)
formatted()
run("build-ripples", "cargo", "build")
snapshot("g-ripples")
play("play-ripple", ", ".join(taps([4], start=2.6) + ["3.3 shot 13-ripple", "3.5 quit"]))

# A wave for a win.
edit(SHADER, "const RIPPLE_SECONDS: f32 = 2.6;\n", LIFT_CONST)
edit(SHADER, "@fragment\n", CLEAR_LIFT, before=True)
edit(SHADER, SHADER_LIFE_LET, LIFT_LET)
replace(SHADER, K_D, K_E)
edit(SHADER, EDGES_B, EDGES_LIFT)
replace(SHADER, RING_END, "            col += light * (ring + echo);\n" + ELSE_WAVE)
snapshot("h-wave")
play("play-wave", ", ".join(taps(BOARD_1) + ["5.3 shot 13-wave", "5.5 quit"]))

# Test the backdrop.
replace(BACKDROP, USES_D, USES_F)
add_test(BACKDROP, "        assert!(shader.contains(&format!(\"const CLEAR: f32 = {CLEAR:?};\")));\n    }\n", TESTS_F)
formatted()
run("test-world", "cargo", "test", "backdrop")
snapshot("i-world")

# Tidy up.
run("fmt-check", "cargo", "fmt", "--check")
run("clippy", "cargo", "clippy")
run("test", "cargo", "test")

FILES = ["Cargo.toml", "Cargo.lock", "core/src/lib.rs", "core/src/tier.rs", "core/src/puzzle.rs",
         "core/src/progress.rs", "core/src/session.rs", "game/Cargo.toml", "game/src/main.rs",
         "game/src/game.rs", "game/src/theme.rs", "game/src/page.rs", "game/src/board.rs", "game/src/input.rs",
         "game/src/hud.rs", "game/src/keys.rs", "game/src/hint.rs", "game/src/buttons.rs", "game/src/controls.rs",
         "game/src/screens.rs", "game/src/boards.rs", "game/src/banner.rs", "game/src/animation.rs",
         "game/src/sound.rs", "game/src/backdrop.rs", "game/assets/shaders/backdrop.wesl",
         "game/assets/fonts/Fredoka-Variable.ttf", "game/assets/fonts/OFL.txt"]
if WRITE_STEP:
    shutil.rmtree(STEP, ignore_errors=True)
    shutil.copytree(WORK, STEP, ignore=shutil.ignore_patterns("target", ".git"), symlinks=True)
    print("wrote", STEP)
for name in FILES:
    print(name, "matches the step folder:", (WORK / name).read_bytes() == (STEP / name).read_bytes())

# Make it yours, both answers, then put the files back.
replace(BACKDROP, TIDE_OLD, TIDE_NEW)
run("challenge-colours", "cargo", "test", "backdrop")
replace(BACKDROP, TIDE_TEST_OLD, TIDE_TEST_NEW)
run("challenge-colours-fixed", "cargo", "test", "backdrop")
play("play-colours", IDLE.format("x-colours"))
replace(BACKDROP, TIDE_TEST_NEW, TIDE_TEST_OLD)
replace(BACKDROP, TIDE_NEW, TIDE_OLD)
replace(SHADER, SPEED_OLD, SPEED_NEW)
run("challenge-slow-ripple", "cargo", "test", "backdrop")
play("play-slow-ripple", ", ".join(taps([4], start=2.6) + ["3.3 shot x-slow-ripple", "3.5 quit"]))
replace(SHADER, SPEED_NEW, SPEED_OLD)
