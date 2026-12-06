"""Writes the diagrams of tutorial chapter 12. Usage: make_diagrams_12.py OUT_DIR"""
import math
import struct
import sys

OUT = sys.argv[1]
NAVY, RAISED, LINE = "#0B1530", "#16244A", "#3D4F7F"
CREAM, LIME, DIM = "#F7ECD6", "#C6FF2E", "#9AA8CC"
FONT = "Fredoka, ui-rounded, system-ui, sans-serif"
WIDTH = 684

# The numbers of sound.rs.
SAMPLE_RATE, ATTACK, DECAY = 44_100, 0.003, 0.4
TAP = (392.0, 0.07)
CHORD = [(523.25, 0.0, 0.18), (587.33, 0.012, 0.21), (659.25, 0.024, 0.24)]
WIN = [(523.25, 0.0, 0.22), (659.25, 0.08, 0.22), (783.99, 0.16, 0.22), (1046.5, 0.24, 0.45)]


def text(x, y, body, color=DIM, size=13, anchor="middle"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{FONT}" font-weight="600" '
            f'font-size="{size}" fill="{color}">{body}</text>')


def write(name, title, desc, height, body):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" '
           f'height="{height}" role="img">\n<title>{title}</title>\n<desc>{desc}</desc>\n'
           f'<rect width="{WIDTH}" height="{height}" rx="18" fill="{NAVY}"/>\n{"".join(body)}\n</svg>\n')
    open(f"{OUT}/{name}", "w").write(svg)
    print("wrote", name, WIDTH, height)


def envelope(t, duration):
    return min(t / ATTACK, 1.0) * math.exp(-t / (duration * DECAY))


def wave(t, frequency):
    return (math.sin(2 * math.pi * frequency * t) + 0.3 * math.sin(4 * math.pi * frequency * t)
            + 0.1 * math.sin(6 * math.pi * frequency * t))


def note_chart():
    frequency, duration = TAP
    left, right, top, bottom = 76, 652, 44, 284
    middle = (top + bottom) / 2
    half = (bottom - top) / 2 - 10
    # The loudest the wave gets, so the drawn wave fits inside its envelope.
    loudest = max(abs(wave(i / 10_000 / frequency, frequency)) for i in range(10_000))

    def x_of(t):
        return left + t / duration * (right - left)

    body = [f'<rect x="{left}" y="{top}" width="{right - left}" height="{bottom - top}" rx="10" fill="{RAISED}"/>',
            f'<path d="M{left} {middle} L{right} {middle}" stroke="{LINE}" stroke-width="1"/>']
    for ms in range(0, 71, 10):
        body.append(text(f"{x_of(ms / 1000):.1f}", bottom + 22, ms, DIM, 12))
    samples = 3000
    points = []
    for i in range(samples + 1):
        t = duration * i / samples
        points.append(f"{x_of(t):.1f},{middle - half * envelope(t, duration) * wave(t, frequency) / loudest:.1f}")
    body.append(f'<polyline points="{" ".join(points)}" fill="none" stroke="{CREAM}" stroke-width="1.2" '
                f'stroke-linejoin="round"/>')
    for sign in (1, -1):
        edge = " ".join(f"{x_of(duration * i / 400):.1f},"
                        f"{middle - sign * half * envelope(duration * i / 400, duration):.1f}" for i in range(401))
        body.append(f'<polyline points="{edge}" fill="none" stroke="{LIME}" stroke-width="2.5" '
                    f'stroke-dasharray="7 5" stroke-linecap="round"/>')
    fade = duration * DECAY
    fade_x, fade_y = x_of(fade), middle - half * envelope(fade, duration)
    loud_y = middle - half * envelope(ATTACK, duration)
    body.append(f'<circle cx="{x_of(ATTACK):.1f}" cy="{loud_y:.1f}" r="5" fill="{LIME}"/>')
    body.append(text(f"{x_of(ATTACK) + 12:.1f}", f"{loud_y - 8:.1f}", "loudest after 3 ms", CREAM, 13, "start"))
    body.append(f'<circle cx="{fade_x:.1f}" cy="{fade_y:.1f}" r="5" fill="{LIME}"/>')
    body.append(text(f"{fade_x + 12:.1f}", f"{fade_y - 8:.1f}", "37% after 28 ms", CREAM, 13, "start"))
    body.append(text((left + right) / 2, bottom + 44, "milliseconds", DIM, 12))
    body.append(text(WIDTH / 2, bottom + 72, "The wave repeats 392 times a second. The envelope sets how loud it is.",
                     DIM, 13))
    write("12-note.svg", "The tap's one note",
          "A chart of the tap's note over its 70 milliseconds. A thin cream wave swings up and down 27 times, "
          "between two dashed lime lines, the envelope, that mirror each other above and below the middle. The "
          "envelope climbs from nothing to its loudest in the first 3 milliseconds, then curves down, and is at 37% "
          "after 28 milliseconds and nearly flat at the end. The wave fills the envelope all the way.",
          bottom + 92, body)


