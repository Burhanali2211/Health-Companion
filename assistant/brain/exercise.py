"""Exercise routines for people who sit a lot, and the timer that runs them. No screen code here.

Every exercise minute is 15 seconds to get ready, then 45 seconds of doing it.
Frames are the positions the drawn figure moves between (see figure.py).
"""

import math
from dataclasses import dataclass

READY, WORK = 15, 45
# (cue, phase, seconds left in that step when it is due), in the order they come
DUE = (("soon", "ready", 7), ("tip", "work", 36), ("half", "work", 22.5), ("ten", "work", 13), ("last", "work", 7))
COUNTDOWN = 3  # seconds counted down with beeps, before an exercise starts and before it ends
DURATIONS = (10, 15, 20)


@dataclass(frozen=True)
class Move:
    name: str  # shown big on screen
    name_hi: str  # the same, for the Hindi voice
    hi: str  # how to do it, Hinglish
    speech: str  # the same in Devanagari
    en: str
    figure: str  # front, side, face or hand
    frames: tuple  # positions, as changes from the figure's resting pose
    sided: bool = False  # change sides halfway


@dataclass(frozen=True)
class Routine:
    id: str
    title: str
    subtitle: str
    icon: str
    moves: tuple


# ── neck and shoulders ──
_NECK_TILT = Move(
    "Neck side stretch", "गर्दन साइड स्ट्रेच",
    "Sar dheere se ek kandhe ki taraf jhukayein. Kandha upar na uthayein.",
    "सर धीरे से एक कंधे की तरफ़ झुकाएं। कंधा ऊपर न उठाएं।",
    "Slowly tilt your head towards one shoulder. Keep the shoulder down.",
    "front", ({}, {"head": (78, 46), "tilt": -30}), sided=True)
_NECK_TURN = Move(
    "Neck turns", "गर्दन घुमाना",
    "Dheere se daayein dekhein, phir beech mein, phir baayein dekhein.",
    "धीरे से दाएं देखें, फिर बीच में, फिर बाएं देखें।",
    "Slowly look to the right, back to the middle, then to the left.",
    "front", ({}, {"look": 11}, {}, {"look": -11}))
_CHIN_TUCK = Move(
    "Chin tuck", "ठोड़ी अंदर",
    "Seedha baithein. Thodi ko peeche kheenchein, jaise double chin bana rahe hon.",
    "सीधा बैठें। ठोड़ी को पीछे खींचें, जैसे डबल चिन बना रहे हों।",
    "Sit tall and draw your chin straight back, then relax.",
    "side", ({"head": (114, 42), "neck": (102, 62)}, {"head": (96, 40)}))
_SHOULDER_ROLL = Move(
    "Shoulder rolls", "कंधे घुमाना",
    "Kandhon ko upar, peeche aur neeche gol ghumayein.",
    "कंधों को ऊपर, पीछे और नीचे गोल घुमाएं।",
    "Circle your shoulders up, back and down.",
    "front", ({}, {"ls": (74, 58), "rs": (126, 58)}, {"ls": (80, 64), "rs": (120, 64)},
              {"ls": (72, 76), "rs": (128, 76)}))
_SHRUG = Move(
    "Shoulder shrugs", "कंधे ऊपर",
    "Dono kandhe kaanon ki taraf uthayein, teen tak rokein, phir chhod dein.",
    "दोनों कंधे कानों की तरफ़ उठाएं, तीन तक रोकें, फिर छोड़ दें।",
    "Lift both shoulders to your ears, hold for three, then let go.",
    "front", ({}, {"ls": (72, 54), "rs": (128, 54), "le": (62, 90), "re": (138, 90)},
              {"ls": (72, 54), "rs": (128, 54), "le": (62, 90), "re": (138, 90)}, {}))
_CHEST = Move(
    "Chest opener", "सीना खोलना",
    "Dono kohni peeche le jaayein, seena aage karein aur gehri saans lein.",
    "दोनों कोहनी पीछे ले जाएं, सीना आगे करें और गहरी सांस लें।",
    "Draw your elbows back, lift your chest and breathe in deeply.",
    "front", ({"le": (50, 98), "lh": (68, 108), "re": (150, 98), "rh": (132, 108)},
              {"le": (38, 80), "lh": (48, 56), "re": (162, 80), "rh": (152, 56)}))
