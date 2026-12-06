"""Writes the diagram of tutorial chapter 10. Usage: make_diagrams_10.py OUT_DIR"""
import sys

OUT = sys.argv[1]
NAVY, RAISED, LINE = "#0B1530", "#16244A", "#3D4F7F"
CREAM, LIME, DIM = "#F7ECD6", "#C6FF2E", "#9AA8CC"
FONT = "Fredoka, ui-rounded, system-ui, sans-serif"
WIDTH = 684

# The ramp, as tap_count_for_board in the chapter works it out.
PER_TIER = 15
TIER_START = [3, 4, 6, 7, 8, 9, 10, 11, 12, 13]
TIER_END = [5, 7, 8, 9, 10, 11, 12, 13, 14, 15]
NAMES = ["TIDE", "DEEP", "DUSK", "SLATE", "MOON"]
TIERS = len(NAMES)


def taps(number):
    tier = min((number - 1) // PER_TIER, len(TIER_START) - 1)
    step = (number - 1) % PER_TIER
    start, end = TIER_START[tier], TIER_END[tier]
    if step == PER_TIER - 1:
        return end
    # No board of the ramp lands on a half, so Python's rounding gives what Rust's does.
    return start + round((end - start) * step / (PER_TIER - 2))


def text(x, y, body, color=DIM, size=13, anchor="middle"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{FONT}" font-weight="600" '
            f'font-size="{size}" fill="{color}">{body}</text>')


LEFT, RIGHT, TOP, BOTTOM = 64, 664, 52, 292
LOW, HIGH = 3, 10
BOARDS = TIERS * PER_TIER
step_x = (RIGHT - LEFT) / BOARDS


def x_of(number):
    return LEFT + (number - 0.5) * step_x


def y_of(count):
    return BOTTOM - (count - LOW) / (HIGH - LOW) * (BOTTOM - TOP)


body = []
for tier, name in enumerate(NAMES):
    left = LEFT + tier * PER_TIER * step_x
    fill = RAISED if tier % 2 == 0 else NAVY
    body.append(f'<rect x="{left:.1f}" y="{TOP - 30}" width="{PER_TIER * step_x:.1f}" '
                f'height="{BOTTOM - TOP + 38}" fill="{fill}"/>')
    body.append(text(f"{left + PER_TIER * step_x / 2:.1f}", TOP - 12, name, CREAM, 14))
for count in range(LOW, HIGH + 1):
    y = y_of(count)
    body.append(f'<path d="M{LEFT} {y:.1f} L{RIGHT} {y:.1f}" stroke="{LINE}" stroke-width="1" opacity="0.6"/>')
    body.append(text(LEFT - 12, f"{y + 4.5:.1f}", count, DIM, 12, "end"))
for tier in range(TIERS):
    first = tier * PER_TIER + 1
    body.append(text(f"{x_of(first):.1f}", BOTTOM + 26, first, DIM, 12))
body.append(text(f"{x_of(BOARDS):.1f}", BOTTOM + 26, BOARDS, DIM, 12))
points = " ".join(f"{x_of(n):.1f},{y_of(taps(n)):.1f}" for n in range(1, BOARDS + 1))
body.append(f'<polyline points="{points}" fill="none" stroke="{LIME}" stroke-width="2.5" '
            f'stroke-linejoin="round" stroke-linecap="round"/>')
for n in range(1, BOARDS + 1):
    body.append(f'<circle cx="{x_of(n):.1f}" cy="{y_of(taps(n)):.1f}" r="2.8" fill="{LIME}"/>')
body.append(text(LEFT - 40, f"{(TOP + BOTTOM) / 2:.1f}", "taps", DIM, 12, "middle"))
body.append(text((LEFT + RIGHT) / 2, BOTTOM + 48, "board", DIM, 12))
body.append(text(WIDTH / 2, BOTTOM + 76, "Each tier climbs to its hardest board, and the next tier starts a little lower.",
                 DIM, 13))
height = BOTTOM + 96

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" '
       f'height="{height}" role="img">\n<title>The difficulty ramp of the first five tiers</title>\n'
       f'<desc>A chart of how many taps build each of the first 75 boards, in five bands, one for each '
       f'tier: TIDE, DEEP, DUSK, SLATE and MOON. A lime line climbs through each band and drops at the start '
       f'of the next. TIDE climbs from 3 taps on board 1 to 5 on board 15. DEEP starts at 4 on board 16 and '
       f'climbs to 7. DUSK climbs from 6 to 8, SLATE from 7 to 9 and MOON from 8 to 10 on board 75. Each tier '
       f'climbs to its hardest board, and the next tier starts a little lower.</desc>\n'
       f'<rect width="{WIDTH}" height="{height}" rx="18" fill="{NAVY}"/>\n'
       f'<clipPath id="r"><rect width="{WIDTH}" height="{height}" rx="18"/></clipPath>\n'
       f'<g clip-path="url(#r)">{"".join(body)}</g>\n</svg>\n')
open(f"{OUT}/10-ramp.svg", "w").write(svg)
print("wrote 10-ramp.svg", WIDTH, height)
