"""A bounded PGN reader for one standard chess game. SPDX-License-Identifier: GPL-3.0-or-later"""

from __future__ import annotations

import re
from dataclasses import dataclass

import chess

MAX_TEXT = 65536
MAX_MOVES = 1024
MAX_BRANCHES = 96
MAX_DEPTH = 10
RESULTS = ("*", "0-1", "1-0", "1/2-1/2")
HEADER = re.compile(r'\[([A-Za-z][A-Za-z0-9_]*)[ \t]+"((?:[^"\\\n]|\\["\\])*)"[ \t]*\]')
TOKEN = re.compile(
    r"(?P<space>\s+)|(?P<comment>\{[^}]*\}|;[^\n]*)|(?P<open>\()|(?P<close>\))"
    r"|(?P<number>[0-9]+\.(?:\.\.)?)|(?P<nag>\$[0-9]+)|(?P<token>[^\s(){};$\[\]]+)"
)
MOVE = re.compile(
    r"(?P<san>(?:O-O(?:-O)?|[KQRBN][a-h]?[1-8]?x?[a-h][1-8]|(?:[a-h]x)?[a-h][1-8](?:=[QRBN])?)"
    r"[+#]?)(?:!!|\?\?|!\?|\?!|!|\?)?"
)


@dataclass
class Line:
    board: chess.Board
    branch: int
    count: int = 0
    numbered: bool = False


def check(text: str) -> dict:
    """Stop at the first discrepancy. No player tags or free text in results."""
    if not isinstance(text, str):
        return {"ok": False, "code": "INPUT_TYPE"}
    if len(text) > MAX_TEXT:
        return {"ok": False, "code": "TEXT_LIMIT"}
    text = text.replace("\r\n", "\n").replace("\r", "\n").removeprefix("\ufeff")
    pos = 0
    tags = {}
    locations = {}

    def error(code, at=None, san=None):
        p = pos if at is None else at
        data = {
            "ok": False,
            "code": code,
            "line": text.count("\n", 0, p) + 1,
            "column": p - text.rfind("\n", 0, p),
        }
        if line is not None:
            data.update(
                branch=line.branch,
                path=[a.branch for a in stack] + [line.branch],
                before=line.board.fen(),
                main_plies=(stack[0] if stack else line).count,
                plies_checked=checked,
            )
        if san is not None:
            data["move"] = san
        return data

    line = None
    while pos < len(text):
        if text[pos].isspace():
            pos += 1
            continue
        if text[pos] != "[":
            break
        tag = HEADER.match(text, pos)
        if not tag or len(tag[1]) > 64 or len(tag[2]) > 2048:
            return error("BAD_TAG")
        key, value = tag.groups()
        if key in tags:
            return error("DUPLICATE_TAG")
        if len(tags) >= 64:
            return error("TAG_LIMIT")
        tags[key] = value
        locations[key] = pos
        pos = tag.end()
    if "Result" in tags and tags["Result"] not in RESULTS:
        return error("BAD_RESULT", locations["Result"])
    if tags.get("Variant", "Standard") != "Standard":
        return error("UNSUPPORTED_VARIANT", locations["Variant"])
    setup = tags.get("SetUp", "0")
    if setup not in ("0", "1") or (setup == "1") != ("FEN" in tags):
        return error("BAD_SETUP", locations.get("SetUp", locations.get("FEN")))
    fen = tags.get("FEN", chess.STARTING_FEN)
    if (
        not re.fullmatch(
            r"[prnbqkPRNBQK1-8/]+ [wb] (?:-|K?Q?k?q?) (?:-|[a-h][36]) [0-9]{1,6} [1-9][0-9]{0,5}",
            fen,
        )
        or "  " in fen
    ):
        return error("BAD_FEN", locations.get("FEN"))
    try:
        board = chess.Board(fen)
    except ValueError:
        return error("BAD_FEN", locations.get("FEN"))
    if not board.is_valid():
        return error("BAD_FEN", locations.get("FEN"))

    line = Line(board, 0)
    stack: list[Line] = []
    checked = branches = comments = 0
    result = None
    while pos < len(text):
        m = TOKEN.match(text, pos)
        if not m:
            return error(
                "UNTERMINATED_COMMENT" if text[pos] == "{" else "BAD_CHARACTER"
            )
        kind, token = m.lastgroup, m[0]
        if kind == "comment":
            comments += 1
        elif kind == "space":
            pass
        elif result is not None:
            return error("AFTER_RESULT")
        elif kind == "open":
            if not line.count or line.numbered:
                return error("MISPLACED_VARIATION")
            if len(stack) >= MAX_DEPTH or branches >= MAX_BRANCHES:
                return error("VARIATION_LIMIT")
            stack.append(line)
            child = line.board.copy(stack=True)
            child.pop()
            branches += 1
            line = Line(child, branches)
        elif kind == "close":
            if not stack:
                return error("EXTRA_CLOSE")
            if not line.count or line.numbered:
                return error("INCOMPLETE_VARIATION")
            line = stack.pop()
        elif kind == "number":
            expected = str(line.board.fullmove_number) + (
                "." if line.board.turn else "..."
            )
            if token != expected or line.numbered:
                return error("MOVE_NUMBER")
            line.numbered = True
        elif kind == "nag":
            if (
                not line.count
                or line.numbered
                or len(token) > 4
                or int(token[1:]) > 255
            ):
                return error("BAD_NAG")
        elif token in RESULTS:
            if stack or line.numbered:
                return error("MISPLACED_RESULT")
            if not line.count:
                return error("NO_MOVES")
            outcome = line.board.outcome()
            if tags.get("Result", token) != token or (
                outcome and outcome.result() != token
            ):
                return error("RESULT_CONFLICT")
            result = token
        else:
            if checked >= MAX_MOVES:
                return error("MOVE_LIMIT")
            move = MOVE.fullmatch(token)
            if not move:
                return error("MOVE_FORMAT")
            san = move["san"]
            b = line.board
            if b.is_game_over():
                return error("AFTER_END", san=san)
            try:
                parsed = b.parse_san(san)
            except chess.AmbiguousMoveError:
                return error("AMBIGUOUS", san=san)
            except (chess.InvalidMoveError, chess.IllegalMoveError, ValueError):
                return error("ILLEGAL", san=san)
            canonical = b.san(parsed)
            if san != canonical:
                issue = error("SAN_MISMATCH", san=san)
                issue["expected_san"] = canonical
                return issue
            b.push(parsed)
            checked += 1
            line.count += 1
            line.numbered = False
        pos = m.end()
    if stack:
        return error("UNCLOSED_VARIATION")
    if not checked:
        return error("NO_MOVES")
    if result is None:
        return error("MISSING_RESULT")
    return {
        "ok": True,
        "code": "OK",
        "main_plies": line.count,
        "plies_checked": checked,
        "variations": branches,
        "comments": comments,
        "result": result,
        "final_fen": line.board.fen(),
        "terminal": line.board.is_game_over(),
    }
