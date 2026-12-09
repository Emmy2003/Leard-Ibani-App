import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from ibani import Lexicon, search_key, strip_dots, strip_tones
from ibani.build import main as build_main
from ibani.build import split_of
from ibani.parse import parse_meaning, split_top_level

ROWS = [
    ("a", "pron.", "I"),
    ("aba", "n.", "forked stick"),
    ("aba", "n.", "hammer-headed shark (Sphyrna spp.)"),
    ("ábá", "n.", "charm used by traditional doctors"),
    ("aba", "n.", "forked stick"),                       # exact duplicate
    ("ọbọ́lọ́", "n.", "ocean (cf. ebezi); sea"),
    ("pTdírí", "n.", "broken ocr word"),                  # mid-word capital -> review
    ("bọ", "v.", "do it [?]"),                            # editor note -> review
]


def make_db(path):
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE ibani_dictionary (Ibani_word TEXT, Pos TEXT, Meaning TEXT)")
    con.executemany("INSERT INTO ibani_dictionary VALUES (?,?,?)", ROWS)
    con.commit()
    con.close()


class TextTests(unittest.TestCase):
    def test_strip_tones_keeps_dots(self):
        self.assertEqual(strip_tones("ábá"), "aba")
        self.assertEqual(strip_tones("ẹ́"), "ẹ")

    def test_strip_dots(self):
        self.assertEqual(strip_dots("ọbọ"), "obo")

    def test_search_key_handles_decomposed_input(self):
        self.assertEqual(search_key("Ḅupiri"), "bupiri")
        self.assertEqual(search_key("ọ́bo"), "obo")  # decomposed ọ́


class ParseTests(unittest.TestCase):
    def test_split_ignores_semicolons_in_parentheses(self):
        self.assertEqual(split_top_level("A; B (x; y); C"), ["A", "B (x; y)", "C"])

    def test_xref_and_notes(self):
        glosses, xrefs, notes = parse_meaning("ocean (cf. ebezi); sea [?]")
        self.assertEqual(glosses, ["ocean", "sea"])
        self.assertEqual(xrefs, [{"type": "cf", "target": "ebezi"}])
        self.assertEqual(notes, ["[?]"])


class BuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        make_db(root / "d.db")
        build_main(["--dictionary-db", str(root / "d.db"), "--out", str(root / "out")])
        cls.out = root / "out"

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def rows(self, rel):
        return [json.loads(l) for l in (self.out / rel).read_text(encoding="utf-8").splitlines()]

    def test_duplicates_dropped_and_ids_unique(self):
        lex = self.rows("data/lexicon.jsonl")
        self.assertEqual(len(lex), len(ROWS) - 1)
        self.assertEqual(len({e["id"] for e in lex}), len(lex))

    def test_review_rows_excluded_from_training(self):
        flagged = {e["headword"] for e in self.rows("data/review/flagged.jsonl")}
        self.assertEqual(flagged, {"pTdírí", "bọ"})
        text = "".join((self.out / "data" / "pairs" / f"{s}.jsonl").read_text(encoding="utf-8")
                       for s in ("train", "valid", "test"))
        self.assertNotIn("pTdírí", text)

    def test_homographs_merge_into_one_pair(self):
        pairs = [p for s in ("train", "valid", "test") for p in self.rows(f"data/pairs/{s}.jsonl")]
        aba = [p for p in pairs if p["ibani"] == "aba"]
        self.assertEqual(len(aba), 1)
        self.assertIn("forked stick", aba[0]["english"])
        self.assertIn("shark", aba[0]["english"])

    def test_tone_variants_share_a_split(self):
        self.assertEqual(split_of(search_key("aba")), split_of(search_key("ábá")))

    def test_lookup_is_tolerant(self):
        lex = Lexicon.load(self.out / "data" / "lexicon.jsonl")
        self.assertTrue(lex.lookup("obolo"))               # plain keyboard
        self.assertTrue(lex.lookup("ọbọ́lọ́"))              # exact
        self.assertEqual(lex.search_english("ocean")[0]["headword"], "ọbọ́lọ́")


if __name__ == "__main__":
    unittest.main()
