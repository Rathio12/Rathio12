#!/usr/bin/env python3
"""Draws ascii/now.svg from now.txt and ascii/latest.svg from GitHub.

Standard library only. Needs GITHUB_TOKEN or GH_TOKEN, like generate_images.py.
"""
import re
import textwrap
from html import escape
from pathlib import Path

from generate_images import LOGIN, gql
from snow import snow

ROOT = Path(__file__).resolve().parent.parent
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace"
W, X = 840, 32
ROWS = 5
CYAN, BLUE, VIOLET, TEXT, MUTED = "#67e8f9", "#7c9cfb", "#a78bfa", "#e0e7ff", "#8a9cc8"
# Commits that say little to a visitor.
BORING = re.compile(r"(chore|docs|test|ci|build|style|refactor)\b.*?:|merge |bump |add files via upload|(create|update|add) \S+\.md$", re.I)
KIND = re.compile(r"(feat|fix|perf)(?:\([^)]*\))?!?:\s*", re.I)


def text(x, y, s, fill, extra=""):
    return f'<text x="{x}" y="{y}" fill="{fill}"{extra}>{escape(s)}</text>'


def shorten(s, n):
    s = "".join(c for c in s if c.isprintable())
    return s if len(s) <= n else s[:n - 3].rstrip() + "..."


def save(name, label, command, h, body):
    (ROOT / "ascii" / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" role="img" '
        f'aria-label="{escape(label)}" font-family="{FONT}" font-size="14">'
        f'<rect x=".5" y=".5" width="{W-1}" height="{h-1}" rx="8" fill="#1a1b27" stroke="#1e3a8a"/>'
        f'{snow(W, h, name, .7)}{text(X, 40, "neeon@luwan:~$", BLUE)}{text(X + 126, 40, command, TEXT)}{body}</svg>\n',
        encoding="utf-8")


def now():
    body, label, y = "", [], 74
    for line in (ROOT / "now.txt").read_text(encoding="utf-8").splitlines():
        key, _, value = (p.strip() for p in line.partition(":"))
        if not key or not value or key.startswith("#"):
            continue
        label.append(f"{key}: {value}")
        body += text(X, y, ">", VIOLET) + text(X + 20, y, shorten(key, 12), CYAN, ' font-weight="700"')
        for part in textwrap.wrap(value, 76):
            body += text(X + 126, y, part, TEXT)
            y += 22
        y += 6
    save("now", "Now. " + ". ".join(label), "cat now.txt", y, body)


QUERY = """query($login:String!){ user(login:$login){ repositories(first:15, privacy:PUBLIC, isFork:false,
  ownerAffiliations:OWNER, orderBy:{field:PUSHED_AT,direction:DESC}){ nodes{ name
    releases(first:5, orderBy:{field:CREATED_AT,direction:DESC}){ nodes{ tagName publishedAt isDraft isPrerelease } }
    defaultBranchRef{ target{ ... on Commit{ history(first:40){ nodes{
      committedDate message parents{totalCount} author{user{login}} } } } } } } } } }"""


def pick(repos):
    """Newest first: per repo one release at most, and two commits made after it."""
    items = []
    for repo in repos:
        name = repo["name"]
        if name == LOGIN:  # this profile
            continue
        release = next((r for r in repo["releases"]["nodes"] if not r["isDraft"] and not r["isPrerelease"]), None)
        released = release["publishedAt"][:10] if release else ""
        if release:
            items.append((release["publishedAt"], name, "release", release["tagName"]))
        found = 0
        branch = repo["defaultBranchRef"]
        for c in branch["target"]["history"]["nodes"] if branch else []:
            title = (c["message"].splitlines() or [""])[0].strip()
            user = c["author"]["user"]
            if (not user or user["login"] != LOGIN or c["parents"]["totalCount"] > 1 or not title
                    or BORING.match(title) or c["committedDate"][:10] <= released):
                continue
            kind = KIND.match(title)
            items.append((c["committedDate"], name, kind[1].lower() if kind else "commit",
                          title[kind.end():] if kind else title))
            found += 1
            if found == 2:
                break
    return sorted(items, reverse=True)[:ROWS]


def latest(items):
    colours = {"release": VIOLET, "feat": CYAN, "fix": BLUE}
    body, y = "", 74
    for date, repo, kind, title in items:
        body += (text(X, y, date[:10], MUTED) + text(X + 104, y, kind, colours.get(kind, MUTED), ' font-weight="700"')
                 + text(X + 176, y, shorten(repo, 19), CYAN) + text(X + 344, y, shorten(title, 53), TEXT))
        y += 26
    label = "Latest activity. " + ". ".join(f"{d[:10]} {r} {k} {t}" for d, r, k, t in items)
    save("latest", label, "git log --latest", y, body)


def main():
    now()
    data = gql(QUERY, {"login": LOGIN})
    if data.get("errors"):
        raise SystemExit(data["errors"])
    items = pick(data["data"]["user"]["repositories"]["nodes"])
    if items:
        latest(items)


if __name__ == "__main__":
    main()