def cue_chart():
    left, right, seconds = 160, 584, 0.7
    rows, row_height, bar = 18, 18, 12

    def x_of(t):
        return left + t / seconds * (right - left)

    body = []
    top = 30
    panels = [("Tap", "one note", [(TAP[0], 0.0, TAP[1])]), ("Zero(3)", "a chord", CHORD), ("Win", "a run", WIN)]
    for name, kind, notes in panels:
        height = len(notes) * row_height + 20
        body.append(f'<rect x="24" y="{top}" width="{WIDTH - 48}" height="{height}" rx="10" fill="{RAISED}"/>')
        body.append(text(44, top + height / 2 - 2, name, CREAM, 15, "start"))
        body.append(text(44, top + height / 2 + 16, kind, DIM, 12, "start"))
        # Higher notes sit higher.
        for row, (frequency, start, duration) in enumerate(sorted(notes, key=lambda note: -note[0])):
            y = top + 10 + row * row_height + (row_height - bar) / 2
            x, end = x_of(start), x_of(start + duration)
            body.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{end - x:.1f}" height="{bar}" rx="6" fill="{LIME}"/>')
            body.append(text(f"{end + 8:.1f}", f"{y + bar - 1.5:.1f}", f"{frequency:g} Hz", DIM, 11, "start"))
        top += height + 12
    axis = top + 6
    body.append(f'<path d="M{left} {axis} L{right} {axis}" stroke="{LINE}" stroke-width="1"/>')
    for i in range(8):
        t = i / 10
        body.append(f'<path d="M{x_of(t):.1f} {axis} L{x_of(t):.1f} {axis + 6}" stroke="{LINE}" stroke-width="1"/>')
        body.append(text(f"{x_of(t):.1f}", axis + 22, f"{t:.1f}", DIM, 12))
    body.append(text((left + right) / 2, axis + 44, "seconds", DIM, 12))
    body.append(text(WIDTH / 2, axis + 72, "A chord starts its notes almost together. A run plays them one after "
                     "another, and the last one rings.", DIM, 13))
    write("12-cues.svg", "Three cues, note by note",
          "Three panels share one time axis, from 0 to 0.7 seconds, and each lime bar is one note, from its start "
          "to its end, with higher notes higher. Tap is one short note of 392 hertz, 0.07 seconds long. Zero(3), "
          "a chord, is three notes of 523.25, 587.33 and 659.25 hertz that start a hundredth of a second apart, "
          "each a little longer than the last, the longest ending at 0.264 seconds. Win, a run, is four notes "
          "that climb from 523.25 to 1046.5 hertz, 0.08 seconds apart. The first three last 0.22 seconds each, "
          "and the last rings until 0.69 seconds.",
          axis + 92, body)


