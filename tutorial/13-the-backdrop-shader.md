---
title: The backdrop shader
chapter: 13
part: Polish
description: Write a shader that draws a slowly drifting field of light behind the board.
endsWith: A game with a field of slowly drifting light behind the board, drawn by a shader you wrote, in the colours of each tier, brighter for every star the tier holds, and rippling with every tap
minutes: 75
rust: 1.100.1
bevy: 0.20.1
checked: 2026-12-06
step: steps/13-the-backdrop-shader
---

# 13. The backdrop shader

> ![Pip, happy](images/pip-happy.svg)
>
> **Pip:** Welcome back! Last time the game learned to make its own sounds. Today you write a program for the graphics card, and the flat navy behind the board comes alive.

Behind the board, the window is still one flat colour, chapter 5's `ClearColor`. In this chapter a shader paints it instead. First you stretch a shape over the whole window, behind the page, and colour it from top to bottom. Then two soft lights drift across it, bent into slow folds, and each tier gets colours of its own, which grow brighter as the tier's stars are earned. Last, every tap sends a ring of light out from the tapped tile, and a win sends a wave. The game's window opens 960 points wide, so this chapter's pictures are that wide too, to show the backdrop beside the page. This is where the chapter ends:

![Board 1 a moment after a tap on the top right tile, in a window 960 points wide. TAPS LEFT says 2, with one empty pip and two lime ones. The tapped tile and the one below it are 3s now, and the tile to the left of the tapped one has cleared, and still glows a faint green. Behind the page, a pale teal ring in the shape of a plus spreads out through the field of light around the tapped tile. Its top arm nearly reaches the top of the window, its right arm reaches far to the right of the page, and its lower arm passes behind the board.](images/13-ripple.png)

**You will end with** a game with a field of slowly drifting light behind the board, drawn by a shader you wrote, in the colours of each tier, brighter for every star the tier holds, and rippling with every tap.

## A canvas behind the board

Everything the game shows so far, Bevy drew with programs of its own. A **shader** is such a program: a small one that runs on the graphics card. A graphics card has thousands of small cores, and runs one shader on many of them at once. A **fragment shader** runs once for every pixel a shape covers, and gives back that pixel's colour. The game's window is 960 by 840 points, and on a high-density screen every point is 2 by 2 pixels. That's over three million pixels, sixty times a second, each with its own run of the shader.

Graphics cards draw triangles, so Bevy draws its shapes as meshes. A **mesh** is a shape made of triangles, such as a rectangle made of two. A **material** says how to colour a mesh: which shader to run, and which values to hand it. The backdrop is one rectangle as big as the window, with a material of your own.

Bevy's shaders are written in **WESL**. It's WGSL, the shading language of the web's graphics interface WebGPU, with `import` lines and a few more things on top. It reads a little like Rust: `fn`, `let`, `var`, `struct`, and types after a colon. Make a folder `game/assets/shaders`, and in it a file `backdrop.wesl`:

```wgsl
import bevy_sprite_render::mesh2d::{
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
```

- The `import` lines bring in names from Bevy's own shaders, the way `use` does in Rust. `VertexOutput` is what the graphics card knows about each pixel it colours, `view` knows the size of the window, and `srgb_to_linear` comes up below.
- `vec4<f32>` is four `f32`s, the shader's `Vec4`. A `vec2` holds two, and a `vec3` three.
- `struct Params` is what the game hands the shader: two colours, for the top and the bottom of the window.
- The line with `var<uniform>` declares it. A **uniform** is a value that's the same for every pixel of one draw: the game writes it, and the graphics card reads it. `@binding(0)` is its slot. `@group` names the group of slots the material's values go in, and Bevy fills in its number through `constants::MATERIAL_BIND_GROUP`.
- `@fragment` marks the function that runs for every pixel. It takes the pixel's `VertexOutput`, and gives back a colour. `@location(0)` says where the colour goes: the picture being drawn.
- `mesh.position.xy` is the pixel's place, in pixels from the window's top left corner, and `view.viewport.zw` is the window's size in pixels. `.xy` picks the first two of a `vec4`'s four numbers, and `.zw` the last two. Dividing one by the other gives `uv`, from (0, 0) at the top left to (1, 1) at the bottom right.
- `.rgb` picks a colour's red, green and blue, and leaves its alpha.
- `let` names a value that never changes, as in Rust, and `var` one that may. `col` is the pixel's colour, and the next sections add light to it.
- `mix(top, bottom, t)` is the linear interpolation of chapter 11: `top` when `t` is 0, `bottom` when it's 1. `smoothstep(0.0, 1.0, uv.y)` goes from 0 to 1 down the window, and eases in and out at both ends, so the fade has no hard start or stop.
- `return` gives back the colour, with an alpha of 1, so it's opaque. Colours such as `0x0B2C3C` are written in sRGB, the encoding screens use, which spends more of its numbers on dark shades, where eyes notice small steps. Bevy expects a shader to give back **linear colour** instead, where each number is in proportion to the light, and turns it back into sRGB for the screen. This shader works on its colours as the sRGB numbers they were picked as, and turns the result linear only at the very end, with `srgb_to_linear`.

Now the Rust side. Make a new file, `game/src/backdrop.rs`:

```rust
//! Backdrop. A field of slowly drifting light behind the page, in the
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
```

