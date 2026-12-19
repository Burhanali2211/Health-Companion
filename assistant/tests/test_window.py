"""Minimize and full screen are reachable from every screen, since full screen has no title bar."""

import os
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication  # noqa: E402

from assistant import app  # noqa: E402


class WindowButtons(unittest.TestCase):
    def setUp(self):
        self.qt = QApplication.instance() or QApplication([])
        with mock.patch.object(app.Window, "_warm_up", lambda self: None):
            self.window = app.Window()
        self.window.store.save = lambda *a: "x"
        self.window.resize(1024, 600)
        self.window.show()
        self.qt.processEvents()

    def tearDown(self):
        self.window.close()

    def top_right(self, screen):
        self.qt.processEvents()
        shown = [b for pair in self.window.screen_buttons for b in pair if b.isVisible() and screen.isAncestorOf(b)]
        self.assertEqual([b.accessibleName() for b in shown], ["Minimize", "Full screen"])
        for button in shown:
            corner = button.mapTo(self.window, button.rect().topRight())
            self.assertGreater(corner.x(), self.window.width() - 160)  # the main screen also has Close beside them
            self.assertLess(corner.y(), 30)
        return shown

    def test_on_the_main_screen_the_coach_and_the_tour(self):
        self.top_right(self.window.centralWidget())
        self.window.open_coach()
        self.top_right(self.window.coach)
        self.window.coach.leave()
        self.window.intro.open()
        self.top_right(self.window.intro)
        self.window.intro.finish()

    def test_they_do_what_they_say(self):
        smaller, full = self.top_right(self.window.centralWidget())
        full.click()
        self.qt.processEvents()
        self.assertTrue(self.window.isFullScreen())
        full.click()
        self.qt.processEvents()
        self.assertFalse(self.window.isFullScreen())
        smaller.click()
        self.qt.processEvents()
        self.assertTrue(self.window.isMinimized())
