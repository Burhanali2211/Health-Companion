"""The microphone, and staying in Kashmiri once it is chosen."""

import unittest

import numpy as np

from assistant.brain import answers
from assistant.voice import kspeech, recorder


def blocks(*levels):
    rng = np.random.default_rng(1)
    for level in levels:
        yield (rng.standard_normal(recorder.BLOCK) * level).astype(np.float32)


class Mic(unittest.TestCase):
    def test_silence_while_the_mic_wakes_is_ignored(self):
        heard = []
        kept = recorder.endpoint(blocks(0, 0, 0, .01, .2, .2, .2, *[.01] * 40), on_level=heard.append)
        self.assertIsNotNone(kept)
        self.assertLess(len(kept), 30 * recorder.BLOCK)  # it noticed that the speaker had stopped
        self.assertGreater(heard[0], 0)

    def test_a_room_with_nobody_speaking_is_not_speech(self):
        self.assertIsNone(recorder.endpoint(blocks(0, 0, *[.01] * 90)))

    def test_letters_that_sound_the_same_are_the_same(self):
        self.assertEqual(kspeech.skeleton("ذُکام"), kspeech.skeleton("زُکام"))


class KashmiriStays(unittest.TestCase):
    def test_another_language_is_answered_in_kashmiri_when_chosen(self):
        chosen = answers.find("I have a headache", "hi", koshur=True)
        self.assertEqual(chosen.id, "headache")
        self.assertRegex(chosen.display, "[\\u0600-\\u06ff]")
        self.assertNotRegex(answers.find("I have a headache", "en").display, "[\\u0600-\\u06ff]")

    def test_what_is_not_understood_stays_in_kashmiri(self):
        self.assertEqual(answers.find("tell me about the moon landing", "en", koshur=True).id, "koshur_unknown")
