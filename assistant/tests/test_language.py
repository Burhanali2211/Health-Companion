"""The reply comes back in the language the question was asked in."""

import unittest

from assistant.brain import answers
from assistant.brain.textnorm import detect_style
from assistant.voice import kspeech


class Language(unittest.TestCase):
    def test_hinglish_and_english_are_told_apart(self):
        for question in ("kutte ne kaat liya", "mere pet mein dard hai", "naak band hai", "moch aa gayi"):
            self.assertEqual(detect_style(question), "hi", question)
        for question in ("I have a fever", "my leg is swollen", "what is harissa", "can i take a bath"):
            self.assertEqual(detect_style(question), "en", question)

    def test_back_pain_said_as_pushtas_is_known(self):
        self.assertEqual(answers.find("me chu pushtas dod", "hi").id, "back_pain")
        self.assertEqual(kspeech.understand("بیٚیہِ چھُ پُشتس دود", {}), "back_pain")

    def test_an_unknown_word_is_named(self):
        self.assertEqual(kspeech.unknown_words("مےٚ چھُ ترس دود"), ["ترس"])
        self.assertEqual(kspeech.unknown_words("مےٚ چھُ کلس دود"), [])

    def test_stomach_however_it_was_heard(self):
        for heard in ("مےٚ چھِ یر دود", "بیٚیہِ چھِ یٔڑ دود", "مےٚ چھُ یڈ دود"):
            self.assertEqual(answers.find(kspeech.question_from(heard, {}), "hi").id, "stomach", heard)

    def test_voice_reaches_what_typed_kashmiri_knows(self):
        for heard, wanted in (("مےٚ چھُ ہٹس دود", "cough_cold"), ("مےٚ چھُ کنس دود", "ear"),
                              ("مےٚ چھِ اچھن دود", "eyes"), ("مےٚ چھُ شوگر", "diabetes")):
            question = kspeech.question_from(heard, {})
            self.assertTrue(question, heard)
            self.assertNotEqual(answers.find(question, "hi").id, "koshur_unknown", heard)

    def test_kashmiri_is_told_from_hindi_and_english(self):
        self.assertTrue(kspeech.sounds_kashmiri("مےٚ چھُ ترس دود"))
        for heard in ("آی ایم ہیوِنگ دی سٹرامک پن", "مجھے پیٹ میں درد ہے", "کیا حال ہے", "",
                      # what the model really wrote for Hindi and English speech on the Pi
                      "می پیٹۍ مییہِ دَدٕ ہ", "سنے مے دردٕ ہا", "دود پیٖنی کہِ فٲیدے", "وۍ ہیو چھس فینۍ", "وۄہِ چھُ ران یِیٖٹۍ"):
            self.assertFalse(kspeech.sounds_kashmiri(heard), heard)

    def test_nothing_named_is_not_guessed(self):
        for heard in ("مےٚ چھُ ترس دود", "مےٚ چھُ", ""):
            self.assertEqual(kspeech.question_from(heard, {}), "", heard)


if __name__ == "__main__":
    unittest.main()
