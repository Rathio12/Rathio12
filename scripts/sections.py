#!/usr/bin/env python3
"""Draws ascii/stack-list.svg and one ascii/project-*.svg per project.

Edit STACK or PROJECTS, then run: python scripts/sections.py
"""
from html import escape

from panels import BLUE, CYAN, FONT, MUTED, ROOT, TEXT, VIOLET, W, X, save, text
from snow import snow

STACK = [
    ("languages", "JavaScript · TypeScript · Python · Rust · Go · C · C#"),
    ("frontend", "React · Next.js · Vue.js · Tailwind · HTML5 · CSS3"),
    ("backend", "Node.js · Express · PostgreSQL · MongoDB"),
    ("tools", "Docker · Git · AWS · GitHub Actions · VS Code · Linux"),
]
PROJECTS = [
    ("OpenModmail", "Self-hosted Discord modmail and support platform", "TypeScript", CYAN),
    ("LuwanTerm", "Lightweight Windows SSH terminal", "JavaScript", BLUE),
    ("SE_BlueprintEditor", "Space Engineers blueprint viewer and cost calculator", "C#", VIOLET),
    ("VPP-Admin-Tools", "DayZ VanillaPlusPlus admin tools", "C", CYAN),
]


def stack():
    body, y = "", 76
    for key, value in STACK:
        body += (text(X, y, ">", VIOLET) + text(X + 20, y, key, CYAN, ' font-weight="700"')
                 + text(X + 126, y, value, TEXT, ' font-size="15"'))
        y += 30
    save("stack-list", "Stack. " + ". ".join(f"{k}: {v}" for k, v in STACK), "cat stack.txt", y, body)


def project(name, about, language, colour, h=58):
    y = 34
    body = (text(X, y, ">", VIOLET) + text(X + 20, y, name, colour, ' font-weight="700"')
            + text(X + 194, y, about, TEXT) + text(W - X, y, language, MUTED, ' text-anchor="end"'))
    (ROOT / "ascii" / f"project-{name.lower()}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" role="img" '
        f'aria-label="{escape(f"{name}: {about}. {language}")}" font-family="{FONT}" font-size="14">'
        f'<rect x=".5" y=".5" width="{W-1}" height="{h-1}" rx="8" fill="#1a1b27" stroke="#1e3a8a"/>'
        f'{snow(W, h, name, .5)}{body}</svg>\n', encoding="utf-8")


if __name__ == "__main__":
    stack()
    for item in PROJECTS:
        project(*item)