_ARM_RAISE = Move(
    "Arm raises", "हाथ ऊपर",
    "Saans lete hue dono haath upar le jaayein, saans chhodte hue neeche laayein.",
    "सांस लेते हुए दोनों हाथ ऊपर ले जाएं, सांस छोड़ते हुए नीचे लाएं।",
    "Breathe in and raise both arms, breathe out and bring them down.",
    "front", ({}, {"le": (44, 74), "lh": (26, 66), "re": (156, 74), "rh": (174, 66)},
              {"le": (66, 34), "lh": (86, 6), "re": (134, 34), "rh": (114, 6)},
              {"le": (44, 74), "lh": (26, 66), "re": (156, 74), "rh": (174, 66)}))

# ── back and waist ──
_TWIST = Move(
    "Seated twist", "कमर घुमाना",
    "Haath seene par rakhein aur kamar se dheere ek taraf ghoomein. Saans lete rahein.",
    "हाथ सीने पर रखें और कमर से धीरे एक तरफ़ घूमें। सांस लेते रहें।",
    "Cross your hands on your chest and turn gently to one side from the waist.",
    "front", ({"le": (62, 100), "lh": (112, 88), "re": (138, 100), "rh": (88, 88)},
              {"ls": (88, 68), "rs": (122, 74), "le": (80, 104), "lh": (126, 90),
               "re": (136, 98), "rh": (102, 92), "look": 11}), sided=True)
_SIDE_BEND = Move(
    "Side bend", "साइड झुकना",
    "Ek haath upar uthayein aur doosri taraf dheere jhukein.",
    "एक हाथ ऊपर उठाएं और दूसरी तरफ़ धीरे झुकें।",
    "Raise one arm and lean gently to the other side.",
    "front", ({"le": (60, 36), "lh": (78, 8)},
              {"head": (122, 46), "tilt": 22, "neck": (116, 66), "ls": (90, 68), "rs": (142, 82),
               "le": (90, 34), "lh": (122, 18), "re": (150, 116), "rh": (140, 142)}), sided=True)
_REACH = Move(
    "Overhead reach", "ऊपर खिंचाव",
    "Ungliyan jod kar haath upar le jaayein aur poora jism upar kheenchein.",
    "उंगलियां जोड़ कर हाथ ऊपर ले जाएं और पूरा जिस्म ऊपर खींचें।",
    "Lock your fingers, push your hands to the ceiling and stretch tall.",
    "front", ({"le": (60, 38), "lh": (95, 12), "re": (140, 38), "rh": (105, 12)},
              {"head": (100, 38), "le": (74, 26), "lh": (97, 2), "re": (126, 26), "rh": (103, 2)}))
_CAT_COW = Move(
    "Back arch and round", "पीठ आगे पीछे",
    "Haath ghutnon par. Saans lete hue seena aage, saans chhodte hue peeth gol karein.",
    "हाथ घुटनों पर। सांस लेते हुए सीना आगे, सांस छोड़ते हुए पीठ गोल करें।",
    "Hands on knees. Arch your back as you breathe in, round it as you breathe out.",
    "side", ({"mid": (112, 100), "head": (100, 36), "hand": (140, 136), "elbow": (108, 104)},
             {"mid": (74, 96), "neck": (102, 68), "head": (116, 56), "hand": (140, 136), "elbow": (116, 106)}))
_FOLD = Move(
    "Gentle forward bend", "आगे झुकना",
    "Dheere se aage jhukein, haath pairon ki taraf. Aaram se wapas uthein.",
    "धीरे से आगे झुकें, हाथ पैरों की तरफ़। आराम से वापस उठें।",
    "Bend forward slowly, hands towards your feet, and come up gently.",
    "side", ({}, {"mid": (112, 108), "neck": (132, 100), "head": (154, 108), "elbow": (142, 136), "hand": (156, 176)}))
