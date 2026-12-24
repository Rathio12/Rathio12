"""Draws the ASCII art SVGs in ascii/. Usage: make_ascii.py <avatar image>
Needs: pip install pyfiglet pillow"""
import sys
from html import escape
from pathlib import Path

import pyfiglet
from PIL import Image, ImageOps

from snow import snow

OUT = Path(__file__).resolve().parent.parent / "ascii"
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace"
GRAD = ('<linearGradient id="g" gradientUnits="userSpaceOnUse" x1="{a}" y1="0" x2="{b}" y2="0">'
        '<stop offset="0" stop-color="#67e8f9"/><stop offset=".5" stop-color="#7c9cfb"/>'
        '<stop offset="1" stop-color="#a78bfa"/></linearGradient>')


def grid(lines, x0, y0, cw, lh):
    """Place every character on a fixed grid so any monospace font lines up."""
    out = []
    for r, line in enumerate(lines):
        cells = [(c, i) for i, c in enumerate(line) if c != " "]
        if cells:
            xs = " ".join(f"{x0 + i * cw:.1f}".rstrip("0").rstrip(".") for _, i in cells)
            out.append(f'<text y="{y0 + r * lh:.1f}" x="{xs}">{escape("".join(c for c, _ in cells))}</text>')
    return "".join(out)


def figlet(text, font, gap=1):
    # Letters are drawn one by one so figlet cannot squash them together.
    glyphs = [pyfiglet.figlet_format(c, font=font).splitlines() for c in text]
    rows = max(map(len, glyphs))
    lines = [""] * rows
    for g in glyphs:
        used = [l for l in g if l.strip()]
        left = min(len(l) - len(l.lstrip()) for l in used)
        g = [l.rstrip()[left:] for l in g] + [""] * (rows - len(g))
        gw = max(map(len, g))
        lines = [a + b.ljust(gw + gap) for a, b in zip(lines, g)]
    lines = [l.rstrip() for l in lines]
    lines = [l for l in lines if l]
    pad = min(len(l) - len(l.lstrip()) for l in lines)
    return [l[pad:] for l in lines]


def save(name, w, h, label, body, span=None):
    a, b = span or (0, w)  # where the gradient starts and ends
    (OUT / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{escape(label)}" font-family="{FONT}">'
        f'<defs>{GRAD.format(a=a, b=b)}</defs><rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="8" '
        f'fill="#1a1b27" stroke="#1e3a8a"/>{snow(w, h, name)}{body}</svg>\n', encoding="utf-8")


def banner():
    w, fs, lh, cw = 840, 19, 20, 11.4
    art = figlet("neeon", "colossal", 2)
    x = (w - max(map(len, art)) * cw) / 2
    h = 70 + len(art) * lh + 50
    body = f'<g fill="url(#g)" font-size="{fs}" font-weight="700">{grid(art, x, 62, cw, lh)}</g>'
    body += (f'<text x="{w/2}" y="{h-32}" text-anchor="middle" font-size="17" fill="#c4b5fd">'
             'Software Developer @ LuwanIO</text>')
    save("banner", w, h, "neeon, Software Developer at LuwanIO", body, (x, w - x))


def section(title):
    w, fs, lh, cw = 840, 8, 7.6, 4.8
    art = figlet(title, "banner3", 2)
    aw = max(map(len, art)) * cw
    x, h = (w - aw) / 2, round(30 + len(art) * lh)
    mid = h / 2 + 3
    n = int((x - 50) / cw)
    body = f'<g fill="url(#g)" fill-opacity=".45" font-size="{fs}">{grid(["=" * (n - 1) + ">"], 24, mid, cw, lh)}'
    body += grid(["<" + "=" * (n - 1)], w - 24 - n * cw, mid, cw, lh) + "</g>"
    body += f'<g fill="url(#g)" font-size="{fs}" font-weight="700">{grid(art, x, 22, cw, lh)}</g>'
    save(title.lower(), w, h, title.capitalize(), body, (x, w - x))


