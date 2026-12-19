"""Full-screen exercise coach: choose a routine and a length, then follow along."""

import logging
import queue
import re
import threading
import time

import qtawesome as qta
from PyQt6.QtCore import QRectF, QSize, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import (QAbstractButton, QGridLayout, QHBoxLayout, QLabel, QProgressBar, QPushButton, QSizePolicy,
                             QStackedWidget, QVBoxLayout, QWidget)

from ..brain import exercise, exercise_cues, exercise_ks, profile
from ..brain.kashmiri import plain_script
from ..voice.music import Music, beep
from .figure import Figure, draw, scenery
from .scene import picture
from .words import settings_words
from .widgets import (ALERT, BUSY, DEEP, HEAD, INK, LAKE, LINE, LISTEN, MUTED, PAPER, PRIMARY, TINT,
                      VIOLET, Minutes,
                      ui_font)

log = logging.getLogger("sehat")

LANGUAGES = ("ks", "hi", "en")
# everything the coach shows or says, in each language; "hi" is Urdu in Roman letters, with the Hindi voice
CUES = {  # (shown, spoken); for Kashmiri the spoken part is the name of a ready sound clip
    "ks": {**{key: (line, f"ex_{key}") for key, line in exercise_ks.CUES.items()}, **exercise_ks.SHOWN},
    "hi": {"go": ("Shuru!", "शुरू कीजिए।"), "half": ("Aadha ho gaya", "बहुत अच्छा, आधा हो गया।"),
           "swap": ("Ab doosri taraf", "अब दूसरी तरफ़ से करें।"),
           "done": ("Shabash! Exercise poori ho gayi.", "शाबाश! आपकी एक्सरसाइज़ पूरी हो गई।"),
           "ready": "Tayyar ho jaayein", "work": "Ab karein", "paused": "Ruka hua hai",
           "safety": "Aaram se karein. Dard, chakkar ya saans phoole to ruk jaayein."},
    "en": {"go": ("Start!", "Start now."), "half": ("Halfway", "Well done, halfway."),
           "swap": ("Other side", "Now change sides."),
           "done": ("Well done! Your exercise is complete.", "Well done! Your exercise is complete."),
           "ready": "Get ready", "work": "Do it now", "paused": "Paused",
           "safety": "Go gently. Stop if you feel pain, dizziness or breathlessness."},
}
TEXT = {
    "ks": {"name": "کٲشر", "exercise": "کسرت", "pick": "کتھ جایہ چھ دود؟ اکھ کسرت ژٲرو۔",
           "long": "کوتاہ کال؟", "minutes": "منٹ", "count": "کسرتہ", "back": "واپس", "pause": "رکو",
           "resume": "جٲری تھٲوو", "next": "بیاکھ", "stop": "بند کرو", "again": "بیاکھ کسرت ژٲرو",
           "close": "بند", "left": "باقی"},
    "hi": {"name": "Urdu", "exercise": "Exercise", "pick": "Kahan takleef hai? Ek exercise chuniye.",
           "long": "Kitni der?", "minutes": "minute", "count": "exercise", "back": "Wapas", "pause": "Rokein",
           "resume": "Jaari rakhein", "next": "Agli", "stop": "Band karein", "again": "Doosri exercise chunein",
           "close": "Band", "left": "baaki"},
    "en": {"name": "English", "exercise": "Exercise", "pick": "Where does it trouble you? Choose an exercise.",
           "long": "How long?", "minutes": "minutes", "count": "exercises", "back": "Back", "pause": "Pause",
           "resume": "Continue", "next": "Next", "stop": "Stop", "again": "Choose another exercise",
           "close": "Close", "left": "left"},
}
ROUTINE_NAMES = {  # id: (title, line under it)
    "ks": {"neck": ("گردن تہ پھیکی", "گردنہ دود"), "back": ("تھر تہ کمر", "تھر دود"),
           "legs": ("کوٹھی تہ زنگہ", "کوٹھین دود"), "hands": ("ترنی اتھ کھۄر", "اتھ کھۄر گرم"),
           "warmup": ("وندس گرمی", "بدن گرم کرن"), "eyes": ("أچھ تہ شاہ", "أچھن آرام")},
    "hi": {"neck": ("Gardan aur kandhe", "Gardan ka dard"), "back": ("Peeth aur kamar", "Kamar ka dard"),
           "legs": ("Ghutne aur pair", "Ghutnon ka dard"), "hands": ("Thande haath pair", "Sardi ki akdan"),
           "warmup": ("Sardi warm-up", "Jism garam karein"), "eyes": ("Aankh aur saans", "Thakan door karein")},
    "en": {"neck": ("Neck & Shoulders", "Stiff, sore neck"), "back": ("Back & Waist", "Lower back ache"),
           "legs": ("Knees & Legs", "Aching knees"), "hands": ("Cold Hands & Feet", "Stiff with cold"),
           "warmup": ("Winter Warm-up", "Warm the whole body"), "eyes": ("Eyes & Breathing", "Rest and calm")},
}
# the move shown on each routine's card, and the card's colour
CARDS = {"neck": (1, PRIMARY), "back": (0, VIOLET), "legs": (0, LISTEN), "hands": (0, BUSY),
         "warmup": (1, LAKE), "eyes": (0, DEEP)}