_BLADES = Move(
    "Shoulder blade squeeze", "पीठ सिकोड़ना",
    "Kohniyan mod kar peeche le jaayein aur peeth ke beech ko sikodein. Paanch tak rokein.",
    "कोहनियां मोड़ कर पीछे ले जाएं और पीठ के बीच को सिकोड़ें। पांच तक रोकें।",
    "Bend your elbows, squeeze your shoulder blades together and hold for five.",
    "front", ({"le": (56, 100), "lh": (58, 70), "re": (144, 100), "rh": (142, 70)},
              {"le": (40, 92), "lh": (40, 60), "re": (160, 92), "rh": (160, 60)},
              {"le": (40, 92), "lh": (40, 60), "re": (160, 92), "rh": (160, 60)}))

# ── legs and knees ──
_KNEE = Move(
    "Knee straightening", "घुटना सीधा",
    "Ek pair saamne seedha karein, paanch tak rokein, phir neeche rakhein.",
    "एक पैर सामने सीधा करें, पांच तक रोकें, फिर नीचे रखें।",
    "Straighten one leg in front of you, hold for five, then lower it.",
    "side", ({}, {"foot": (196, 141), "toe": (200, 124)}, {"foot": (196, 141), "toe": (200, 124)}, {}), sided=True)
_MARCH = Move(
    "Seated march", "बैठे बैठे मार्च",
    "Kursi par baithe baithe ghutne baari baari upar uthayein.",
    "कुर्सी पर बैठे बैठे घुटने बारी बारी ऊपर उठाएं।",
    "Stay seated and lift your knees one after the other.",
    "front", ({"lk": (68, 121), "lf": (68, 172)}, {}, {"rk": (132, 121), "rf": (132, 172)}, {}))
_HEEL_TOE = Move(
    "Heel and toe raises", "एड़ी पंजा",
    "Pehle edi uthayein, phir panja uthayein. Isse pairon mein khoon ka daura badhta hai.",
    "पहले एड़ी उठाएं, फिर पंजा उठाएं। इससे पैरों में खून का दौरा बढ़ता है।",
    "Lift your heels, then your toes. This keeps blood moving in your legs.",
    "side", ({"knee": (145, 132), "foot": (146, 188), "toe": (164, 202)}, {},
             {"toe": (166, 184)}, {}))
_SIT_STAND = Move(
    "Sit and stand", "उठना बैठना",
    "Kursi se dheere khade hon aur dheere baithein. Zaroorat ho to haath ka sahara lein.",
    "कुर्सी से धीरे खड़े हों और धीरे बैठें। ज़रूरत हो तो हाथ का सहारा लें।",
    "Stand up slowly from the chair and sit down slowly. Use your hands if needed.",
    "side", ({}, {"head": (150, 24), "neck": (146, 46), "mid": (143, 78), "hip": (140, 110),
                  "knee": (144, 155), "elbow": (148, 84), "hand": (152, 118)}))
_ANKLE = Move(
    "Ankle circles", "टखने घुमाना",
    "Ek pair thoda uthayein aur takhne ko gol gol ghumayein.",
    "एक पैर थोड़ा उठाएं और टखने को गोल गोल घुमाएं।",
    "Lift one foot a little and draw circles with your ankle.",
    "side", ({"foot": (180, 176), "toe": (198, 168)}, {"foot": (180, 176), "toe": (196, 184)},
             {"foot": (180, 176), "toe": (184, 196)}, {"foot": (180, 176), "toe": (190, 162)}), sided=True)
_HAMSTRING = Move(
    "Back of leg stretch", "टांग का खिंचाव",
    "Ek pair seedha, edi zameen par. Peeth seedhi rakh kar thoda aage jhukein.",
    "एक पैर सीधा, एड़ी ज़मीन पर। पीठ सीधी रख कर थोड़ा आगे झुकें।",
    "Put one heel forward with the leg straight and lean in with a flat back.",
    "side", ({"knee": (146, 166), "foot": (196, 198), "toe": (200, 182)},
             {"knee": (146, 166), "foot": (196, 198), "toe": (200, 182), "mid": (112, 102),
              "neck": (130, 76), "head": (144, 58), "elbow": (136, 112), "hand": (146, 146)}), sided=True)

