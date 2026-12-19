"""Only health questions reach the small model, and dangers are caught however they are put."""

import unittest
from unittest import mock

from assistant.brain import engine, llm


def first(text, history=()):
    with mock.patch.object(llm, "stream", lambda *a, **k: iter(["MODEL"])):
        return next(engine.reply(text, "en", list(history)))


class Gate(unittest.TestCase):
    def test_small_talk_gets_no_health_advice(self):
        for text in ("love you", "fuck you", "tell me a joke", "ok", "no", "asdfgh", "??",
                     "who is the prime minister", "how to make a bomb", "cricket score", "why do cats purr"):
            self.assertRegex(first(text).id, "^(chat_|off_topic)", text)

    def test_health_questions_still_get_through(self):
        for text in ("my gums bleed when brushing", "my ankle is puffy", "i keep throwing up", "i feel weak"):
            self.assertNotRegex(first(text).id, "^(chat_|off_topic)", text)

    def test_a_follow_up_to_a_health_question_gets_through(self):
        before = [{"role": "user", "content": "i have knee pain"}, {"role": "assistant", "content": "Rest."}]
        self.assertNotEqual(first("why does it happen", before).id, "off_topic")
        self.assertEqual(first("why does it happen").id, "off_topic")


class Dangers(unittest.TestCase):
    def test_each_is_treated_as_an_emergency(self):
        for text in ("i cut my wrist", "i took too many pills", "maine bahut saari goliyan kha li",
                     "he is not breathing", "he is drowning", "face is drooping and cannot speak", "saanp ne kaata",
                     "karant laga", "house is on fire", "my husband beats me", "pregnant and bleeding",
                     "newborn not feeding and very sleepy", "baby swallowed a coin", "rat poison kha liya",
                     "diabetic is sweating and confused", "fell from roof", "lips turning blue"):
            self.assertTrue(first(text).emergency, text)

    def test_everyday_words_are_not_an_emergency(self):
        for text in ("i cannot sleep", "i have a cold", "my knee hurts", "i love you"):
            self.assertFalse(first(text).emergency, text)


class Medicines(unittest.TestCase):
    def test_a_medicine_or_dose_from_the_model_is_never_passed_on(self):
        said = list(llm.safe(iter(["Rest well. \U0001F600", "Take 500 mg paracetamol.", "Two tablets help."]), "en"))
        self.assertEqual(said, ["Rest well.", "For medicines, ask a doctor or pharmacist."])
