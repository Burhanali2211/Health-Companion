import tempfile
import unittest
from pathlib import Path

from assistant.brain import history
from assistant.brain.answers import find
from assistant.brain.llm import limit
from assistant.brain.textnorm import romanize


class Topics(unittest.TestCase):
    def test_common_health_topics_have_checked_answers(self):
        for q in ["mujhe sugar hai kya khana chahiye", "meri maa ko thyroid hai", "मेरा बीपी बढ़ा हुआ है",
                  "kamar mein dard hai", "daant mein dard", "mujhe kabz hai", "khoon ki kami ke liye kya khayein",
                  "chakkar aa rahe hain", "period mein dard hota hai", "peshab mein jalan hai",
                  "wajan kaise kam karein", "bachche ko bhookh nahi lagti", "mujhe gusse par control nahi rehta",
                  "doodh peene ke fayde kya hain", "pitaji ko raat mein baar baar peshab aata hai", "haath jal gaya", "chillai kalan mein kya dhyan rakhein"]:
            answer = find(q, "hi")
            self.assertIsNotNone(answer, q)
            self.assertFalse(answer.emergency, q)

    def test_gas_and_smoke_are_emergencies(self):
        for q in ["gas leak ho rahi hai", "kangri ke dhuen se chakkar aa rahe hain"]:
            self.assertTrue(find(q, "hi").emergency, q)


class Hinglish(unittest.TestCase):
    def test_everyday_spelling(self):
        self.assertEqual(romanize("थायराइड में डाइट और एक्सरसाइज़ करें"), "thyroid mein diet aur exercise karein")
        self.assertEqual(romanize("अच्छे बच्चे कुछ ज़्यादा लें"), "achhe bachche kuch zyada lein")


class Length(unittest.TestCase):
    def test_reply_stops_after_three_sentences(self):
        self.assertEqual(list(limit(iter("abcde"), 3)), ["a", "b", "c"])


class SavedChats(unittest.TestCase):
    def test_save_list_load_delete(self):
        with tempfile.TemporaryDirectory() as folder:
            store = history.Store(Path(folder))
            messages = [["user", "sar mein dard", ""], ["bot", "Paani piyein.", "Health guide"]]
            chat = store.save(None, messages)
            self.assertEqual(store.save(chat, messages), chat)
            self.assertEqual([(c[0], c[1]) for c in store.chats()], [(chat, "sar mein dard")])
            self.assertEqual(store.load(chat), messages)
            (Path(folder) / "broken.json").write_text("{", encoding="utf-8")
            self.assertEqual(len(store.chats()), 1)
            store.delete(chat)
            self.assertEqual(store.chats(), [])


if __name__ == "__main__":
    unittest.main()
