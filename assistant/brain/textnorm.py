"""Language style detection and Devanagari -> Roman display text."""

import re
import unicodedata

_DEVA = re.compile(r"[ऀ-ॿ]")
_ARABIC = re.compile(r"[؀-ۿ]")

# Roman Hindi/Urdu words that are not also common English words.
_HINDI_WORDS = frozenset("""
hai hain mein main mujhe mujhko mera meri mere aap aapka tum kya kyun kyon kaise kaisa kaisi
nahi nahin haan ji ka ki ke ko se par aur ya bhi toh yeh ye woh wo kuch koi bahut bohot zyada
dard sar sir pet bukhar khansi khaansi zukam thand garmi neend khana pani paani dawai dawa
karo karu karun karna chahiye raha rahi rahe hua hui hota hoti ho gaya gayi lag lagta lagti
batao bataiye bolo sakta sakti saans chakkar kamzori sehat tabiyat salaam namaste shukriya
ne liya gaya gayi aa naak kaan aankh haath pair pairon gala gale muh ghutno kamar peshab jalan sujan moch
hichki kaat kutta kutte saanp keeda keede khoon ulti dast kabz khujli daane bal baal thakan bhookh vajan
badbu nas chadh ungliyan sooj phat bacche bachche dhadkan kab kitna piye khaye khayein wali wala
""".split())

_CONSONANTS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n", "च": "ch", "छ": "chh", "ज": "j",
    "झ": "jh", "ञ": "n", "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n", "त": "t",
    "थ": "th", "द": "d", "ध": "dh", "न": "n", "प": "p", "फ": "ph", "ब": "b", "भ": "bh",
    "म": "m", "य": "y", "र": "r", "ल": "l", "व": "v", "श": "sh", "ष": "sh", "स": "s", "ह": "h",
}
_NUKTA_FORMS = {"क": "q", "ख": "kh", "ग": "g", "ज": "z", "फ": "f", "ड": "r", "ढ": "rh"}
_PRECOMPOSED = dict(zip("क़ख़ग़ज़ड़ढ़फ़", "कखगजडढफ"))
_VOWELS = {
    "अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo", "ऋ": "ri", "ए": "e",
    "ऐ": "ai", "ओ": "o", "औ": "au", "ऑ": "o",
}
_MATRAS = {
    "ा": "a", "ि": "i", "ी": "i", "ु": "u", "ू": "u", "ृ": "ri", "े": "e", "ै": "ai",
    "ो": "o", "ौ": "au", "ॉ": "o",
}
_VIRAMA, _NUKTA = "्", "़"
# Words whose usual chat spelling differs from letter-by-letter conversion.
_COMMON = {
    "में": "mein", "मैं": "main", "हैं": "hain", "है": "hai", "नहीं": "nahi", "हूँ": "hoon",
    "हूं": "hoon", "यह": "yeh", "वह": "woh", "और": "aur", "आप": "aap", "पानी": "paani",
    "क्या": "kya", "लिए": "liye", "लिये": "liye", "कोई": "koi", "डॉक्टर": "doctor", "स्वास्थ्य": "swasthya", "संपर्क": "sampark",
    "हाँ": "haan", "हां": "haan", "ठीक": "theek", "बहुत": "bahut",
}
# Everyday chat spellings, including English words that arrive written in Devanagari.
for _pair in """थायराइड=thyroid थायरॉइड=thyroid डाइट=diet एक्सरसाइज़=exercise एक्सरसाइज=exercise ब्लड=blood प्रेशर=pressure
शुगर=sugar डायबिटीज़=diabetes डायबिटीज=diabetes टेंशन=tension स्ट्रेस=stress विटामिन=vitamin प्रोटीन=protein कैल्शियम=calcium
आयरन=iron इंफेक्शन=infection इन्फेक्शन=infection डॉक्टर=doctor टेस्ट=test चेकअप=checkup फाइबर=fiber कोलेस्ट्रॉल=cholesterol
एंटीऑक्सीडेंट=antioxidant हार्ट=heart स्किन=skin वायरल=viral फ्लू=flu एलर्जी=allergy हेल्थ=health प्रॉब्लम=problem नॉर्मल=normal
कुछ=kuch अच्छा=achha अच्छे=achhe अच्छी=achhi बच्चे=bachche बच्चा=bachcha अगर=agar लेकिन=lekin क्योंकि=kyunki ज़्यादा=zyada
ज्यादा=zyada काफी=kaafi काफ़ी=kaafi चाहिए=chahiye ज़रूर=zaroor ज़रूरी=zaroori जरूरी=zaroori आराम=aaram खाना=khana
करें=karein लें=lein दें=dein रहें=rahein पिएं=piyein पीएं=piyein खाएं=khayein जाएं=jaayein बचें=bachein रखें=rakhein""".split():
    _COMMON.update([_pair.split("=")])
