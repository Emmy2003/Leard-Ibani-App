import tempfile
import unittest
from pathlib import Path

from ibani import Lexicon, search_key
from ibani.assistant import Assistant
from ibani.finetune import data
from ibani.finetune.metrics import hit_gloss, hit_words, is_refusal, listed_ibani_words, reference_glosses

LIB = Path(__file__).resolve().parent.parent


class FakeTokenizer:
    """Char-level stand-in with a chat template, so masking can be tested without transformers."""

    def apply_chat_template(self, messages, add_generation_prompt=False, tokenize=True):
        text = "".join(f"<{m['role']}>{m['content']}</s>" for m in messages)
        if add_generation_prompt:
            text += "<assistant>"
        return [ord(c) for c in text]


class MaskingTests(unittest.TestCase):
    def test_only_assistant_answer_is_trained_on(self):
        msgs = [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "yo"}]
        ex = data.build_example(FakeTokenizer(), msgs, 200)
        trained = "".join(chr(t) for t in ex["labels"] if t != -100)
        self.assertEqual(trained, "<assistant>yo</s>"[len("<assistant>"):])
        self.assertEqual(len(ex["labels"]), len(ex["input_ids"]))

    def test_too_long_example_is_skipped(self):
        msgs = [{"role": "user", "content": "x" * 50}, {"role": "assistant", "content": "y"}]
        self.assertIsNone(data.build_example(FakeTokenizer(), msgs, 20))


class DataPrepTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        data.main(["--out", cls.tmp.name, "--negatives", "50"])
        cls.train = data.read_jsonl(Path(cls.tmp.name) / "train.jsonl")
        cls.valid = data.read_jsonl(Path(cls.tmp.name) / "valid.jsonl")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_fake_words_are_not_real_words(self):
        lex = Lexicon.load(quality="all")
        real = {search_key(e["headword"]) for e in lex.entries}
        for ex in self.train + self.valid:
            if ex["task"] == "unknown_word":
                word = ex["messages"][0]["content"].split("“")[1].split("”")[0]
                self.assertNotIn(search_key(word), real)

    def test_train_and_valid_fakes_do_not_overlap(self):
        def fakes(rows):
            return {r["messages"][0]["content"].split("“")[1] for r in rows if r["task"] == "unknown_word"}
        self.assertFalse(fakes(self.train) & fakes(self.valid))

    def test_test_words_never_appear_in_training_prompts(self):
        test_keys = {search_key(p["ibani"]) for p in data.read_jsonl(LIB / "data" / "pairs" / "test.jsonl")}
        for ex in self.train:
            if ex["task"] in ("ibani_to_english", "plain_keyboard"):
                word = ex["messages"][0]["content"].split("“")[1].split("”")[0]
                self.assertNotIn(search_key(word), test_keys)

    def test_english_to_ibani_answers_do_not_name_test_words(self):
        test_keys = {search_key(p["ibani"]) for p in data.read_jsonl(LIB / "data" / "pairs" / "test.jsonl")}
        for ex in self.train:
            if ex["task"] == "english_to_ibani":
                for w in listed_ibani_words(ex["messages"][-1]["content"]):
                    self.assertNotIn(search_key(w), test_keys)

    def test_every_example_ends_with_assistant(self):
        for ex in self.train + self.valid:
            self.assertEqual(ex["messages"][-1]["role"], "assistant")


class MetricTests(unittest.TestCase):
    def test_gloss_matching_is_whole_word(self):
        refs = reference_glosses("forked stick | hammer-headed shark (Sphyrna spp.)")
        self.assertTrue(hit_gloss(refs, "It means a forked stick."))
        self.assertFalse(hit_gloss(reference_glosses("sea"), "It means season."))

    def test_listed_words_and_refusal(self):
        ans = "Ibani words glossed “brother”: mbiré (noun), numborowí (noun)."
        self.assertEqual(listed_ibani_words(ans), ["mbiré", "numborowí"])
        self.assertTrue(hit_words(["mbiré"], "You say mbiré."))
        self.assertTrue(is_refusal("I don't have “xx” in my Ibani dictionary"))
        self.assertFalse(is_refusal("“abana” means: shoulder"))


class AssistantTests(unittest.TestCase):
    def setUp(self):
        self.bot = Assistant()

    def test_known_word_and_plain_keyboard(self):
        self.assertIn("shoulder", self.bot.respond("what does abana mean"))
        self.assertIn("shoulder", self.bot.respond("abana"))

    def test_unknown_word_is_not_invented(self):
        self.assertIn("don't have", self.bot.respond("what does qqzzx mean"))

    def test_english_to_ibani(self):
        self.assertIn("abana", self.bot.respond("how do you say shoulder in Ibani"))

    def test_sentence_is_marked_as_lookup_only(self):
        self.assertIn("not a translation", self.bot.respond("abana aba mbiré"))


if __name__ == "__main__":
    unittest.main()
