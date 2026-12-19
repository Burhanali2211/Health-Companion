"""The touch keyboard, and a microphone that is not plugged in."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import Qt  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from assistant import app  # noqa: E402
from assistant.brain import profile  # noqa: E402
from assistant.voice import recorder  # noqa: E402


class Screen(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        patch = mock.patch.dict(os.environ, {"CHILLAI_PROFILE": str(Path(folder.name) / "p.json"),
                                             "CHILLAI_MIC": "1"})
        patch.start()
        self.addCleanup(patch.stop)
        self.qt = QApplication.instance() or QApplication([])
        with mock.patch.object(app.Window, "_warm_up", lambda self: None):
            self.window = app.Window()
        self.window.store.save = lambda *a: "x"
        self.window.resize(1024, 600)
        self.window.show()
        self.window.ready = True
        self.window.set_state("idle")
        self.addCleanup(self.window.close)

    def tap(self, box):
        QTest.mouseClick(box, Qt.MouseButton.LeftButton)

    def test_tapping_the_text_box_brings_up_the_keyboard(self):
        keys = self.window.keyboard
        self.assertTrue(keys.isHidden())
        self.tap(self.window.input)
        self.assertFalse(keys.isHidden())
        self.assertEqual(keys.geometry().bottom(), self.window.height() - 1)
        self.assertEqual(keys.width(), 1024)
        self.assertLess(keys.height(), 420)
        for letter in "tap":
            keys.type(letter)
        keys.backspace()
        self.assertEqual(self.window.input.text(), "ta")

    def test_enter_sends_and_closes(self):
        sent = []
        self.window.ask = lambda text, *a: sent.append(text)
        self.tap(self.window.input)
        self.window.keyboard.type("مےٚ چھُ تپ")
        self.window.keyboard.enter.click()
        self.assertEqual(sent, ["مےٚ چھُ تپ"])
        self.assertTrue(self.window.keyboard.isHidden())

    def test_a_name_with_a_space_can_be_typed(self):
        self.window.open_settings()
        self.tap(self.window.settings.name)
        for letter in "Abdul Gani":
            self.window.keyboard.type(letter)
        self.assertEqual(self.window.settings.name.text(), "Abdul Gani")
        self.assertEqual(profile.current(profile.load())["name"], "Abdul Gani")
        self.window.settings.leave()
        self.assertTrue(self.window.keyboard.isHidden())

    def test_no_microphone_means_no_recording(self):
        os.environ["CHILLAI_MIC"] = "0"
        self.window.check_mic()
        self.assertEqual(self.window.talk_button.state, "nomic")
        self.assertFalse(self.window.koshur_button.isEnabled())
        self.assertFalse(self.window.hint.isHidden())
        with mock.patch.object(recorder, "record", side_effect=AssertionError("must not record")):
            self.window.talk_button.click()
            self.window.talk_koshur()
        self.assertEqual(self.window.state, "idle")
        os.environ["CHILLAI_MIC"] = "1"
        self.window.check_mic()
        self.assertEqual(self.window.talk_button.state, "idle")
        self.assertTrue(self.window.hint.isHidden())


class Detect(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "reads the Linux sound cards")
    def test_only_a_card_that_can_record_counts(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, {"CHILLAI_MIC": ""}):
            (Path(folder) / "card0" / "pcm0p").mkdir(parents=True)
            self.assertFalse(recorder.connected(folder))
            (Path(folder) / "card2" / "pcm0c").mkdir(parents=True)
            self.assertTrue(recorder.connected(folder))
