"""Writes the diagrams of tutorial chapter 15. Usage: make_diagrams_15.py OUT_DIR"""
import sys

OUT = sys.argv[1]
NAVY, RAISED, LINE = "#0B1530", "#16244A", "#3D4F7F"
CREAM, LIME, DIM = "#F7ECD6", "#C6FF2E", "#9AA8CC"
FONT = "Fredoka, ui-rounded, system-ui, sans-serif"
WIDTH = 684
BOX_W, BOX_H, GAP = 196, 78, 28
LEFTS = [20 + n * (BOX_W + GAP) for n in range(3)]


def text(x, y, body, color=DIM, size=14, anchor="middle"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{FONT}" font-weight="600" '
            f'font-size="{size}" fill="{color}">{body}</text>')


def box(left, top, name, notes, yours):
    """A step or a file: its name, and one or two lines under it. Lime marks
    what the reader makes in this chapter."""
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


def write(name, title, desc, height, body):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" '
           f'height="{height}" role="img">\n<title>{title}</title>\n<desc>{desc}</desc>\n'
           f'<rect width="{WIDTH}" height="{height}" rx="18" fill="{NAVY}"/>\n{"".join(body)}\n</svg>\n')
    open(f"{OUT}/{name}", "w").write(svg)
    print("wrote", name, WIDTH, height)


def road():
    """The six steps from the game's code to a browser tab, in two rows."""
    tops = [24, 24 + BOX_H + 44]
    steps = [
        ("cargo build", ["for the target", "wasm32-unknown-unknown"], False),
        ("plus_out.wasm", ["the whole game", "as WebAssembly"], False),
        ("wasm-bindgen", ["writes plus_out.js,", "which starts the game"], False),
        ("wasm-opt", ["makes the file smaller,", "for a build to publish"], False),
        ("game/web/dist", ["your page, the assets", "and the two files"], True),
        ("a browser tab", ["fetches the folder", "from a web server"], False),
    ]
    body = []
    for n, (name, notes, yours) in enumerate(steps):
        body.append(box(LEFTS[n % 3], tops[n // 3], name, notes, yours))
    for row in range(2):
        middle = tops[row] + BOX_H / 2
        for n in range(2):
            body.append(path([(LEFTS[n] + BOX_W + 4, middle), (LEFTS[n + 1] - 4, middle)], (1, 0)))
    # From the end of the first row down to the start of the second.
    turn = tops[0] + BOX_H + 22
    body.append(path([(LEFTS[2] + BOX_W / 2, tops[0] + BOX_H + 4), (LEFTS[2] + BOX_W / 2, turn),
                      (LEFTS[0] + BOX_W / 2, turn), (LEFTS[0] + BOX_W / 2, tops[1] - 4)], (0, 1)))
    caption_y = tops[1] + BOX_H + 32
    body.append(text(WIDTH / 2, caption_y, "game/build-web.sh runs the first five steps. Lime marks the folder "
                     "you put on a web host.", DIM, 13))
    write("15-road.svg", "From the game's code to a browser tab",
          "Six steps in two rows. cargo build builds the game for the target wasm32-unknown-unknown, which "
          "gives plus_out.wasm, the whole game as WebAssembly. wasm-bindgen writes plus_out.js, which starts "
          "the game. wasm-opt makes the file smaller, for a build to publish. The folder game/web/dist, marked "
          "in lime, holds your page, the assets and the two files. A browser tab fetches the folder from a "
          "web server. The script game/build-web.sh runs the first five steps.",
          caption_y + 20, body)


def half(left, top, name, cfg, notes, yours):
    """One half of storage: its name, the attribute that keeps it, and what it does."""
    stroke = f' stroke="{LIME}" stroke-width="2.5"' if yours else ""
    centre = left + HALF_W / 2
    parts = [f'<rect x="{left}" y="{top}" width="{HALF_W}" height="{HALF_H}" rx="14" fill="{RAISED}"{stroke}/>',
             text(centre, top + 30, name, LIME if yours else CREAM, 16),
             text(centre, top + 52, f"#[cfg({cfg})]", CREAM, 11)]
    for n, note in enumerate(notes):
        parts.append(text(centre, top + 76 + 16 * n, note, DIM, 13))
    return "".join(parts)


HALF_W, HALF_H = 240, 106


def halves():
    """storage.rs and the two halves it picks from, one per target."""
    tops = [24, 24 + BOX_H + 40, 24 + 2 * (BOX_H + 40) + 10]
    middle_left = LEFTS[1]
    body = [box(middle_left, tops[0], "save.rs", ["calls storage::load", "and storage::save"], False),
            box(middle_left, tops[1], "storage.rs", ["keeps the half for", "the target it builds"], True)]
    centre = middle_left + BOX_W / 2
    body.append(path([(centre, tops[0] + BOX_H + 4), (centre, tops[1] - 4)], (0, 1)))
    # The two halves sit under the outer columns, each reached by a line
    # that splits below storage.rs.
    split = tops[1] + BOX_H + 22
    for left, name, cfg, notes, yours in [
        (20, "storage/native.rs", 'not(target_arch = "wasm32")', ["a file in the", "preferences folder"], False),
        (WIDTH - 20 - HALF_W, "storage/web.rs", 'target_arch = "wasm32"', ["a key in the page's", "local storage"], True),
    ]:
        body.append(half(left, tops[2], name, cfg, notes, yours))
        x = left + HALF_W / 2
        body.append(path([(centre, tops[1] + BOX_H + 4), (centre, split), (x, split), (x, tops[2] - 4)], (0, 1)))
    caption_y = tops[2] + HALF_H + 32
    body.append(text(WIDTH / 2, caption_y, "The desktop build compiles the left half, the browser build the right. "
                     "Lime marks what's new.", DIM, 13))
    write("15-halves.svg", "One storage module, two halves",
          "save.rs at the top calls storage::load and storage::save. Below it, storage.rs, marked in lime, "
          "keeps the half for the target it builds. A line splits below it to two boxes. On the left, "
          "storage/native.rs, under the attribute #[cfg(not(target_arch = \"wasm32\"))], keeps the save in "
          "a file in the preferences folder. On the right, storage/web.rs, marked in lime, under "
          "#[cfg(target_arch = \"wasm32\")], keeps it under a key in the page's local storage. The desktop "
          "build compiles the left half, and the browser build the right.",
          caption_y + 20, body)


road()
halves()
