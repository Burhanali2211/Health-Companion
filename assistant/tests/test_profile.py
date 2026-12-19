"""Profiles, the Kashmiri default, and exercises left out for a person."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication  # noqa: E402

from assistant import app  # noqa: E402
from assistant.brain import exercise, profile  # noqa: E402
from assistant.voice import kspeech  # noqa: E402


class Saved(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name) / "profile.json"
        patch = mock.patch.dict(os.environ, {"CHILLAI_PROFILE": str(self.file)})
        patch.start()
        self.addCleanup(patch.stop)

    def test_kashmiri_is_the_default(self):
        self.assertEqual(profile.load()["language"], "ks")

    def test_a_damaged_file_does_not_stop_the_app(self):
        for text in ("not json", "[]", '{"people": "x", "current": 9}', '{"people": [], "language": "fr"}'):
            self.file.write_text(text, encoding="utf-8")
            self.assertEqual(profile.current(profile.load())["conditions"], [], text)

    def test_what_is_saved_comes_back(self):
        data = profile.load()
        data["people"].append(profile.person("Amma", 74, ["knee"]))
        data["current"] = 1
        profile.save(data)
        self.assertEqual(profile.current(profile.load()), {"name": "Amma", "age": 74, "conditions": ["knee"]})


class Care(unittest.TestCase):
    def test_exercises_are_left_out_for_the_person(self):
        names = {s.move.name for s in exercise.build("legs", 20, profile.left_out(profile.person(age=74)))}
        self.assertNotIn("Sit and stand", names)
        self.assertIn("Sit and stand", {s.move.name for s in exercise.build("legs", 20)})

    def test_every_routine_keeps_something_even_with_everything_ticked(self):
        avoid = profile.left_out(profile.person(age=90, conditions=profile.CONDITIONS))
        for routine in exercise.ROUTINES:
            kept = [m for m in routine.moves if m.name not in avoid]
            self.assertGreaterEqual(len(kept), 3, routine.id)

    def test_the_rules_name_real_exercises(self):
        real = {m.name for r in exercise.ROUTINES for m in r.moves}
        for names in (*profile.AVOID.values(), profile.AVOID_WHEN_OLDER):
            self.assertLessEqual(set(names), real)


class Screen(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        patch = mock.patch.dict(os.environ, {"CHILLAI_PROFILE": str(Path(folder.name) / "p.json")})
        patch.start()
        self.addCleanup(patch.stop)
        self.qt = QApplication.instance() or QApplication([])
        with mock.patch.object(app.Window, "_warm_up", lambda self: None):
            self.window = app.Window()
        self.window.store.save = lambda *a: "x"
        self.window.resize(1024, 600)
        self.window.show()
        self.addCleanup(self.window.close)

    @unittest.skipUnless(kspeech.available(), "needs the Kashmiri model")
    def test_opens_in_kashmiri_and_the_setting_changes_it(self):
        self.assertEqual(self.window.language(), "ks")
        self.window.open_settings()
        self.window.settings.language_buttons["en"].click()
        self.window.settings.leave()
        self.assertEqual(self.window.language(), "en")
        self.assertEqual(self.window.profile_button.text(), "Profile")

    def test_age_health_and_people_are_kept(self):
        self.window.open_settings()
        screen = self.window.settings
        screen.older.click()
        screen.condition_buttons["knee"].click()
        self.assertEqual(profile.current(profile.load()), {"name": "", "age": 40, "conditions": ["knee"]})
        screen._add()
        self.assertEqual(len(profile.load()["people"]), 2)
        self.assertEqual(profile.current(profile.load())["conditions"], [])
        screen._remove()
        self.assertEqual(len(profile.load()["people"]), 1)
