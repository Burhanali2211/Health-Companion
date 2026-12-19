"""Chat answers take the person's age and health into account."""

import unittest
from unittest import mock

from assistant.brain import care, engine, llm, profile
from assistant.voice import tts

OLD = profile.person(age=74)


def ids(text, who, style="hi", history=(), koshur=False):
    return [c.id for c in engine.reply(text, style, list(history), koshur=koshur, who=who)]


class Ready(unittest.TestCase):
    def test_the_line_follows_the_answer(self):
        self.assertEqual(ids("mujhe bukhar hai", OLD), ["fever", "care_older"])
        self.assertEqual(ids("mujhe bukhar hai", profile.person(age=30)), ["fever"])
        self.assertEqual(ids("mujhe bukhar hai", profile.person(age=8))[1], "care_child")
        self.assertEqual(ids("mujhe bukhar hai", profile.person(conditions=["pregnant"]))[1], "care_pregnant")

    def test_no_line_on_greetings_or_emergencies(self):
        everything = profile.person(age=80, conditions=profile.CONDITIONS)
        self.assertEqual(len(ids("namaste", everything)), 1)
        self.assertEqual(len(ids("seene mein bahut dard hai", everything)), 1)

    def test_said_once_in_a_conversation(self):
        said = [{"role": "assistant", "content": care.line("care_older", "hi", False)[1]}]
        self.assertEqual(ids("mujhe bukhar hai", OLD, history=said), ["fever"])

    def test_every_line_has_a_kashmiri_clip(self):
        for name in care.LINES:
            self.assertTrue(tts.has_clip(name), name)


class Model(unittest.TestCase):
    def test_the_model_is_told_age_and_health_but_not_the_name(self):
        about = care.about_me(profile.person("Zoona", 72, ["knee"]), "en")
        self.assertEqual(about, "(I am 72 years old. I have knee pain.) ")
        self.assertEqual(llm._messages("why?", "en", [], about)[-1]["content"], about + "why?")
        self.assertEqual(care.about_me(profile.person("Zoona"), "en"), "")


class Memory(unittest.TestCase):
    def talk(self, count, words="x"):
        return [{"role": ("user", "assistant")[i % 2], "content": f"{i} {words}"} for i in range(count)]

    def test_about_six_exchanges_are_remembered(self):
        self.assertEqual(len(llm.remembered(self.talk(12))), 12)
        for count in range(13, 40):
            kept = llm.remembered(self.talk(count))
            self.assertTrue(9 <= len(kept) <= 12, count)
            self.assertEqual(kept[-1]["content"], f"{count - 1} x")

    def test_long_answers_cannot_push_out_the_instructions(self):
        kept = llm.remembered(self.talk(12, "x" * 1000))
        self.assertLessEqual(sum(len(m["content"]) for m in kept), 3500)
        self.assertTrue(kept)
