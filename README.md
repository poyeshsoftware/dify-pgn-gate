# PGN Gate

A chess game can look convincing for sixty moves and still contain a mistake three moves into a footnote. A club editor should be able to stop the import at the mistake, see the position that led to it and fix the source before the lesson goes out.

This Dify tool replays **one standard chess game** with its annotated alternatives. It returns one JSON object. A bad move in a side branch fails the check even if every move in the main game is legal. No chess engine, LLM or API key is required. The tool does not evaluate the quality of play.

[Source repository](https://github.com/poyeshsoftware/dify-pgn-gate) · [Examples](https://github.com/poyeshsoftware/dify-pgn-gate/tree/main/examples) · [Data handling](https://github.com/poyeshsoftware/dify-pgn-gate/blob/main/PRIVACY.md)

## Give it a game

Install PGN Gate from a reviewed Marketplace listing if available, or build it from source as described below. An administrator may need to approve a local package. Use your workspace's normal review process. This project needs no provider credential and does not need tool, model or storage permissions.

1. Add a paragraph input named `score` to a Dify workflow. Pass it directly to **Check a chess score** as `pgn`. Preserve punctuation and line breaks.
2. Connect its JSON output to the end of the workflow. When Dify presents the output as an array, take the first and only object. Do not branch on whether the array is nonempty. Both a pass and an error produce an object.
3. For an import workflow, continue only when `ok` is the boolean `true`. Send every other case, including a missing result object, to a human editor. Never ask a model to silently replace a recorded move.

Try this position first.

```pgn
1. e4 e5
(1... e4)
2. Nf3 *
```

It looks like a normal king's pawn opening. But Black's alternative starts **before** the recorded reply 1...e5. The black pawn on e7 cannot move to e4. The tool stops at line 2, column 7.

```json
{
  "ok": false,
  "code": "ILLEGAL",
  "line": 2,
  "column": 7,
  "branch": 1,
  "path": [0, 1],
  "before": "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1",
  "main_plies": 2,
  "plies_checked": 2,
  "move": "e4"
}
```

Inspect the source sheet. If it says 1...c5, replace the move inside the parentheses and check again. The corrected example has three moves by individual players in the main line and four across all branches. If the record is unclear, leave it unresolved. The tool does not know what was played.

## Two exercises for a club editor

### Does the parent position survive two alternatives?

```pgn
[Event "Clubs · Échecs et variantes"]
[Result "*"]

1. e4 {A central start} (1. d4 d5 (1... Nf6 $1)) e5 2. Nf3 Nc6 *
```

The main game ends with a black knight on c6 and a white knight on f3. Black's move Nf6 is an alternative to d5 after 1.d4. It has no effect on the main board. Expect four main plies, seven plies checked, two variations and one comment. The numeric annotation $1 is not a comment. Replace Nf6 with Nf5 to get an illegal move in path [0, 1, 2].

### Can the same king have no escape in both lines?

```pgn
[SetUp "1"]
[FEN "8/8/8/8/8/1R6/8/k1K5 w - - 0 1"]
[Result "1-0"]

1. Ra3# (1. Rb2 {No check. The king still cannot move.}) 1-0
```

White's rook attacks a1 from a3. From b2 it takes away exits without giving check. The main game is checkmate and the alternative is stalemate. Both are legal. Omit the hash from Ra3 and the result is `SAN_MISMATCH` with `expected_san` equal to `Ra3#`. Make Rb2 the main move and the game and tag must both say 1/2-1/2.

For a second lesson, show the position without the comments and ask a partner to explain each result. The [fixture guide](https://github.com/poyeshsoftware/dify-pgn-gate/blob/main/examples/README.md) includes the correction exercise and expected boards.

## What the answer means

| Field | How to use it |
| --- | --- |
| `ok` and `code` | Only `true` and `OK` mean the whole submitted score passed this profile. |
| `main_plies` | Number of main-line half-moves read so far. The recorded move being varied already counts. |
| `plies_checked` | Number of accepted half-moves across all lines. A position repeated in two lines counts twice. |
| `variations` and `comments` | Total completed alternative lines and comments on success. |
| `final_fen` | Standard main-line board after the last move. En passant is recorded only when legal capture is available. |
| `result` and `terminal` | The written marker and whether the rules library sees an automatic end. A resignation can end a game in a nonterminal position. |
| `line` and `column` | One-based Unicode character positions after normalising line endings and removing an initial byte order mark. A missing close or result points to the end of input. |
| `branch` and `path` | Zero is the main game. Each opening parenthesis receives a new number in reading order. The path lists the containing branches. |
| `before` | Board reached in the active branch at the point of failure. It can differ from the main board. |
| `move` and `expected_san` | A chess-shaped token and, only when resolvable, its canonical spelling. Arbitrary invalid text is never echoed. |

Early errors do not always have coordinates or a board. Code consuming the response must treat diagnostic fields as optional. A FEN is sufficient for a diagram. Keep the original history to reason about repetition.

## Reading the first error

| Codes | Where to look |
| --- | --- |
| INPUT_TYPE, TEXT_LIMIT, TAG_LIMIT, MOVE_LIMIT, VARIATION_LIMIT | Check the field mapping and size. Split a collection into individual games before invoking the tool. |
| BAD_TAG, DUPLICATE_TAG, BAD_SETUP, BAD_FEN, UNSUPPORTED_VARIANT | Check quoted headers, FEN and the exact SetUp flag. Remove nonstandard games from this import. |
| MOVE_NUMBER, MOVE_FORMAT, BAD_NAG, BAD_CHARACTER, UNTERMINATED_COMMENT | Check whose turn it is, move spelling, braces and punctuation. This may be a format problem even for a legal game. |
| MISPLACED_VARIATION, EXTRA_CLOSE, UNCLOSED_VARIATION, INCOMPLETE_VARIATION | Match each opening parenthesis to a preceding move and give each alternative at least one move. |
| ILLEGAL, AMBIGUOUS, SAN_MISMATCH, AFTER_END | Set up the board from `before` and check the piece, disambiguation, capture mark and check suffix. |
| NO_MOVES, MISSING_RESULT, BAD_RESULT, MISPLACED_RESULT, RESULT_CONFLICT, AFTER_RESULT | Finish one main game with exactly one marker. The Result header must agree if present. Do not put an extra result inside a variation. |

## Accepted notation and limits

This is a deliberately narrow import profile. It does not certify archival PGN conformance, prove historical accuracy or validate the truth of player names, clocks, comments or tournament claims.

* Provide one game, starting with optional quoted tags. Names are case-sensitive, start with an ASCII letter and contain only letters, digits or underscores. Use up to 64 names of up to 64 characters. Each quoted value may contain up to 2,048 characters including escape sequences. A backslash escapes a quote or backslash. The seven standard headers are optional. Place comments after the headers.
* Use ordinary chess or declare `[Variant "Standard"]`. A nonstandard starting position needs both `[SetUp "1"]` and a six-field FEN with conventional castling flags. Counters are limited to six digits. Position consistency checks cannot establish whether a historical game really reached that position. Repetition history begins at this position.
* Use English SAN with uppercase letter O in castling, the x on captures, correct disambiguation and + or # when appropriate. No null moves, UCI strings, diagrams or language-specific piece names. Move numbers are optional. If supplied, use one dot for White and three for Black. Attach !, ?, !!, ??, !? or ?! to a move. Numeric annotations run from $0 through $255.
* Use non-nested brace comments or a semicolon through the end of a line. Comments may follow the final marker. Start each variation immediately after the move it replaces. Finish the main game with *, 1-0, 0-1 or 1/2-1/2. An automatic ending must match the declared result. Claimable draws are not automatic. A nonterminal result is a declaration, not proof.
* Limits are 65,536 input characters, 1,024 total half-moves including variations, 96 branches and ten nested levels. The first failing check stops the scan. Platform input limits can be smaller. No text is downloaded from URLs.

## Reproduce the checks

Python 3.12 is the plugin runtime. The manifest declares a 1.0.0 minimum for the plugin interface. Use the tested versions below when reproducing results. Installation may download Python packages. Game checking itself requires no remote API.

```sh
git clone https://github.com/poyeshsoftware/dify-pgn-gate.git
cd dify-pgn-gate
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

For an automated import outside Dify, use the same local parser directly.

```python
from pathlib import Path
from scorecheck import check

report = check(Path("examples/repair.pgn").read_text(encoding="utf-8"))
assert report["code"] == "ILLEGAL" and report["path"] == [0, 1]
print(report["line"], report["column"], report["before"])
```

For a packaged test install the [Dify plugin CLI](https://github.com/langgenius/dify-plugin-daemon/releases) and make sure `uv` is on PATH. The example uses CLI 0.6.20 and the Dify Python SDK 0.11.2. Run from the repository root. Keep the package outside the source directory.

```sh
export DIFY_CLI_PATH="$(command -v dify)"
dify plugin package . -o ../pgn_gate-0.1.0.difypkg
python tests/runtime.py ../pgn_gate-0.1.0.difypkg
python tests/community.py ../pgn_gate-0.1.0.difypkg
```

The last command additionally requires Docker and the official `langgenius/dify-api:1.21.1` image. The test passes three examples through Community Edition's tool manager. A test transport bridges the manager to the actual local plugin runner and sends responses through the manager's decoder. The container runs with networking disabled. This checks the API boundary. It does not exercise the web editor, Marketplace installation, a deployment's permissions or Dify Cloud. The examples, unit tests and container adapter stay in the source repository and are excluded from the installed plugin.

In a separate local test, Dify Community Edition 1.21.1 discovered the provider over a real remote debugging session through its 0.6.17-local daemon. The tool manager dispatched all three fixtures without the transport adapter. The two valid inputs returned OK with seven and two checked half-moves. The repair case returned ILLEGAL after two. This was an API test with disposable local data, without the web editor, a model or a Cloud account.

## Maintenance

[Report an issue with a minimal invented score](https://github.com/poyeshsoftware/dify-pgn-gate/issues). Include Python, Dify and plugin versions, the expected result and the exact diagnostic code. See the [privacy notes](https://github.com/poyeshsoftware/dify-pgn-gate/blob/main/PRIVACY.md) before sharing.

Poyesh Software. Developed with AI assistance. Distributed under GPL-3.0-or-later. Legal move generation and position checks use [python-chess](https://python-chess.readthedocs.io/). The plugin is independent of the Dify and python-chess projects.
