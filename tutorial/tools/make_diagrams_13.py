"""Writes the diagrams of tutorial chapter 13. Usage: make_diagrams_13.py OUT_DIR"""
import sys

OUT = sys.argv[1]
NAVY, RAISED, LINE = "#0B1530", "#16244A", "#3D4F7F"
CREAM, LIME, DIM = "#F7ECD6", "#C6FF2E", "#9AA8CC"
FONT = "Fredoka, ui-rounded, system-ui, sans-serif"
WIDTH = 684

# The numbers of backdrop.wesl, in logical pixels: a tile is 76 wide with a gap
# of 8, so the cell pitch is 84.
PITCH = 84
REACH, HALF_WIDTH = 1.5 * PITCH, 0.5 * PITCH
RING_AGES = [0.15, 0.4, 0.8]


def text(x, y, body, color=DIM, size=13, anchor="middle"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{FONT}" font-weight="600" '
            f'font-size="{size}" fill="{color}">{body}</text>')


def write(name, title, desc, height, body):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" '
           f'height="{height}" role="img">\n<title>{title}</title>\n<desc>{desc}</desc>\n'
           f'<rect width="{WIDTH}" height="{height}" rx="18" fill="{NAVY}"/>\n{"".join(body)}\n</svg>\n')
    open(f"{OUT}/{name}", "w").write(svg)
    print("wrote", name, WIDTH, height)


def ring_radius(age):
    return PITCH * 0.1 + age * 230.0


def ring_fade(age):
    return max(0.0, 1.0 - age / 1.4) ** 2


def rings():
    scale = 0.8
    cx, cy = WIDTH / 2, 318
    body = []
    # Each ring is every point at distance r from the plus: the outline of two
    # bars with corners rounded by r. Each ring's two bars are stroked, then
    # filled with the background, so only the outer edge of their union shows.
    # Largest first, so a smaller ring is painted over the inside of a larger.
    for age in sorted(RING_AGES, reverse=True):
        r = ring_radius(age) * scale
        reach, half = REACH * scale, HALF_WIDTH * scale
        bars = [(reach + r, half + r), (half + r, reach + r)]
        opacity = 0.35 + 0.65 * ring_fade(age) / ring_fade(RING_AGES[0])
        for half_w, half_h in bars:
            body.append(f'<rect x="{cx - half_w:.1f}" y="{cy - half_h:.1f}" width="{2 * half_w:.1f}" '
                        f'height="{2 * half_h:.1f}" rx="{r:.1f}" fill="none" stroke="{LIME}" '
                        f'stroke-opacity="{opacity:.2f}" stroke-width="6"/>')
        for half_w, half_h in bars:
            body.append(f'<rect x="{cx - half_w:.1f}" y="{cy - half_h:.1f}" width="{2 * half_w:.1f}" '
                        f'height="{2 * half_h:.1f}" rx="{r:.1f}" fill="{NAVY}"/>')
    # The five tiles of the plus, with the tapped one in the middle.
    for column, row in [(2, 1), (1, 2), (2, 2), (3, 2), (2, 3)]:
        x = cx + (column - 2) * PITCH * scale - 38 * scale
        y = cy + (row - 2) * PITCH * scale - 38 * scale
        body.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{76 * scale:.1f}" height="{76 * scale:.1f}" '
                    f'rx="{9 * scale:.1f}" fill="{RAISED}" stroke="{LINE}" stroke-width="1.5"/>')
    body.append(f'<circle cx="{cx}" cy="{cy}" r="6" fill="{CREAM}"/>')
    # A tag on each ring, where it crosses the right, the lower and the left arm.
    for age, (dx, dy) in zip(RING_AGES, [(1, 0), (0, 1), (-1, 0)]):
        distance = (REACH + ring_radius(age)) * scale
        x, y = cx + dx * distance, cy + dy * distance
        body.append(f'<rect x="{x - 26:.1f}" y="{y - 12:.1f}" width="52" height="24" rx="12" fill="{NAVY}" '
                    f'stroke="{LIME}" stroke-width="2"/>')
        body.append(text(f"{x:.1f}", f"{y + 5:.1f}", f"{age} s", CREAM, 13))
    body.append(text(WIDTH / 2, 618, "Every point of a ring is the same distance from the plus.", DIM, 13))
    body.append(text(WIDTH / 2, 640, "The distance grows with the ring's age, and the ring fades as it grows.",
                     DIM, 13))
    write("13-rings.svg", "The ring of a tap",
          "The five tiles of a plus, with a cream dot on the tapped tile in the middle. Around them are three "
          "lime rings, each shaped like the plus, with rounded outer corners and sharp inner corners. A tag on "
          "each says its age: 0.15 seconds after the tap for the ring that hugs the plus, 0.4 seconds for the "
          "next, and 0.8 seconds for the widest, which is about twice as far out. Each ring is fainter than "
          "the one inside it.",
          660, body)


def params():
    left, top, cell, row_height = 84, 54, 34, 28
    fields = [("top", 16), ("bottom", 16), ("glow_a", 16), ("glow_b", 16), ("life", 4), ("scale_factor", 4),
              ("cell_pitch", 4), (None, 4)]
    fields += [(f"reactions[{i}]", 16) for i in range(8)]
    body = [text(left - 14, top - 16, "offset", DIM, 12, "end")]
    for column in range(0, 16, 4):
        body.append(text(left + column * cell + 2 * cell, top - 16, f"+{column}", DIM, 12))
    offset = 0
    for name, size in fields:
        row, column = divmod(offset, 16)
        x, y = left + column * cell, top + row * row_height
        width = size * cell
        if column == 0:
            body.append(text(left - 14, y + 19, offset, DIM, 12, "end"))
        if name is None:
            body.append(f'<rect x="{x + 2}" y="{y + 2}" width="{width - 4}" height="{row_height - 4}" rx="6" '
                        f'fill="none" stroke="{LIME}" stroke-width="2" stroke-dasharray="5 4"/>')
            body.append(text(x + width / 2, y + 19, "padding", LIME, 12))
        else:
            body.append(f'<rect x="{x + 2}" y="{y + 2}" width="{width - 4}" height="{row_height - 4}" rx="6" '
                        f'fill="{RAISED}" stroke="{LINE}" stroke-width="1"/>')
            label = name if size == 16 or name == "life" else name.replace("_", " ")
            body.append(text(x + width / 2, y + 19, label, CREAM, 12 if size == 4 else 13))
        offset += size
    end_y = top + 13 * row_height
    body.append(text(left - 14, end_y + 19, offset, DIM, 12, "end"))
    body.append(text(left + 8 * cell, end_y + 19, "the end: 208 bytes in all", DIM, 12))
    body.append(text(WIDTH / 2, end_y + 52, "Each row is 16 bytes. A vec4 fills a row, and an f32 a quarter of one.",
                     DIM, 13))
    body.append(text(WIDTH / 2, end_y + 74, "The array must start at a multiple of 16, so 4 bytes are left empty.",
                     DIM, 13))
    write("13-params.svg", "The bytes of Params",
          "The 208 bytes of Params, as rows of 16 bytes with each row's offset at the left: 0, 16, 32 and so on "
          "to 192. The four colours, top, bottom, glow_a and glow_b, fill the first four rows. The fifth row, at "
          "offset 64, holds life, scale factor and cell pitch, 4 bytes each, and then 4 bytes of padding, drawn "
          "dashed in lime. The last eight rows, from offset 80, are reactions[0] to reactions[7], one row each. "
          "The struct ends at byte 208.",
          end_y + 96, body)


rings()
params()
