"""Splits the mood sheet into one SVG per mood. Usage: split_moods.py SHEET OUT_DIR"""
import re, sys

sheet, out = open(sys.argv[1]).read(), sys.argv[2]
pattern = re.compile(r'<g transform="translate\([^)]*\) scale\(0\.8\)(?: rotate\(([-\d.]+)\))?">(.*?)</g>\s*<text[^>]*>(\w+)</text>', re.S)
for rotate, body, mood in pattern.findall(sheet):
    turn = f' transform="rotate({rotate})"' if rotate else ""
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-80 -80 160 150" width="96" height="90" role="img">\n'
        f"  <title>Pip, {mood.lower()}</title>\n"
        f"  <g{turn}>{body}</g>\n"
        "</svg>\n"
    )
    open(f"{out}/pip-{mood.lower()}.svg", "w").write(svg)
    print(mood.lower())