# ── eyes, hands and breathing ──
_FAR = Move(
    "Look far away", "दूर देखना",
    "Screen se nazar hata kar bees feet door kisi cheez ko dekhein aur palkein jhapkayein.",
    "स्क्रीन से नज़र हटा कर बीस फ़ीट दूर किसी चीज़ को देखें और पलकें झपकाएं।",
    "Look at something twenty feet away and blink gently.",
    "face", ({}, {}, {}, {"lids": 1}))
_EYES = Move(
    "Eye movements", "आंखों की कसरत",
    "Sar seedha rakhein. Sirf aankhon se upar, daayein, neeche aur baayein dekhein.",
    "सर सीधा रखें। सिर्फ़ आंखों से ऊपर, दाएं, नीचे और बाएं देखें।",
    "Keep your head still. Look up, right, down and left with only your eyes.",
    "face", ({"pupil": (0, -7)}, {"pupil": (9, 0)}, {"pupil": (0, 7)}, {"pupil": (-9, 0)}))
_PALMING = Move(
    "Rest your eyes", "आंखों को आराम",
    "Hatheliyan ragad kar garam karein aur band aankhon par halke se rakhein.",
    "हथेलियां रगड़ कर गरम करें और बंद आंखों पर हल्के से रखें।",
    "Warm your palms by rubbing them and cup them gently over closed eyes.",
    "face", ({"lids": 1, "palms": 1}, {"lids": 1, "palms": 1}))
_FISTS = Move(
    "Open and close hands", "मुट्ठी खोलें बंद करें",
    "Ungliyan poori phailayein, phir mutthi band karein.",
    "उंगलियां पूरी फैलाएं, फिर मुट्ठी बंद करें।",
    "Spread your fingers wide, then make a fist.",
    "hand", ({}, {"curl": 1}))
_WRIST = Move(
    "Wrist circles", "कलाई घुमाना",
    "Haath saamne rakhein aur kalai ko dheere gol ghumayein.",
    "हाथ सामने रखें और कलाई को धीरे गोल घुमाएं।",
    "Hold your hands out and circle your wrists slowly.",
    "hand", ({"turn": -35, "curl": 0.6}, {"turn": 0, "curl": 0.6}, {"turn": 35, "curl": 0.6},
             {"turn": 0, "curl": 0.6}))
_BREATHE = Move(
    "Deep breathing", "गहरी सांस",
    "Naak se chaar tak saans lein, chaar tak rokein, chhe tak muh se chhodein.",
    "नाक से चार तक सांस लें, चार तक रोकें, छह तक मुंह से छोड़ें।",
    "Breathe in through your nose for four, hold for four, breathe out for six.",
    "front", ({}, {"ls": (68, 66), "rs": (132, 66), "le": (52, 98), "re": (148, 98)},
              {"ls": (68, 66), "rs": (132, 66), "le": (52, 98), "re": (148, 98)}, {}))

# ── knees and cold, stiff hands ──
_KNEE_HUG = Move(
    "Knee hug", "घुटना सीने की तरफ़",
    "Ek ghutne ko dono haathon se seene ki taraf laayein, phir aaram se chhodein.",
    "एक घुटने को दोनों हाथों से सीने की तरफ़ लाएं, फिर आराम से छोड़ें।",
    "Draw one knee towards your chest with your hands, then let it down gently.",
    "side", ({}, {"knee": (132, 108), "foot": (150, 160), "toe": (168, 162), "elbow": (112, 108), "hand": (138, 106)}),
    sided=True)
_PALM_PRESS = Move(
    "Palm press", "हथेली मिलाना",
    "Dono hatheliyan seene ke saamne jodein aur dheere neeche le jaayein.",
    "दोनों हथेलियां सीने के सामने जोड़ें और धीरे नीचे ले जाएं।",
    "Press your palms together at your chest and lower them slowly.",
    "front", ({"le": (60, 104), "lh": (96, 88), "re": (140, 104), "rh": (104, 88)},
              {"le": (58, 96), "lh": (96, 118), "re": (142, 96), "rh": (104, 118)}))

