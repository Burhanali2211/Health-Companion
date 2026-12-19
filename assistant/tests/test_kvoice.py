"""Kashmiri replies are played from sound files. No speaker or microphone needed."""

import tempfile
import unittest
import wave
from pathlib import Path
from unittest import mock

import numpy as np

from assistant.brain import engine
from assistant.voice import tts
from tools import kashmiri_voice


class Clips(unittest.TestCase):
    def test_a_clip_is_saved_trimmed_and_read_back(self):
        rate = 22050
        tone = 0.2 * np.sin(np.arange(rate) * 0.1).astype(np.float32)
        silence = np.zeros(rate, np.float32)
        kept = kashmiri_voice.trim(np.concatenate([silence, tone, silence]), rate)
        self.assertLess(len(kept), 1.5 * rate)
        self.assertGreaterEqual(len(kept), rate)
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(tts, "CLIPS", Path(folder)):
            self.assertFalse(tts.has_clip("headache"))
            kashmiri_voice.save(Path(folder) / "headache.wav", kept, rate)
            self.assertTrue(tts.has_clip("headache"))
            (samples, got_rate), = tts.Speaker().synthesize("headache", "ks")
            self.assertEqual((len(samples), got_rate), (len(kept), rate))

    def test_silence_is_not_kept(self):
        self.assertEqual(len(kashmiri_voice.trim(np.zeros(1000, np.float32), 22050)), 0)

    def test_the_answer_says_which_clip_it_needs(self):
        self.assertEqual(next(iter(engine.reply("me chu kalas dod", "hi", []))).id, "headache")

    @unittest.skipUnless((kashmiri_voice.ROOT / "docs").is_dir(), "the meanings are only on the laptop")
    def test_every_line_to_record_has_a_meaning(self):
        for answer_id, _, meaning in kashmiri_voice.lines():
            with self.subTest(answer=answer_id):
                self.assertTrue(meaning)

    def test_every_reply_has_a_voice(self):
        for answer_id, _, _ in kashmiri_voice.lines():
            with self.subTest(answer=answer_id):
                self.assertTrue(tts.has_clip(answer_id))
                (samples, rate), = tts.Speaker().synthesize(answer_id, "ks")
                self.assertTrue(0.5 < len(samples) / rate < 30)


if __name__ == "__main__":
    unittest.main()
