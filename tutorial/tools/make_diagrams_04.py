"""Writes the diagram of tutorial chapter 4. Usage: make_diagrams_04.py OUT_DIR"""
import sys

OUT = sys.argv[1]
NAVY, RAISED = "#0B1530", "#16244A"
CREAM, LIME, DIM = "#F7ECD6", "#C6FF2E", "#9AA8CC"
FONT = "Fredoka, ui-rounded, system-ui, sans-serif"
WIDTH, BOX_W, BOX_H, TOP = 684, 150, 64, 30
LEFTS = [20, (WIDTH - BOX_W) / 2, WIDTH - 20 - BOX_W]
MIDDLE = TOP + BOX_H / 2


def text(x, y, body, color=DIM, size=14, anchor="middle"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{FONT}" font-weight="600" '
            f'font-size="{size}" fill="{color}">{body}</text>')


def box(left, name, note, ink, outline):
    stroke = f' stroke="{LIME}" stroke-width="2.5"' if outline else ""
    centre = left + BOX_W / 2
    return (f'<rect x="{left}" y="{TOP}" width="{BOX_W}" height="{BOX_H}" rx="14" fill="{RAISED}"{stroke}/>'
            + text(centre, TOP + 28, name, ink, 17) + text(centre, TOP + 49, note, DIM, 13))


def arrow(x0, x1, y, label, label_y):
    """A horizontal arrow from x0 to x1 with its head at x1."""
    step = 7 if x1 > x0 else -7
    return (f'<line x1="{x0}" y1="{y}" x2="{x1 - step / 2}" y2="{y}" stroke="{LIME}" stroke-width="2.5" '
            f'stroke-linecap="round"/><path d="M{x1 - step} {y - 5.5} L{x1} {y} L{x1 - step} {y + 5.5}" '
            f'fill="none" stroke="{LIME}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'
            + text((x0 + x1) / 2, label_y, label, CREAM, 14))


failed, playing, won = LEFTS
gap = 10
body = [
    box(failed, "Failed", "out of taps", CREAM, False),
    box(playing, "Playing", "tap, undo, hint", CREAM, True),
    box(won, "Won", "1 to 3 stars", LIME, False),
    arrow(playing - gap, failed + BOX_W + gap, MIDDLE - 12, "last tap", MIDDLE - 20),
    arrow(failed + BOX_W + gap, playing - gap, MIDDLE + 12, "undo", MIDDLE + 32),
    arrow(playing + BOX_W + gap, won - gap, MIDDLE, "board clear", MIDDLE - 9),
    text(WIDTH / 2, TOP + BOX_H + 48, "Restart takes any attempt back to Playing, with every tap.", DIM, 13),
]
height = TOP + BOX_H + 72

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" '
       f'height="{height}" role="img">\n<title>The three statuses of a session</title>\n'
       f'<desc>Three boxes in a row: Failed, Playing and Won. Every attempt starts in Playing, where the player '
       f'can tap, undo and ask for a hint. When the board is clear, Playing becomes Won, which earns 1 to 3 '
       f'stars. When the last tap leaves the board unclear, Playing becomes Failed. Undo takes Failed back to '
       f'Playing. Restart takes any attempt back to Playing, with every tap.</desc>\n'
       f'<rect width="{WIDTH}" height="{height}" rx="18" fill="{NAVY}"/>\n{"".join(body)}\n</svg>\n')
open(f"{OUT}/04-status.svg", "w").write(svg)
print("wrote 04-status.svg", WIDTH, height)
