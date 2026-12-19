"""The start screen and the guided tour of the controls."""

import os
import unittest

from assistant.voice import tts

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtWidgets import QApplication
except ImportError:  # no screen toolkit here
    QApplication = None


@unittest.skipIf(QApplication is None, "PyQt6 is not installed")
class Intro(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from assistant import app

        cls.qt = QApplication.instance() or QApplication([])
        cls.qt.setStyleSheet(app.STYLE)
        cls.app = app

    def setUp(self):
        warm = self.app.Window._warm_up
        self.app.Window._warm_up = lambda window: None
        self.addCleanup(setattr, self.app.Window, "_warm_up", warm)
        self.window = self.app.Window()
        self.window.resize(1024, 600)
        self.window.show()
        self.qt.processEvents()
        self.addCleanup(self.window.close)
        self.intro = self.window.intro
        self.said = []
        self.window.coach.voice.say = lambda clip, style, wait=False: self.said.append((clip, style))
        self.intro.music.start = lambda: None  # no sound card in a test

    def test_waits_for_start(self):
        self.assertTrue(self.intro.isHidden())  # only the real launch opens it
        self.intro.open()
        self.assertFalse(self.intro.isHidden())
        self.assertEqual(self.intro.step, -1)

    def test_start_walks_through_every_control_and_ends_in_the_app(self):
        self.intro.open()
        seen = []
        self.intro.next()
        while not self.intro.isHidden():
            seen.append(self.intro.title)
            card = self.intro.card_rect()
            self.assertTrue(self.intro.rect().contains(card.toAlignedRect()), self.intro.title)
            target = self.intro.target_rect()
            if target is not None:
                self.assertFalse(card.intersects(target), self.intro.title)  # never covers what it explains
            self.intro.next()
            self.assertLess(len(seen), 20)
        for word in ("Speak", "Type", "Exercise", "SOS"):
            self.assertTrue(any(word in title for title in seen), word)

    def test_kashmiri_voice_guides_every_step(self):
        self.intro.open()
        self.assertEqual(self.said, [])  # the music has a moment to itself
        while self.intro.clock < 4:
            self.intro._tick()
        self.assertEqual(self.said, [("intro_welcome", "ks")])
        self.intro.next()
        while not self.intro.isHidden():
            self.intro.next()
        clips = [clip for clip, _ in self.said]
        self.assertEqual(len(clips), len(set(clips)))  # each step says its own line
        for clip in clips:
            self.assertTrue(tts.has_clip(clip), clip)

    def test_sound_can_be_turned_off(self):
        self.intro.open()
        self.intro.sound_button.click()
        del self.said[:]
        self.intro.next()
        self.assertEqual(self.said, [])

    def test_skip_and_replay(self):
        self.intro.open()
        self.intro.next()
        self.window.escape()
        self.assertTrue(self.intro.isHidden())
        self.window.guide_button.click()
        self.assertEqual(self.intro.step, 0)


if __name__ == "__main__":
    unittest.main()
