"""Writes the diagram of tutorial chapter 3. Usage: make_diagrams_03.py OUT_DIR"""
import sys

OUT = sys.argv[1]
NAVY, RAISED = "#0B1530", "#16244A"
CREAM, LIME, DIM = "#F7ECD6", "#C6FF2E", "#9AA8CC"
FONT = "Fredoka, ui-rounded, system-ui, sans-serif"
CELL, GAP, PAD = 30, 5, 8
BOARD = PAD * 2 + CELL * 5 + GAP * 4


def text(x, y, body, color=DIM, size=14, anchor="middle"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{FONT}" font-weight="600" '
            f'font-size="{size}" fill="{color}">{body}</text>')


def cell_xy(left, top, row, column):
    return left + PAD + column * (CELL + GAP), top + PAD + row * (CELL + GAP)


def board(left, top, look):
    """look(row, column) gives (face, outline, label, label_color) for a cell."""
    parts = [f'<rect x="{left}" y="{top}" width="{BOARD}" height="{BOARD}" rx="12" fill="{RAISED}"/>']
    for row in range(5):
        for column in range(5):
            x, y = cell_xy(left, top, row, column)
            face, outline, label, ink = look(row, column)
            parts.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="6" fill="{face}"/>')
            if outline:
                parts.append(f'<rect x="{x + 1.25}" y="{y + 1.25}" width="{CELL - 2.5}" height="{CELL - 2.5}" '
                             f'rx="5" fill="none" stroke="{LIME}" stroke-width="2.5"/>')
            if label:
                parts.append(text(x + CELL / 2, y + CELL / 2 + 5, label, ink, 14))
    return "".join(parts)


def arrow(left, top, row, column):
    """A short arrow from the gap under (row, column) into the cell below."""
    x, y = cell_xy(left, top, row, column)
    cx, y0, y1 = x + CELL / 2, y + CELL - 4, y + CELL + GAP + 9
    return (f'<line x1="{cx}" y1="{y0}" x2="{cx}" y2="{y1 - 4}" stroke="{LIME}" stroke-width="2.5" '
            f'stroke-linecap="round"/><path d="M{cx - 4.5} {y1 - 6} L{cx} {y1} L{cx + 4.5} {y1 - 6}" '
            f'fill="none" stroke="{LIME}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>')


def choose(row, column):
    if row == 0:
        return NAVY, True, "?", CREAM
    return NAVY, False, "", DIM


def fill(row, column):
    if row == 0:
        return LIME, False, "", NAVY
    if row == 1:
        return NAVY, True, "", CREAM
    return NAVY, False, "", DIM


def check(row, column):
    if row < 4:
        return LIME, False, "", NAVY
    return NAVY, True, "0", CREAM


margin, between, top = 20, 28, 44
width = margin * 2 + BOARD * 3 + between * 2
panels = [
    ("1 · CHOOSE", choose, "Choose the top row", "1024 ways to tap it"),
    ("2 · FILL IN", fill, "Fill in the rows below", "a tap fixes the cell above"),
    ("3 · CHECK", check, "Check the last row", "all 0 means it clears"),
]
body = []
for n, (label, look, line1, line2) in enumerate(panels):
    left = margin + n * (BOARD + between)
    centre = left + BOARD / 2
    body.append(text(centre, 30, label))
    body.append(board(left, top, look))
    if look is fill:
        for column in range(5):
            body.append(arrow(left, top, 0, column))
    body.append(text(centre, top + BOARD + 30, line1, CREAM, 15))
    body.append(text(centre, top + BOARD + 52, line2, LIME, 14))
body.append(text(width / 2, top + BOARD + 90,
                 "The solver tries all 1024 top rows and keeps the one that clears with the fewest taps.", DIM, 13))
height = top + BOARD + 110

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" '
       f'height="{height}" role="img">\n<title>How the solver finds the fewest taps</title>\n'
       f'<desc>Three 5 by 5 boards. First, the solver chooses how often to tap each cell of the top row, '
       f'which can be done in 1024 ways. Second, it fills in the rows below one at a time: each cell of the '
       f'row above can only still be changed by the tap directly below it, so that tap is forced. Third, it '
       f'checks that the last row ends up all 0. The solver tries all 1024 top rows and keeps the one that '
       f'clears the board with the fewest taps.</desc>\n'
       f'<rect width="{width}" height="{height}" rx="18" fill="{NAVY}"/>\n{"".join(body)}\n</svg>\n')
open(f"{OUT}/03-row-by-row.svg", "w").write(svg)
print("wrote 03-row-by-row.svg", width, height)