SOS = "Emergency: 108 (ambulance).  Health advice: 104."
FRAME_MS = 40  # 25 frames a second


def clip_id(move) -> str:
    return "ex_" + re.sub(r"[^a-z]+", "_", move.name.lower()).strip("_")


class RoutineCard(QAbstractButton):
    """A picture of the exercise over its name. The picture is drawn once and kept."""

    def __init__(self, routine):
        super().__init__()
        index, self.colour = CARDS[routine.id]
        self.routine, self.move_drawn = routine, routine.moves[index]
        self.title, self.subtitle, self._art = "", "", None
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)
        self.setMinimumHeight(150)

    def name(self, title: str, subtitle: str):
        self.title, self.subtitle = title, subtitle
        self.setText(title)
        self.setAccessibleName(title)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        box = QRectF(self.rect()).adjusted(1.5, 1.5, -1.5, -1.5)
        p.setPen(QPen(QColor(self.colour), 3 if self.isDown() or self.hasFocus() else 2))
        p.setBrush(QColor(TINT if self.isDown() else PAPER))
        p.drawRoundedRect(box, 18, 18)
        tall = any("\u0600" <= c <= "\u06ff" for c in self.title)
        art = QSize(self.width() - 16, self.height() - (108 if tall else 66))
        if self._art is None or self._art.size() != art:
            self._art = QPixmap(art)
            self._art.fill(Qt.GlobalColor.transparent)
            q = QPainter(self._art)
            whole = QRectF(0, 0, art.width(), art.height())
            scenery(q, whole)
            draw(q, whole, self.move_drawn, 2.0)
            q.end()
        p.drawPixmap(8, 8, self._art)
        p.setPen(QColor(INK))
        font = ui_font()
        font.setPixelSize(20 if tall else 21)
        font.setWeight(QFont.Weight.ExtraBold)
        p.setFont(font)
        p.drawText(QRectF(8, self.height() - (100 if tall else 57), self.width() - 16, 52 if tall else 28),
                   Qt.AlignmentFlag.AlignCenter, self.title)
        font.setPixelSize(16 if tall else 15)
        font.setWeight(QFont.Weight.Normal)
        p.setFont(font)
        p.setPen(QColor(MUTED))
        p.drawText(QRectF(8, self.height() - (48 if tall else 30), self.width() - 16, 42 if tall else 22),
                   Qt.AlignmentFlag.AlignCenter, self.subtitle)


# (share of the move still left, colour): green with time in hand, then blue, then amber near the end
_TIME_COLOURS = ((1.0, "#2F9E6E"), (.7, "#2F9E6E"), (.5, "#3B6EA8"), (.25, "#D9901C"), (0.0, "#D9901C"))


