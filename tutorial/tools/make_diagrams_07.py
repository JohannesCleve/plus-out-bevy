"""Writes the diagram of tutorial chapter 7. Usage: make_diagrams_07.py OUT_DIR"""
import sys

OUT = sys.argv[1]
NAVY, RAISED, LINE = "#0B1530", "#16244A", "#3D4F7F"
CREAM, LIME, DIM = "#F7ECD6", "#C6FF2E", "#9AA8CC"
FONT = "Fredoka, ui-rounded, system-ui, sans-serif"
WIDTH = 684
BOX_W, BOX_H, GAP = 196, 78, 28
LEFTS = [20 + n * (BOX_W + GAP) for n in range(3)]
TOPS = [24, 24 + BOX_H + 44]


def text(x, y, body, color=DIM, size=14, anchor="middle"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{FONT}" font-weight="600" '
            f'font-size="{size}" fill="{color}">{body}</text>')


def box(left, top, name, notes, yours):
    """A step: its name, and one or two lines under it. Lime marks the reader's own code."""
    stroke = f' stroke="{LIME}" stroke-width="2.5"' if yours else ""
    centre = left + BOX_W / 2
    parts = [f'<rect x="{left}" y="{top}" width="{BOX_W}" height="{BOX_H}" rx="14" fill="{RAISED}"{stroke}/>',
             text(centre, top + 30, name, LIME if yours else CREAM, 16)]
    for n, note in enumerate(notes):
        parts.append(text(centre, top + 51 + 16 * n, note, DIM, 13))
    return "".join(parts)


def head(x, y, dx, dy):
    """An arrowhead with its tip at (x, y), pointing along (dx, dy)."""
    if dx:
        return f"M{x - 7 * dx} {y - 5.5} L{x} {y} L{x - 7 * dx} {y + 5.5}"
    return f"M{x - 5.5} {y - 7 * dy} L{x} {y} L{x + 5.5} {y - 7 * dy}"


def path(points, direction):
    """A line through `points`, with an arrowhead at the last one."""
    d = "M" + " L".join(f"{x} {y}" for x, y in points)
    x, y = points[-1]
    return (f'<path d="{d}" fill="none" stroke="{LINE}" stroke-width="2.5" stroke-linecap="round" '
            f'stroke-linejoin="round"/><path d="{head(x, y, *direction)}" fill="none" stroke="{LINE}" '
            f'stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>')


STEPS = [
    ("Bevy's picking", ["finds the tile", "under the pointer"], False),
    ("PointerClick", ["tile, board, page,", "then the window"], False),
    ("click_tile", ["input.rs", "checks for a tile"], True),
    ("Action::Tap(9)", ["a request", "to tap cell 9"], True),
    ("apply", ["game.rs", "changes the session"], True),
    ("paint_tiles", ["board.rs", "runs when Game changes"], False),
]
body = []
for n, (name, notes, yours) in enumerate(STEPS):
    body.append(box(LEFTS[n % 3], TOPS[n // 3], name, notes, yours))
for row in range(2):
    middle = TOPS[row] + BOX_H / 2
    for n in range(2):
        body.append(path([(LEFTS[n] + BOX_W + 4, middle), (LEFTS[n + 1] - 4, middle)], (1, 0)))
# From the end of the first row down to the start of the second.
turn = TOPS[0] + BOX_H + 22
body.append(path([(LEFTS[2] + BOX_W / 2, TOPS[0] + BOX_H + 4), (LEFTS[2] + BOX_W / 2, turn),
                  (LEFTS[0] + BOX_W / 2, turn), (LEFTS[0] + BOX_W / 2, TOPS[1] - 4)], (0, 1)))
caption_y = TOPS[1] + BOX_H + 32
body.append(text(WIDTH / 2, caption_y, "One click on tile 9 becomes a tap. Lime marks the code you write in this chapter.",
                 DIM, 13))
height = caption_y + 20

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" '
       f'height="{height}" role="img">\n<title>How a click becomes a tap</title>\n'
       f'<desc>Six steps in two rows. Bevy\'s picking finds the tile under the pointer. A PointerClick goes to '
       f'the tile, then to the board, the page and the window. The observer click_tile in input.rs checks that '
       f'it is a tile, and triggers the request Action::Tap(9). The observer apply in game.rs changes the '
       f'session. paint_tiles in board.rs runs when Game changes, and paints the tiles. click_tile, '
       f'Action::Tap and apply are the code this chapter adds.</desc>\n'
       f'<rect width="{WIDTH}" height="{height}" rx="18" fill="{NAVY}"/>\n{"".join(body)}\n</svg>\n')
open(f"{OUT}/07-click-to-tap.svg", "w").write(svg)
print("wrote 07-click-to-tap.svg", WIDTH, height)
