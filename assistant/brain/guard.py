"""What may reach the small AI model, and what is said instead.

The model answers anything with health advice, so only health questions are passed to it. Small talk
and everything else gets a short, fixed reply.
"""

import re

from .answers import Answer, _clean

_REPLIES = {  # name: (Hinglish on screen, Hindi spoken, English)
    "chat_love": ("Shukriya, bahut pyari baat hai. Main aapki sehat ka saathi hoon. Aap kaisa mehsoos kar rahe hain?",
                  "शुक्रिया, बहुत प्यारी बात है। मैं आपकी सेहत का साथी हूँ। आप कैसा महसूस कर रहे हैं?",
                  "That is kind of you, thank you. I am your health companion. How are you feeling today?"),
    "chat_rude": ("Maaf kijiye agar main madad nahi kar paaya. Sehat ke baare mein jo poochna ho, poochiye.",
                  "माफ़ कीजिए अगर मैं मदद नहीं कर पाया। सेहत के बारे में जो पूछना हो, पूछिए।",
                  "I am sorry if I was not helpful. Ask me anything about your health."),
    "chat_fun": ("Gaane aur chutkule mujhe nahi aate. Haan, halki kasrat karwa sakta hoon: Exercise dabayein.",
                 "गाने और चुटकुले मुझे नहीं आते। हाँ, हल्की कसरत करवा सकता हूँ: एक्सरसाइज़ दबाएँ।",
                 "I cannot sing or tell jokes, but I can guide gentle exercises. Tap Exercise."),
    "chat_ok": ("Theek hai. Sehat ke baare mein kuch poochna ho to batayein.",
                "ठीक है। सेहत के बारे में कुछ पूछना हो तो बताएँ।",
                "All right. Tell me if you have a health question."),
    "chat_who": ("Main Chillai Kalan sehat saathi hoon. Main doctor nahi hoon, aur bina internet ke chalta hoon.",
                 "मैं चिल्लई कलां सेहत साथी हूँ। मैं डॉक्टर नहीं हूँ, और बिना इंटरनेट के चलता हूँ।",
                 "I am the Chillai Kalan health companion. I am not a doctor, and I work without internet."),
    "off_topic": ("Main sirf sehat aur sardi ke baare mein madad kar sakta hoon. Jaise: bukhar, neend ya pet dard.",
                  "मैं सिर्फ़ सेहत और सर्दी के बारे में मदद कर सकता हूँ। जैसे: बुख़ार, नींद या पेट दर्द।",
                  "I can only help with health and winter care. Try asking about fever, sleep or stomach pain."),
}

# whole phrases, so that "no" never matches "nose"
_CHAT = {
    "chat_love": ("love you", "i love", "love u", "marry me", "miss you", "you are cute", "pyar hai", "pyaar hai",
                  "tumse pyar", "pyar karta", "pyar karti", "प्यार", "kiss"),
    "chat_rude": ("stupid", "idiot", "shut up", "fuck", "fucking", "bitch", "useless", "you are bad", "hate you",
                  "bekar ho", "pagal ho", "chup raho", "chup kar", "bakwas", "बेकार", "पागल", "चुप"),
    "chat_fun": ("joke", "chutkula", "sing", "song", "gana", "gaana", "play music", "bored", "story", "kahani",
                 "poem", "shayari", "game", "चुटकुला", "गाना", "कहानी"),
    "chat_who": ("your name", "who made you", "who are you", "tumhara naam", "aapka naam", "kisne banaya",
                 "आपका नाम", "तुम्हारा नाम"),
}
_ACK = {"ok", "okay", "k", "yes", "no", "yeah", "nope", "hmm", "hm", "haan", "han", "nahi", "accha", "acha",
        "achha", "theek", "thik", "hai", "nice", "good", "great", "cool", "wow", "job", "very", "test", "testing",
        "हाँ", "हां", "नहीं", "अच्छा", "ठीक", "है"}

