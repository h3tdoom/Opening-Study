"""Reads Lichess PGN from stdin and writes book.json: {position: [[move, games], ...]}"""
import json, os, re, sys
from collections import Counter, defaultdict
import chess

MAX_GAMES = int(os.getenv("MAX_GAMES", "500000"))
PLIES, MIN_GAMES = 20, 10

counts, used, tags = Counter(), 0, {}
for line in sys.stdin:
    if line.startswith("["):
        name, _, value = line[1:].partition(' "')
        if name == "Event":
            tags = {}
        tags[name] = value.rstrip().rstrip('"]')
        continue
    if not line.startswith("1."):
        continue
    event = tags.get("Event", "")
    elo = [tags.get("WhiteElo", ""), tags.get("BlackElo", "")]
    if not any(s in event for s in ("Blitz", "Rapid", "Classical")):
        continue
    if not all(e.isdigit() for e in elo) or (int(elo[0]) + int(elo[1])) / 2 < 1600:
        continue
    text = re.sub(r"\{[^}]*\}", " ", line)
    moves = [t.rstrip("?!") for t in text.split()
             if t[0].isalpha() and t[0] in "abcdefghKQRBNO"][:PLIES]
    for i in range(len(moves)):
        counts[" ".join(moves[: i + 1])] += 1
    used += 1
    if used % 50000 == 0:
        print(used, "games", file=sys.stderr)
    if used >= MAX_GAMES:
        break

if not used:
    sys.exit("No games read. Check the month.")

book, boards = defaultdict(Counter), {"": chess.Board()}
for seq in sorted((s for s, n in counts.items() if n >= MIN_GAMES), key=lambda s: s.count(" ")):
    parent, _, san = seq.rpartition(" ")
    board = boards[parent].copy(stack=False)
    # same position key as chess.js 0.10.3 in the app
    key = " ".join(board.fen(en_passant="fen").split()[:4])
    book[key][san] += counts[seq]
    board.push_san(san)
    boards[seq] = board

with open("book.json", "w") as f:
    json.dump({k: v.most_common(8) for k, v in book.items()}, f, separators=(",", ":"))
print(f"{used} games, {len(book)} positions", file=sys.stderr)
