"""Falling ASCII snow for the SVG panels. Standard library only."""
import random

# flake, font size, speed in px per second, opacity, area per flake in px
LAYERS = ((".", 14, 9, .45, 5200), ("*", 11, 15, .40, 8500), ("*", 17, 24, .55, 17000))


def snow(w, h, seed, strength=1.0):
    """Snow for a w x h panel. Each layer is drawn twice, one panel height
    apart, and slides down by that height, so the loop has no visible jump."""
    rnd = random.Random(seed)
    css, body = f"@keyframes fall{{to{{transform:translateY({h}px)}}}}" \
                "@keyframes sway{from{transform:translateX(-7px)}to{transform:translateX(7px)}}", ""
    for i, (char, size, speed, opacity, area) in enumerate(LAYERS):
        flakes = "".join(
            f'<text x="{rnd.uniform(8, w - 8):.0f}" y="{rnd.uniform(0, h):.0f}">{char}</text>'
            for _ in range(max(3, round(w * h / area))))
        css += (f".f{i}{{animation:fall {h / speed:.1f}s linear infinite}}"
                f".s{i}{{animation:sway {5 + 2 * i}s ease-in-out infinite alternate}}")
        body += (f'<g class="s{i}"><g class="f{i}" font-size="{size}" opacity="{opacity * strength:.2f}">'
                 f'<g id="n{i}">{flakes}</g><use href="#n{i}" y="{-h}"/></g></g>')
    css += "@media(prefers-reduced-motion:reduce){g{animation:none!important}}"
    return (f'<style>{css}</style><clipPath id="c"><rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="8"/>'
            f'</clipPath><g clip-path="url(#c)" fill="#dbeafe">{body}</g>')
