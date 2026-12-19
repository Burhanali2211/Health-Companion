"""Each kind of a complaint gets its own reply, in all three languages."""

import json
import unittest
from pathlib import Path

from assistant.brain import answers

KINDS = json.loads((Path(__file__).parents[1] / "data" / "types.json").read_text(encoding="utf-8"))["types"]


class Kinds(unittest.TestCase):
    def test_every_question_reaches_its_own_reply(self):
        for kind in KINDS:
            for language, question in zip(("en", "hi", "ks"), kind["q"]):
                found = answers.find(question, "hi" if language == "hi" else "en", language == "ks")
                self.assertEqual(found and found.id, kind["id"], question)

    def test_no_two_kinds_share_a_reply(self):
        self.assertEqual(len({kind["en"] for kind in KINDS}), len(KINDS))