- `Backdrop` marks the backdrop's entity, the way `Page` marks the page in chapter 6.
- `BackdropMaterial` is the material. `Asset` makes it an asset, kept in `Assets<BackdropMaterial>` like the sounds of chapter 12, and `TypePath` gives the type a name Bevy can show. `AsBindGroup` packs its fields for the graphics card: `#[uniform(0)]` puts `params` in the slot the shader reads as `@binding(0)`.
- `Params` is the shader's struct, on the Rust side. `ShaderType` lets Bevy turn it into the bytes the shader expects. The Rust compiler never reads the shader, so nothing checks that the two structs match, and the comment above it says so. The next section shows what happens when they don't.
- `impl Material2d` makes it a material for 2D meshes. Every method of `Material2d` has a default, so you only give `fragment_shader`, the shader's path in the `assets` folder, as for the font in chapter 6. `into` turns the `&str` into a `ShaderRef`.
- `srgb` turns a colour written as `0xRRGGBB` into four numbers from 0 to 1. `>>` shifts the bits right, by 16 for red and by 8 for green, and `& 0xFF` keeps the lowest 8 bits, one byte. It's a `const fn`, like `with_volume` in chapter 12, so it can make constants later on.
- `plugin` adds `Material2dPlugin`, which teaches Bevy to draw meshes with this material. Then it spawns the backdrop at start-up, and fits it to the window every frame.
- `spawn_backdrop` adds a `Rectangle` 1 by 1 to `Assets<Mesh>`, Bevy's store of meshes, and the material to `Assets<BackdropMaterial>`. `Mesh2d` and `MeshMaterial2d` hold their handles, the way `AudioPlayer` holds a sound's.
- `fit_backdrop` stretches the rectangle. Chapter 5's camera shows one unit as one point, and looks at the middle, where the rectangle is. So scaling it by the window's size makes it cover the whole window. `Transform` moves, scales and turns everything that isn't a UI node, as `UiTransform` does for a node in chapter 11. As there, the system writes the scale only when it changed.

Open `main.rs`, and add the module above `mod banner;`:

```rust
mod backdrop;
```

And add the plugin on a line of its own, below the sound's:

```rust
        .add_plugins(backdrop::plugin)
```

Run `cargo run`:

![Board 1 at the start, in a window 960 points wide. The page is unchanged: BOARDS and SOUND ON at the top, BOARD 1, PAR 3 and TAPS LEFT 3 with three lime pips, the board with five 3s and three 2s in its two right columns, and UNDO, HINT and RESTART. Around the page, the flat navy is gone: the window fades from a dark teal at the top to nearly black at the bottom.](images/13-gradient.png)

The navy is gone. Around the page, the window fades from a dark teal at the top to nearly black at the bottom. The page stays in front, because Bevy draws the UI after everything else the camera shows.

> ![Pip, thinking](images/pip-thinking.svg)
>
> **Pip:** Picture a painter for every pixel, all painting at the same moment. Each one knows only where its own pixel is, and still the colours line up into one smooth fade.

### What if the shader has a mistake?

> ![Pip, oops](images/pip-oops.svg)
>
> **Pip:** I misspell `smoothstep` more often than I'd like to admit. In `backdrop.wesl`, change it to `smothstep`, and run the game.

```text
...
2026-12-06T18:41:02.634685Z ERROR bevy_render::render_resource::pipeline_cache: failed to process shader error:
error: cannot find declaration of `smothstep`
   |
23 |     var col = mix(top, bottom, smothstep(0.0, 1.0, uv.y));
   |                                ^^^^^^^^^^^^^^^^^^^^^^^^^ cannot find declaration of `smothstep`
   |
   = note: in declaration of `fragment` in unknown module
...
```

`cargo run` built the game without a word, because the Rust compiler never reads the shader. Bevy compiles it while the game runs, and the error shows up in the game's log, with the line and a mark under the mistake, much like Rust's own errors. The game plays on, but the window is flat navy again: Bevy draws no mesh whose shader failed, so `ClearColor` shows. When the backdrop goes missing, look for an `ERROR` line in the log. Put `smoothstep` back.

## Light that drifts

A shader that only knows where its pixel is draws the same picture every frame. Bevy hands every shader the time too, in `globals`. In `backdrop.wesl`, bring it in with `view`:

```wgsl
import bevy_sprite_render::mesh2d::{
    vertex_output::VertexOutput,
    view_bindings::view,
    view_bindings::globals,
};
```

Give `Params` a colour for each of two lights:

```wgsl
struct Params {
    top: vec4<f32>,
    bottom: vec4<f32>,
    glow_a: vec4<f32>,
    glow_b: vec4<f32>,
};
```

In `fragment`, replace the lines from `uv` to `bottom` with these:

```wgsl
    let uv = pixel / size;
    let aspect = size.x / size.y;
    let time = globals.time;
    let top = params.top.rgb;
    let bottom = params.bottom.rgb;
    let glow_a = params.glow_a.rgb;
    let glow_b = params.glow_b.rgb;
```

And add the lights between the base colour and the return:

```wgsl
    // Two lights.
    let a = vec2<f32>(0.28 + 0.14 * sin(time * 0.050), 0.24 + 0.08 * cos(time * 0.041));
    let b = vec2<f32>(0.74 + 0.12 * cos(time * 0.037), 0.78 + 0.07 * sin(time * 0.046));
    let da = vec2<f32>((uv.x - a.x) * aspect, uv.y - a.y);
    let db = vec2<f32>((uv.x - b.x) * aspect, uv.y - b.y);
    let light_a = exp(-dot(da, da) / 0.10);
    let light_b = exp(-dot(db, db) / 0.13);
    let k = 0.16;
    col += glow_a * light_a * k + glow_b * light_b * k * 0.85;
```

- `globals.time` is the number of seconds since the game started. It's the clock of chapter 11's `Time`, as an `f32` that starts again at 0 after an hour.
- `a` and `b` are where the two lights are, as uv positions. Each coordinate swings around a middle with `sin` or `cos`, very slowly: a sine repeats every 2π, about 6.28, so `sin(time * 0.050)` takes about two minutes to go round once. With four different speeds, the lights wander along paths that take a long time to repeat.
- `da` is the way from light `a` to this pixel. `aspect` is the window's width divided by its height, and multiplying the across part by it measures both ways in the same unit, so the light is round and not squashed.
- `dot(da, da)` is the length of `da`, squared. So `exp(-dot(da, da) / 0.10)` is 1 at the light and falls smoothly towards 0 further away, the same `exp` as the fading notes of chapter 12. A third of the window's height from the light, it's down to 37%.
- `k` is how strong the lights are. `col +=` adds each light's glow to the colour, so where the two lights meet, their light adds up.

