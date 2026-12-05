import bevy_sprite_render::mesh2d::{
    vertex_output::VertexOutput,
    view_bindings::view,
    view_bindings::globals,
};
import bevy_render::color_operations::srgb_to_linear;

const REACTIONS: u32 = 8u;

struct Params {
    top: vec4<f32>,
    bottom: vec4<f32>,
    glow_a: vec4<f32>,
    glow_b: vec4<f32>,
    life: f32,
    scale_factor: f32,
    cell_pitch: f32,
    reactions: array<vec4<f32>, REACTIONS>,
};

@group(constants::MATERIAL_BIND_GROUP) @binding(0) var<uniform> params: Params;

const EMPTY: f32 = 0.0;
const TAP: f32 = 1.0;
const CLEAR: f32 = 2.0;

const RIPPLE_SECONDS: f32 = 2.6;
// The iOS app keeps a clear's lift until it drops the reaction, 5 seconds on.
const LIFT_SECONDS: f32 = 5.0;

// pow(x, 2.0) is undefined for a negative x in WGSL.
fn square(x: f32) -> f32 {
    return x * x;
}

// Inigo Quilez's sdCross.
fn sd_plus(point: vec2<f32>, reach: f32, half_width: f32) -> f32 {
    let b = vec2<f32>(reach, half_width);
    let folded = abs(point);
    let p = select(folded, folded.yx, folded.y > folded.x);
    let q = p - b;
    let k = max(q.y, q.x);
    let w = select(vec2<f32>(b.y - p.x, -k), q, k > 0.0);
    return sign(k) * length(max(w, vec2<f32>(0.0)));
}

fn field_hash(point: vec2<f32>) -> f32 {
    var p = fract(point * vec2<f32>(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}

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

@fragment
fn fragment(mesh: VertexOutput) -> @location(0) vec4<f32> {
    let size = view.viewport.zw;
    let pixel = mesh.position.xy;
    let uv = pixel / size;
    let aspect = size.x / size.y;
    let time = globals.time;
    let top = params.top.rgb;
    let bottom = params.bottom.rgb;
    let glow_a = params.glow_a.rgb;
    let glow_b = params.glow_b.rgb;
    let life = params.life;
    let lift = clear_lift(time);

    // Base.
    var col = mix(top, bottom, smoothstep(0.0, 1.0, uv.y));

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

    // Two lights.
    let a = vec2<f32>(0.28 + 0.14 * sin(time * 0.050), 0.24 + 0.08 * cos(time * 0.041));
    let b = vec2<f32>(0.74 + 0.12 * cos(time * 0.037), 0.78 + 0.07 * sin(time * 0.046));
    let da = vec2<f32>((uv.x - a.x) * aspect, uv.y - a.y);
    let db = vec2<f32>((uv.x - b.x) * aspect, uv.y - b.y);
    let light_a = exp(-dot(da, da) / 0.10) * (0.55 + 0.7 * n);
    let light_b = exp(-dot(db, db) / 0.13) * (0.55 + 0.7 * (1.0 - n));
    let k = 0.16 + 0.14 * life + 0.22 * lift;
    col += glow_a * light_a * k + glow_b * light_b * k * 0.85;

    // Sheen.
    col += mix(glow_a, glow_b, uv.y) * pow(n, 4.0) * (0.03 + 0.04 * life);

    // Edges.
    let edge = length(vec2<f32>((uv.x - 0.5) * aspect * 1.4, uv.y - 0.45));
    col *= mix(1.0, 0.72, smoothstep(0.35, 0.85, edge));
    col += mix(glow_a, glow_b, 0.5) * lift * 0.05;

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
        } else {
            let r = age * 430.0 * scale_factor;
            let w = (36.0 + age * 70.0) * scale_factor;
            let fade = square(max(0.0, 1.0 - age / 2.4));
            let ring = exp(-square((length(d) - r) / w)) * fade * 0.32;
            col += mix(light, glow_b, 0.4) * ring;
        }
    }

    // Grain.
    col += (field_hash(pixel) - 0.5) * (2.0 / 255.0);
    // The iOS app adds light to sRGB components, so the sum turns linear only here.
    return vec4<f32>(srgb_to_linear(max(col, vec3<f32>(0.0))), 1.0);
}