def about(avatar):
    cols, rows, cw, lh = 92, 52, 3.7, 6.5
    img = Image.open(avatar).convert("RGB").resize((cols, rows), Image.LANCZOS)
    sat = img.convert("HSV").getchannel("S").tobytes()
    px = ImageOps.autocontrast(ImageOps.grayscale(img), cutoff=1).tobytes()
    # Brightness picks both the character and the shade of purple.
    ramp = " .:-=+*#%@"
    tones = ["#1e3a8a", "#2563eb", "#8b8ffb", "#8fb8fc", "#f0f9ff"]
    layers = [[[" "] * cols for _ in range(rows)] for _ in tones]
    for i, v in enumerate(px):
        r, c = divmod(i, cols)
        if sat[i] > 80:  # the brown background; the character is almost grey
            continue
        layers[min(v * len(tones) // 256, len(tones) - 1)][r][c] = ramp[max(1, v * (len(ramp) - 1) // 255)]
    w, h = 840, 392
    body = '<g font-size="6.4" font-weight="700">'
    for tone, layer in zip(tones, layers):
        body += f'<g fill="{tone}">{grid(["".join(l) for l in layer], 26, 34, cw, lh)}</g>'
    body += "</g>"
    x, y = 392, 62
    body += f'<g font-size="15"><text x="{x}" y="{y}" fill="#a78bfa" font-weight="700">neeon@luwan</text>'
    body += f'<text x="{x}" y="{y+22}" fill="#1d4ed8">-----------</text>'
    rows_ = [("Role", "Software Developer"), ("Company", "LuwanIO"), ("Location", "Germany"),
             ("Focus", "performance"), ("Languages", "JS, TS, Python, Rust, Go, C, C#"),
             ("Discord", "neon.real"), ("Status", "shipping")]
    for i, (k, v) in enumerate(rows_):
        yy = y + 50 + i * 27
        body += (f'<text x="{x}" y="{yy}" fill="#67e8f9" font-weight="700">{k}</text>'
                 f'<text x="{x+108}" y="{yy}" fill="#e0e7ff">{escape(v)}</text>')
    for i, c in enumerate(["#67e8f9", "#5ccbf9", "#60a5fa", "#7c9cfb", "#8b8ffb", "#a78bfa", "#c4b5fd"]):
        body += f'<rect x="{x+i*28}" y="{y+238}" width="28" height="16" fill="{c}"/>'
    yy = y + 294
    body += (f'<text x="{x}" y="{yy}" fill="#7c9cfb">neeon@luwan:~$</text>'
             f'<rect x="{x+140}" y="{yy-13}" width="9" height="16" fill="#e0e7ff">'
             '<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;.5;.5;1" dur="1.2s" repeatCount="indefinite"/>'
             '</rect></g>')
    save("neofetch", w, h, "neeon at luwan. Software Developer at LuwanIO in Germany. Focus: performance. "
         "Languages: JS, TS, Python, Rust, Go, C, C#. Discord: neon.real", body)


def footer():
    w, h = 840, 150

    def drift(y, wave):
        return (f"M0 {y} C {w*.2:.0f} {y-wave}, {w*.3:.0f} {y+wave}, {w*.5:.0f} {y} "
                f"S {w*.8:.0f} {y-wave}, {w} {y+wave//3} V{h} H0 Z")
    stops = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in ((0, "#67e8f9"), (.5, "#7c9cfb"), (1, "#a78bfa")))
    (OUT / "footer.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
        f'aria-label="Snowfall" font-family="{FONT}"><defs><linearGradient id="g">{stops}</linearGradient></defs>'
        f'{snow(w, h, "footer", 1.3)}<g fill="url(#g)"><path d="{drift(92, 26)}" opacity=".25"/>'
        f'<path d="{drift(108, -20)}" opacity=".45"/><path d="{drift(126, 14)}" opacity=".9"/></g></svg>\n',
        encoding="utf-8")


OUT.mkdir(exist_ok=True)
footer()
banner()
about(sys.argv[1])
for t in "ABOUT STACK PROJECTS BRANDS PLAY STATS ACTIVITY TROPHIES CONTRIBUTIONS CONNECT".split():
    section(t)