> ![Pip, curious](images/pip-curious.svg)
>
> **Pip:** The shader's `Params` now holds four colours, and the Rust one still holds two. Run the game before you change `backdrop.rs`. What do you think happens?

```text
...
2026-12-06T18:41:10.599372Z ERROR bevy_render::error_handler: Caught rendering error: Validation Error

Caused by:
  In Device::create_render_pipeline, label = 'opaque_mesh2d_pipeline'
    Error matching ShaderStages(FRAGMENT) shader requirements against the pipeline
      Shader global ResourceBinding { group: 2, binding: 0 } is not available in the pipeline layout
        Buffer structure size 64, added to one element of an unbound array, if it's the last field, ended up greater than the given `min_binding_size`, which is 32
...
2026-12-06T18:41:10.600469Z ERROR bevy_render::error_handler: Quitting the application due to Validation RenderError
```

The window opens and closes at once. Before Bevy draws anything with the material, it checks the shader against it. The shader's `Params` needs 64 bytes, four colours of 16 bytes each, but the material hands over only 32, two colours' worth. The graphics card would read past the end of them, so Bevy quits instead. `group: 2, binding: 0` is your uniform: 2D materials put their values in group 2, and `#[uniform(0)]` is binding 0. When a shader and its material disagree, compare the two structs first.

Now give the Rust `Params` the same two colours:

```rust
struct Params {
    top: Vec4,
    bottom: Vec4,
    glow_a: Vec4,
    glow_b: Vec4,
}
```

And give the material the lights' colours, a teal and a blue:

```rust
    let material = BackdropMaterial {
        params: Params {
            top: srgb(0x0B2C3C),
            bottom: srgb(0x04111C),
            glow_a: srgb(0x2FB5B0),
            glow_b: srgb(0x2A6FB0),
        },
    };
```

Run the game again. A soft teal light glows to the left of the page, near the top, and a fainter blue one at the bottom right. Leave the game running for a minute, and you'll see them drift.

## Folds in the light

Two plain glows look flat. The finished backdrop bends its light into slow folds, as if it shone through rippled glass. In `backdrop.wesl`, add the folds below the base colour:

```wgsl
    // Folds.
    var q = vec2<f32>(uv.x * aspect, uv.y) * 2.4;
    for (var i = 0; i < 3; i++) {
        let fi = f32(i);
        q += 0.34 * vec2<f32>(
            sin(q.y * 1.7 + time * 0.10 + fi * 1.3),
            cos(q.x * 1.5 - time * 0.08 + fi * 2.1),
        );
    }
    let n = 0.5 + 0.5 * sin(q.x * 1.3 + q.y * 0.9);
```

Let each light follow them. Change the two lines for `light_a` and `light_b`:

```wgsl
    let light_a = exp(-dot(da, da) / 0.10) * (0.55 + 0.7 * n);
    let light_b = exp(-dot(db, db) / 0.13) * (0.55 + 0.7 * (1.0 - n));
```

Add a sheen, darker edges and some grain above the comment before the return:

```wgsl
    // Sheen.
    col += mix(glow_a, glow_b, uv.y) * pow(n, 4.0) * 0.03;

    // Edges.
    let edge = length(vec2<f32>((uv.x - 0.5) * aspect * 1.4, uv.y - 0.45));
    col *= mix(1.0, 0.72, smoothstep(0.35, 0.85, edge));

    // Grain.
    col += (field_hash(pixel) - 0.5) * (2.0 / 255.0);
```

Add the function for the grain above `@fragment`:

```wgsl
fn field_hash(point: vec2<f32>) -> f32 {
    var p = fract(point * vec2<f32>(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}
```

And let the return keep every colour at 0 or above:

```wgsl
    return vec4<f32>(srgb_to_linear(max(col, vec3<f32>(0.0))), 1.0);
```

- The folds start from `q`, the pixel's place, measured in the same unit both ways and scaled so it runs from 0 to 2.4 down the window.
- The loop runs three times, as a `for` loop in C would: `var i = 0` starts the counter, the loop runs while `i < 3`, and `i++` adds 1 after each round. Each round pushes `q` across by a sine of its height, and up or down by a cosine of its place across. `f32(i)` turns the counter into a float, as `as f32` would in Rust, so each round pushes a little differently. `time` slides every push along slowly, so the folds move.
- `n` draws straight stripes across `q`, as a wave from 0 to 1. `q` was bent first, so the stripes come out folded. Bending the coordinates before drawing a pattern with them is called **domain warping**.
- Light `a` is strongest where `n` is high, and light `b` where it's low, so both lights show the folds.
- The sheen adds a faint glint along the crests of the folds. `pow(n, 4.0)` is `n` to the fourth power, which is close to 0 except where `n` is close to 1. Its colour shades from the first glow at the top to the second at the bottom.
- The edges darken the corners. `edge` is the distance from a point a little above the middle, with the distance across counted 1.4 times, so the sides darken sooner. `col *=` multiplies the colour by 1 near that point, down to 0.72 far from it.
- `field_hash` makes a number from 0 to 1 out of the pixel's place, one that looks random. `fract` keeps the part of a number after the decimal point. A screen shows each colour in 256 steps, and in a dark, slow gradient like this one, the steps can show as bands. Moving every pixel up or down by at most one step breaks the bands into a fine grain. That trick is called **dithering**.
- The grain can push a colour that's nearly black below 0, so `max` keeps each part of `col` at 0 or above, before `srgb_to_linear` gets it.

