"""Matching what the speech model writes to the important questions. No model or microphone needed.

The spellings here are written by hand; they are not what a real recording produced.
"""

import unittest

from assistant.brain import kashmiri
from assistant.voice import kspeech
from assistant.brain.answers import find


class Matching(unittest.TestCase):
    def test_clear_questions(self):
        for heard, wanted in [("مےٚ چھُ کلس دود", "headache"), ("مے چھُ تپھ", "fever"), ("چلہ کلان کیاہ گوو", "chillai_what"),
                              ("چلہ کلان کر شروع گژھہِ", "chillai_dates"), ("کانگٕر کیاہ چھِ", "kangri"),
                              ("مےٚ چھُ دَندَس دود", "tooth"), ("وارے چھکھا", "greeting"), ("نون چای کیاہ چھِ", "noon_chai")]:
            with self.subTest(heard=heard):
                self.assertEqual(kspeech.understand(heard, {}), wanted)

    def test_a_danger_is_never_outvoted(self):
        wrong = {"greeting": ["مے چھنہ شاہ یوان"]}
        self.assertEqual(kspeech.understand("مے چھُنہٕ شاہ یِوان", wrong), "breathing")

    def test_silence_and_other_talk_are_not_guessed(self):
        for heard in ("", "آ", "تۄہۍ کوت چھِوٕ گژھان", "hello"):
            with self.subTest(heard=heard):
                self.assertEqual(kspeech.understand(heard, {}), "")

    def test_learns_how_a_speaker_is_heard(self):
        learned = {"harissa": ["ہرِسہٕ کیا چو"], "pheran": ["فرن کیاہ گو"]}
        self.assertEqual(kspeech.understand("ہرسہ کیا چو", learned), "harissa")

    def test_words_heard_from_a_real_speaker(self):
        for heard, wanted in [("مےٚ چھِ یٲر دۄد", "stomach"), ("مےٚ چھُ کمبرس دود", "back_pain"),
                              ("رسہٕ کیاہ چھُ", "harissa"), ("پھن کی گوٚو", "pheran"),
                              ("مےٚ چھِ یٲٹھ دۄد", "stomach"), ("پیرن کیٛ گوٚو", "pheran")]:
            with self.subTest(heard=heard):
                self.assertEqual(kspeech.understand(heard, {}), wanted)

    def test_shared_words_alone_do_not_make_a_match(self):
        learned = {"headache": ["مے چھُ کلس دود"], "breathing": ["مے چھُ ن شاہ یِوان"]}
        for heard in ("مے چھُ کنس دود", "مے چھُ نِندٕر یِوان"):
            with self.subTest(heard=heard):
                self.assertNotIn(kspeech.understand(heard, learned), ("headache", "breathing"))

    def test_every_topic_reaches_its_checked_answer(self):
        for wanted, (question, _) in kspeech.TOPICS.items():
            with self.subTest(topic=wanted):
                answer = find(question, "hi")
                self.assertEqual(answer.id, wanted)
                self.assertEqual(answer.emergency, wanted in kspeech.EMERGENCIES)
                self.assertEqual(answer.display, kashmiri.reply_line(wanted))  # Kashmiri only


if __name__ == "__main__":
    unittest.main()
