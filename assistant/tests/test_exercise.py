import math
import os
import unittest

from assistant.brain import exercise


class Plans(unittest.TestCase):
    def test_every_routine_lasts_exactly_the_chosen_time(self):
        for routine in exercise.ROUTINES:
            for minutes in exercise.DURATIONS:
                steps = exercise.build(routine.id, minutes)
                self.assertEqual(sum(s.seconds for s in steps), minutes * 60)
                self.assertEqual([s.phase for s in steps[:2]], ["ready", "work"])

    def test_every_move_is_complete(self):
        for routine in exercise.ROUTINES:
            self.assertGreaterEqual(len(routine.moves), 6)
            for move in routine.moves:
                self.assertTrue(all((move.name, move.name_hi, move.hi, move.speech, move.en)), move.name)
                self.assertIn(move.figure, ("front", "side", "face", "hand"))
                self.assertTrue(move.frames, move.name)


class Languages(unittest.TestCase):
    """Every move must be shown and said in Kashmiri too."""

    def test_every_move_has_kashmiri_words_and_a_voice_clip(self):
        from assistant.brain import exercise_ks
        from assistant.voice import tts

        for routine in exercise.ROUTINES:
            for move in routine.moves:
                self.assertIn(move.name, exercise_ks.MOVES)
                slug = "ex_" + "_".join("".join(c if c.isalpha() else " " for c in move.name.lower()).split())
                self.assertTrue(tts.has_clip(slug), slug)
        for cue in exercise_ks.CUES:
            self.assertTrue(tts.has_clip(f"ex_{cue}"), cue)

    def test_suggestions_point_at_real_routines_and_never_at_emergencies(self):
        import json
        from pathlib import Path

        data = json.loads((Path(exercise.__file__).parents[1] / "data" / "answers.json").read_text(encoding="utf-8"))
        ids = {r.id for r in exercise.ROUTINES}
        emergencies = {a["id"] for a in data.get("emergency", [])}
        for answer, routine in exercise.SUGGEST.items():
            self.assertIn(routine, ids)
            self.assertNotIn(answer, emergencies)


class Timer(unittest.TestCase):
    def test_counts_down_and_moves_on(self):
        session = exercise.Session(exercise.build("neck", 10))
        self.assertEqual(session.tick(7), [])
        self.assertEqual(session.tick(1), ["soon"])
        self.assertEqual(session.tick(6), [])
        self.assertEqual((session.step.phase, session.seconds_left), ("ready", 1))
        self.assertEqual(session.tick(1), ["step"])
        self.assertEqual((session.step.phase, session.seconds_left), ("work", 45))
        self.assertEqual(session.tick(9), ["tip"])
        self.assertEqual(session.tick(14), ["half"])
        self.assertEqual(session.tick(1), [])

    def test_skip_goes_to_the_next_exercise_and_finishes(self):
        session = exercise.Session(exercise.build("legs", 10))
        session.skip()
        self.assertEqual((session.step.phase, session.number), ("ready", 2))
        for _ in range(9):
            session.skip()
        self.assertTrue(session.done)
        self.assertEqual(session.total_left, 0)

    def test_runs_to_the_end(self):
        session = exercise.Session(exercise.build("eyes", 10))
        events = []
        for _ in range(700):
            events += session.tick(1)
        self.assertTrue(session.done)
        self.assertEqual(events.count("done"), 1)