Run the game:

![The same board, with the finished field of light behind it. A soft teal glow fills the left of the window beside the top half of the page, and fades into dark teal towards the right. The corners are darker than the middle, and the bottom of the window is nearly black.](images/13-lights.png)

The lights now shimmer through their folds, and the corners have darkened. Watch the teal light for a while: the folds slide through it.

## A palette for each tier

Each tier of the boards screen has a name, from TIDE to AURORA, and now each gets colours of its own. In `backdrop.rs`, bring in `Tier` and the game below the `use` line for the window:

```rust
use plus_out_core::Tier;

use crate::game::Game;
```

Add `Default` to the derives of both structs, so a material can start out as all zeros:

```rust
#[derive(Asset, TypePath, AsBindGroup, Debug, Clone, Default)]
```

```rust
#[derive(Debug, Clone, Default, ShaderType)]
```

Add the palette type above `srgb`:

```rust
/// The four colours of a tier.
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
```

And the ten palettes below it:

```rust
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
```

Now the material takes its colours from the game. Replace `plugin`:

```rust
pub fn plugin(app: &mut App) {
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
```

Replace `spawn_backdrop`:

```rust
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
```

Add `paint_backdrop` at the end of the file:

```rust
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
```

And add a test below it:

```rust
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
```

- `Palette` holds a tier's four colours, and `colours` builds one from four numbers. `srgb` is a `const fn`, so `colours` can be one too, and so the whole table can be a constant.
- `PALETTES` pairs each palette with the name of its tier, in the order of the tiers. The names are there for the test.
- `palette` picks a tier's palette with `%`, the remainder from chapter 1, so the eleventh tier, LEGEND 1, starts the round again with TIDE's.
- `spawn_backdrop` now starts from `BackdropMaterial::default()`, all zeros, and `paint_backdrop` fills in the colours. It runs when `Game` changes, and a resource that was just added counts as changed, as chapter 6 said, so the colours are there on the very first frame.
- `materials.get_mut` gives the material behind a handle. `let Some(...) else` returns early if there is none, as in chapter 4. It gives back an `AssetMut`, which works like a component you change through a query: changing the material through it tells Bevy that it changed, and Bevy sends the new numbers to the graphics card.
- `&mut material.params` borrows the `Params` inside the material, so the four lines after it can be short.
- The test checks TIDE's colours and some of AURORA's, then that the names line up with `Tier::name` from chapter 10. Then it checks that no two of the ten palettes are the same, and that the eleventh and twelfth tiers start the round again. `truncate` drops a `Vec4`'s last number, the alpha, to compare it with what `rgb` gives. `&named[i + 1..]` is a slice of the palettes after `a`, so each pair is compared once.

Run the test:

```bash
cargo test backdrop
```

```text
running 1 test
test backdrop::tests::each_named_tier_has_its_own_palette_and_legends_go_round_again ... ok

test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 29 filtered out; finished in 0.00s
...
```

Run the game, and the backdrop looks as it did. Board 1 is in TIDE, and TIDE's colours are the ones `spawn_backdrop` used before.

> ![Pip, curious](images/pip-curious.svg)
>
> **Pip:** You'd have to clear the whole first tier to see DEEP's colours. Here's a shortcut: in `paint_backdrop`, change the line for `palette` to this one, and run the game.

```rust
    let palette = palette(Tier { index: 5 });
```

![The same board in PLUM's colours. The field behind the page is a deep purple, with a soft violet glow to the left of the page near the top, and it fades to nearly black at the bottom corners. The page itself hasn't changed.](images/13-plum.png)

That's PLUM, the sixth tier's palette, on board 1. Rust noticed the shortcut too:

```text
warning: unused variable: `tier`
   --> game/src/backdrop.rs:130:9
    |
130 |     let tier = Tier::for_board(game.session().puzzle().number);
    |         ^^^^ help: if this is intentional, prefix it with an underscore: `_tier`
```

Nothing reads `tier` any more, and an unused variable is often a sign of a mistake, so Rust warns. Try a few other tiers if you like, then put the line back.

## More stars, more light

The backdrop can grow with the player: the more of a tier's stars you earn, the brighter its lights. In `backdrop.rs`, change the `use` line for the rules:

```rust
use plus_out_core::{BOARDS_PER_TIER, ProgressBook, Tier};
```

Add a constant below the `use` lines:

```rust
/// The most stars a tier holds: three for each of its boards.
const MOST_STARS: usize = BOARDS_PER_TIER as usize * 3;
```

Give `Params` a field after `glow_b`:

```rust
    life: f32,
```

Add `life` below `palette`:

```rust
/// How alive the backdrop is: the share of the tier's stars earned so far.
fn life(book: &ProgressBook, tier: Tier) -> f32 {
    book.stars_in(tier) as f32 / MOST_STARS as f32
}
```

Set it at the end of `paint_backdrop`:

```rust
    params.life = life(game.book(), tier);
```

In the tests module, bring in a helper below `use super::*;`:

```rust
    use crate::game::testing::cleared_up_to;
```

And add a test at the end of the module:

```rust
    #[test]
    fn life_is_the_share_of_the_tiers_45_stars() {
        let game = cleared_up_to(1, 3);
        assert_eq!(life(game.book(), Tier { index: 0 }), 3.0 / 45.0);

        let game = cleared_up_to(15, 3);
        assert_eq!(life(game.book(), Tier { index: 0 }), 1.0);
        assert_eq!(life(game.book(), Tier { index: 1 }), 0.0);
    }
```

Then the shader. In `backdrop.wesl`, give `Params` the same field after `glow_b`:

```wgsl
    life: f32,
```

Name it in `fragment`, below the line for `glow_b`:

```wgsl
    let life = params.life;
```

