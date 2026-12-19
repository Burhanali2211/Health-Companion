"""Every fixed word on the main screen, the guide and the settings, in each language.

The Kashmiri has not been checked by a native speaker.
"""

from ..brain.kashmiri import plain_script
from ..brain.season import banner, season

HOME = {
    "en": {"rail": ("Chat", "Exercise", "History", "New", "Guide", "SOS", "Profile"),
           "hello": "Salaam! Your health companion for Kashmir's winter",
           "cards": (("Speak Kashmiri", "Or Hindi, English"), ("Exercises", "Neck, back, knees"),
                     ("Winter care", "Stay warm and well"), ("Emergency 108", "I am not a doctor")),
           "chips": ("What is harissa?", "Kangri safety", "I cannot sleep"),
           "type": "Type, or tap the mic", "stop": "Stop", "cancel": "Cancel",
           "history": "Previous chats", "empty": "No saved chats yet. Ask a question and it appears here."},
    "ks": {"rail": ("کَتھ", "کسرت", "پرٛانہِ", "نٔو", "گایڈ", "SOS", "پروفائل"),
           "hello": "السلام علیکم! کٲشرِ وَندٕ خٲطرٕ تُہُنٛد صِحت ساتھی",
           "cards": (("کٲشُر بولِو", "ہِندی، انگریزی تہِ"), ("کسرت", "گردن، کمر، کوٹھۍ"),
                     ("وَندٕچ دیکھ بال", "گَرٕم روٗزِو"), ("ایمرجنسی 108", "بہٕ چھُس نہٕ ڈاکٹر")),
           "chips": ("ہریسہ کیا چھُ؟", "کانٛگٕر احتیاط", "نِنٛدٕر چھَنہٕ یِوان"),
           "type": "لیٖکھِو، یا مایک دبٲوِو", "stop": "ٹھہرِو", "cancel": "ترٛٲوِو",
           "history": "پرٛانہِ کَتھہٕ", "empty": "وُنہِ چھَنہٕ کانٛہہ کَتھ۔ سوال پرٛژھِو۔"},
}
HOME["hi"] = {**HOME["en"], "type": "Likhiye, ya mic dabayein", "history": "Purani baatein",
              "empty": "Abhi koi baat nahi. Sawal poochiye."}
NO_MIC = {"en": "Mic is not connected. Plug it in, or type your question.",
          "hi": "Mic juda nahi hai. Mic lagayein, ya likh kar poochein.",
          "ks": plain_script("مایک چھُنہٕ لَگِتھ۔ مایک لَگٲوِو، یا لیٖکھِتھ پرٛژھِو۔")}
HINTS_KS = {"loading": "تیار گژھان…", "idle": "", "listening": "وَنِو، پَتہٕ دبٲوِو مایک", "thinking": "جواب ژھاران…",
            "speaking": "جواب", "opening": "مایک کھُلان… اَکھ مِنٹ"}


def home(language: str) -> dict:
    words = HOME.get(language, HOME["en"])
    if language != "ks":
        return words
    return {key: (plain_script(value) if isinstance(value, str) else
                  tuple(tuple(map(plain_script, v)) if isinstance(v, tuple) else plain_script(v) for v in value))
            for key, value in words.items()}


def season_line(language: str, today=None) -> str:
    if language != "ks":
        return banner(language, today)
    name, number = season(today)
    if name == "before":
        return plain_script("چِلے کلان پگاہ شُروع" if number == 1 else f"چِلے کلان {number} دۄہن منٛز شُروع")
    title, length = {"kalan": ("چِلے کلان", 40), "khurd": ("چِلہ خورد", 20), "bachha": ("چِلہ بَچہ", 10)}[name]
    return plain_script(f"{title}: دۄہ {number} / {max(length, number)}")


