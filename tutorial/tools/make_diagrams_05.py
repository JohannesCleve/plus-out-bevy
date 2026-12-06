"""Writes the diagram of tutorial chapter 5. Usage: make_diagrams_05.py OUT_DIR"""
import sys

OUT = sys.argv[1]
NAVY, RAISED = "#0B1530", "#16244A"
CREAM, LIME, DIM = "#F7ECD6", "#C6FF2E", "#9AA8CC"
FONT = "Fredoka, ui-rounded, system-ui, sans-serif"
WIDTH = 684
CHIP_H = 26


def text(x, y, body, color=DIM, size=14, anchor="middle"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{FONT}" font-weight="600" '
            f'font-size="{size}" fill="{color}">{body}</text>')


def panel(left, top, width, height):
    return f'<rect x="{left}" y="{top}" width="{width}" height="{height}" rx="14" fill="{RAISED}"/>'


def chips(left, y, labels, yours=()):
    """A row of rounded labels starting at `left`. Returns the parts and the right edge."""
    parts, x = [], left
    for label in labels:
        width = 16 + 7.6 * len(label)
        mine = label in yours
        stroke = f' stroke="{LIME}" stroke-width="2"' if mine else ""
        parts.append(f'<rect x="{x}" y="{y}" width="{width}" height="{CHIP_H}" rx="9" fill="{NAVY}"{stroke}/>')
        parts.append(text(x + width / 2, y + 18, label, LIME if mine else CREAM, 13))
        x += width + 8
    return parts, x - 8


body = []
# The world.
world_left, world_top, world_w = 20, 42, 404
body.append(text(world_left + world_w / 2, 28, "THE WORLD"))
body.append(panel(world_left, world_top, world_w, 228))
body.append(text(world_left + 18, world_top + 28, "Entities", CREAM, 15, "start"))
body.append(text(world_left + 18, world_top + 56, "the window", DIM, 13, "start"))
row, _ = chips(world_left + 110, world_top + 40, ["Window", "PrimaryWindow", "…"])
body += row
body.append(text(world_left + 18, world_top + 92, "the camera", DIM, 13, "start"))
row, camera_right = chips(world_left + 110, world_top + 76, ["Camera2d", "Camera", "Transform", "…"], ["Camera2d"])
body += row
body.append(text(world_left + 18, world_top + 146, "Resources", CREAM, 15, "start"))
row, _ = chips(world_left + 18, world_top + 160, ["ClearColor", "Time", "ButtonInput"], ["ClearColor"])
body += row
body.append(text(world_left + 18, world_top + 212, "one of each kind", DIM, 13, "start"))

# The schedules.
sched_left = world_left + world_w + 20
sched_w = WIDTH - 20 - sched_left
body.append(text(sched_left + sched_w / 2, 28, "THE SCHEDULES"))
body.append(panel(sched_left, world_top, sched_w, 228))
body.append(text(sched_left + 18, world_top + 28, "Startup", CREAM, 15, "start"))
body.append(text(sched_left + 18, world_top + 46, "runs once", DIM, 13, "start"))
spawn_y = world_top + 76
row, _ = chips(sched_left + 18, spawn_y, ["spawn_camera"], ["spawn_camera"])
body += row
body.append(text(sched_left + 18, spawn_y + CHIP_H + 20, "spawns the camera", LIME, 13, "start"))
body.append(text(sched_left + 18, world_top + 154, "Update", CREAM, 15, "start"))
body.append(text(sched_left + 18, world_top + 172, "runs every frame", DIM, 13, "start"))
row, _ = chips(sched_left + 18, world_top + 184, ["Bevy's own systems"])
body += row

# spawn_camera spawns the camera entity.
y = spawn_y + CHIP_H / 2
x0, x1 = sched_left + 12, camera_right + 10
body.append(f'<line x1="{x0}" y1="{y}" x2="{x1 + 3}" y2="{y}" stroke="{LIME}" stroke-width="2.5" '
            f'stroke-linecap="round"/>')
body.append(f'<path d="M{x1 + 7} {y - 5.5} L{x1} {y} L{x1 + 7} {y + 5.5}" fill="none" stroke="{LIME}" '
            f'stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>')

body.append(text(WIDTH / 2, world_top + 228 + 34,
                 "Lime marks what this chapter adds. Systems are functions that Bevy runs on a schedule.", DIM, 13))
height = world_top + 228 + 54

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" '
       f'height="{height}" role="img">\n<title>The world and the schedules of a Bevy app</title>\n'
       f'<desc>Two panels. The world holds entities and resources. One entity is the window, with the '
       f'components Window and PrimaryWindow. Another is the camera, with Camera2d, Camera, Transform and more. '
       f'Resources such as ClearColor, Time and ButtonInput exist once each. The schedules panel shows Startup, '
       f'which runs once and holds the system spawn_camera, and Update, which runs every frame and holds '
       f'Bevy\'s own systems. An arrow shows that spawn_camera spawns the camera entity. Camera2d, ClearColor '
       f'and spawn_camera are what this chapter adds.</desc>\n'
       f'<rect width="{WIDTH}" height="{height}" rx="18" fill="{NAVY}"/>\n{"".join(body)}\n</svg>\n')
open(f"{OUT}/05-world-and-schedules.svg", "w").write(svg)
print("wrote 05-world-and-schedules.svg", WIDTH, height)