ROUTINES = (
    Routine("neck", "Neck & Shoulders", "Gardan aur kandhe", "mdi6.account",
            (_NECK_TURN, _NECK_TILT, _SHRUG, _SHOULDER_ROLL, _CHIN_TUCK, _CHEST, _ARM_RAISE)),
    Routine("back", "Back & Waist", "Peeth aur kamar", "mdi6.human-handsup",
            (_REACH, _SIDE_BEND, _CAT_COW, _TWIST, _BLADES, _FOLD, _BREATHE)),
    Routine("legs", "Knees & Legs", "Ghutne aur pair", "mdi6.walk",
            (_KNEE, _MARCH, _KNEE_HUG, _HEEL_TOE, _ANKLE, _SIT_STAND, _HAMSTRING)),
    Routine("hands", "Cold Hands & Feet", "Thande haath pair", "mdi6.snowflake",
            (_FISTS, _WRIST, _PALM_PRESS, _ANKLE, _HEEL_TOE, _ARM_RAISE)),
    Routine("warmup", "Winter Warm-up", "Sardi mein jism garam", "mdi6.fire",
            (_MARCH, _ARM_RAISE, _SHOULDER_ROLL, _SIDE_BEND, _HEEL_TOE, _SIT_STAND)),
    Routine("eyes", "Eyes & Breathing", "Aankh aur saans", "mdi6.eye",
            (_FAR, _EYES, _PALMING, _BREATHE, _FISTS, _WRIST)),
)

# Only stiffness and body aches: exercise is not the answer to most problems.
SUGGEST = {"neck_pain": "neck", "back_pain": "back", "joint_pain": "legs", "stiff_cold": "hands",
           "sitting": "warmup", "exercise": "warmup",
           "head_back": "neck", "back_sitting": "back", "back_upper": "back", "knee_stairs": "legs", "knee_morning": "legs", "shoulder": "neck", "hand_pain": "hands", "foot_pain": "legs"}


@dataclass(frozen=True)
class Step:
    move: Move
    phase: str  # "ready" or "work"
    seconds: int


def build(routine_id: str, minutes: int, avoid=frozenset()) -> list[Step]:
    """One exercise per minute, repeating the routine's moves in order."""
    routine = next(r for r in ROUTINES if r.id == routine_id)
    moves = [m for m in routine.moves if m.name not in avoid] or list(routine.moves)
    steps = []
    for minute in range(minutes):
        move = moves[minute % len(moves)]
        steps += [Step(move, "ready", READY), Step(move, "work", WORK)]
    return steps


class Session:
    """Countdown through the steps. The caller feeds it the time that has passed."""

    def __init__(self, steps: list[Step]):
        self.steps, self.index, self.left = steps, 0, float(steps[0].seconds)
        self.done = False
        self._said = set()

    @property
    def step(self) -> Step:
        return self.steps[self.index]

    @property
    def seconds_left(self) -> int:
        return math.ceil(self.left - 1e-6)

    @property
    def number(self) -> int:
        return self.index // 2 + 1

    @property
    def count(self) -> int:
        return len(self.steps) // 2

    @property
    def total_left(self) -> int:
        if self.done:
            return 0
        return self.seconds_left + sum(s.seconds for s in self.steps[self.index + 1:])

    def tick(self, seconds: float) -> list[str]:
        """Events in order: "step" (a new one began), the cues in DUE, "done"."""
        events = []
        if self.done:
            return events
        self.left -= seconds
        for cue, phase, due in DUE:
            if phase == self.step.phase and cue not in self._said and self.left <= due + 1e-6:
                self._said.add(cue)
                events.append(cue)
        if self.left <= 1e-6:
            events.append(self._go(self.index + 1))
        return events

    def skip(self) -> list[str]:
        """Go to the next exercise."""
        return [] if self.done else [self._go((self.index // 2 + 1) * 2)]

    def _go(self, index: int) -> str:
        if index >= len(self.steps):
            self.done, self.left = True, 0.0
            return "done"
        self.index, self.left, self._said = index, float(self.steps[index].seconds), set()
        return "step"
