"""Writes the diagram of tutorial chapter 8. Usage: make_diagrams_08.py OUT_DIR"""
import sys

OUT = sys.argv[1]
NAVY, RAISED, LINE = "#0B1530", "#16244A", "#3D4F7F"
CREAM, LIME, DIM = "#F7ECD6", "#C6FF2E", "#9AA8CC"
FONT = "Fredoka, ui-rounded, system-ui, sans-serif"
WIDTH = 684
LEFT_X = 28
PAGE_X, PAGE_W = 330, 326
GAP = 14


def text(x, y, body, color=DIM, size=14, anchor="start"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{FONT}" font-weight="600" '
            f'font-size="{size}" fill="{color}">{body}</text>')


def arrow(x1, x2, y):
    return (f'<path d="M{x1} {y} L{x2} {y}" fill="none" stroke="{LINE}" stroke-width="2.5" stroke-linecap="round"/>'
            f'<path d="M{x2 - 7} {y - 5.5} L{x2} {y} L{x2 - 7} {y + 5.5}" fill="none" stroke="{LINE}" '
            f'stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>')


def mini_board(left, top, size):
    """Five by five small sockets, like the board."""
    cell, gap = (size - 4 * 4) / 5, 4
    parts = []
    for row in range(5):
        for column in range(5):
            parts.append(f'<rect x="{left + column * (cell + gap):.1f}" y="{top + row * (cell + gap):.1f}" '
                         f'width="{cell:.1f}" height="{cell:.1f}" rx="3" fill="{NAVY}"/>')
    return "".join(parts)


# Each row: the variant, its number, the row it lands in, what sits there, its height, and whether it's new.
ROWS = [
    ("Stats", 0, "the panel", "hud.rs", 64, True),
    ("Board", 1, "the board", "board.rs", 150, False),
    ("Status", 2, "the status line", "hud.rs", 52, True),
]
top = 64
body = [text(LEFT_X, 34, "pub enum Area", CREAM, 15),
        text(PAGE_X, 34, "the page, a grid of one column", CREAM, 15)]
for name, number, what, module, height, new in ROWS:
    middle = top + height / 2
    body.append(text(LEFT_X, middle - 4, f"Area::{name}", LIME, 15))
    body.append(text(LEFT_X, middle + 16, f"is {number}, so row {number + 1}", DIM, 13))
    body.append(arrow(LEFT_X + 196, PAGE_X - 14, middle))
    if what == "the status line":
        body.append(f'<rect x="{PAGE_X}" y="{top}" width="{PAGE_W}" height="{height}" rx="10" fill="none" '
                    f'stroke="{LIME}" stroke-width="2" stroke-dasharray="5 5"/>')
    else:
        stroke = f' stroke="{LIME}" stroke-width="2.5"' if new else ""
        body.append(f'<rect x="{PAGE_X}" y="{top}" width="{PAGE_W}" height="{height}" rx="14" fill="{RAISED}"{stroke}/>')
    if what == "the board":
        body.append(mini_board(PAGE_X + 18, top + 15, height - 30))
        body.append(text(PAGE_X + height + 20, middle - 4, what, CREAM, 15))
        body.append(text(PAGE_X + height + 20, middle + 16, module, DIM, 13))
    else:
        body.append(text(PAGE_X + PAGE_W / 2, middle - 2, what, CREAM, 15, "middle"))
        body.append(text(PAGE_X + PAGE_W / 2, middle + 16, module, DIM, 13, "middle"))
    top += height + GAP
caption_y = top + 22
body.append(text(WIDTH / 2, caption_y, "Variants count from 0 and grid rows from 1, so area() adds 1. Lime marks what "
                 "this chapter adds.", DIM, 13, "middle"))
height = caption_y + 20

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" '
       f'height="{height}" role="img">\n<title>Each area is a row of the page</title>\n'
       f'<desc>On the left, the three variants of the enum Area: Stats is 0, so row 1. Board is 1, so row 2. '
       f'Status is 2, so row 3. An arrow leads from each to a row of the page, a grid of one column. Row 1 holds '
       f'the panel, from hud.rs. Row 2 holds the board, from board.rs. Row 3 holds the status line, also from '
       f'hud.rs. Variants count from 0 and grid rows from 1, so area() adds 1. The variants, the panel and the '
       f'status line are new in this chapter.</desc>\n'
       f'<rect width="{WIDTH}" height="{height}" rx="18" fill="{NAVY}"/>\n{"".join(body)}\n</svg>\n')
open(f"{OUT}/08-page-rows.svg", "w").write(svg)
print("wrote 08-page-rows.svg", WIDTH, height)
