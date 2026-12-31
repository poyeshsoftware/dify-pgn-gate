import json
import random
import unittest
from pathlib import Path

import chess
from scorecheck import check

SAMPLES = Path(__file__).resolve().parents[1] / "examples"
FEN = "8/8/8/8/8/1R6/8/k1K5 w - - 0 1"


def setup(fen):
    return '[SetUp "1"]\n[FEN "' + fen + '"]\n\n'


class ScoreTests(unittest.TestCase):
    def assert_code(self, text, code):
        result = check(text)
        self.assertEqual(result["code"], code, result)
        self.assertEqual(result["ok"], code == "OK")
        return result

    def test_examples(self):
        for name, code, main, total in [
            ("nested", "OK", 4, 7),
            ("corner", "OK", 1, 2),
            ("repair", "ILLEGAL", 2, 2),
        ]:
            s = (SAMPLES / (name + ".pgn")).read_text(encoding="utf-8")
            report = self.assert_code(s, code)
            self.assertEqual(
                (report["main_plies"], report["plies_checked"]), (main, total)
            )
        self.assertEqual(
            (report["line"], report["column"], report["path"]), (2, 7, [0, 1])
        )
        self.assertEqual(report["before"].split()[1], "b")

    def test_forms(self):
        for s in [
            "1.e4! c5 $0 2.Nf3 d6 $255 *",
            "1.e4 c5 (1...e5 2.Nf3 (2.Bc4) Nc6) (1...d6) 2.Nf3 *",
            "1. e4 a6 2. e5 d5 3. exd6 *",
            "e4 e5 Nf3 Nc6 Bc4 Nf6 O-O *",
            "1.f3 e5 2.g4 Qh4# 0-1",
            setup(FEN) + "1. Rb2 1/2-1/2",
            setup("k7/4P3/8/8/8/8/8/4K3 w - - 0 1") + "1.e8=Q+ *",
            setup("k7/4P3/8/8/8/8/8/4K3 w - - 0 1") + "1.e8=N 1/2-1/2",
            setup("8/8/8/8/8/1R6/8/k1K5 b - - 0 42") + "42... Ka2 *",
            '\ufeff[Event "École ◇ \\"Torre\\""]\r\n; Spiel\r\ne4 {رخ} e5 1-0',
        ]:
            self.assert_code(s, "OK")
        self.assertEqual(
            check("e4 (d4) e5 *")["final_fen"], check("e4 e5 *")["final_fen"]
        )

    def test_diagnostics(self):
        for s, code in [
            (None, "INPUT_TYPE"),
            ("", "NO_MOVES"),
            ("*", "NO_MOVES"),
            ("1.e4", "MISSING_RESULT"),
            ("e4 * d4 *", "AFTER_RESULT"),
            ("1. e4 3...e5 *", "MOVE_NUMBER"),
            ("1.e5 *", "ILLEGAL"),
            ("1. e4 e5 2. Nf3 Nc6 3. Bc4 e3 *", "ILLEGAL"),
            ("e4 * {test", "UNTERMINATED_COMMENT"),
            ("e4 [] *", "BAD_CHARACTER"),
            ("e4 $256 *", "BAD_NAG"),
            ("e4 (d4 *", "MISPLACED_RESULT"),
            ("e4 (d4", "UNCLOSED_VARIATION"),
            ("e4 ) *", "EXTRA_CLOSE"),
            ("e4 () *", "INCOMPLETE_VARIATION"),
            ("(e4) *", "MISPLACED_VARIATION"),
            ("1.e4+ *", "SAN_MISMATCH"),
            ("e4 e5 Nf3 Nc6 Bc4 Nf6 0-0 *", "MOVE_FORMAT"),
            ("e4 -- *", "MOVE_FORMAT"),
            ("e2e4 *", "MOVE_FORMAT"),
            ('[FEN "x"] e4 *', "BAD_SETUP"),
            (setup("8/8/8/8/8/8/8/8 w - - 0 1") + "e4 *", "BAD_FEN"),
            ("[Missing] e4 *", "BAD_TAG"),
            ('[A "1"] [A "2"] e4 *', "DUPLICATE_TAG"),
            ('[Result "0-1"] e4 *', "RESULT_CONFLICT"),
            ('[Result "---"] e4 *', "BAD_RESULT"),
            ('[Variant "Crazyhouse"] e4 *', "UNSUPPORTED_VARIANT"),
            (setup(FEN) + "1. Ra3# *", "RESULT_CONFLICT"),
            (setup(FEN) + "1. Rb2 Ka2 *", "AFTER_END"),
            (setup("k7/8/8/8/8/1N3N2/8/5K2 w - - 0 1") + "Nd4 *", "AMBIGUOUS"),
            ("Z" * 65537, "TEXT_LIMIT"),
            ("e4 " + "(d4 " * 11 + ")" * 11 + " *", "VARIATION_LIMIT"),
            ("e4 " + "(d4) " * 97 + "*", "VARIATION_LIMIT"),
            ("".join(f'[N{n} "v"]' for n in range(65)) + "e4 *", "TAG_LIMIT"),
        ]:
            with self.subTest(case=str(s)[:60]):
                self.assert_code(s, code)

    def test_branch_restore_and_privacy(self):
        s = '[White "Private Name"]\n1.e4 e5 (1... c5 {Secret note} (1... e4)) 2. Nf3 *'
        r = self.assert_code(s, "ILLEGAL")
        self.assertEqual(r["path"], [0, 1, 2])
        for private in ["Private Name", "Secret note", "non_move_content"]:
            self.assertNotIn(private, json.dumps(r))
        self.assertNotIn("non_move_content", json.dumps(check("e4 non_move_content *")))
        self.assertEqual(check("e4+ *")["expected_san"], "e4")
        self.assertEqual(check("e4\r\nc4 *")["line"], 2)

    def test_replay(self):
        rng = random.Random(374)
        for _ in range(30):
            b = chess.Board()
            tokens = []
            while len(tokens) < 32 and not b.is_game_over():
                moves = list(b.legal_moves)
                rng.shuffle(moves)
                if len(moves) > 1:
                    tokens.extend((b.san(moves[0]), "(" + b.san(moves[1]) + ")"))
                else:
                    tokens.append(b.san(moves[0]))
                b.push(moves[0])
            tokens.append(b.result())
            r = self.assert_code(" ".join(tokens), "OK")
            self.assertEqual(r["final_fen"], b.fen())
            self.assertEqual(r["main_plies"], len(b.move_stack))
            self.assertEqual(r["plies_checked"], len(tokens) - 1)

    def test_total_move_budget(self):
        self.assert_code(
            "e4 " + "(d4 d5 c4 e6 Nc3 Nf6 Nf3 Be7 Bg5 O-O e3) " * 94 + "*", "MOVE_LIMIT"
        )


if __name__ == "__main__":
    unittest.main()
