"""How the speech model writes Kashmiri words, mapped to the spellings typed questions use.

The model writes in the Urdu-style script and often misses a letter, so each word lists the ways it
may come out. Vowel marks do not matter: both sides are stripped before comparing.
"""

WORDS = {
    # I, is, no, very
    "me": "مے مۍ بہ", "chu": "چھ چھی چھس چھم", "ne": "نہ ن چھنہ چھسنہ چھمنہ چھنہٕ",
    # body
    "kalas": "کلس کلہ کل کلی", "dandas": "دندس دند ددس", "kanas": "کنس کن", "achen": "اچھن اچھ اچ اچن",
    "hotis": "ہٹس ہوٹس ہوٹ", "seenas": "سینس سینہ وچھس وچس دلس سانس", "yad": "یڈ یڈس یر یڑ یٲر یاٹھ یٲٹھ یڈی",
    "thari": "تھر تھری کمبر کمبرس پشتس پشت", "kothen": "کوٹھین کوٹھن کوٹھس کوٹھ کۄٹھ",
    "athan": "اتھن اتھ", "gardan": "گردن گردنس", "khoran": "کھورن کھۄرن کھور", "zang": "زنگ زنگن", "nas": "نس نستس نستہ",
    "vuthan": "وٹھن وٹھ", "badnas": "بدنس بدن ژم", "mas": "مس وال",
    # what is wrong
    "dod": "دود دۄد دگ درد", "tap": "تپ تپھ تاپھ", "tsaas": "ژاس چاس زکام", "shah": "شاہ شہہ ساہ",
    "nindir": "نندر نیندر نندرے", "yivaan": "یوان یوو یوہ", "pheraan": "پھیران پھران پیران", "chakar": "چکر",
    "thakun": "تھکن تھکتھ تھکاوٹ تھۄکمت کمزوری کمزور", "vamun": "ومن وامن الٹی", "dast": "دست",
    "pareshan": "پریشان پریشانی فکر ٹینشن اداس گھبران", "mushkil": "مشکل بند اٹکان",
    "khoon": "خون رتھ", "behosh": "بیہوش بےہوش", "soozith": "سوزتھ سزتھ سوزن ورم", "kash": "کش خارش خرش دانہ",
    "dodmut": "دودمت دزتھ دزن زولمت", "zakhm": "زخم چوٹ ژوٹ", "kabz": "قبض کبز", "peshab": "پیشاب",
    "sugar": "شوگر شگر", "bp": "بیپی", "thyroid": "تھایرایڈ تھرڈی تھرٹی", "asthma": "دمہ دما", "pathri": "پتھری",
    "boch": "بوچھ بچھ", "hazam": "ہضم ہاضمہ حظم حضم", "aarak": "عرق ارق آرکھ پسینہ", "vazan": "وزن",
    "yarqaan": "یرقان", "allergy": "الرجی", "tsakh": "ژکھ ژخ غصہ",
    # things and danger
    "saruph": "سرف سورف سروپھ", "tsop": "ژوپ ٹوپ", "zahar": "زہر", "gas": "گیس", "mushuk": "مشک بو",
    "dih": "دہہ دھواں", "sheen": "شین شینس", "aab": "آب اب تریش", "kotah": "کوتاہ کوت",
    "kangri": "کانگر کانگڑی کانگری", "bukhari": "بخاری ہیٹر", "hamam": "حمام ہمام",
    # season and food
    "vandas": "وندس وند تر", "khyon": "کھین کھیون", "palav": "پلو", "dwad": "دودھ", "thool": "ٹھول",
    "noon": "نون", "chai": "چای چاے", "harissa": "ہریسہ ہرسہ رسہ", "wazwan": "وازوان",
    "nadru": "ندر ندرو", "haakh": "ہاکھ", "kahwa": "قہوہ کہوہ", "pheran": "پھیرن فیرن",
    "tsoonth": "ژونٹھ میوہ", "cigarette": "سگریٹ تموک", "kasrat": "کسرت ورزش", "walking": "پکن پکنک",
    "shraan": "شران", "shukriya": "شکریہ مہربانی", "waray": "وارے سلام", "doctor": "ڈاکٹر",
    "chillai": "چلہ چلے چلی", "kalan": "کلان قلان چلہکلان", "kar": "کر", "kyah": "کیاہ کیا کی", "pati": "پتہ",
    "kong": "کونگ زعفران", "wular": "وولر ولر", "dal": "ڈل", "gulmarg": "گلمرگ", "chinar": "بوین چنار",
    "herath": "ہیرتھ", "samavar": "سماوار", "shikara": "شکارہ شکار", "koshur": "کاشر کأشر کشر",
}