def time_colour(share: float, seconds: int) -> str:
    """The timer's colour, blending as the time runs. Red for the counted-down last seconds."""
    if seconds <= exercise.COUNTDOWN:
        return ALERT
    share = max(0.0, min(1.0, share))
    for (high, first), (low, then) in zip(_TIME_COLOURS, _TIME_COLOURS[1:]):
        if share >= low:
            towards = (high - share) / (high - low)
            a, b = QColor(first), QColor(then)
            mix = [round(x + (y - x) * towards) for x, y in zip(a.getRgb()[:3], b.getRgb()[:3])]
            return QColor(*mix).name()
    return ALERT


class Ring(QWidget):
    """The seconds left, inside a circle that empties and changes colour."""

    def __init__(self):
        super().__init__()
        self.number, self.share, self.colour = 0, 1.0, PRIMARY
        self.setFixedSize(112, 112)

    def show_time(self, number: int, share: float, colour: str):
        if (number, colour) != (self.number, self.colour) or abs(share - self.share) > .004:
            self.number, self.share, self.colour = number, share, colour
            self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        box = QRectF(self.rect()).adjusted(8, 8, -8, -8)
        pale = QColor(self.colour)
        pale.setAlpha(45)  # the used part of the circle, in the same colour
        p.setPen(QPen(pale, 11))
        p.drawEllipse(box)
        p.setPen(QPen(QColor(self.colour), 11, cap=Qt.PenCapStyle.RoundCap))
        p.drawArc(box, 90 * 16, int(360 * 16 * max(0.0, min(1.0, self.share))))
        font = ui_font()
        font.setPixelSize(44)
        font.setWeight(QFont.Weight.ExtraBold)
        p.setFont(font)
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, str(self.number))


STYLE = f"""
QWidget#coach QLabel {{ background: transparent; }}
QLabel#coachTitle {{ font-family: {HEAD}; font-size: 24px; font-weight: 700; color: {DEEP}; }}
QLabel#move {{ font-size: 27px; font-weight: 800; color: {DEEP}; }}
QLabel#how {{ font-size: 21px; }}
QLabel#phase {{ font-size: 18px; font-weight: 800; }}
QLabel#small {{ font-size: 15px; color: {MUTED}; }}
QPushButton#sos {{ background: {ALERT}; color: white; border: 2px solid {ALERT}; font-weight: 800; }}
QPushButton#primary {{ background: {PRIMARY}; color: white; border: 2px solid {PRIMARY}; font-size: 19px; font-weight: 700; }}
QProgressBar {{ background: {LINE}; border: none; border-radius: 5px; max-height: 10px; }}
QProgressBar::chunk {{ background: {LISTEN}; border-radius: 5px; }}
"""


# Nastaliq letters stand much taller than English ones, so Kashmiri is set a size smaller
KS_STYLE = """
QLabel#coachTitle, QLabel#move, QLabel#how, QLabel#small { padding-left: 4px; padding-right: 14px; }
QLabel#coachTitle { font-size: 26px; }
QLabel#move { font-size: 30px; }
QLabel#how { font-size: 22px; }
QLabel#phase { font-size: 20px; }
QLabel#small { font-size: 17px; }
"""


class Voice:
    """Says one cue at a time. An important cue cuts off the old one; a small one waits its turn,
    so instructions are not lost half way. The timer never waits for the voice."""

    def __init__(self, speaker):
        self.speaker = speaker
        self.music = None  # steps back while something is being said
        self._cancel = threading.Event()
        self._waiting = queue.Queue()  # one worker, so cues are said in the order they were asked
        threading.Thread(target=self._run, daemon=True).start()

    def say(self, text: str, style: str, wait: bool = False):
        if not wait:
            self.stop()
        self._waiting.put((text, style, self._cancel))

    def _run(self):
        while True:
            text, style, cancel = self._waiting.get()
            if cancel.is_set():
                continue
            try:
                if self.music:
                    self.music.duck(600)
                self.speaker.say(text, style, cancel.is_set)
            except Exception:
                log.exception("speak")
            if self.music:
                self.music.duck(.3)

    def stop(self):
        self._cancel.set()
        self._cancel = threading.Event()


