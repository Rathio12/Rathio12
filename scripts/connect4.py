"""Connect Four for the profile README. Visitors are O, the bot is X.

A move is an issue titled "connect4: drop N". The workflow runs this script,
which plays every open move, redraws the board, pushes, then closes the issues.
Only the standard library is used. `connect4.py --render` just redraws.
"""
import json
import re
import subprocess
import sys
from html import escape
from pathlib import Path

from snow import snow

ROOT = Path(__file__).resolve().parent.parent
REPO = "Rathio12/Rathio12"
COLS, ROWS = 7, 6
YOU, BOT, EMPTY = "O", "X", "."
MOVE = re.compile(r"connect4: drop ([1-7])")
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace"
LINES = [[(r + i * dr, c + i * dc) for i in range(4)]
         for r in range(ROWS) for c in range(COLS)
         for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1))
         if 0 <= r + 3 * dr < ROWS and 0 <= c + 3 * dc < COLS]


# --- rules ---------------------------------------------------------------
def new_board():
    return [[EMPTY] * COLS for _ in range(ROWS)]


def legal(board):
    return [c for c in range(COLS) if board[0][c] == EMPTY]


def drop(board, col, who):
    for r in reversed(range(ROWS)):
        if board[r][col] == EMPTY:
            board[r][col] = who
            return r
    raise ValueError("column is full")


def winning_line(board):
    for line in LINES:
        first = board[line[0][0]][line[0][1]]
        if first != EMPTY and all(board[r][c] == first for r, c in line):
            return line
    return None


# --- bot -----------------------------------------------------------------
def score(board):
    total = 0
    for line in LINES:
        cells = [board[r][c] for r, c in line]
        x, o = cells.count(BOT), cells.count(YOU)
        if x and not o:
            total += (0, 1, 5, 25)[x]
        elif o and not x:
            total -= (0, 1, 5, 25)[o]
    return total


def search(board, depth, alpha, beta, who):
    if winning_line(board):  # the player who just moved has won
        return (-10000 - depth if who == BOT else 10000 + depth), None
    moves = sorted(legal(board), key=lambda c: abs(c - COLS // 2))
    if not moves:
        return 0, None
    if depth == 0:
        return score(board), None
    best = None
    for c in moves:
        r = drop(board, c, who)
        value, _ = search(board, depth - 1, alpha, beta, YOU if who == BOT else BOT)
        board[r][c] = EMPTY
        if who == BOT and value > alpha:
            alpha, best = value, c
        elif who == YOU and value < beta:
            beta, best = value, c
        if alpha >= beta:
            break
    return (alpha if who == BOT else beta), best


def bot_move(board, depth=4):
    _, col = search(board, depth, -10**6, 10**6, BOT)
    return legal(board)[0] if col is None else col


# --- one turn ------------------------------------------------------------
def fresh_state():
    return {"game": 1, "turn": 0, "board": new_board(), "result": None,
            "wins": {"you": 0, "bot": 0, "draw": 0}, "recent": [], "last_issue": 0}


def finish(state, result):
    state["result"] = result
    state["wins"][result] += 1


def play(state, col, player):
    """Play the visitor's move and the bot's answer. Returns the reply text."""
    if state["result"]:
        state.update(game=state["game"] + 1, turn=0, board=new_board(), result=None)
    board = state["board"]
    if col not in legal(board):
        return f"Column {col + 1} is full, so nothing changed. Pick another one."
    drop(board, col, YOU)
    state["turn"] += 1
    text, entry = f"You dropped in column {col + 1}.", f"{player}: {col + 1}"
    if winning_line(board):
        finish(state, "you")
        text += " Four in a row, you win!"
    elif not legal(board):
        finish(state, "draw")
        text += " The board is full. Draw."
    else:
        reply = bot_move(board)
        drop(board, reply, BOT)
        text += f" The bot answered in column {reply + 1}."
        entry += f", bot: {reply + 1}"
        if winning_line(board):
            finish(state, "bot")
            text += " That's four in a row for the bot."
        elif not legal(board):
            finish(state, "draw")
            text += " The board is full. Draw."
    state["recent"] = ([entry] + state["recent"])[:4]
    return text


# --- drawing -------------------------------------------------------------
def draw(state):
    cw, lh, x0, y0 = 13.2, 24, 40, 60
    board, win = state["board"], set(map(tuple, winning_line(state["board"]) or []))

    def row(text, y, fill):
        cells = [(ch, i) for i, ch in enumerate(text) if ch != " "]
        xs = " ".join(f"{x0 + i * cw:.1f}" for _, i in cells)
        return f'<text x="{xs}" y="{y}" fill="{fill}">{escape("".join(c for c, _ in cells))}</text>'

    out = [row("  " + "   ".join("1234567"), y0 - 22, "#7c9cfb")]
    for r in range(ROWS):
        y = y0 + r * 2 * lh
        out.append(row("+" + "---+" * COLS, y, "#34509e"))
        out.append(row("|" + "   |" * COLS, y + lh, "#34509e"))
        for c in range(COLS):
            if board[r][c] != EMPTY:
                fill = "#ffffff" if (r, c) in win else "#a78bfa" if board[r][c] == YOU else "#67e8f9"
                out.append(row(" " * (2 + 4 * c) + board[r][c], y + lh, fill))
    out.append(row("+" + "---+" * COLS, y0 + ROWS * 2 * lh, "#34509e"))

    headline = {None: "Your move", "you": "Visitors win!", "bot": "The bot wins!", "draw": "Draw!"}[state["result"]]
    wins = state["wins"]
    side = [("#f3e8ff", headline), ("#1d4ed8", "-" * 24),
            ("#a78bfa", "O  you, the visitors"), ("#67e8f9", "X  the bot"), ("", ""),
            ("#7c9cfb", f"Game {state['game']}, turn {state['turn']}"),
            ("#e0e7ff", f"Visitors {wins['you']}  Bot {wins['bot']}  Draws {wins['draw']}"), ("", ""),
            ("#7c9cfb", "Last moves")]
    side += [("#e0e7ff", m) for m in state["recent"] or ["none yet, go first"]]
    text = "".join(f'<text x="470" y="{y0 + i * 25}" font-size="15" fill="{f}">{escape(t)}</text>'
                   for i, (f, t) in enumerate(side) if t)
    w, h = 840, y0 + ROWS * 2 * lh + 30
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
            f'aria-label="Connect Four board" font-family="{FONT}" font-size="22" font-weight="700">'
            f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="8" fill="#1a1b27" stroke="#1e3a8a"/>'
            f'{snow(w, h, "board", .6)}{"".join(out)}{text}</svg>\n')


def button(col, enabled):
    label = f"[ {col + 1} ]"
    tint = ("#67e8f9", "#5ccbf9", "#60a5fa", "#7c9cfb", "#8b8ffb", "#a78bfa", "#8fb8fc")[col]
    fill = tint if enabled else "#475069"
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 36" width="80" height="36">'
            '<rect x=".5" y=".5" width="79" height="35" rx="6" fill="#1a1b27" '
            f'stroke="{fill}"/>'
            f'<text x="40" y="23" text-anchor="middle" font-family="{FONT}" font-size="16" '
            f'font-weight="700" fill="{fill}">{label}</text></svg>\n')


