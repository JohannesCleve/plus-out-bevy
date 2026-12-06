"""Writes the diagrams of tutorial chapter 11. Usage: make_diagrams_11.py OUT_DIR"""
import math
import sys

OUT = sys.argv[1]
NAVY, RAISED, LINE = "#0B1530", "#16244A", "#3D4F7F"
CREAM, LIME, DIM = "#F7ECD6", "#C6FF2E", "#9AA8CC"
FONT = "Fredoka, ui-rounded, system-ui, sans-serif"
WIDTH = 684

# The timings and curves of animation.rs, with Bevy's easing formulas.
POP_UP, POP_DOWN, GROW = 0.09, 0.24, 0.45


def cubic_out(t):
    return 1 - (1 - t) ** 3


def sine_in_out(t):
    return -(math.cos(math.pi * t) - 1) / 2


def back_out(t):
    c = 1.70158
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


def clamp(t):
    return min(max(t, 0.0), 1.0)


def pop_scale(t, peak=1.14):
    lift = cubic_out(clamp(t / POP_UP)) if t < POP_UP else 1 - sine_in_out(clamp((t - POP_UP) / POP_DOWN))
    return 1 + (peak - 1) * lift


def grow_scale(t, start=0.55):
    return start + (1 - start) * back_out(clamp(t / GROW))


def text(x, y, body, color=DIM, size=13, anchor="middle"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{FONT}" font-weight="600" '
            f'font-size="{size}" fill="{color}">{body}</text>')


def chart(name, title, desc, curve, seconds, low, high, ticks, notes, caption):
    left, right, top, bottom = 76, 652, 44, 284

    def x_of(t):
        return left + t / seconds * (right - left)

    def y_of(scale):
        return bottom - (scale - low) / (high - low) * (bottom - top)

    body = [f'<rect x="{left}" y="{top}" width="{right - left}" height="{bottom - top}" rx="10" fill="{RAISED}"/>']
    for scale in ticks:
        y = y_of(scale)
        dash = "" if scale != 1.0 else ' stroke-dasharray="6 5"'
        body.append(f'<path d="M{left} {y:.1f} L{right} {y:.1f}" stroke="{LINE}" stroke-width="1"{dash}/>')
        body.append(text(left - 12, f"{y + 4.5:.1f}", f"{scale:.2f}", DIM, 12, "end"))
    step = 0.05
    t = 0.0
    while t <= seconds + 1e-9:
        body.append(text(f"{x_of(t):.1f}", bottom + 22, f"{t:.2f}", DIM, 12))
        t += step
    samples = 240
    points = " ".join(f"{x_of(seconds * i / samples):.1f},{y_of(curve(seconds * i / samples)):.1f}"
                      for i in range(samples + 1))
    body.append(f'<polyline points="{points}" fill="none" stroke="{LIME}" stroke-width="3" '
                f'stroke-linejoin="round" stroke-linecap="round"/>')
    for t, label, anchor, dx, dy in notes:
        x, y = x_of(t), y_of(curve(t))
        body.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{LIME}"/>')
        body.append(text(f"{x + dx:.1f}", f"{y + dy:.1f}", label, CREAM, 13, anchor))
    body.append(text(left - 12, top - 16, "scale", DIM, 12, "end"))
    body.append(text((left + right) / 2, bottom + 44, "seconds", DIM, 12))
    body.append(text(WIDTH / 2, bottom + 72, caption, DIM, 13))
    height = bottom + 92
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" '
           f'height="{height}" role="img">\n<title>{title}</title>\n<desc>{desc}</desc>\n'
           f'<rect width="{WIDTH}" height="{height}" rx="18" fill="{NAVY}"/>\n{"".join(body)}\n</svg>\n')
    open(f"{OUT}/{name}", "w").write(svg)
    print("wrote", name, WIDTH, height)


chart("11-pop.svg", "How a pop scales a tile",
      "A chart of the tapped tile's scale over a third of a second. A lime curve rises fast from 1.00 to "
      "1.14 in the first 0.09 seconds, slowing as it nears the top, and then falls back to 1.00 more slowly, "
      "in a gentle S shape that ends at 0.33 seconds. The tile swells fast and settles slowly.",
      pop_scale, 0.35, 0.98, 1.16, [1.0, 1.04, 1.08, 1.12, 1.16],
      [(POP_UP, "1.14 after 0.09 s", "start", 12, -6), (POP_UP + POP_DOWN, "1.00 after 0.33 s", "end", -4, 26)],
      "The tile swells fast and settles slowly.")

peak_t = max((i / 1000 * GROW for i in range(1001)), key=grow_scale)
chart("11-grow.svg", "How a new tile grows in",
      "A chart of a new tile's scale over half a second. A lime curve climbs from 0.55, fast at first, "
      f"passes the dashed line at 1.00, peaks at {grow_scale(peak_t):.2f} after {peak_t:.2f} seconds, and "
      "settles back to 1.00 at 0.45 seconds. A new tile grows a little past full size, and settles back.",
      grow_scale, 0.5, 0.5, 1.1, [0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1],
      [(0.0, "0.55 at the start", "start", 12, 4),
       (peak_t, f"{grow_scale(peak_t):.2f} after {peak_t:.2f} s", "middle", 0, -14),
       (GROW, "1.00 after 0.45 s", "end", -4, 26)],
      "A new tile grows a little past full size, and settles back.")