class Coach(QWidget):
    def paintEvent(self, _):
        p = QPainter(self)  # the same winter morning as the chat, paled so the words stand out
        p.drawPixmap(0, 0, picture(self.width(), self.height()))
        p.fillRect(self.rect(), QColor(245, 247, 249, 200))

    def __init__(self, parent, speaker, on_close):
        super().__init__(parent)
        self.setObjectName("coach")
        self.setStyleSheet(STYLE)
        self.voice = Voice(speaker)
        self.music, self.music_on = Music(), True
        self.voice.music = self.music
        self._counted = None
        self.on_close = on_close
        self.style_name = "hi"
        self.routine = None
        self.session = None
        self.paused = False
        self.tip_shown = False
        self.elapsed = 0.0  # seconds within the current step, drives the figure
        self._last = 0.0
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)  # even steps, so movement does not judder
        self._timer.timeout.connect(self._tick)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(22, 14, 22, 14)
        top = QHBoxLayout()
        self.title = QLabel()
        self.title.setObjectName("coachTitle")
        self.title.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        top.addWidget(self.title, 1)
        self.total = QLabel()
        self.total.setObjectName("small")
        top.addWidget(self.total)
        self.language_button = self._button("", "language", "mdi6.translate", INK, self.switch_language)
        self.language_button.setAccessibleName("Exercise language")
        top.addWidget(self.language_button)
        sos = self._button("SOS", "sos", "mdi6.phone-alert", "white", self.show_sos)
        self.music_button = self._button("", "", "mdi6.music", INK, self.toggle_music)
        self._set_music_button()
        top.addWidget(self.music_button)
        top.addWidget(sos)
        self.close_button = self._button("Close", "", "mdi6.close", INK, self.leave)
        top.addWidget(self.close_button)
        for button in getattr(parent, "window_buttons", lambda: ())():
            top.addWidget(button)
        outer.addLayout(top)

        self.pages = QStackedWidget()
        outer.addWidget(self.pages, 1)
        self.pages.addWidget(self._routine_page())
        self.pages.addWidget(self._length_page())
        self.pages.addWidget(self._play_page())
        self.pages.addWidget(self._done_page())
        self.hide()

    def _button(self, text, name, icon=None, colour=INK, action=None, size=22):
        button = QPushButton(text)
        button.setObjectName(name)
        if icon:
            button.setIcon(qta.icon(icon, color=colour))
            button.setIconSize(QSize(size, size))
        if action:
            button.clicked.connect(action)
        return button

    # ── pages ──
    def _routine_page(self):
        page = QWidget()
        page.setObjectName("clear")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 8, 0, 0)
        self.pick = QLabel()
        self.pick.setObjectName("small")
        layout.addWidget(self.pick)
        grid = QGridLayout()
        grid.setSpacing(12)
        self.cards = []
        for i, routine in enumerate(exercise.ROUTINES):
            card = RoutineCard(routine)
            card.clicked.connect(lambda _, r=routine: self.choose(r))
            grid.addWidget(card, i // 3, i % 3)
            self.cards.append(card)
        layout.addLayout(grid, 1)
        return page

    def _length_page(self):
        page = QWidget()
        page.setObjectName("clear")
        layout = QVBoxLayout(page)
        layout.addStretch()
        question = self.question = QLabel()
        question.setObjectName("move")
        question.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(question)
        layout.addSpacing(18)
        row = QHBoxLayout()
        row.setSpacing(16)
        self.lengths = []
        for minutes, colour in zip(exercise.DURATIONS, (LAKE, VIOLET, PRIMARY)):
            button = Minutes(minutes, colour)
            button.clicked.connect(lambda _, m=minutes: self.start(m))
            row.addWidget(button)
            self.lengths.append(button)
        layout.addLayout(row)
        layout.addSpacing(12)
        self.personal = QLabel()  # what was left out for this person, and why to take care
        self.personal.setObjectName("small")
        self.personal.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.personal.setWordWrap(True)
        layout.addWidget(self.personal)
        layout.addStretch()
        back = self.back_button = self._button("Back", "", "mdi6.arrow-left", INK, self.show_routines)
        layout.addWidget(back, 0, Qt.AlignmentFlag.AlignCenter)
        return page

    def _play_page(self):
        page = QWidget()
        page.setObjectName("clear")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 6, 0, 0)
        layout.setSpacing(10)
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        layout.addWidget(self.progress)
        middle = QHBoxLayout()
        middle.setSpacing(22)
        self.figure = Figure()
        middle.addWidget(self.figure, 5)
        words = QVBoxLayout()
        words.setSpacing(2)
        self.phase = QLabel()
        self.phase.setObjectName("phase")
        self.name = QLabel()
        self.name.setObjectName("move")
        self.how = QLabel()
        self.how.setObjectName("how")
        self.clock = Ring()
        for label in (self.name, self.how):
            label.setWordWrap(True)
            label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Minimum)  # keep the column wide
        words.addWidget(self.phase, 0, Qt.AlignmentFlag.AlignLeft)
        words.addWidget(self.name)
        words.addWidget(self.how)
        words.addStretch()
        words.addWidget(self.clock)
        column = QWidget()
        column.setObjectName("clear")
        column.setLayout(words)
        column.setFixedWidth(490)
        words.setContentsMargins(0, 0, 0, 0)
        middle.addWidget(column)
        layout.addLayout(middle, 1)
        self.safety = QLabel()
        self.safety.setObjectName("small")
        self.safety.setWordWrap(True)
        layout.addWidget(self.safety)
        controls = QHBoxLayout()
        controls.setSpacing(14)
        self.pause_button = self._button("Pause", "primary", "mdi6.pause", "white", self.toggle_pause)
        self.next_button = self._button("Next exercise", "", "mdi6.skip-next", INK, self.skip)
        self.stop_button = self._button("Stop", "", "mdi6.stop-circle-outline", ALERT, self.show_routines)
        for button, stretch in ((self.stop_button, 2), (self.pause_button, 4), (self.next_button, 3)):
            button.setMinimumHeight(64)
            controls.addWidget(button, stretch)
        layout.addLayout(controls)
        return page

    def _done_page(self):
        page = QWidget()
        page.setObjectName("clear")
        layout = QVBoxLayout(page)
        layout.addStretch()
        self.praise = QLabel()
        self.praise.setObjectName("move")
        self.praise.setWordWrap(True)
        self.praise.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.praise)
        self.advice = QLabel()
        self.advice.setObjectName("how")
        self.advice.setWordWrap(True)
        self.advice.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.advice)
        layout.addSpacing(18)
        again = self.again_button = self._button("Choose another exercise", "primary", action=self.show_routines)
        again.setMinimumSize(360, 70)
        layout.addWidget(again, 0, Qt.AlignmentFlag.AlignCenter)
        layout.addStretch()
        return page

    # ── flow ──
    def open(self, style: str, routine_id: str = ""):
        self.style_name = style
        self.setGeometry(self.parentWidget().rect())
        self.show()
        self.raise_()
        self.music_on = profile.load()["music"]
        self._set_music_button()
        self.show_routines()
        self._words()
        for routine in exercise.ROUTINES:
            if routine.id == routine_id:
                self.choose(routine)
        if self.music_on:
            self.music.start()

    def switch_language(self):
        self.style_name = LANGUAGES[(LANGUAGES.index(self.style_name) + 1) % len(LANGUAGES)]
        self.voice.stop()
        self._words()
        if self.session is not None:  # say and show the current move again, without losing time
            self._show_step()
            if not self.paused:
                self._say_step()
            else:
                self.phase.setText(CUES[self.style_name]["paused"])

    def _words(self):
        """Put every fixed label into the chosen language."""
        text, names = TEXT[self.style_name], ROUTINE_NAMES[self.style_name]
        self.setStyleSheet(STYLE + (KS_STYLE if self.style_name == "ks" else ""))
        self.language_button.setText(text["name"])
        self.close_button.setText(text["close"])
        self.pick.setText(text["pick"])
        self.question.setText(text["long"])
        self.back_button.setText(text["back"])
        self.next_button.setText(text["next"])
        self.stop_button.setText(text["stop"])
        self.again_button.setText(text["again"])
        for card in self.cards:
            card.name(*names[card.routine.id])
        for button in self.lengths:
            button.word, button.line = text["minutes"], f"{button.minutes} {text['count']}"
            button.update()
        self._set_pause_button()
        page = self.pages.currentIndex()
        if page == 0:
            self.title.setText(text["exercise"])
        elif page in (1, 2):
            self.title.setText(names[self.routine.id][0])
            self._personal_note()
        else:
            self._show_advice()

    def leave(self):
        self._halt()
        self.music.stop()
        self.hide()
        self.on_close()

    def _halt(self):
        self._timer.stop()
        self.voice.stop()
        self.session = None

    def show_routines(self):
        self._halt()
        self.title.setText(TEXT[self.style_name]["exercise"])
        self.total.setText("")
        self.pages.setCurrentIndex(0)

    def choose(self, routine):
        self.routine = routine
        self.title.setText(ROUTINE_NAMES[self.style_name][routine.id][0])
        self._personal_note()
        self.pages.setCurrentIndex(1)

    def _who(self) -> dict:
        return profile.current(profile.load())

    def _personal_note(self):
        who, words = self._who(), settings_words(self.style_name)
        skipped = [m.name for m in self.routine.moves if m.name in profile.left_out(who)]
        if self.style_name == "ks":
            skipped = [plain_script(exercise_ks.MOVES[name][0]) for name in skipped]
        lines = [words["skipped"].format("، ".join(skipped) if self.style_name == "ks" else ", ".join(skipped))] if skipped else []
        if profile.should_ask_a_doctor(who):
            lines.append(words["doctor"])
        self.personal.setText("\n".join(lines))
        self.personal.setVisible(bool(lines))

    def start(self, minutes: int):
        self.session = exercise.Session(exercise.build(self.routine.id, minutes, profile.left_out(self._who())))
        self.paused = False
        self.progress.setRange(0, minutes * 60)
        self.safety.setText(CUES[self.style_name]["safety"])
        self.pages.setCurrentIndex(2)
        self._set_pause_button()
        self._new_step()
        self._last = time.monotonic()
        self._timer.start(FRAME_MS)

    def _new_step(self):
        self.elapsed = 0.0
        self.tip_shown = False
        self._show_step()
        self._say_step()
        self._refresh()

    def _colour(self) -> str:
        return BUSY if self.session.step.phase == "ready" else PRIMARY

    def _show_step(self):
        step, cues = self.session.step, CUES[self.style_name]
        move = step.move
        if self.style_name == "ks":
            name, how = exercise_ks.MOVES[move.name]
        else:
            name, how = move.name, move.hi if self.style_name == "hi" else move.en
        self.name.setText(name)
        self.how.setText(self._tip()[0] if self.tip_shown else how)
        self.phase.setText(f"{cues[step.phase]}   {self.session.number} / {self.session.count}")
        self.phase.setStyleSheet(f"background: {self._colour()}; color: white; border-radius: 14px; padding: 4px 16px;")
        self.safety.setText(cues["safety"])

    def _tip(self) -> tuple[str, str]:
        """(shown, spoken) for the move on screen."""
        move = self.session.step.move
        shown, spoken = exercise_cues.INDEX[self.style_name]
        tip = exercise_cues.TIPS[move.name]
        if self.style_name == "ks":
            return plain_script(tip[shown]), clip_id(move).replace("ex_", "ex_tip_", 1)
        return tip[shown], tip[spoken]

    def _cue(self, event: str):
        """A short warning: about to start, ten seconds left, nearly over."""
        shown, spoken = exercise_cues.INDEX[self.style_name]
        line = exercise_cues.CUES[event]
        text = plain_script(line[shown]) if self.style_name == "ks" else line[shown]
        self.phase.setText(f"{text}   {self.session.number} / {self.session.count}")
        self.voice.say(f"ex_{event}" if self.style_name == "ks" else line[spoken], self.style_name, wait=True)

    def _show_advice(self):
        self.praise.setText(CUES[self.style_name]["done"][0])
        shown = exercise_cues.INDEX[self.style_name][0]
        line = exercise_cues.ADVICE[self.routine.id][shown]
        self.advice.setText(plain_script(line) if self.style_name == "ks" else line)

    def _say_step(self):
        move = self.session.step.move
        if self.session.step.phase == "work":
            self.voice.say(CUES[self.style_name]["go"][1], self.style_name)
        elif self.style_name == "ks":
            self.voice.say(clip_id(move), "ks")
        elif self.style_name == "hi":
            self.voice.say(f"{move.name_hi}। {move.speech}", "hi")
        else:
            self.voice.say(f"{move.name}. {move.en}", "en")

    def _refresh(self):
        session = self.session
        share = session.left / session.step.seconds
        self.clock.show_time(session.seconds_left, share, time_colour(share, session.seconds_left))
        left = session.total_left
        self.total.setText(f"{left // 60}:{left % 60:02d} {TEXT[self.style_name]['left']}")
        self.progress.setValue(self.progress.maximum() - left)
        second_half = session.step.phase == "work" and session.left <= session.step.seconds / 2
        self.figure.show_move(session.step.move, self.elapsed, session.step.move.sided and second_half)

    def toggle_music(self):
        self.music_on = not self.music_on
        self.music.start() if self.music_on else self.music.stop()
        self._set_music_button()

    def _set_music_button(self):
        self.music_button.setIcon(qta.icon("mdi6.music" if self.music_on else "mdi6.music-off", color=INK))
        self.music_button.setToolTip("Music on" if self.music_on else "Music off")
        self.music_button.setAccessibleName(self.music_button.toolTip())

    def _count(self):
        """A beep at 3, 2 and 1, before an exercise starts and before it ends."""
        session = self.session
        if session is None:
            return
        now = (session.index, session.seconds_left)
        if session.seconds_left <= exercise.COUNTDOWN and now != self._counted:
            self._counted = now
            beep()

    def _tick(self):
        now = time.monotonic()
        passed, self._last = min(now - self._last, 1.0), now
        if self.paused or self.session is None:
            return
        self.elapsed += passed
        events = self.session.tick(passed)
        if "done" in events or "step" in events:  # the end of a countdown, going in or coming out
            beep(go=True)
        self._handle(events)
        self._count()

    def _handle(self, events):
        cues = CUES[self.style_name]
        for event in events:
            if event == "done":
                self._finish()
                return
            if event == "step":
                self._new_step()
            elif event == "half":
                shown, spoken = cues["swap" if self.session.step.move.sided else "half"]
                self.phase.setText(f"{shown}   {self.session.number} / {self.session.count}")
                self.voice.say(spoken, self.style_name, wait=True)
            elif event == "tip":
                self.tip_shown = True
                shown, spoken = self._tip()
                self.how.setText(shown)
                self.voice.say(spoken, self.style_name, wait=True)
            else:
                self._cue(event)
        self._refresh()

    def _finish(self):
        praise = CUES[self.style_name]["done"][1]
        self._timer.stop()
        self.session = None
        self.total.setText("")
        self._show_advice()
        self.pages.setCurrentIndex(3)
        self.voice.say(praise, self.style_name)
        advice = exercise_cues.ADVICE[self.routine.id][exercise_cues.INDEX[self.style_name][1]]
        self.voice.say(f"ex_done_{self.routine.id}" if self.style_name == "ks" else advice, self.style_name, wait=True)

    def toggle_pause(self):
        if self.session is None:
            return
        self.paused = not self.paused
        if self.paused:
            self.voice.stop()
            self.phase.setText(CUES[self.style_name]["paused"])
        else:
            self.phase.setText(f"{CUES[self.style_name][self.session.step.phase]}   "
                               f"{self.session.number} / {self.session.count}")
            self.safety.setText(CUES[self.style_name]["safety"])
        self._set_pause_button()

    def _set_pause_button(self):
        self.pause_button.setText(TEXT[self.style_name]["resume" if self.paused else "pause"])
        self.pause_button.setIcon(qta.icon("mdi6.play" if self.paused else "mdi6.pause", color="white"))

    def skip(self):
        if self.session is None:
            return
        if self.paused:
            self.toggle_pause()
        self._handle(self.session.skip())

    def show_sos(self):
        if self.session is not None and not self.paused:
            self.toggle_pause()
        if self.session is not None:
            self.safety.setText(SOS)
        self.title.setText(SOS)