def readme_block(state, board_file):
    out = [f'<img src="./game/{board_file}" width="100%" alt="Connect Four board" />', "", "<br/>", ""]
    # A finished game restarts on the next move, so every column is open again.
    open_cols = range(COLS) if state["result"] else legal(state["board"])
    for c in range(COLS):
        if c in open_cols:
            url = (f"https://github.com/{REPO}/issues/new?title=connect4%3A+drop+{c + 1}"
                   "&body=Just+press+Create.+The+board+updates+in+about+a+minute.")
            out.append(f'<a href="{url}"><img src="./game/col-{c + 1}.svg" alt="Drop in column {c + 1}" /></a>')
        else:
            out.append(f'<img src="./game/col-{c + 1}-full.svg" alt="Column {c + 1} is full" />')
    hint = "Pick a column to start a new game" if state["result"] else "Pick a column"
    out += ["", "<br/>", "", f"<sub>{hint}, then press Create on the issue. The bot answers in about a minute.</sub>"]
    return "\n".join(out)


def render(state):
    folder = ROOT / "game"
    folder.mkdir(exist_ok=True)
    for old in folder.glob("board-*.svg"):
        old.unlink()
    # A new filename per turn gets around GitHub's image cache.
    name = f"board-{state['game']}-{state['turn']}.svg"
    (folder / name).write_text(draw(state), encoding="utf-8", newline="\n")
    for c in range(COLS):
        (folder / f"col-{c + 1}.svg").write_text(button(c, True), encoding="utf-8", newline="\n")
        (folder / f"col-{c + 1}-full.svg").write_text(button(c, False), encoding="utf-8", newline="\n")
    (folder / "state.json").write_text(json.dumps(state) + "\n", encoding="utf-8", newline="\n")
    path = ROOT / "README.md"
    text = path.read_text(encoding="utf-8")
    start, end = "<!-- connect4:start -->", "<!-- connect4:end -->"
    head, rest = text.split(start, 1)
    tail = rest.split(end, 1)[1]
    path.write_text(f"{head}{start}\n{readme_block(state, name)}\n{end}{tail}", encoding="utf-8", newline="\n")


def load():
    path = ROOT / "game" / "state.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else fresh_state()


# --- GitHub --------------------------------------------------------------
def run(*cmd, check=True):
    return subprocess.run(cmd, cwd=ROOT, check=check, capture_output=True, text=True, encoding="utf-8")


def push():
    run("git", "add", "-A", "game", "README.md")
    run("git", "commit", "-m", "connect4: play move")
    for attempt in range(3):
        if run("git", "push", check=False).returncode == 0:
            return
        run("git", "pull", "--rebase")
    raise RuntimeError("could not push the move")


def main():
    state = load()
    if "--render" in sys.argv:
        return render(state)
    # Take every open move, not just the one that started this run: GitHub drops
    # queued runs when several people play at once.
    issues = json.loads(run("gh", "issue", "list", "--state", "open", "--limit", "50",
                            "--json", "number,title,author").stdout)
    replies = []
    for issue in sorted(issues, key=lambda i: i["number"]):
        number, title = issue["number"], issue["title"].strip()
        if not title.startswith("connect4:"):
            continue
        move = MOVE.fullmatch(title)
        if not move:
            text = "That isn't a move I know. Use the column buttons on the profile."
        elif number <= state["last_issue"]:  # played before, but closing it failed
            text = "This move is already on the board."
        else:
            text = play(state, int(move[1]) - 1, issue["author"]["login"])
            state["last_issue"] = number
        replies.append((number, text))
    if not replies:
        return
    before = (ROOT / "game" / "state.json").read_text(encoding="utf-8")
    render(state)
    if (ROOT / "game" / "state.json").read_text(encoding="utf-8") != before:
        push()
    for number, text in replies:
        run("gh", "issue", "close", str(number), "--comment",
            f"{text}\n\n[Back to the board](https://github.com/{REPO.split('/')[0]})")


if __name__ == "__main__":
    main()
