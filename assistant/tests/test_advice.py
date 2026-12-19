"""Advice is not repeated, and exercise is not offered for everything."""

import unittest

from assistant.brain import exercise, llm


class Doctor(unittest.TestCase):
    def test_said_once_at_most(self):
        lines = ["Drink water.", "See a doctor.", "Rest well.", "Visit a doctor soon."]
        self.assertEqual(list(llm.once_about_the_doctor(lines, [])), lines[:3])

    def test_not_again_later_in_the_conversation(self):
        history = [{"role": "assistant", "content": "See a doctor."}]
        self.assertEqual(list(llm.once_about_the_doctor(["Rest.", "See a doctor."], history)), ["Rest."])

    def test_never_answers_with_nothing(self):
        history = [{"role": "assistant", "content": "See a doctor."}]
        self.assertEqual(list(llm.once_about_the_doctor(["Please see a doctor."], history)), ["Please see a doctor."])


class Exercise(unittest.TestCase):
    def test_only_for_aches_and_stiffness(self):
        for answer in ("headache", "fever", "stress", "eyes", "chilblains", "cramp", "winter"):
            self.assertNotIn(answer, exercise.SUGGEST)


if __name__ == "__main__":
    unittest.main()


class CalmStomachReplies(unittest.TestCase):
    def test_everyday_stomach_trouble_does_not_talk_about_blood(self):
        from assistant.brain import answers

        for said in ("stomach pain", "constipation", "i have diarrhoea", "vomiting", "indigestion"):
            found = answers.find(said, "en")
            if found:
                self.assertNotRegex(found.display.lower(), "blood|stool", said)

    def test_someone_who_reports_blood_is_told_to_see_a_doctor(self):
        from assistant.brain import answers

        for said in ("there is blood in my stool", "vomiting blood", "stool me khoon aa raha hai"):
            self.assertEqual(answers.find(said, "en").id, "blood_seen", said)


from assistant.brain import answers  # noqa: E402


class Thirst(unittest.TestCase):
    """Frequent thirst can be diabetes, so it must not be left to the small model."""

    def test_asked_in_each_language(self):
        for text, style in (("daadi ko raat mein baar baar pyaas lagti hai", "hi"),
                            ("दादी को रात में बार बार प्यास लगती है, क्यों?", "hi"),
                            ("why is my grandmother so thirsty at night", "en"),
                            ("me chi baar baar treish lagaan", "hi")):
            found = answers.find(text, style)
            self.assertEqual(found.id, "thirst", text)

    def test_no_thirst_is_something_else(self):
        found = answers.find("mujhe pyaas nahi lagti", "hi")
        self.assertNotEqual(found and found.id, "thirst")
