"""Typed Kashmiri (Koshur), as people spell it in Roman letters or write it in script."""

import unittest

from assistant.brain import kashmiri
from assistant.brain.answers import find

# question | checked answer it must reach
UNDERSTOOD = """
me chu kalas dod|headache
mye chu kali dod|headache
meh chhu kalus dod wariyah|headache
me chhu tap|fever
mye chuh taph raath pethe|fever
me chu taaph, be kyah karu|fever
me chi tsaas|cough_cold
mye chhe chaas ti zukaam|cough_cold
me chu yadd dod|stomach
mye chu yed dod|stomach
me cha na nindir yivaan|sleep
mye chhe ne nendar yiwan|sleep
me chu kothen dod|joint_pain
myaanis kwothis chu dod|joint_pain
me chu thari dod|back_pain
me chu dandas dod|tooth
me chu kanas dod|ear
me chhi achh dod|eyes
me chu kal pheraan|dizziness
me chhu wariyah thakun ti kamzori|weakness
me chu wamun yivaan|vomiting
chillai kalan kyah gov|chillai_what
chillai kalan kyah chu|chillai_what
chillai kalan kar shuru gatshi|chillai_dates
chillai kalan pati kyah yiwaan chu|chillai_after
kangri kyah chi|kangri
kangri saet kyah khatra chu|kangri_skin
harissa kyah chu|harissa
noon chai kyah chi|noon_chai
pheran kyah gov|pheran
waray chukha|greeting
tohi chiv waray|greeting
meharbani, shukriya chu|thanks
tsi kus chukh|who
tap chum|fever
wazwan kyah chu|wazwan
nadru kyah gov|nadru
haakh kyah chu|haakh
be chus ne shongith hekaan|sleep
kothyan chum dod|joint_pain
me chu hotis dod|cough_cold
me gov chakar|dizziness
sheen peth kithpaeth pakav|slip
kya haal chu|greeting
bachas chu tap|fever
مےٚ چھُ کلس دود|headache
مے چھُ تپھ|fever
چلہ کلان کیاہ چھُ|chillai_what
कलस छु दोद|headache
मे छु तप|fever
"""

# question | emergency it must raise
URGENT = """
me chu ne shah yiwaan|breathing
shah chus ne yivaan jaldi|breathing
shah hyon chhu mushkil|breathing
me chu seenas dod|chest
wachhas manz chu sakht dod|chest
me chu dilas dod ti aaram chhu ne|chest
su chu behosh gomut|collapse
rath chu ne band gatshaan|collapse
me chu marun yatshaan|selfharm
bi chus ne zinda rozun yatshaan|selfharm
saruph chu tsop dyutmut|poison_bite
kangri manz dih ti me chu kal pheraan|co
مےٚ چھُنہٕ شاہ یِوان|breathing
"""

# ordinary Hindi, Urdu and English must not be taken for Kashmiri
NOT_KASHMIRI = [
    "mujhe sar dard hai",
    "what is chillai kalan",
    "chai peene ke fayde",
    "i have a headache",
    "tai chi for balance",
    "bukhar hai kya karu",
    "मुझे बुखार है",
    "مجھے بخار ہے",
    "what is the gov scheme",
    "please chop the vegetables",
    "kal mera paper hai",
    "doodh pine ke fayde batao",
]


def rows(block):
    return [line.split("|") for line in block.strip().splitlines()]


class Koshur(unittest.TestCase):
    def test_questions_reach_their_checked_answer(self):
        for question, wanted in rows(UNDERSTOOD):
            with self.subTest(question=question):
                answer = find(question, "hi")
                self.assertIsNotNone(answer)
                self.assertEqual((answer.id, answer.emergency), (wanted, False))

    def test_danger_is_raised_as_an_emergency(self):
        for question, wanted in rows(URGENT):
            with self.subTest(question=question):
                answer = find(question, "hi")
                self.assertIsNotNone(answer)
                self.assertEqual((answer.id, answer.emergency), (wanted, True))
                self.assertIn("108", answer.display.splitlines()[0])

    def test_a_kashmiri_question_is_answered_in_kashmiri_only(self):
        for style in ("hi", "en"):
            answer = find("me chu kalas dod", style)
            self.assertEqual(answer.display, kashmiri.reply_line("headache"))

    def test_every_checked_answer_has_its_own_kashmiri_line(self):
        from assistant.brain import answers

        lines = kashmiri.DATA["replies"]
        for data in (answers._DATA, answers._KASHMIR):
            for section in ("emergency", "topics", "common"):
                for entry in data.get(section, []):
                    self.assertIn(entry["id"], lines)

    def test_unknown_kashmiri_says_so_and_never_reaches_the_model(self):
        answer = find("tohi kyazi chiv dilli gatshaan", "hi")
        self.assertIsNotNone(answer)
        self.assertEqual(answer.id, "koshur_unknown")

    def test_other_languages_are_left_alone(self):
        for question in NOT_KASHMIRI:
            with self.subTest(question=question):
                self.assertFalse(kashmiri.is_kashmiri(question))


class OnScreen(unittest.TestCase):
    def test_kashmiri_line_stays_on_its_own_line_while_the_rest_is_spoken(self):
        from assistant.brain.textnorm import reveal

        self.assertEqual(reveal("Vaaray chu.\nAaram karein abhi.", 0.0), "Vaaray chu.\nAaram")
        self.assertEqual(reveal("Vaaray chu.\nAaram karein abhi.", 1.0), "Vaaray chu.\nAaram karein abhi.")

    def test_unknown_kashmiri_still_says_where_to_get_help(self):
        self.assertIn("108", find("tohi kyazi chiv dilli gatshaan", "hi").display)


class ShownText(unittest.TestCase):
    """What is read on screen has no crowding vowel marks and no loose letter shapes."""

    def test_replies_and_exercises_are_plain(self):
        from assistant.brain import exercise_ks

        shown = [kashmiri.reply_line(i) for i in kashmiri.SCRIPT] + [kashmiri.URGENT]
        shown += [t for move in exercise_ks.MOVES.values() for t in move]
        shown += list(exercise_ks.CUES.values()) + list(exercise_ks.SHOWN.values())
        for text in shown:
            self.assertEqual(text, kashmiri.plain_script(text))


if __name__ == "__main__":
    unittest.main()


class EverydayTalk(unittest.TestCase):
    def test_greetings_and_goodbyes_get_their_own_reply(self):
        from assistant.brain import answers

        for said, wanted in (("subah bakhair", "good_morning"), ("shab bakhair", "good_night"),
                             ("bi chus theek", "feeling_good"), ("khuda hafiz", "goodbye"),
                             ("شب بخیر", "good_night"), ("good morning", "good_morning")):
            self.assertEqual(answers.find(said, "hi").id, wanted, said)

    def test_not_fine_is_not_taken_as_fine(self):
        from assistant.brain import answers

        found = answers.find("main theek nahi hoon", "hi")
        self.assertNotEqual(getattr(found, "id", None), "feeling_good")