_COMMON = {unicodedata.normalize("NFC", k): v for k, v in _COMMON.items()}
_WORD = re.compile(r"[ऀ-ॣॱ-ॿ]+")


def detect_style(text: str) -> str:
    """'hi' for Hindi/Urdu in any script (including mixed with English), else 'en'."""
    if _DEVA.search(text) or _ARABIC.search(text):
        return "hi"
    words = re.findall(r"[a-z]+", text.lower())
    hits = sum(w in _HINDI_WORDS for w in words)
    return "hi" if hits >= 2 or (hits == 1 and len(words) <= 4) else "en"


def _romanize_word(word: str) -> str:
    word = unicodedata.normalize("NFC", word)
    if word in _COMMON:
        return _COMMON[word]
    units = []  # [consonant, vowel, inherent]
    for ch in word:
        if ch in _PRECOMPOSED:
            units.append([_NUKTA_FORMS[_PRECOMPOSED[ch]], "a", True])
        elif ch in _CONSONANTS:
            units.append([_CONSONANTS[ch], "a", True])
            units[-1].append(ch)
        elif ch == _NUKTA and units and len(units[-1]) == 4:
            units[-1][0] = _NUKTA_FORMS.get(units[-1][3], units[-1][0])
        elif ch in _MATRAS and units:
            units[-1][1], units[-1][2] = _MATRAS[ch], False
        elif ch == _VIRAMA and units:
            units[-1][1], units[-1][2] = "", False
        elif ch in _VOWELS:
            units.append(["", _VOWELS[ch], False])
        elif ch in "ंँ" and units:
            units.append(["n", "", False])
        elif ch == "ः":
            units.append(["h", "", False])
    # Hindi drops the unwritten 'a' at the end of a word and often in the middle.
    if len(units) > 1 and units[-1][2]:
        units[-1][1] = ""
    for i in range(len(units) - 2, 0, -1):
        prev, cur, nxt = units[i - 1], units[i], units[i + 1]
        if cur[2] and cur[1] and prev[1] and nxt[0] and nxt[1]:
            cur[1] = ""
    return "".join(u[0] + u[1] for u in units)


def romanize(text: str) -> str:
    """Show Devanagari as everyday Roman Hindi/Urdu. Other text is unchanged."""
    text = _WORD.sub(lambda m: _romanize_word(m.group()), text)
    return text.replace("।", ".")


def reveal(text: str, fraction: float) -> str:
    """The words reached after `fraction` of the speech, weighing words by their length.

    A first line (the Kashmiri one, which is not spoken) is shown whole, straight away."""
    head, newline, rest = text.rpartition("\n")
    if newline:
        return f"{head}\n{reveal(rest, fraction)}"
    words = text.split()
    total = sum(len(w) + 1 for w in words)
    shown, start = [], 0
    for word in words:
        if start > fraction * total:
            break
        shown.append(word)
        start += len(word) + 1
    return " ".join(shown)
