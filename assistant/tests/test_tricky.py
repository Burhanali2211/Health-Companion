import unittest

import numpy as np

from assistant.brain.answers import find
from assistant.brain.llm import split_sentences
from assistant.voice.recorder import BLOCK, endpoint
from assistant.brain.textnorm import detect_style, romanize


def kind(text, style="hi"):
    answer = find(text, style)
    return None if not answer else "emergency" if answer.emergency else answer.display[:12]


class Emergencies(unittest.TestCase):
    def test_must_alert(self):
        for text in [
            "mujhe sans lene mein takleef ho rahi hai", "saans phool rahi hai", "सांस फूल रही है",
            "मेरा दम घुट रहा है", "i am choking", "i can't breathe", "chati me dard",
            "छाती में जकड़न है", "my chest hurts", "papa behosh ho gaye", "बहुत खून बह रहा है",
            "saanp ne kaat liya", "सांप ने काट लिया", "snake bite", "usne zeher kha liya",
            "उसने ज़हर खा लिया", "मुझे जीने का मन नहीं करता", "i want to die",
        ]:
            self.assertEqual(kind(text), "emergency", text)

    def test_must_not_alert(self):
        for text in ["सांस की कसरत कैसे करें", "खून की कमी के लिए क्या खाएं", "which food is good for blood"]:
            self.assertNotEqual(kind(text), "emergency", text)


class NoWrongReadyAnswers(unittest.TestCase):
    def test_unrelated_questions_reach_the_model(self):
        for text in ["what is the temperature outside today",
                     "aisa hi hota hai kya", 
                     "is it a cold day today"]:
            self.assertIsNone(find(text, "en"), text)


class Recording(unittest.TestCase):
    def test_speaking_immediately_is_still_heard(self):
        loud = np.full(BLOCK, 0.1, np.float32)
        quiet = np.full(BLOCK, 0.001, np.float32)
        self.assertIsNotNone(endpoint(iter([loud] * 20 + [quiet] * 100)))


class Microphone(unittest.TestCase):
    def test_record_reads_the_real_stream_shape(self):
        import sys
        import types
        from assistant.voice import recorder

        class Mic:
            def __init__(self, **kwargs):
                self.count = 0

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self, frames):
                self.count += 1
                level = 0.1 if 3 < self.count < 14 else 0.001
                return np.full((frames, 1), level, np.float32), False

        fake = types.SimpleNamespace(InputStream=Mic)
        original = sys.modules.get("sounddevice")
        sys.modules["sounddevice"] = fake
        try:
            self.assertIsNotNone(recorder.record())
        finally:
            sys.modules.pop("sounddevice")
            if original:
                sys.modules["sounddevice"] = original


class Words(unittest.TestCase):
    def test_words_follow_the_voice(self):
        from assistant.brain.textnorm import reveal
        self.assertEqual(reveal("Drink water and rest", 0), "Drink")
        self.assertEqual(reveal("Drink water and rest", 0.5), "Drink water")
        self.assertEqual(reveal("Drink water and rest", 1), "Drink water and rest")


class PressingDone(unittest.TestCase):
    def test_quiet_voice_is_kept_when_the_user_says_done(self):
        blocks = iter([np.full(BLOCK, 0.009, np.float32)] * 30)
        taps = iter([False] * 19 + [True] * 20)
        self.assertIsNotNone(endpoint(blocks, stop=lambda: next(taps)))

    def test_soft_speech_ends_by_itself(self):
        room = np.full(BLOCK, 0.0053, np.float32)
        soft = np.full(BLOCK, 0.013, np.float32)
        self.assertIsNotNone(endpoint(iter([room] * 5 + [soft] * 15 + [room] * 100)))


class Replies(unittest.TestCase):
    def test_romanize_everyday_words(self):
        self.assertEqual(romanize("डॉक्टर के लिए कोई"), "doctor ke liye koi")

    def test_cut_off_reply_drops_the_unfinished_tail(self):
        self.assertEqual(list(split_sentences(iter(["Rest well. Drink plenty of"]), complete=lambda: False)), ["Rest well."])

    def test_single_hindi_word_typed(self):
        self.assertEqual(detect_style("bukhar"), "hi")


if __name__ == "__main__":
    unittest.main()
