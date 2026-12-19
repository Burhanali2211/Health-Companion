"""One extra line under an answer when the person's age or health makes it matter.

Cautious general advice; NOT checked by a doctor. The Kashmiri has not been checked by a native speaker.
Each name has a Kashmiri clip in data/voice_ks.
"""

from .kashmiri import plain_script
from .profile import OLDER

CHILD = 12

# name: (Hinglish on screen, Hindi spoken, English, Kashmiri)
LINES = {
    "care_pregnant": (
        "Aap pregnant hain, isliye koi bhi dawai ya gharelu nuskha doctor se pooch kar hi lein.",
        "आप गर्भवती हैं, इसलिए कोई भी दवाई या घरेलू नुस्खा डॉक्टर से पूछ कर ही लें।",
        "Because you are pregnant, ask your doctor before taking any medicine or home remedy.",
        "حملَس منٛز مہٕ کھیٚیِو کانٛہہ دوا ڈاکٹرَس پرٛژھنہٕ ورٲے۔"),
    "care_child": (
        "Bachche ko koi bhi dawai doctor se pooch kar hi dein.",
        "बच्चे को कोई भी दवाई डॉक्टर से पूछ कर ही दें।",
        "For a child, ask a doctor before giving any medicine.",
        "بَچَس مہٕ دِیِو کانٛہہ دوا ڈاکٹرَس پرٛژھنہٕ ورٲے۔"),
    "care_heart": (
        "Aapko BP ya dil ki takleef hai: seene mein dard ya saans phoole to turant 108 par call karein.",
        "आपको बीपी या दिल की तकलीफ़ है: सीने में दर्द या साँस फूले तो तुरंत एक सौ आठ पर कॉल करें।",
        "You have a BP or heart problem: if your chest hurts or you get breathless, call 108 at once.",
        "تۄہہِ چھُ بی پی یا دِلُک تکلیٖف۔ سینَس دود گژھِ یا شاہ کھَسہِ، فوراً 108 پٮ۪ٹھ فون کٔرِو۔"),
    "care_salt": (
        "BP ya dil ki takleef mein namak kam rakhein.",
        "बीपी या दिल की तकलीफ़ में नमक कम रखें।",
        "With a BP or heart problem, keep your salt low.",
        "بی پی یا دِلہٕ کِس تکلیٖفَس منٛز کھیٚیِو نوٗن کَم۔"),
    "care_dizzy": (
        "Aapko chakkar aate hain, isliye dheere uthein aur sahara paas rakhein.",
        "आपको चक्कर आते हैं, इसलिए धीरे उठें और सहारा पास रखें।",
        "You get dizzy, so stand up slowly and keep something to hold nearby.",
        "تۄہہِ چھُ کَلہٕ گیر یِوان۔ وارٕ وارٕ وۄتھِو تہٕ سہارا رٔٹِو۔"),
    "care_joints": (
        "Jahan pehle se dard hai wahan zor na daalein, dard badhe to ruk jayein.",
        "जहाँ पहले से दर्द है वहाँ ज़ोर न डालें, दर्द बढ़े तो रुक जाएँ।",
        "Do not strain the part that already hurts, and stop if the pain grows.",
        "یَتھ جایہِ دود چھُ، تَتھ مہٕ دِیِو زور۔ دود بَڑِ تہٕ رُکِو۔"),
    "care_older": (
        "Is umar mein takleef badhe ya do din mein theek na ho to doctor ko dikhayein.",
        "इस उम्र में तकलीफ़ बढ़े या दो दिन में ठीक न हो तो डॉक्टर को दिखाएँ।",
        "At your age, see a doctor if it gets worse or is not better in two days.",
        "یَتھ وٲنٛسہِ منٛز، اگر تکلیٖف بَڑِ یا دۄن دۄہن منٛز ٹھیٖک گژھِ نہٕ، ڈاکٹرَس نِش گٔژھِو۔"),
}

_NOT_HEALTH = {"greeting", "thanks", "good_morning", "good_night", "feeling_good", "goodbye", "who",
               "kashmir_unknown", "koshur_unknown"}
_EXERTION = {"exercise", "walking", "sitting", "winter", "bathing", "stiff_cold", "weakness", "headache", "stress",
             "head_side", "head_back", "head_screen", "head_fever"}
_SALT = {"diet", "salt", "tea_empty", "winter"}
_UNSTEADY = {"exercise", "walking", "sitting", "bathing", "weakness", "fasting", "hot_weather", "heat"}
_MOVING = {"exercise", "walking", "sitting"}
_EVERYDAY = {"water", "egg", "banana", "fruit", "milk", "diet", "salt", "tea_empty", "screen", "concentration",
             "vaccine", "bathing", "walking", "exercise", "sitting", "winter", "hair", "dark_circles"}


def about(who: dict, topic: str) -> str:
    """The name of the one line that matters most for this person and topic, or ""."""
    if topic in _NOT_HEALTH:
        return ""
    age, has = who["age"], set(who["conditions"])
    ailment = topic not in _EVERYDAY
    for name, applies in (
            ("care_pregnant", "pregnant" in has and (ailment or topic in {"diet", "fasting", "exercise"})),
            ("care_child", bool(age and age < CHILD) and ailment),
            ("care_heart", "heart" in has and topic in _EXERTION),
            ("care_salt", "heart" in has and topic in _SALT),
            ("care_dizzy", "dizzy" in has and topic in _UNSTEADY),
            ("care_joints", bool(has & {"knee", "back", "neck", "shoulder"}) and topic in _MOVING),
            ("care_older", bool(age and age >= OLDER) and ailment)):
        if applies:
            return name
    return ""


def line(name: str, style: str, koshur: bool) -> tuple[str, str]:
    """(what to show, what to say)."""
    shown, hindi, english, kashmiri = LINES[name]
    if koshur:
        kashmiri = plain_script(kashmiri)
        return kashmiri, kashmiri
    return (english, english) if style == "en" else (shown, hindi)


_ABOUT = {"knee": ("घुटनों का दर्द", "knee pain"), "back": ("कमर दर्द", "back pain"),
          "neck": ("गर्दन का दर्द", "neck pain"), "shoulder": ("कंधे का दर्द", "shoulder pain"),
          "dizzy": ("चक्कर आने की तकलीफ़", "dizzy spells"), "heart": ("बीपी या दिल की बीमारी", "a BP or heart problem"),
          "pregnant": ("गर्भ", "a pregnancy")}


def about_me(who: dict, style: str) -> str:
    """What the offline model is told about the person, ahead of the question. No name."""
    english = style == "en"
    facts = []
    if who["age"]:
        facts.append(f"I am {who['age']} years old." if english else f"मेरी उम्र {who['age']} साल है।")
    if who["conditions"]:
        names = [_ABOUT[c][english] for c in who["conditions"]]
        facts.append(f"I have {', '.join(names)}." if english else f"मुझे {', '.join(names)} है।")
    return f"({' '.join(facts)}) " if facts else ""
