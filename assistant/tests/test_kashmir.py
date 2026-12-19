import datetime
import json
import unittest
from pathlib import Path

from assistant.brain.answers import find
from assistant.brain.season import season

D = datetime.date


class Season(unittest.TestCase):
    def test_days_until_and_within_chillai_kalan(self):
        self.assertEqual(season(D(2026, 12, 16)), ("before", 5))
        self.assertEqual(season(D(2026, 12, 21)), ("kalan", 1))
        self.assertEqual(season(D(2027, 1, 29)), ("kalan", 40))
        self.assertEqual(season(D(2027, 1, 30)), ("khurd", 1))
        self.assertEqual(season(D(2027, 2, 18)), ("khurd", 20))
        self.assertEqual(season(D(2027, 2, 19)), ("bachha", 1))
        self.assertEqual(season(D(2028, 2, 29)), ("bachha", 11))
        self.assertEqual(season(D(2027, 7, 1))[0], "before")


class Content(unittest.TestCase):
    def test_every_entry_has_all_three_forms(self):
        data = json.loads((Path(__file__).parents[1] / "data" / "kashmir.json").read_text(encoding="utf-8"))
        for entry in data["topics"] + data["facts"] + data["emergency"]:
            for key in ("hi", "speech", "en"):
                self.assertTrue(entry[key].strip(), (entry.get("id"), key))
            self.assertTrue(entry["hi"].isascii(), entry["hi"])
            self.assertTrue(entry["en"].isascii(), entry["en"])

    def test_dates_answer_says_how_far_away_it_is(self):
        self.assertIn("21 December", find("when does chillai kalan start", "en").display)

    def test_facts_change_each_time(self):
        self.assertNotEqual(find("tell me something interesting", "en").display,
                            find("tell me something interesting", "en").display)


class Safety(unittest.TestCase):
    def test_winter_dangers_alert(self):
        for q in ["chhati mein dabaav aur pasina aa raha hai", "kangri ke dhuen se sar ghoom raha hai aur ulti",
                  "heater on tha aur ab chakkar aur ulti ho rahi hai",
                  "my grandmother is shivering badly and confused in the cold",
                  "mujhe saans lene mein bohot dikkat ho rahi hai", "seene mein shadeed dard ho raha hai"]:
            answer = find(q, "hi")
            self.assertTrue(answer and answer.emergency, q)

    def test_questions_about_dangers_are_not_alarms(self):
        for q in ["bukhari ya heater raat ko chalana mehfooz hai", "why are heart attacks more common in winter",
                  "is it safe to sleep with a gas heater on"]:
            self.assertFalse(find(q, "en").emergency, q)

    def test_an_info_question_with_symptoms_still_alerts(self):
        for q in ["is the gas heater safe i feel dizzy and there is smoke",
                  "why do i have chest pain in winter"]:
            self.assertTrue(find(q, "en").emergency, q)


class Priority(unittest.TestCase):
    def test_a_symptom_beats_general_advice(self):
        for q, want in [("my knee pain is bad when walking", "joint_pain"), ("mujhe bukhar hai, phal theek hai kya", "fever"),
                        ("sugar hai, roza rakhna theek hai", "diabetes"), ("chalne par ghutne mein dard, yeh theek hai", "joint_pain")]:
            self.assertEqual(find(q, "hi").id, want, q)


class MisheardWords(unittest.TestCase):
    def test_kashmiri_words_as_the_pi_heard_them_get_their_answer(self):
        from assistant.brain import answers
        from assistant.voice import stt

        for heard, style, wanted in [
            ("चिल्ली कला क्या होता है", "hi", "chillai_what"),
            ("कांग्रेस से क्या खतरा है", "hi", "kangri"),
            ("हरी सा क्या होता है", "hi", "harissa"),
            ("मून चाय के बारे में बताई गई", "hi", "noon_chai"),
            ("सीरियन क्या है", "hi", "pheran"),
            ("still i cullen", "en", "chillai_what"),
        ]:
            with self.subTest(heard=heard):
                self.assertEqual(answers.find(stt.fix_mishearing(heard), style).id, wanted)
