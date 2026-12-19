"""Every Kashmir topic is reached by its own words in Hinglish and English mode."""

import json
import unittest
from pathlib import Path

from assistant.brain.answers import find

TOPICS = json.loads((Path(__file__).parents[1] / "data" / "kashmir.json").read_text(encoding="utf-8"))["topics"]

OTHER_LANGUAGES = """
what is pheran day|pheran_day
where does kashmiri saffron grow|saffron
tell me about wular lake|wular
dal lake ke baare mein batao|dal
why does dal lake freeze|freeze
what is a chinar tree|chinar
who is a kandur|kandur
what is goshtaba|wazwan_dishes
what is haakh batta|haakh_batta
haakh kya hai|haakh
kya tum doctor ho|not_doctor
do you need internet|offline
what can you do|abilities
my water pipe is frozen pipe what to do|frozen_pipes
"""


class Judge(unittest.TestCase):
    def test_english_and_hinglish_questions(self):
        for line in OTHER_LANGUAGES.strip().splitlines():
            question, wanted = line.split("|")
            for style in ("hi", "en"):
                with self.subTest(question=question, style=style):
                    answer = find(question, style)
                    self.assertIsNotNone(answer)
                    self.assertEqual(answer.id, wanted)

    def test_every_topic_is_written_in_all_three_ways(self):
        for topic in TOPICS:
            with self.subTest(topic=topic["id"]):
                self.assertTrue(topic["hi"] and topic["speech"] and topic["en"])
                self.assertTrue(topic["en"].isascii())


if __name__ == "__main__":
    unittest.main()
