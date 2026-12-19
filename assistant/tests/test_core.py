import unittest

import numpy as np

from assistant.brain.answers import find
from assistant.brain.llm import split_sentences
from assistant.voice.recorder import BLOCK, endpoint
from assistant.voice.stt import pick
from assistant.brain.textnorm import detect_style, romanize


class Text(unittest.TestCase):
    def test_style(self):
        self.assertEqual(detect_style("sar mein dard hai"), "hi")
        self.assertEqual(detect_style("मुझे बुखार है"), "hi")
        self.assertEqual(detect_style("I have a headache"), "en")
        self.assertEqual(detect_style("what is the main cause of fever"), "en")

    def test_romanize(self):
        self.assertEqual(romanize("सर में दर्द है"), "sar mein dard hai")
        self.assertEqual(romanize("आप आराम करें।"), "aap aaram karein.")


class Answers(unittest.TestCase):
    def test_emergencies(self):
        for q in ["mujhe saans nahi aa rahi", "I have chest pain", "सीने में बहुत दर्द है", "I want to kill myself"]:
            self.assertTrue(find(q, "hi").emergency, q)

    def test_common_in_both_styles(self):
        self.assertIn("Paani", find("sar mein dard hai", "hi").display)
        self.assertIn("Drink water", find("I have a headache", "en").display)

    def test_greeting_does_not_hide_question(self):
        self.assertIn("Drink water", find("hi, I have a headache", "en").display)

    def test_water_question_uses_checked_answer(self):
        self.assertIn("6 se 8", find("सर्दियों में बुजुर्ग को कितना पानी पीना चाहिए", "hi").display)

    def test_filler_words_do_not_match(self):
        self.assertIsNone(find("aaj mujhe kya hai", "hi"))
        self.assertIsNone(find("is this higher than high", "en"))


class Hearing(unittest.TestCase):
    def test_picks_the_surer_recogniser_and_drops_noise(self):
        sure = {"text": "hello", "result": [{"conf": 0.9}]}
        unsure = {"text": "हलो", "result": [{"conf": 0.3}]}
        self.assertEqual(pick({"hi": unsure, "en": sure}), ("hello", "en"))
        self.assertEqual(pick({"hi": unsure, "en": {"text": ""}})[0], "")
        sentence = {"text": "a b c d e f g h i", "result": [{"conf": 0.7}] * 9}
        one_word = {"text": "yeah", "result": [{"conf": 0.95}]}
        self.assertEqual(pick({"hi": sentence, "en": one_word})[1], "hi")


class ShortWords(unittest.TestCase):
    def test_only_a_sure_single_greeting_counts(self):
        from assistant.voice.stt import lone_greeting
        self.assertEqual(lone_greeting({"result": [{"word": "नमस्ते", "conf": 0.9}]}), "नमस्ते")
        self.assertEqual(lone_greeting({"result": [{"word": "[unk]", "conf": 1.0}]}), "")
        self.assertEqual(lone_greeting({"result": [{"word": "सलाम", "conf": 0.5}]}), "")


class Audio(unittest.TestCase):
    def test_silence_gives_nothing(self):
        self.assertIsNone(endpoint(iter([np.zeros(BLOCK, np.float32)] * 100)))

    def test_stops_after_pause(self):
        quiet = np.full(BLOCK, 0.001, np.float32)
        loud = np.full(BLOCK, 0.1, np.float32)
        blocks = [quiet] * 3 + [loud] * 10 + [quiet] * 100
        self.assertEqual(len(endpoint(iter(blocks))), BLOCK * 33)


class Sentences(unittest.TestCase):
    def test_split(self):
        got = list(split_sentences(iter(["Drink 1.", "5 litres. Rest", " well! आराम करें।", "ठीक"])))
        self.assertEqual(got, ["Drink 1.5 litres.", "Rest well!", "आराम करें।", "ठीक"])


if __name__ == "__main__":
    unittest.main()
