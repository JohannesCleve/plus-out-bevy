"""Writes the diagram of tutorial chapter 9. Usage: make_diagrams_09.py OUT_DIR"""
import math
import sys

OUT = sys.argv[1]
NAVY, RAISED, LINE = "#0B1530", "#16244A", "#3D4F7F"
CREAM, LIME, DIM = "#F7ECD6", "#C6FF2E", "#9AA8CC"
FONT = "Fredoka, ui-rounded, system-ui, sans-serif"
WIDTH = 684
BOX_W = 184
LEFT_X, MID_X, RIGHT_X = 20, 250, 480


def text(x, y, body, color=DIM, size=14):
    return (f'<text x="{x}" y="{y}" text-anchor="middle" font-family="{FONT}" font-weight="600" '
            f'font-size="{size}" fill="{color}">{body}</text>')


def box(left, top, height, name, note, yours):
    """A step: its name and one line under it. Lime marks the reader's own code."""
    stroke = f' stroke="{LIME}" stroke-width="2.5"' if yours else ""
    centre = left + BOX_W / 2
    middle = top + height / 2
    return (f'<rect x="{left}" y="{top}" width="{BOX_W}" height="{height}" rx="14" fill="{RAISED}"{stroke}/>'
            + text(centre, middle - 3, name, LIME if yours else CREAM, 16)
            + text(centre, middle + 17, note, DIM, 13))


def arrow(x1, y1, x2, y2):
    """A straight line from (x1, y1) to (x2, y2), with an arrowhead at the end."""
    angle = math.atan2(y2 - y1, x2 - x1)
    wings = []
    for side in (-1, 1):
        wing = angle + math.pi - side * 0.65
        wings.append((x2 + 9 * math.cos(wing), y2 + 9 * math.sin(wing)))
    (ax, ay), (bx, by) = wings
    style = f'fill="none" stroke="{LINE}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"'
    return (f'<path d="M{x1} {y1} L{x2} {y2}" {style}/>'
            f'<path d="M{ax:.1f} {ay:.1f} L{x2} {y2} L{bx:.1f} {by:.1f}" {style}/>')


WAYS_IN = [
    ("click on a tile", "input.rs, Action::Tap", False),
    ("click on a button", "controls.rs, on Activate", True),
    ("U, H, R or N", "keys.rs", True),
]
PAINTERS = [
    ("paint_tiles", "board.rs", False),
    ("the panel and status", "hud.rs", False),
    ("show_hint", "hint.rs", True),
    ("paint_controls", "controls.rs", True),
]
LEFT_H, LEFT_GAP, LEFT_TOP = 72, 16, 48
RIGHT_H, RIGHT_GAP, RIGHT_TOP = 52, 12, 50
MID_H = 88
middle = LEFT_TOP + LEFT_H + LEFT_GAP + LEFT_H / 2
body = [text(LEFT_X + BOX_W / 2, 30, "three ways in", DIM, 13),
        text(MID_X + BOX_W / 2, 30, "one way to change", DIM, 13),
        text(RIGHT_X + BOX_W / 2, 30, "run when Game changes", DIM, 13)]
for n, (name, note, yours) in enumerate(WAYS_IN):
    top = LEFT_TOP + n * (LEFT_H + LEFT_GAP)
    body.append(box(LEFT_X, top, LEFT_H, name, note, yours))
    body.append(arrow(LEFT_X + BOX_W + 5, top + LEFT_H / 2, MID_X - 6, middle))
body.append(box(MID_X, middle - MID_H / 2, MID_H, "apply", "asks allows, then changes", True))
for n, (name, note, yours) in enumerate(PAINTERS):
    top = RIGHT_TOP + n * (RIGHT_H + RIGHT_GAP)
    body.append(box(RIGHT_X, top, RIGHT_H, name, note, yours))
    body.append(arrow(MID_X + BOX_W + 6, middle, RIGHT_X - 6, top + RIGHT_H / 2))
bottom = LEFT_TOP + 3 * LEFT_H + 2 * LEFT_GAP
body.append(text(WIDTH / 2, bottom + 32, "A refused action changes nothing, so nothing is painted again.", DIM, 13))
body.append(text(WIDTH / 2, bottom + 52, "Lime marks the code you write in this chapter.", DIM, 13))
height = bottom + 72

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" '
       f'height="{height}" role="img">\n<title>Three ways in, one way to change the game</title>\n'
       f'<desc>On the left, three ways in. A click on a tile, in input.rs, triggers Action::Tap. A click on a '
       f'button becomes an action in controls.rs when Bevy triggers Activate. The keys U, H, R and N become '
       f'actions in keys.rs. Arrows lead from all three to one box in the middle: apply, which asks allows and '
       f'then changes the game. Arrows lead from apply to four boxes on the right, which run when Game changes: '
       f'paint_tiles in board.rs, the panel and status in hud.rs, show_hint in hint.rs and paint_controls in '
       f'controls.rs. A refused action changes nothing, so nothing is painted again. The button clicks, the keys, '
       f'apply, show_hint and paint_controls are the code this chapter adds.</desc>\n'
       f'<rect width="{WIDTH}" height="{height}" rx="18" fill="{NAVY}"/>\n{"".join(body)}\n</svg>\n')
open(f"{OUT}/09-one-road.svg", "w").write(svg)
print("wrote 09-one-road.svg", WIDTH, height)
