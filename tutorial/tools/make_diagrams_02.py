"""Writes the diagram of tutorial chapter 2. Usage: make_diagrams_02.py OUT_DIR"""
import sys

OUT = sys.argv[1]
NAVY, RAISED = "#0B1530", "#16244A"
CREAM, LIME, DIM = "#F7ECD6", "#C6FF2E", "#9AA8CC"
FONT = "Fredoka, ui-rounded, system-ui, sans-serif"
CELL, GAP, PAD = 32, 5, 8
BOARD = PAD * 2 + CELL * 5 + GAP * 4


def group(index):
    row, column = divmod(index, 5)
    out = []
    if row > 0:
        out.append(index - 5)
    if column > 0:
        out.append(index - 1)
    out.append(index)
    if column < 4:
        out.append(index + 1)
    if row < 4:
        out.append(index + 5)
    return out


def caption(x, y, text, color=DIM, size=14, anchor="middle"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{FONT}" font-weight="600" '
            f'font-size="{size}" fill="{color}">{text}</text>')


def numbered_board(left, top, tapped):
    touched = group(tapped)
    parts = [f'<rect x="{left}" y="{top}" width="{BOARD}" height="{BOARD}" rx="14" fill="{RAISED}"/>']
    for index in range(25):
        row, column = divmod(index, 5)
        x = left + PAD + column * (CELL + GAP)
        y = top + PAD + row * (CELL + GAP)
        if index == tapped:
            face, ink = LIME, NAVY
        else:
            face, ink = NAVY, CREAM if index in touched else DIM
        parts.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="7" fill="{face}"/>')
        if index in touched and index != tapped:
            parts.append(f'<rect x="{x + 1.25}" y="{y + 1.25}" width="{CELL - 2.5}" height="{CELL - 2.5}" '
                         f'rx="6" fill="none" stroke="{LIME}" stroke-width="2.5"/>')
        parts.append(f'<text x="{x + CELL / 2}" y="{y + CELL / 2 + 5}" text-anchor="middle" '
                     f'font-family="{FONT}" font-weight="600" font-size="14" fill="{ink}">{index}</text>')
    return "".join(parts)


shapes = [("CORNER", 0), ("EDGE", 14), ("MIDDLE", 12)]
margin, between, top = 20, 28, 44
width = margin * 2 + BOARD * 3 + between * 2
body = []
for n, (name, tapped) in enumerate(shapes):
    left = margin + n * (BOARD + between)
    centre = left + BOARD / 2
    count = len(group(tapped))
    body.append(caption(centre, 30, f"{name} · {count} CELLS"))
    body.append(numbered_board(left, top, tapped))
    body.append(caption(centre, top + BOARD + 30, f"Board::group({tapped})", CREAM, 15))
    listed = ", ".join(str(i) for i in group(tapped))
    body.append(caption(centre, top + BOARD + 54, f"[{listed}]", LIME, 15))
body.append(caption(width / 2, top + BOARD + 92,
                    "The tapped cell is filled. The neighbours it changes are outlined.", DIM, 13))
height = top + BOARD + 112

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" '
       f'height="{height}" role="img">\n<title>The three shapes of a tap</title>\n'
       f'<desc>Three 5 by 5 boards with their cells numbered 0 to 24. A tap on corner cell 0 changes '
       f'cells 0, 1 and 5. A tap on edge cell 14 changes cells 9, 13, 14 and 19. A tap on middle cell 12 '
       f'changes cells 7, 11, 12, 13 and 17. Each list is in index order.</desc>\n'
       f'<rect width="{width}" height="{height}" rx="18" fill="{NAVY}"/>\n{"".join(body)}\n</svg>\n')
open(f"{OUT}/02-tap-shapes.svg", "w").write(svg)
print("wrote 02-tap-shapes.svg")
