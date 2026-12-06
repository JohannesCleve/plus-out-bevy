"""Writes the diagram of tutorial chapter 6. Usage: make_diagrams_06.py OUT_DIR"""
import sys

OUT = sys.argv[1]
NAVY, RAISED, LINE = "#0B1530", "#16244A", "#3D4F7F"
CREAM, LIME, DIM = "#F7ECD6", "#C6FF2E", "#9AA8CC"
FONT = "Fredoka, ui-rounded, system-ui, sans-serif"
WIDTH = 684
CHIP_H = 26
ROW_H = 56
CHIPS_LEFT = 184


def text(x, y, body, color=DIM, size=14, anchor="middle"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{FONT}" font-weight="600" '
            f'font-size="{size}" fill="{color}">{body}</text>')


def chips(left, y, labels, ours=()):
    """A row of rounded labels starting at `left`. Returns the parts and the right edge."""
    parts, x = [], left
    for label in labels:
        width = 16 + 7.6 * len(label)
        mine = label in ours
        stroke = f' stroke="{LIME}" stroke-width="2"' if mine else ""
        parts.append(f'<rect x="{x}" y="{y}" width="{width}" height="{CHIP_H}" rx="9" fill="{NAVY}"{stroke}/>')
        parts.append(text(x + width / 2, y + 18, label, LIME if mine else CREAM, 13))
        x += width + 8
    return parts, x - 8


LEVELS = [
    ("the page", ["Page", "Node"]),
    ("the board", ["Node", "BackgroundColor", "ChildOf(page)"]),
    ("25 tiles", ["Tile", "Node", "BackgroundColor", "BoxShadow", "ChildOf(board)"]),
    ("its digit", ["Digit", "Text", "TextFont", "TextColor", "ChildOf(tile)"]),
]
OURS = ["Page", "Tile", "Digit"]

top = 24
panel_h = ROW_H * len(LEVELS) + 16
body = [f'<rect x="20" y="{top}" width="{WIDTH - 40}" height="{panel_h}" rx="14" fill="{RAISED}"/>']
for depth, (label, components) in enumerate(LEVELS):
    y = top + 16 + depth * ROW_H
    x = 40 + depth * 22
    if depth > 0:
        # An elbow from the parent's label down to this one.
        px, py = x - 22 + 6, y - ROW_H + CHIP_H / 2 + 9
        cy = y + CHIP_H / 2
        body.append(f'<path d="M{px} {py} L{px} {cy} L{x - 6} {cy}" fill="none" stroke="{LINE}" '
                    f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')
    body.append(text(x, y + 18, label, CREAM, 15, "start"))
    row, right = chips(CHIPS_LEFT, y, components, OURS)
    assert right <= WIDTH - 36, (label, right)
    body += row

caption_y = top + panel_h + 30
body.append(text(WIDTH / 2, caption_y,
                 "Each row is an entity with its components. Lime marks the components the game defines.", DIM, 13))
height = caption_y + 20

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" '
       f'height="{height}" role="img">\n<title>The entities that draw the board</title>\n'
       f'<desc>A tree of four entities. The page has the components Page and Node. Its child, the board, has '
       f'Node, BackgroundColor and ChildOf pointing at the page. The board has 25 children, the tiles, each with '
       f'Tile, Node, BackgroundColor, BoxShadow and ChildOf pointing at the board. Each tile has one child, its '
       f'digit, with Digit, Text, TextFont, TextColor and ChildOf pointing at the tile. Page, Tile and Digit are '
       f'the components the game defines.</desc>\n'
       f'<rect width="{WIDTH}" height="{height}" rx="18" fill="{NAVY}"/>\n{"".join(body)}\n</svg>\n')
open(f"{OUT}/06-entity-tree.svg", "w").write(svg)
print("wrote 06-entity-tree.svg", WIDTH, height)