Let it strengthen the lights. Change the line for `k`:

```wgsl
    let k = 0.16 + 0.14 * life;
```

And the sheen:

```wgsl
    col += mix(glow_a, glow_b, uv.y) * pow(n, 4.0) * (0.03 + 0.04 * life);
```

- `MOST_STARS` is 45: three stars for each of a tier's 15 boards. `BOARDS_PER_TIER` is a `u32`, and `as usize` makes it the type that `stars_in` counts in.
- `life` is the share of those stars earned so far, from 0 to 1, with `stars_in` from chapter 10's `ProgressBook`.
- In the shader, `k` grows from 0.16 to 0.30 as the tier fills up, and the sheen from 0.03 to 0.07.
- The test uses chapter 10's `cleared_up_to`. Three stars on board 1 make 3 of 45. All fifteen boards with three stars make the whole tier, and the next tier, with nothing earned yet, is at 0.

Run the tests:

```bash
cargo test backdrop
```

```text
running 2 tests
test backdrop::tests::each_named_tier_has_its_own_palette_and_legends_go_round_again ... ok
test backdrop::tests::life_is_the_share_of_the_tiers_45_stars ... ok

test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 29 filtered out; finished in 0.00s
...
```

One board is 3 stars of 45, so you won't see a change after a single clear. By the end of a tier, the lights shine almost twice as bright as at its start.

## Reactions

Now the board answers back: every tap sends a ring of light out from the tapped tile, and a win sends a wave as well. The shader draws the rings. The game tells it where and when each one started, and keeps the last eight in a fixed array that the shader reads.

In `backdrop.rs`, add these constants above the comment for `MOST_STARS`:

```rust
/// How many ripples the shader can show at once.
const REACTIONS: usize = 8;

/// The kinds of reaction. 0 marks an empty slot.
const TAP: f32 = 1.0;
const CLEAR: f32 = 2.0;
```

Change the `use` line for the rules once more:

```rust
use plus_out_core::{BOARDS_PER_TIER, ProgressBook, Status, Tier};
```

Give the material a field below `params`:

```rust
    /// The slot the next reaction goes into.
    oldest: usize,
```

Give `Params` three fields after `life`:

```rust
    scale_factor: f32,
    cell_pitch: f32,
    /// Each one is x, y, the time it started and its kind.
    reactions: [Vec4; REACTIONS],
```

Add these below `life`:

```rust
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
```

And three tests at the end of the module:

```rust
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
```

In `backdrop.wesl`, add the same count above `Params`:

```wgsl
const REACTIONS: u32 = 8u;
```

And the same three fields after `life`:

```wgsl
    scale_factor: f32,
    cell_pitch: f32,
    reactions: array<vec4<f32>, REACTIONS>,
```

- A reaction is a `Vec4` of four numbers: where it started, as x and y in pixels, when it started, by the shader's clock, and its kind. `TAP` is 1 and `CLEAR` is 2. An empty slot is all zeros, so its kind is 0.
- `scale_factor` and `cell_pitch` let the shader size the rings to the board. The scale factor is how many pixels make one point, and the cell pitch is the distance from one tile's centre to the next.
- `[Vec4; REACTIONS]` is an array of eight, and in the shader `array<vec4<f32>, REACTIONS>` is the same. `8u` is 8 as a `u32`, the type a shader counts with.
- `oldest` isn't part of `Params`, and has no `#[uniform]`, so it never goes to the graphics card. It's the slot the next reaction goes into.
- `push` writes a reaction into that slot, and moves `oldest` on by one. `% REACTIONS` wraps it round from 7 back to 0, so the eighth reaction after this one will write over it. A fixed row of slots filled in turn, round and round, is a **ring buffer**.
- `reactions` makes the list a tap sends: a ripple always, and a wave as well when the tap won.
- `starts` lists the start times of the slots that are filled, sorted, because once the buffer has gone round, the slots are in no order. Floats have no `sort` of their own, because NaN fits nowhere among them, as chapter 11 said. `sort_by(f32::total_cmp)` sorts them with a comparison that gives every float a place.
- The first test fills all eight slots, then pushes a ninth reaction, which writes over the first. The second is about the clock, as the question below shows. The third checks what each kind of tap sends.

Run the tests:

```bash
cargo test backdrop
```

```text
running 5 tests
test backdrop::tests::each_named_tier_has_its_own_palette_and_legends_go_round_again ... ok
test backdrop::tests::life_is_the_share_of_the_tiers_45_stars ... ok
test backdrop::tests::empty_slots_fill_first_then_the_oldest_reaction_goes ... ok
test backdrop::tests::the_oldest_reaction_goes_after_the_clock_wraps ... ok
test backdrop::tests::a_tap_sends_a_ripple_and_a_winning_tap_a_wave_as_well ... ok

test result: ok. 5 passed; 0 failed; 0 ignored; 0 measured; 29 filtered out; finished in 0.00s
...
```

### Why not look for the smallest start time?

It sounds simpler: find the smallest start time, and write over that slot. Try it. Replace `push` with this one:

```rust
fn push(material: &mut BackdropMaterial, reaction: Vec4) {
    let reactions = &mut material.params.reactions;
    let mut oldest = 0;
    for slot in 1..REACTIONS {
        if reactions[slot].z < reactions[oldest].z {
            oldest = slot;
        }
    }
    reactions[oldest] = reaction;
}
```

```text
test backdrop::tests::the_oldest_reaction_goes_after_the_clock_wraps ... FAILED
...
thread 'backdrop::tests::the_oldest_reaction_goes_after_the_clock_wraps' (2164972) panicked at game/src/backdrop.rs:267:9:
assertion `left == right` failed
  left: [2.0, 3593.0, 3594.0, 3595.0, 3596.0, 3597.0, 3598.0, 3599.0]
 right: [1.0, 2.0, 3594.0, 3595.0, 3596.0, 3597.0, 3598.0, 3599.0]
...
test result: FAILED. 4 passed; 1 failed; 0 ignored; 0 measured; 29 filtered out; finished in 0.00s

warning: field `oldest` is never read
  --> game/src/backdrop.rs:35:5
```

