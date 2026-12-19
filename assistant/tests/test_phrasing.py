"""People say where it hurts in many ways. Each must reach the ready answer, not the slow model."""

import unittest

from assistant.brain import answers

WAYS = ("i am having pain in my {} what should i do", "my {} is paining", "my {} hurts", "i have {} pain",
        "there is pain in my {}", "my {} has been aching since morning")
PARTS = {"stomach": "stomach", "head": "headache", "back": "back_pain", "knee": "joint_pain", "tooth": "tooth",
         "ear": "ear", "neck": "neck_pain", "throat": "sore_throat", "leg": "joint_pain", "shoulder": "neck_pain",
         "foot": "joint_pain", "hand": "joint_pain", "lower back": "back_pain"}


class BodyParts(unittest.TestCase):
    def test_every_way_of_saying_it(self):
        for part, wanted in PARTS.items():
            for way in WAYS:
                said = way.format(part)
                with self.subTest(said=said):
                    found = answers.find(said, "en")
                    self.assertEqual(getattr(found, "id", None), wanted)

    def test_hinglish(self):
        for said, wanted in (("mere pet me bahut dard ho raha hai", "stomach"), ("sar mein dard hai", "headache"),
                             ("kaan mein dard hai", "ear"), ("mere pair mein dard hai", "joint_pain")):
            self.assertEqual(getattr(answers.find(said, "hi"), "id", None), wanted, said)

    def test_chest_pain_is_still_an_emergency(self):
        for way in WAYS:
            self.assertTrue(answers.find(way.format("chest"), "en").emergency, way)
