"""Every written-out Kashmiri question, spelled well or badly, reaches its checked answer."""

import unittest

from assistant.brain import kashmiri
from assistant.brain.answers import find
from assistant.tests import koshur_cases as cases
from tools import evalset


class Cases(unittest.TestCase):
    def check(self, block: str, emergency: bool):
        for line in block.strip().splitlines():
            question, wanted = line.split("|")
            with self.subTest(question=question):
                answer = find(question, "hi")
                self.assertIsNotNone(answer)
                self.assertEqual((answer.id, answer.emergency), (wanted, emergency))

    def test_questions(self):
        self.check(cases.TUNE, False)

    def test_misspelled(self):
        self.check(cases.MISTAKES, False)
        self.check(cases.MISTAKES_URGENT, True)

    def test_second_set(self):
        self.check(cases.HOLDOUT, False)

    def test_third_set(self):
        self.check(cases.MORE, False)
        self.check(cases.MORE_URGENT, True)

    def test_fourth_set(self):
        self.check(cases.WIDER, False)
        self.check(cases.WIDER_URGENT, True)

    def test_judge_questions(self):
        self.check(cases.JUDGE, False)
        self.check(cases.JUDGE_AGAIN, False)

    def test_kashmiri_line_shows(self):
        from assistant.tests import test_koshur

        names = ("TUNE", "MISTAKES", "HOLDOUT", "MORE", "WIDER", "JUDGE", "JUDGE_AGAIN")
        blocks = [getattr(cases, n) for n in names] + [test_koshur.UNDERSTOOD]
        for line in "\n".join(b.strip() for b in blocks).splitlines():
            question = line.split("|")[0]
            if question != "shukria":  # plain Urdu as well
                with self.subTest(question=question):
                    self.assertTrue(kashmiri.is_kashmiri(question))

    def test_every_answer_has_its_own_kashmiri_line(self):
        for line in (cases.TUNE + cases.HOLDOUT.lstrip() + cases.JUDGE.lstrip()).strip().splitlines():
            self.assertIn(line.split("|")[1], kashmiri.DATA["replies"])

    def test_other_languages_stay_other_languages(self):
        for _, question in evalset.cases(evalset.TUNE) + evalset.cases(evalset.HOLDOUT):
            with self.subTest(question=question):
                self.assertFalse(kashmiri.is_kashmiri(question))


if __name__ == "__main__":
    unittest.main()