The shader's clock starts again at 0 after an hour, 3,600 seconds. The test fills the slots just before that, from 3,592 to 3,599, then pushes a reaction at 1 second and one at 2, after the clock wrapped. The reaction at 1 writes over the oldest, from 3,592, as it should. But now 1 is the smallest start time, so the reaction at 2 writes over the reaction at 1, the newest, instead of the one from 3,593. A ring buffer never compares times, so the wrap can't fool it. Rust spotted something too: nothing reads `oldest` any more. Put `push` back.

## Ripples in the shader

In `backdrop.wesl`, add the kinds of reaction and how long a ripple lasts, below the line that declares `params`:

```wgsl
const EMPTY: f32 = 0.0;
const TAP: f32 = 1.0;
const CLEAR: f32 = 2.0;

const RIPPLE_SECONDS: f32 = 2.6;
```

Add two functions above `field_hash`:

```wgsl
// pow(x, 2.0) is undefined for a negative x in WGSL.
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
```

And let the board answer, between the edges and the grain:

```wgsl
    // The board answers.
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
```

A tap clears or fills the five cells of a plus, so its ring has the shape of the plus:

![The five tiles of a plus, with a cream dot on the tapped tile in the middle. Around them are three lime rings, each shaped like the plus, with rounded outer corners and sharp inner corners. A tag on each says its age: 0.15 seconds after the tap for the ring that hugs the plus, 0.4 seconds for the next, and 0.8 seconds for the widest, which is about twice as far out. Each ring is fainter than the one inside it.](images/13-rings.svg)

- `square` multiplies a number by itself. WGSL leaves `pow` undefined for a negative number, and `sd - r` is often negative.
- `sd_plus` gives the distance from a point to the edge of a plus whose arms reach `reach` from its middle and are twice `half_width` wide. The distance is positive outside the plus and negative inside it. A function that gives this for a shape is a **signed distance function**. `abs` folds the point into one quarter, and `select` folds it into one half of an arm, because all eight halves look alike. `select(a, b, condition)` gives `b` when the condition holds and `a` when it doesn't, like an `if` that gives back a value. The rest measures the distance to that half arm's edge. The function comes from Inigo Quilez's list of distance functions, linked at the end of the chapter.
- The loop looks at all eight slots. `0u` starts the counter as a `u32`, the type of `REACTIONS`. `age` is how long ago the reaction started, and `continue` skips an empty slot, one that starts in the future, and one older than 2.6 seconds.
- `d` is the way from the tapped tile's centre to this pixel. Both are in pixels, so the game must send the centre in pixels.
- For a tap, `sd` is the pixel's distance from the plus around the tapped tile: three cells long and one cell wide. `r`, the ring's distance from the plus, starts at a tenth of a cell and grows by 230 points a second, and `w`, the ring's width, grows too. `scale_factor` turns points into pixels.
- `exp(-square((sd - r) / w))` is the same bell as the lights, around a distance instead of a point: 1 where `sd` is `r`, and falling away on both sides. Every pixel at the same distance from the plus gets the same light, and that's what gives the ring its shape. `fade` dims it to nothing after 1.4 seconds, and a fainter echo follows at 0.62 of its distance.
- `light` is the first glow, mixed 45% of the way to white.

Both sides now name how many reactions there are and what each kind is, and the Rust compiler can't see the shader's copy. A test can read it, though. Add this one below the last test:

```rust
    #[test]
    fn the_shader_reads_the_same_numbers() {
        let shader = include_str!("../assets/shaders/backdrop.wesl");
        assert!(shader.contains(&format!("const REACTIONS: u32 = {REACTIONS}u;")));
        assert!(shader.contains(&format!("const TAP: f32 = {TAP:?};")));
        assert!(shader.contains(&format!("const CLEAR: f32 = {CLEAR:?};")));
    }
```

- `include_str!` is a macro that reads a file while the code compiles, and puts its text into the program as a `&str`. The path starts from the file the macro is in.
- `format!` writes each line the way the shader spells it. `{TAP:?}` writes the number with `Debug`, as `1.0`, where `{TAP}` would write `1`.
- `contains` asks whether the shader holds that exact line. Change `REACTIONS` on one side only, and this test tells you.

Run the tests:

```bash
cargo test backdrop
```

```text
running 6 tests
...
test backdrop::tests::the_shader_reads_the_same_numbers ... ok

test result: ok. 6 passed; 0 failed; 0 ignored; 0 measured; 29 filtered out; finished in 0.00s
...
```

The shader is ready. Now the game must send it the taps. Open `game/src/board.rs`, and make the size of a tile and the gap between tiles public:

```rust
pub const TILE: f32 = 76.0;
pub const GAP: f32 = 8.0;
```

In `backdrop.rs`, change the `use` line for the game into these:

```rust
use crate::board::{GAP, TILE, Tile};
use crate::game::{Game, Tapped};
```

Observe the taps:

```rust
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
```

And add the observer below `paint_backdrop`:

```rust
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
```

- `on_tapped` runs after every tap, like the observers of chapters 11 and 12. `find` gives back the first tile whose index is the tapped one. `(tile, ..)` names the first part of the tuple, and `..` skips the rest.
- `UiGlobalTransform` is where Bevy's layout put a node, and its `translation` is the node's centre, in pixels from the window's top left corner. That's the same place the shader's `mesh.position` counts from.
- `ComputedNode` is what the layout worked out for a node. Its `inverse_scale_factor` turns pixels into points, so `recip`, which is 1 divided by it, turns points into pixels: it's the scale factor. `cell_pitch` is `TILE + GAP`, 84 points, in pixels.
- `time.elapsed_secs_wrapped()` is the very clock the shader reads as `globals.time`, wrapped after an hour in the same way, so a reaction's start and the shader's time always agree.
- The material changes only when a tile is tapped. Between taps, the shader works out each ring's age from the time by itself, every frame, and the game does nothing at all.