def header_chart():
    count = 3088  # the tap's samples
    data_size = count * 2
    fields = [
        ("RIFF", b"RIFF", "the file is a RIFF file"),
        ("size", struct.pack("<I", 36 + data_size), f"{36 + data_size:,} bytes follow"),
        ("WAVE", b"WAVE", "of sound"),
        ("fmt ", b"fmt ", "the format comes next"),
        ("format size", struct.pack("<I", 16), "16 bytes of format"),
        ("pcm", struct.pack("<H", 1), "1: plain samples"),
        ("channels", struct.pack("<H", 1), "1: mono"),
        ("rate", struct.pack("<I", SAMPLE_RATE), f"{SAMPLE_RATE:,} samples a second"),
        ("byte rate", struct.pack("<I", SAMPLE_RATE * 2), f"{SAMPLE_RATE * 2:,} bytes a second"),
        ("block size", struct.pack("<H", 2), "2 bytes a sample"),
        ("bits", struct.pack("<H", 16), "16 bits a sample"),
        ("data", b"data", "the samples come next"),
        ("data size", struct.pack("<I", data_size), f"{data_size:,} bytes of samples"),
    ]
    left, row_height = 24, 25
    offset_x, bytes_x, name_x, meaning_x = 64, 96, 300, 430
    body = [text(offset_x, 34, "offset", DIM, 12, "end"), text(bytes_x, 34, "bytes", DIM, 12, "start"),
            text(name_x, 34, "field", DIM, 12, "start"), text(meaning_x, 34, "for the tap", DIM, 12, "start")]
    y, offset = 44, 0
    for name, raw, meaning in fields:
        is_text = raw.isalpha() or raw == b"fmt "
        colour = LIME if is_text else CREAM
        body.append(f'<rect x="{left}" y="{y}" width="{WIDTH - 2 * left}" height="{row_height - 4}" rx="7" '
                    f'fill="{RAISED}"/>')
        middle = y + (row_height - 4) / 2 + 4.5
        body.append(text(offset_x, middle, offset, DIM, 12, "end"))
        for i, byte in enumerate(raw):
            body.append(text(bytes_x + 18 + i * 40, middle, byte, colour, 13))
        label = f'"{name}"' if is_text else name
        body.append(text(name_x, middle, label, colour, 13, "start"))
        body.append(text(meaning_x, middle, meaning, DIM, 12, "start"))
        y += row_height
        offset += len(raw)
    body.append(f'<rect x="{left}" y="{y}" width="{WIDTH - 2 * left}" height="{row_height - 4}" rx="7" '
                f'fill="none" stroke="{LINE}" stroke-dasharray="6 5"/>')
    middle = y + (row_height - 4) / 2 + 4.5
    body.append(text(offset_x, middle, offset, DIM, 12, "end"))
    body.append(text(bytes_x + 18, middle, "...", CREAM, 13))
    body.append(text(name_x, middle, "samples", CREAM, 13, "start"))
    body.append(text(meaning_x, middle, f"{count:,} samples, 2 bytes each", DIM, 12, "start"))
    y += row_height
    body.append(text(WIDTH / 2, y + 30, "Lime bytes are letters. Every number is stored lowest byte first.", DIM, 13))
    assert offset == 44
    write("12-wav.svg", "The 44 bytes at the start of a WAV file",
          "A table of the 13 fields of a WAV file's header for the tap's sound, one row each, with the offset where "
          "it starts, its bytes as numbers from 0 to 255, its name and what it says. Four fields are letters, in "
          "lime: RIFF, bytes 82 73 70 70, at offset 0; WAVE at 8; fmt with a space at 12; and data at 36. The "
          "rest are numbers, stored lowest byte first. The size at offset 4 is 6,212, bytes 68 24 0 0. The rate "
          "at 24 is 44,100, bytes 68 172 0 0. The data size at 40 is 6,176, bytes 32 24 0 0. Smaller fields say "
          "16 bytes of format, 1 for plain samples, 1 channel, 88,200 bytes a second, 2 bytes a sample and 16 "
          "bits a sample. A dashed row at offset 44 holds the samples: 3,088 of them, 2 bytes each.",
          y + 52, body)


note_chart()
cue_chart()
header_chart()
