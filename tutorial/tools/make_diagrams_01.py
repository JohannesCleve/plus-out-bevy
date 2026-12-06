"""Writes the two diagrams of tutorial chapter 1. Usage: make_diagrams_01.py OUT_DIR"""
import sys

OUT = sys.argv[1]
NAVY, RAISED, LINE = "#0B1530", "#16244A", "#3D4F7F"
CREAM, CORAL, DEEP, LIME, DIM, INK = "#F7ECD6", "#FF8D75", "#D2381F", "#C6FF2E", "#9AA8CC", "#FFF8EA"
FONT = "Fredoka, ui-rounded, system-ui, sans-serif"
CELL, GAP, PAD = 36, 6, 10
BOARD = PAD * 2 + CELL * 5 + GAP * 4


def tile(x, y, value):
    face = {0: NAVY, 1: CREAM, 2: CORAL, 3: DEEP}[value]
    ink = INK if value == 3 else NAVY
    out = f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="7" fill="{face}"/>'
    if value:
        out += (f'<text x="{x + CELL / 2}" y="{y + CELL / 2 + 6}" text-anchor="middle" '
                f'font-family="{FONT}" font-weight="600" font-size="17" fill="{ink}">{value}</text>')
    return out


def board(left, top, cells, plus=()):
    parts = [f'<rect x="{left}" y="{top}" width="{BOARD}" height="{BOARD}" rx="14" fill="{RAISED}"/>']
    for index, value in enumerate(cells):
        x = left + PAD + (index % 5) * (CELL + GAP)
        y = top + PAD + (index // 5) * (CELL + GAP)
        parts.append(tile(x, y, value))
        if index in plus:
            parts.append(f'<rect x="{x - 2}" y="{y - 2}" width="{CELL + 4}" height="{CELL + 4}" rx="9" '
                         f'fill="none" stroke="{LIME}" stroke-width="2.5"/>')
    return "".join(parts)


def svg(width, height, title, desc, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" '
            f'height="{height}" role="img">\n<title>{title}</title>\n<desc>{desc}</desc>\n'
            f'<rect width="{width}" height="{height}" rx="18" fill="{NAVY}"/>\n{body}\n</svg>\n')


def caption(x, y, text, color=DIM, size=14, anchor="middle"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{FONT}" font-weight="600" '
            f'font-size="{size}" fill="{color}">{text}</text>')


before = [0, 0, 0, 0, 0,
          0, 0, 2, 0, 0,
          0, 1, 3, 1, 0,
          0, 0, 2, 0, 0,
          0, 0, 0, 0, 0]
plus = (7, 11, 12, 13, 17)
after = [(v + 1) % 4 if i in plus else v for i, v in enumerate(before)]
width, top = 24 + BOARD + 120 + BOARD + 24, 44
right = 24 + BOARD + 120
arrow_y = top + BOARD / 2
body = "".join([
    caption(24 + BOARD / 2, 30, "BEFORE"),
    caption(right + BOARD / 2, 30, "AFTER"),
    board(24, top, before, plus),
    board(right, top, after, plus),
    f'<path d="M{24 + BOARD + 22} {arrow_y} H{right - 22}" stroke="{LIME}" stroke-width="3" stroke-linecap="round"/>',
    f'<path d="M{right - 32} {arrow_y - 9} L{right - 21} {arrow_y} L{right - 32} {arrow_y + 9}" fill="none" '
    f'stroke="{LIME}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>',
    caption(24 + BOARD + 60, arrow_y - 16, "tap the", LIME, 13),
    caption(24 + BOARD + 60, arrow_y + 30, "centre", LIME, 13),
    caption(width / 2, top + BOARD + 34, "Every cell in the plus goes up by 1. The 3 in the middle wraps to 0.", CREAM, 14),
])
open(f"{OUT}/01-one-tap.svg", "w").write(svg(
    width, top + BOARD + 54, "One tap on a Plus Out board",
    "Two 5 by 5 boards. Before the tap the centre holds 3, the cells above and below it hold 2, "
    "and the cells left and right of it hold 1. Tapping the centre adds 1 to those five cells. "
    "After the tap the centre is 0, the cells above and below are 3, and the cells left and right are 2.",
    body))

numbered = []
left, top = 70, 64
for index in range(25):
    row, column = divmod(index, 5)
    x = left + PAD + column * (CELL + GAP)
    y = top + PAD + row * (CELL + GAP)
    lit = index == 13
    numbered.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="7" '
                    f'fill="{LIME if lit else NAVY}"/>')
    numbered.append(f'<text x="{x + CELL / 2}" y="{y + CELL / 2 + 5}" text-anchor="middle" font-family="{FONT}" '
                    f'font-weight="600" font-size="14" fill="{NAVY if lit else DIM}">{index}</text>')
labels = [caption(left + PAD + c * (CELL + GAP) + CELL / 2, top - 10, str(c), CREAM, 13) for c in range(5)]
labels += [caption(left - 14, top + PAD + r * (CELL + GAP) + CELL / 2 + 5, str(r), CREAM, 13) for r in range(5)]
width = left + BOARD + 230
body = "".join([
    caption(left + BOARD / 2, 26, "COLUMN", DIM, 12),
    f'<text x="22" y="{top + BOARD / 2}" text-anchor="middle" font-family="{FONT}" font-weight="600" '
    f'font-size="12" fill="{DIM}" transform="rotate(-90 22 {top + BOARD / 2})">ROW</text>',
    f'<rect x="{left}" y="{top}" width="{BOARD}" height="{BOARD}" rx="14" fill="{RAISED}"/>',
    *numbered, *labels,
    caption(left + BOARD + 28, top + 70, "Cell 13 sits in", CREAM, 15, "start"),
    caption(left + BOARD + 28, top + 92, "row 2, column 3.", CREAM, 15, "start"),
    caption(left + BOARD + 28, top + 130, "2 × 5 + 3 = 13", LIME, 17, "start"),
    caption(left + BOARD + 28, top + 168, "index = row × SIZE + column", DIM, 13, "start"),
])
open(f"{OUT}/01-cell-index.svg", "w").write(svg(
    width, top + BOARD + 24, "How cells are numbered",
    "A 5 by 5 board with its cells numbered 0 to 24, left to right and top to bottom. "
    "Cell 13 is highlighted. It sits in row 2, column 3, and 2 times 5 plus 3 is 13.",
    body))
print("wrote 01-one-tap.svg and 01-cell-index.svg")