Run the game, and tap the top right tile. A ring in the shape of the plus spreads out from it, with a fainter echo behind, and fades away in about a second and a half. The picture at the start of this chapter caught it half a second after the tap.

> ![Pip, surprised](images/pip-surprised.svg)
>
> **Pip:** The ring knows nothing about tiles or rows. Every pixel just asks how far it is from a plus, and a plus-shaped ring appears!

## A wave for a win

A win deserves more than a ripple. In `backdrop.wesl`, add how long a win lifts the whole field, below `RIPPLE_SECONDS`:

```wgsl
// A clear's lift outlasts its wave.
const LIFT_SECONDS: f32 = 5.0;
```

Add `clear_lift` above `@fragment`:

```wgsl
fn clear_lift(time: f32) -> f32 {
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
```

Name the lift in `fragment`, below the line for `life`:

```wgsl
    let lift = clear_lift(time);
```

Change the line for `k` again, so it strengthens the lights:

```wgsl
    let k = 0.16 + 0.14 * life + 0.22 * lift;
```

And the whole field, below the line that darkens the edges:

```wgsl
    col += mix(glow_a, glow_b, 0.5) * lift * 0.05;
```

Last, give the `if` in the loop an `else`, for the wave:

```wgsl
        } else {
            let r = age * 430.0 * scale_factor;
            let w = (36.0 + age * 70.0) * scale_factor;
            let fade = square(max(0.0, 1.0 - age / 2.4));
            let ring = exp(-square((length(d) - r) / w)) * fade * 0.32;
            col += mix(light, glow_b, 0.4) * ring;
        }
```

- `clear_lift` finds the strongest lift of any win in the last 5 seconds. A lift climbs from 0 to 1 in the first half second, as `age / 0.5`, then falls away slowly with `exp`. `clamp` keeps it between 0 and 1, and `&&` means "and", as in Rust.
- The lift makes both lights stronger, and adds a little of the two glows to every pixel.
- The wave is a plain circle: it uses `length(d)`, the distance from the tile's centre, where the ripple uses the distance from the plus. It grows faster than a ripple, 430 points a second, it's wider, and it lasts 2.4 seconds.

Run the game, and clear board 1 with chapter 7's three taps, on the last tile of the first, the second and the fourth row.

![Board 1 just after its third tap, cleared. TAPS LEFT says 0, the three pips are empty, every tile is dark except the top left one, which still glows a faint lime, and under the board are BOARD CLEARED and NEXT BOARD. The field behind the page is brighter than before, with a bright teal glow to the left of the page. A wide, soft ring of pale light sweeps around the right of the page and across the bottom of the window, centred on the last tile of the fourth row.](images/13-wave.png)

The winning tap sends a wave as well as a ripple: a wide, soft ring that rolls out from the tapped tile, far past the page. The whole field brightens with it, and settles again over the next few seconds.

## Test the backdrop

Chapter 12's tests played a game in a `World`, and looked at which sounds started. The backdrop's tests do the same, and look at what the material holds. Change the start of the `tests` module:

```rust
    use std::time::Duration;

    use bevy::ecs::system::RunSystemOnce;
    use plus_out_core::{CELL_COUNT, SIZE};

    use super::*;
    use crate::game::Action;
    use crate::game::testing::{cleared_up_to, send, table};
```

And add these at the end of the module:

```rust
    fn centre(index: usize) -> Vec2 {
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
```

- `centre` places the 25 tiles on a made-up grid, in pixels, 168 apart. At a scale factor of 2, that's the 84 points of the real board.
- `add_backdrop` gives a table what the backdrop needs: Bevy's clock, the store of materials, the backdrop's entity, and 25 tiles, each with the `UiGlobalTransform` and `ComputedNode` that the layout would give it in the game. `inverse_scale_factor: 0.5` means a scale factor of 2, and `..default()` fills in the rest of the `ComputedNode`, as in chapter 5. Last, it adds the `on_tapped` observer, and gives back the material's handle.
- `params` reads the material's numbers back, and `shown` keeps the slots that are filled.
- The first test moves the clock on by 12.5 seconds with `advance_by`, and taps tile 7, the third tile of the second row. The ripple starts at that tile's centre, at 12.5 seconds, with the scale factor and the cell pitch in pixels.
- The second clears the first tier with three stars on every board, then runs `paint_backdrop` with chapter 12's `run_system_once`: TIDE's colours, with all the life there is. After NEXT BOARD, board 16 is in DEEP, with DEEP's colours and no life yet.

Run the tests:

```bash
cargo test backdrop
```

```text
running 8 tests
test backdrop::tests::each_named_tier_has_its_own_palette_and_legends_go_round_again ... ok
test backdrop::tests::life_is_the_share_of_the_tiers_45_stars ... ok
test backdrop::tests::empty_slots_fill_first_then_the_oldest_reaction_goes ... ok
test backdrop::tests::the_oldest_reaction_goes_after_the_clock_wraps ... ok
test backdrop::tests::a_tap_sends_a_ripple_and_a_winning_tap_a_wave_as_well ... ok
test backdrop::tests::the_shader_reads_the_same_numbers ... ok
test backdrop::tests::a_tap_ripples_from_the_centre_of_the_tapped_tile ... ok
test backdrop::tests::the_palette_and_life_follow_the_board_on_the_table ... ok

test result: ok. 8 passed; 0 failed; 0 ignored; 0 measured; 29 filtered out; finished in 0.00s
...
```