class FigureDrawing(unittest.TestCase):
    """The head must stay joined to the body in every position."""

    def test_neck_never_detaches(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt6.QtGui import QColor
        from PyQt6.QtWidgets import QApplication

        from assistant.ui.figure import PAPER, Figure, pose

        app = QApplication.instance() or QApplication([])
        figure = Figure()
        figure.resize(224, 224)  # one pixel per drawing unit
        figure.scenery = False  # bare paper behind, so a gap at the neck would show
        figure.close = False  # the whole canvas, so that drawing units are pixels
        moves = {m.name: m for r in exercise.ROUTINES for m in r.moves if m.figure in ("front", "side")}
        broken = set()
        for name, move in moves.items():
            for tenth in range(0, 20 * len(move.frames), 2):
                at = pose(move, tenth / 10)
                figure.show_move(move, tenth / 10)
                image = figure.grab().toImage()
                (nx, ny), (hx, hy) = at["neck"], at["head"]
                length = math.hypot(hx - nx, hy - ny)
                for step in range(25):
                    x = nx + (hx - nx) / length * step + 12
                    y = ny + (hy - ny) / length * step + 7
                    if image.pixelColor(round(x), round(y)) == QColor(PAPER):
                        broken.add(name)
        self.assertEqual(broken, set())


class Framing(unittest.TestCase):
    """Head and arm exercises are shown close; leg exercises show the whole body."""

    def test_the_view_fits_the_part_that_moves(self):
        from assistant.ui.figure import WHOLE, view

        moves = {m.name: m for r in exercise.ROUTINES for m in r.moves}
        for name in ("Neck turns", "Neck side stretch", "Chin tuck", "Shoulder shrugs"):
            self.assertLess(view(moves[name]).bottom(), 140, name)  # no lap, no legs
        for name in ("Knee straightening", "Seated march", "Ankle circles", "Sit and stand"):
            self.assertEqual(view(moves[name]), WHOLE, name)
        raised = view(moves["Arm raises"])
        self.assertLess(raised.top(), 0)  # room for the hands overhead
        self.assertLess(raised.bottom(), WHOLE.bottom())


class Motion(unittest.TestCase):
    """Limbs swing from their joints: they never stretch, and nothing jumps between pictures."""

    def test_limbs_keep_their_length_and_move_smoothly(self):
        from assistant.ui.figure import LIMBS, pose

        moves = {m.name: m for r in exercise.ROUTINES for m in r.moves if m.figure in ("front", "side")}
        for name, move in moves.items():
            frames = [pose(move, i / 25) for i in range(25 * 12)]
            for parent, child in LIMBS[move.figure]:
                lengths = [math.dist(f[parent], f[child]) for f in frames]
                key_lengths = [math.dist(pose(move, 0)[parent], pose(move, 0)[child])]
                key_lengths += [math.dist({**_rest(move), **k}[parent], {**_rest(move), **k}[child]) for k in move.frames]
                self.assertGreater(min(lengths), min(key_lengths) * .9, f"{name} {child} shrinks")
                self.assertLess(max(lengths), max(key_lengths) * 1.1, f"{name} {child} stretches")
                jump = max(math.dist(a[child], b[child]) for a, b in zip(frames, frames[1:]))
                self.assertLess(jump, 9, f"{name} {child} jumps")


def _rest(move):
    from assistant.ui.figure import _REST

    return _REST[move.figure]


class Coaching(unittest.TestCase):
    def test_spoken_warnings_leave_the_countdown_clear(self):
        for cue, _, due in exercise.DUE:
            self.assertGreaterEqual(due, exercise.COUNTDOWN + 3, cue)

    def test_each_move_has_every_cue_in_order(self):
        session = exercise.Session(exercise.build("legs", 10))
        heard = []
        for _ in range(exercise.READY + exercise.WORK):
            heard += session.tick(1)
        self.assertEqual(heard, ["soon", "step", "tip", "half", "ten", "last", "step"])

    def test_every_tip_and_advice_exists_in_every_language_with_a_clip(self):
        from assistant.brain import exercise_cues
        from assistant.ui.coach import clip_id
        from assistant.voice import tts

        for routine in exercise.ROUTINES:
            self.assertIn(routine.id, exercise_cues.ADVICE)
            self.assertTrue(tts.has_clip(f"ex_done_{routine.id}"), routine.id)
            for move in routine.moves:
                self.assertEqual(len(exercise_cues.TIPS[move.name]), 4)
                self.assertTrue(tts.has_clip(clip_id(move).replace("ex_", "ex_tip_", 1)), move.name)
        for cue in exercise_cues.CUES:
            self.assertTrue(tts.has_clip(f"ex_{cue}"), cue)


class Countdown(unittest.TestCase):
    def test_beeps_three_two_one_and_go_and_the_music_can_be_switched_off(self):
        try:
            from PyQt6.QtWidgets import QApplication, QWidget
        except ImportError:
            self.skipTest("PyQt6 is not installed")
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from unittest import mock

        from assistant.ui import coach

        qt = QApplication.instance() or QApplication([])
        window = QWidget()
        window.resize(1024, 600)
        screen = coach.Coach(window, mock.Mock(), lambda: None)
        screen.voice.say = lambda *a, **k: None
        heard = []
        with mock.patch.object(coach, "beep", lambda go=False: heard.append("go" if go else "beep")):
            screen.open("en", "neck")
            screen.start(10)
            screen._timer.stop()
            for _ in range(exercise.READY + exercise.WORK):
                screen._last -= 1.0
                screen._tick()
        self.assertEqual(heard, ["beep"] * 3 + ["go"] + ["beep"] * 3 + ["go"])
        self.assertTrue(screen.music_on)
        screen.music_button.click()
        self.assertFalse(screen.music_on)
        screen.leave()
        qt.processEvents()
