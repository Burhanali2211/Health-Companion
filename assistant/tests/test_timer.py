"""The exercise timer changes colour as the time runs."""

import unittest

from PyQt6.QtGui import QColor

from assistant.ui.coach import ALERT, time_colour


class TimerColours(unittest.TestCase):
    def test_green_then_blue_then_amber_then_red(self):
        hue = lambda share, seconds: QColor(time_colour(share, seconds)).name()
        self.assertEqual(hue(1.0, 45), "#2f9e6e")
        self.assertEqual(hue(.5, 22), "#3b6ea8")
        self.assertEqual(hue(.25, 11), "#d9901c")
        self.assertEqual(time_colour(.06, 3), ALERT)

    def test_it_blends_without_jumping(self):
        last = QColor(time_colour(1.0, 99))
        for step in range(99, -1, -1):
            now = QColor(time_colour(step / 100, 99))
            self.assertLess(sum(abs(a - b) for a, b in zip(now.getRgb()[:3], last.getRgb()[:3])), 40, step)
            last = now