# If none of these appear, the question is not one for a health helper.
_HEALTH = """pain ache aches aching hurt hurts hurting sore fever cough cold flu headache migraine stomach tummy
belly vomit vomiting nausea diarrhoea diarrhea constipation digest digestion acidity gas piles breath breathing
asthma chest heart bp pressure sugar diabetes thyroid cholesterol kidney liver lung urine infection wound cut burn
bleed bleeding blood swelling swollen rash itch itching skin lips eye eyes ear ears nose throat tooth teeth gum
mouth ulcer hair weight fat thin appetite hunger hungry thirst thirsty sleep sleepy insomnia tired tiredness weak
weakness dizzy dizziness giddy vertigo faint numb numbness cramp sprain knee leg legs foot feet hand hands arm neck
shoulder back waist joint joints bone muscle period periods pregnancy pregnant baby child children infant elder
elderly old stress stressed anxiety anxious worry worried sad depressed lonely alone angry anger memory
concentration exercise walk walking yoga diet food eat eating drink drinking water milk tea salt fruit vegetable
breakfast lunch dinner meal soup warm warmth winter chill shiver shivering frost snow kangri heater blanket clothes
bath health healthy sick sickness ill illness disease symptom doctor hospital medicine tablet pill vaccine injury
injured allergy allergic cancer tb jaundice smoking alcohol hygiene sweat sweating pimple acne dandruff
dard bukhar khansi zukam nazla sar sir pet gala seena saans ulti dast kabz neend thakan kamzori chakkar ghutne
ghutna kamar peeth gardan kandha aankh kaan daant haath pair sujan khujli chot jalan khoon peshab pyaas bhook
khana peena paani pani doodh chai namak sardi thand garam garmi bimari tabiyat sehat ilaj ilaaj dawai dawa
sneeze sneezing coughing feverish itchy burning bloated bloating snore snoring throwing puke dehydrated
dehydration swallow swallowing sweaty shaking trembling palpitations heartbeat immunity vitamin iron calcium protein
obesity diabetic pimples rashes ulcers sores stiff stiffness strain tooth toothache backache earache nose blocked
runny phlegm mucus wheeze wheezing hiccup hiccups yawning forgetful posture screen sitting standing stairs climb
climbing lift lifting bleeds bleeding brushing menstrual cramps discharge prostate hernia appendix migraine seizure
fits epilepsy paralysis stroke fracture sprained bruise bruised bite sting poison smoke fumes hypothermia frostbite
akdan jakdan sujan chakar ulti kamjori saans bhookh pyas mitli peshaab thakaan neendh
puffy swell chalne chalna dikkat mushkil uthne baithne sunn pareshan pareshani tension udaas akela gussa yaad kasrat bachcha bacha budhe bujurg motapa vazan wazan
tabeeyat takleef taklif problem feel feeling
nail nails nakhun nakhoon biting calm nervous interview stamina energy focus mood mind relax relaxed
dhoop sunlight sun khich kharash kharish kharrate badboo smell smelly odour odor mouth muh munh
sona soyein soti sota jagna uthna nap heel heels ediyan edi phat balance fall falls falling girne girna gir
hiccup dopahar neend yaad susti kamar ghutne nazar chashma aankhein hazma haazma badhazmi motions potty latrine
toilet stool bowel weight height haddi haddiyan nas nabz saans dum ghabrahat ghabra bechaini chinta
hangover sunburn burp burping belching lips ulcer corn wart mole scar lump gaanth pimple ringworm lice
snore sneezing motion sickness vertigo sinus tonsil tonsils voice hoarse awaz aawaz""".split()
_HEALTH_HINDI = """दर्द बुखार खांसी जुकाम सर्दी ठंड सिर पेट गला सांस उल्टी दस्त कब्ज नींद थकान कमजोरी चक्कर घुटन कमर पीठ
गर्दन कंधे आंख कान दांत हाथ पैर सूजन खुजली चोट जलन खून पेशाब प्यास भूख खाना खाऊं खाएं पीना पानी दूध चाय नमक
गर्म गरम बीमार तबीयत सेहत इलाज दवा परेशान तनाव उदास अकेल गुस्सा याद कसरत व्यायाम बच्च बुजुर्ग वजन तकलीफ
अकड़ सुन्न चलने दिक्कत फट शुगर बीपी दिल डॉक्टर अस्पताल बदन शरीर त्वचा होंठ नाक
एड़ी बदबू मुंह खर्राट धूप खिच घबराहट बेचैन हज़म नाखून साँस""".split()

# short follow-ups that only make sense after a health question
_FOLLOW = re.compile(r"^ (why|how|what else|what should|what can|and|then|tell me more|more|is it|can i|should i|"
                     r"will it|for how|how long|when|aur|kyun|kyu|kaise|kab|kitna|kitne|phir|to|toh|kya main|kya mein|"
                     r"kya karun|kya karu|क्यों|क्यूं|कैसे|कब|कितन|और|फिर|क्या) ")


def _mentions_health(query: str) -> bool:
    words = query.split()
    return any(word in _HEALTH or (word.endswith("s") and word[:-1] in _HEALTH) for word in words) \
        or any(_clean(stem).strip() in query for stem in _HEALTH_HINDI)


def reply(name: str, style: str) -> Answer:
    shown, hindi, english = _REPLIES[name]
    return Answer(shown, hindi, False, name) if style == "hi" else Answer(english, english, False, name)


def small_talk(text: str, style: str) -> Answer | None:
    """A fixed reply for chat that is not a question about health."""
    query = _clean(text)
    words = query.split()
    if not words:
        return reply("chat_ok", style)
    if len(words) > 8:
        return None
    for name, phrases in _CHAT.items():
        if any(_clean(phrase) in query for phrase in phrases) and not (name != "chat_love" and _mentions_health(query)):
            return reply(name, style)
    if all(word in _ACK for word in words):
        return reply("chat_ok", style)
    return None


def for_the_model(text: str, history: list[dict]) -> bool:
    query = _clean(text)
    if _mentions_health(query):
        return True
    asked = [m["content"] for m in history if m["role"] == "user"][-2:]
    return bool(_FOLLOW.match(query)) and any(_mentions_health(_clean(q)) for q in asked)