# the guide: step -> (title, what it does)
GUIDE_KS = {
    "talk_button": ("مایک", "دبٲوِو، سوال وَنِو، بیٚیہِ دبٲوِو۔"),
    "koshur_button": ("کٲشُر بٹن", "کٲشِر پٲٹھۍ پرٛژھنہٕ خٲطرٕ۔"),
    "input": ("لیٖکھِو", "سوال لیٖکھِو تہٕ اینٹر دبٲوِو۔"),
    "exercise_button": ("کسرت", "دودٕچ جاے ژٲرِو تہٕ کسرت کٔرِو۔"),
    "language_button": ("زَبان", "کٲشُر، ہِندی یا انگریزی۔"),
    "history_button": ("پرٛانہِ کَتھہٕ", "پرٛانہِ کَتھہٕ تہٕ نٔو کَتھ۔"),
    "sos_button": ("ایمرجنسی", "108 پٮ۪ٹھ فون کرنہٕ خٲطرٕ۔"),
    None: ("شُروع کٔرِو", "بہٕ چھُس نہٕ ڈاکٹر، مگر مدد کَرہٕ۔"),
}
GUIDE_BUTTONS = {
    "ks": {"start": "شُروع", "next": "برونٛہہ", "back": "پوٚت", "skip": "ترٛٲوِو", "begin": "شُروع کٔرِو",
           "on": "آواز چالو", "off": "آواز بند"},
    "en": {"start": "Start", "next": "Next", "back": "Back", "skip": "Skip guide", "begin": "Let's begin",
           "on": "Sound on", "off": "Sound off"},
}

SETTINGS = {
    "en": {"title": "Profile and settings", "person": "Who", "add": "Add person", "remove": "Remove",
           "name": "Name (optional)", "person_n": "Person {}", "age": "Age", "unknown": "not set",
           "health": "Any of these?", "language": "Language", "guide": "Guide at start", "music": "Music",
           "on": "On", "off": "Off", "done": "Done",
           "private": "Saved only on this device. Exercise choices are general guidance, not medical advice.",
           "conditions": ("Knee pain", "Back pain", "Neck pain", "Shoulder pain", "Dizziness", "BP or heart",
                          "Pregnant"),
           "skipped": "Left out for you: {}", "doctor": "Ask your doctor before you exercise."},
    "hi": {"title": "Profile aur settings", "person": "Kaun", "add": "Naya vyakti", "remove": "Hatayein",
           "name": "Naam (zaroori nahi)", "person_n": "Vyakti {}", "age": "Umar", "unknown": "nahi batayi",
           "health": "Inmein se kuch hai?", "language": "Bhasha", "guide": "Shuru mein guide", "music": "Music",
           "on": "Chalu", "off": "Band", "done": "Ho gaya",
           "private": "Sirf isi device par rehta hai. Yeh salah aam jaankari hai, doctor ki salah nahi.",
           "conditions": ("Ghutne ka dard", "Kamar dard", "Gardan dard", "Kandhe ka dard", "Chakkar", "BP ya dil",
                          "Pregnancy"),
           "skipped": "Aapke liye hataayi gayi: {}", "doctor": "Kasrat se pehle doctor se poochein."},
    "ks": {"title": "پروفائل تہٕ سیٹِنگ", "person": "کُس", "add": "نٔو نَفَر", "remove": "کَڈِو",
           "name": "ناو", "person_n": "نَفَر {}", "age": "وٲنٛس", "unknown": "وَنِو",
           "health": "کانٛہہ تکلیٖف؟", "language": "زَبان", "guide": "گایڈ", "music": "موسیقی",
           "on": "چالو", "off": "بند", "done": "تیار",
           "private": "صِرف یَتھ مِشیٖنہِ منٛز۔ یہ چھُ نہٕ ڈاکٹری صلاح۔",
           "conditions": ("کوٹھیٚن دود", "کمر دود", "گردن دود", "پھیٚکیٚن دود", "کَلہٕ گیر", "بی پی، دِل",
                          "حمل"),
           "skipped": "یِم کسرت ترٛٲوِ: {}", "doctor": "کسرت برونٛہہ پرٛژھِو ڈاکٹرس۔"},
}


def settings_words(language: str) -> dict:
    words = SETTINGS.get(language, SETTINGS["en"])
    if language != "ks":
        return words
    return {k: plain_script(v) if isinstance(v, str) else tuple(map(plain_script, v)) for k, v in words.items()}