<details class="deeper">
<summary>Go deeper: the bytes of Params, and where to learn more</summary>

`ShaderType` lays `Params` out by WGSL's rules for uniforms. A `vec4<f32>` takes 16 bytes, and must start at a multiple of 16. An `f32` takes 4. An array of `vec4` must start at a multiple of 16 as well, so after `life`, `scale_factor` and `cell_pitch` come 4 empty bytes, called padding. That makes 208 bytes in all:

![The 208 bytes of Params, as rows of 16 bytes with each row's offset at the left: 0, 16, 32 and so on to 192. The four colours, top, bottom, glow_a and glow_b, fill the first four rows. The fifth row, at offset 64, holds life, scale factor and cell pitch, 4 bytes each, and then 4 bytes of padding, drawn dashed in lime. The last eight rows, from offset 80, are reactions[0] to reactions[7], one row each. The struct ends at byte 208.](images/13-params.svg)

If you swapped two fields in only one of the structs, the sizes would still match, and nothing would complain. The shader would quietly read `life` where you meant `scale_factor`. So keep both structs in the same order, and change them together. The rules are in [the WGSL specification](https://www.w3.org/TR/WGSL/#memory-layouts).

To write more shaders of your own, [The Book of Shaders](https://thebookofshaders.com/) is a gentle start, and Bevy's example [`shader_material_2d.rs`](https://github.com/bevyengine/bevy/blob/v0.20.1/examples/shader/shader_material_2d.rs) shows a 2D material that also reads a picture. Inigo Quilez lists [distance functions for many 2D shapes](https://iquilezles.org/articles/distfunctions2d/), with the plus among them as a cross.

Your systems never reach the graphics card themselves. Each frame, Bevy copies what drawing needs, including the values of the backdrop's material, into a second world that only draws, and draws the frame from that copy. The guide How Bevy thinks explains why, in [The game and its drawing](https://johannescleve.com/guides/how-bevy-thinks/#the-game-and-its-drawing).

</details>

## Tidy up

Run the two tools again:

```bash
cargo fmt
cargo clippy
```

Neither should find anything to fix. `cargo test` now gives the game's 37 tests first, and the rules' 41 after them:

```text
test result: ok. 37 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
test result: ok. 41 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
```

Commit your work:

```bash
git add .
git commit -m "The backdrop shader"
```

## Make it yours

Two small challenges to try on your own. Chapter 14 works the same with or without them.

1. **Your own colours.** Give TIDE's two lights colours you like better, such as amber and pink. Which test complains, and how do you mend it?
2. **A slower ripple.** Make a tap's ring spread at half its speed. Which number do you change, and which test notices?

<details>
<summary>Show the answers</summary>

1. Change TIDE's last two colours in `PALETTES`:

   ```rust
       ("TIDE", colours(0x0B2C3C, 0x04111C, 0xF0A030, 0xD04A8A)),
   ```

   The palette test fails at the first glow:

   ```text
   test backdrop::tests::each_named_tier_has_its_own_palette_and_legends_go_round_again ... FAILED
   ...
   assertion `left == right` failed
     left: Vec3(0.9411765, 0.627451, 0.1882353)
    right: Vec3(0.18431373, 0.70980394, 0.6901961)
   ```

   The test still expects TIDE's old teal. Mend it with the new colours:

   ```rust
           assert_eq!(tide.glow_a.truncate(), rgb(0xF0, 0xA0, 0x30));
           assert_eq!(tide.glow_b.truncate(), rgb(0xD0, 0x4A, 0x8A));
   ```

   Chapter 14's pictures show TIDE's own colours, so put both changes back when you've had a look.

2. The ring's speed is the 230 in the line for `r`. Halve it:

   ```wgsl
               let r = cell_pitch * 0.1 + age * 115.0 * scale_factor;
   ```

   No test notices:

   ```text
   test result: ok. 8 passed; 0 failed; 0 ignored; 0 measured; 29 filtered out; finished in 0.00s
   ```

   The tests check the numbers the game sends, and never the shader's maths, so only your eyes can check this one. The ring still fades after 1.4 seconds, so a slower ring fades closer to the board. Put 230 back afterwards.

</details>

## Recap

- A shader is a small program that runs on the graphics card. A fragment shader runs once for every pixel a shape covers, and gives back its colour.
- A mesh is a shape made of triangles, and a material says how to colour it: which shader, with which values. `Material2d` makes a material for 2D meshes, and `Material2dPlugin` teaches Bevy to draw it.
- Bevy's shaders are written in WESL, WGSL with imports. Bevy compiles them while the game runs, so their mistakes show in the game's log, not in `cargo build`.
- A uniform is a value that's the same for every pixel of a draw. `AsBindGroup` and `ShaderType` turn a Rust struct into its bytes, and the shader's struct must match it field for field.
- A shader gives back linear colour. This one adds its light to sRGB numbers, and turns the sum linear at the end.
- Domain warping bends coordinates before a pattern is drawn with them. Dithering hides the bands of a slow gradient under fine noise.
- A signed distance function gives the distance from a point to a shape's edge, and a ring is every point at about the same distance.
- A ring buffer fills a fixed row of slots in turn, so the newest entry always replaces the oldest, even after a clock wraps.

The finished code for this chapter is in [`steps/13-the-backdrop-shader`](https://github.com/JohannesCleve/plus-out-bevy/tree/main/tutorial/steps/13-the-backdrop-shader). If something behaves differently on your machine, compare your files with those.

> ![Pip, wink](images/pip-wink.svg)
>
> **Pip:** The backdrop is alive now, but a cleared board still keeps its stars to itself, and closing the window forgets them all. In the next chapter the game shows the stars each clear earns, and saves your progress, so it's waiting the next time you play.
