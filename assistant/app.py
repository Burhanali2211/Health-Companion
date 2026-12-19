"""Chillai Kalan Health & Wellness Companion: offline voice assistant screen."""

import logging
import logging.handlers
import queue
import sys
import threading
import time
from pathlib import Path

import qtawesome as qta
from PyQt6.QtCore import QTimer, QEvent, QLockFile, QObject, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QIcon, QKeySequence, QShortcut
from PyQt6.QtWidgets import (QApplication, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMainWindow,
                             QPushButton, QScrollArea, QScroller, QSizePolicy, QStackedWidget, QToolButton, QVBoxLayout,
                             QWidget)

from .brain import engine, history, kashmiri, llm
from .voice import kspeech, recorder, stt, tts
from .brain import exercise
from .ui.coach import ROUTINE_NAMES, Coach
from .brain.llm import split_sentences
from .brain.season import banner
from .brain.textnorm import detect_style, reveal, romanize
from .ui.intro import Intro
from .ui.scene import Scene
from .brain import profile
from .ui.settings import Settings
from .ui.keyboard import Keyboard, OpenOnTap
from .ui.words import HINTS_KS, NO_MIC, home, season_line
from .ui.widgets import ALERT, Bubble, DEEP, Feature, INK, LAKE, LISTEN, PRIMARY, SKY, STYLE, TalkButton, Tile, VIOLET, load_fonts, arabic

log = logging.getLogger("sehat")
_MAX_BUBBLES = 40  # keeps a long-running kiosk light

STATES = ("loading", "idle", "listening", "thinking", "speaking")
NOTES = {"ready": "Health guide", "model": "AI answer. Please check with a doctor.", "alert": "Call 108 now"}
FACT_QUESTION = {"hi": "Koi dilchasp baat batao", "en": "Tell me something interesting"}
HINTS = {  # shown only while something is happening
    "loading": "Getting ready…  /  Thoda intezar karein",
    "idle": "",
    "listening": "Speak, then tap the mic again  /  Boliye, phir mic dabayein",
    "thinking": "Finding your answer…  /  Jawab dhoondh raha hoon",
    "speaking": "Answering  /  Jawab",
}
KOSHUR_HINTS = {
    "listening": "Speak Kashmiri now. Tap کٲشر again when you finish  /  کٲشر بولو",
}
NOT_HEARD = {"hi": "Mujhe samajh nahi aaya. Aap kya kehna chahte hain? Dobara boliye.",
             "en": "I did not understand. What do you mean? Please say it again."}
SOS = "Emergency: 108 (ambulance)\nHealth advice: 104\nMind health, Tele MANAS: 14416"


TOPICS = (("What is harissa?", "mdi6.pot-steam-outline", "What is harissa?"),
          ("Kangri safety", "mdi6.fire", "Kangri safety tips"),
          ("I cannot sleep", "mdi6.weather-night", "I cannot sleep at night"))


class Signals(QObject):
    # Every signal carries the turn number so a stopped answer cannot reach the screen.
    state = pyqtSignal(int, str)
    heard = pyqtSignal(int, str)
    chunk = pyqtSignal(int, str, str, str, str)  # show, speak, style, kind
    note = pyqtSignal(int, str)
    reveal = pyqtSignal(int, int, float)  # which sentence, how much of it has been said
    level = pyqtSignal(float)
    offer = pyqtSignal(int, str, str)  # routine, language


# (shown on the button, said after the answer)
OFFERS = {"ks": ("یہ کسرت ہیکہ مدد کرتھ۔\n{}  -  کھولو", "ex_offer"),
          "hi": ("Is exercise se aaram mil sakta hai.\n{}  -  yahan dabayein",
                 "इसके लिए कसरत से भी आराम मिल सकता है। नीचे का बटन दबाएं।"),
          "en": ("Gentle exercises may help.\n{}  -  tap to open",
                 "Some gentle exercises may help. Tap the button below.")}


class OfferButton(QPushButton):
    """A button in the chat, under the answer it belongs to."""

    note = None

    def __init__(self, text: str):
        super().__init__(text)
        self.setObjectName("offer")
        self.setIcon(qta.icon("mdi6.yoga", color="white"))
        self.setIconSize(QSize(20, 20))
        if arabic(text):  # two Nastaliq lines
            self.setMinimumHeight(96)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(f"QPushButton {{ background: {LISTEN}; color: white; border: none; "
                           f"font-size: 15px; min-height: {96 if arabic(text) else 48}px; padding: 2px 14px; text-align: left; }}")

    def fit(self, widest: int, full: bool = False):
        self.setMaximumWidth(widest)


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        load_fonts()
        self.turn = 0
        self.cancel = threading.Event()
        self.finish_recording = threading.Event()
        self.state = "loading"
        self.listening_since = 0.0
        self.mic_live = False
        self.has_mic = recorder.connected()
        self.ready = False  # nothing may unlock the talk button before models load
        self.history: list[dict] = []
        self.store = history.Store()
        self.chat_id: str | None = None
        self.reply_style = "hi"  # Hinglish unless the user chooses English
        self.auto = True  # answer in whichever language the question came in
        self.only_koshur = False  # every recording is Kashmiri
        self.koshur = False  # this recording is in Kashmiri, not Hindi or English
        self.last: list[tuple[str, str]] = []
        self.bot_bubble = None
        self.parts: list[str] = []  # sentences of the current answer
        self.kind = "ready"
        self.speaker = tts.Speaker()
        self.signals = Signals()
        self.signals.state.connect(self.on_state)
        self.signals.heard.connect(self.on_heard)
        self.signals.offer.connect(self.on_offer)
        self.spoke = ""  # "ks" after a Kashmiri question, so the coach opens in Kashmiri
        self.signals.chunk.connect(self.on_chunk)
        self.signals.note.connect(self.on_note)
        self.signals.reveal.connect(self.on_reveal)
        self.signals.level.connect(self.on_level)
        self._build()
        self.apply_settings()
        self.set_state("loading")
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFocus()  # no button starts out looking selected
        threading.Thread(target=self._warm_up, daemon=True).start()

    # ── screen ──
    def _button(self, text, name, icon=None, colour=INK, action=None):
        button = QPushButton(text)
        button.setObjectName(name)
        if icon:
            button.setIcon(qta.icon(icon, color=colour, color_disabled="#98A8B5"))
            button.setIconSize(QSize(20, 20))
        if action:
            button.clicked.connect(action)
        return button

    def _nav(self, text, name, icon, action):
        """A side rail button: an icon with its name under it."""
        button = QToolButton()
        button.setObjectName(name)
        button.setText(text)
        button.setAccessibleName(text)
        button.setIcon(qta.icon(icon, color="white" if name == "sos" else INK))
        button.setIconSize(QSize(22, 22))
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        button.clicked.connect(action)
        return button

    def _build(self):
        self.setWindowTitle("Chillai Kalan Health & Wellness Companion")
        self.setMinimumSize(800, 480)  # lets the layout shrink its labels on a small panel
        root = Scene()
        self.setCentralWidget(root)
        across = QHBoxLayout(root)
        across.setContentsMargins(0, 0, 0, 0)
        across.setSpacing(0)

        side = QWidget()
        side.setObjectName("side")
        side.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        side.setFixedWidth(80)
        self.side = side
        menu = QVBoxLayout(side)
        menu.setContentsMargins(7, 10, 7, 10)
        menu.setSpacing(4)
        self.chat_button = self._nav("Chat", "navOn", "mdi6.chat-outline", self.show_chat)
        self.exercise_button = self._nav("Exercise", "nav", "mdi6.yoga", lambda: self.open_coach())
        self.history_button = self._nav("History", "nav", "mdi6.history", self.toggle_history)
        self.new_button = self._nav("New", "nav", "mdi6.plus", self.new_chat)
        self.language_button = self._nav("Auto", "nav", "mdi6.translate", self.switch_language)
        self.language_button.setAccessibleName("Reply language")
        for button in (self.chat_button, self.exercise_button, self.history_button, self.new_button,
                       self.language_button):
            menu.addWidget(button)
        self.guide_button = self._nav("Guide", "nav", "mdi6.help-circle-outline", lambda: self.show_guide())
        menu.addWidget(self.guide_button)
        menu.addStretch()
        self.sos_button = self._nav("SOS", "sos", "mdi6.phone-alert",
                                    lambda: self.add_bubble(SOS, "alert", NOTES["alert"]))
        menu.addWidget(self.sos_button)
        self.profile_button = self._nav("Profile", "nav", "mdi6.account-cog", self.open_settings)
        menu.addWidget(self.profile_button)
        across.addWidget(side)
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        across.addLayout(layout, 1)
        # full screen has no title bar, so minimize and full screen are buttons of our own
        self.screen_buttons: list[tuple[QPushButton, QPushButton]] = []
        corner = QHBoxLayout()
        corner.setContentsMargins(0, 8, 12, 0)
        corner.setSpacing(6)
        corner.addStretch()
        for button in self.window_buttons():
            corner.addWidget(button)
        self.quit_button = self._button("", "window", "mdi6.close", INK, self.close)
        self.quit_button.setFixedSize(44, 40)
        self.quit_button.setAccessibleName("Close")
        self.quit_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        corner.addWidget(self.quit_button)
        layout.addLayout(corner)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.viewport().setAutoFillBackground(False)
        body = QWidget()
        body.setObjectName("chatbody")
        page = QVBoxLayout(body)
        page.setContentsMargins(20, 12, 20, 12)
        self.welcome = QWidget()
        self.welcome.setObjectName("welcome")
        grid = QGridLayout(self.welcome)
        grid.setContentsMargins(0, 4, 0, 0)
        grid.setSpacing(12)
        centre = Qt.AlignmentFlag.AlignHCenter
        self.words_on_home = []
        for row, (text, name) in enumerate((("Chillai Kalan", "brand"),
                                            ("Salaam! Your health companion for Kashmir's winter", "hello"))):
            label = QLabel(text)
            label.setObjectName(name)
            grid.addWidget(label, row, 0, centre)
            self.words_on_home.append(label)
        self.season_card = self._button(banner(self.reply_style), "season", None,
                                        action=lambda: self.ask(FACT_QUESTION[self.reply_style]))
        grid.addWidget(self.season_card, 2, 0, centre)
        self.cards_on_home, self.chips_on_home = [], []
        cards = QHBoxLayout()
        cards.setSpacing(10)
        cards.addStretch()
        speak = (self.talk_koshur if kspeech.available() else self.talk)
        for title, line, icon, colour, action in (
                ("Speak Kashmiri", "Or Hindi, English", "mdi6.microphone", SKY, lambda: speak()),
                ("Exercises", "Neck, back, knees", "mdi6.yoga", LISTEN, lambda: self.open_coach()),
                ("Winter care", "Stay warm and well", "mdi6.snowflake", PRIMARY,
                 lambda: self.ask("how to stay warm in winter")),
                ("Emergency 108", "I am not a doctor", "mdi6.phone-alert", ALERT,
                 lambda: self.add_bubble(SOS, "alert", NOTES["alert"]))):
            card = Feature(title, line, icon, colour)
            card.clicked.connect(lambda _, act=action: act())
            cards.addWidget(card, 10)
            self.cards_on_home.append(card)
        cards.addStretch()
        grid.setRowMinimumHeight(3, 6)
        grid.addLayout(cards, 4, 0)
        topics = QHBoxLayout()
        topics.setSpacing(8)
        topics.addStretch()
        for text, icon, question in TOPICS:
            chip = self._button(text, "chip", icon, PRIMARY)
            chip.clicked.connect(lambda _, q=question, c=chip: self.ask(q, c.text()))
            topics.addWidget(chip)
            self.chips_on_home.append(chip)
        topics.addStretch()
        grid.addLayout(topics, 5, 0)
        grid.setRowStretch(6, 1)  # the lake and the houseboats stay clear
        self.welcome_grid = grid
        page.addWidget(self.welcome, 100)
        self.chat = QVBoxLayout()
        self.chat.setSpacing(10)
        self.chat.addStretch()
        page.addLayout(self.chat, 1)
        self.scroll.setWidget(body)
        self.scroll.verticalScrollBar().rangeChanged.connect(
            lambda _, maximum: self.scroll.verticalScrollBar().setValue(
                maximum if self.welcome.isHidden() else 0))  # follow the chat; the greeting starts at the top
        QScroller.grabGesture(self.scroll.viewport(), QScroller.ScrollerGestureType.TouchGesture)
        self.saved = QScrollArea()
        self.saved.setWidgetResizable(True)
        self.saved.viewport().setAutoFillBackground(False)
        QScroller.grabGesture(self.saved.viewport(), QScroller.ScrollerGestureType.TouchGesture)
        self.pages = QStackedWidget()
        self.pages.addWidget(self.scroll)
        self.pages.addWidget(self.saved)
        layout.addWidget(self.pages, 1)

        dock = QWidget()
        dock.setObjectName("dock")
        bottom = QVBoxLayout(dock)
        bottom.setContentsMargins(20, 2, 20, 12)
        bottom.setSpacing(4)
        self.hint = QLabel()
        self.hint.setObjectName("hint")
        self.hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hint.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        bottom.addWidget(self.hint)
        controls = QHBoxLayout()
        controls.setSpacing(8)
        # Stop and Replay only show when they can do something
        self.stop_button = self._button("Stop", "control", "mdi6.stop", INK, self.stop)
        self.repeat_button = self._button("", "control", "mdi6.volume-high", INK, self.repeat)
        self.repeat_button.setAccessibleName("Listen again")
        self.repeat_button.setToolTip("Listen again")
        self.input = QLineEdit()
        self.input.setPlaceholderText("Type, or tap the mic")
        self.input.returnPressed.connect(self.send_typed)
        send = self._button("", "send", "mdi6.send", "white", self.send_typed)
        send.setAccessibleName("Send")
        send.setVisible(False)
        self.input.textChanged.connect(lambda text: send.setVisible(bool(text.strip())))
        # Kashmiri has its own button: hidden behind a setting, people spoke it to the Hindi listener
        self.koshur_button = self._button("کٲشر", "control", None, action=self.talk_koshur)
        self.koshur_button.setAccessibleName("Speak Kashmiri")
        self.koshur_button.setMinimumWidth(76)
        self.koshur_button.setVisible(kspeech.available())
        self.talk_button = TalkButton()
        self.talk_button.clicked.connect(self.talk)
        controls.addWidget(self.stop_button)
        controls.addWidget(self.repeat_button)
        controls.addWidget(self.input, 1)
        controls.addWidget(send)
        controls.addWidget(self.koshur_button)
        controls.addWidget(self.talk_button)
        bottom.addLayout(controls)
        layout.addWidget(dock)
        self.coach = Coach(self, self.speaker, self.left_coach)
        self.settings = Settings(self)
        self.keyboard = Keyboard(self)
        for box in (self.input, self.settings.name):
            OpenOnTap(self.keyboard, box)
        self.mic_watch = QTimer(self)
        self.mic_watch.timeout.connect(self.check_mic)
        self.mic_watch.start(2000)
        self.intro = Intro(self)  # over everything; opened by the launcher
        QShortcut(QKeySequence("Escape"), self, self.escape)

    # ── minimize and full screen ──
    def window_buttons(self) -> tuple[QPushButton, QPushButton]:
        """A minimize and a full screen button; each screen that covers the others has its own pair."""
        smaller = self._button("", "window", "mdi6.window-minimize", INK, self.showMinimized)
        full = self._button("", "window", "mdi6.fullscreen", INK, self.toggle_full_screen)
        for button, name in ((smaller, "Minimize"), (full, "Full screen")):
            button.setFixedSize(44, 40)
            button.setAccessibleName(name)
            button.setToolTip(name)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)  # or it opens with a ring round it
        self.screen_buttons.append((smaller, full))
        self._set_full_icons()
        return smaller, full

    def toggle_full_screen(self):
        # maximized rather than a small window: it stays usable by touch, with the taskbar showing
        self.showMaximized() if self.isFullScreen() else self.showFullScreen()

    def _set_full_icons(self):
        for _, full in self.screen_buttons:
            full.setIcon(qta.icon("mdi6.fullscreen-exit" if self.isFullScreen() else "mdi6.fullscreen", color=INK))

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange:
            self._set_full_icons()

    # ── profile, settings and language ──
    def apply_settings(self):
        """Start in the chosen language; the rail button can still change it for this visit."""
        chosen = profile.load()["language"]
        if chosen == "ks" and not kspeech.available():
            chosen = "auto"
        self.auto, self.only_koshur = chosen == "auto", chosen == "ks"
        self.reply_style = "en" if chosen == "en" else "hi"
        self.spoke = ""
        self.retitle()
        self.set_state(self.state)
        self.adapt()

    def language(self) -> str:
        """The language of the words on screen."""
        return "ks" if self.only_koshur else self.reply_style

    def retitle(self):
        words = home(self.language())
        rail = (self.chat_button, self.exercise_button, self.history_button, self.new_button, self.guide_button,
                self.sos_button, self.profile_button)
        for button, text in zip(rail, words["rail"]):
            button.setText(text)
            button.setAccessibleName(text)
        self.words_on_home[1].setText(words["hello"])
        for card, (title, line) in zip(self.cards_on_home, words["cards"]):
            card.set_words(title, line)
        for chip, text in zip(self.chips_on_home, words["chips"]):
            chip.setText(text)
        self.input.setPlaceholderText(words["type"])
        self.season_card.setText(season_line(self.language()))

    def open_settings(self):
        self.stop()
        self.keyboard.hide()
        self.settings.open()

    # ── exercise ──
    def open_coach(self, routine: str = "", language: str = ""):
        self.stop()  # one voice at a time
        self.keyboard.hide()
        self.setFocus()
        language = language or ("ks" if self.only_koshur or self.spoke == "ks" else self.reply_style)
        self.coach.open(language, routine)
        self.centralWidget().hide()  # nothing behind the coach is redrawn while it moves

    def left_coach(self):
        self.centralWidget().show()
        self.set_state("idle")

    def show_guide(self):
        self.stop()
        self.keyboard.hide()
        self.intro.tour()

    def escape(self):
        if not self.keyboard.isHidden():
            self.keyboard.hide()
        elif not self.settings.isHidden():
            self.settings.leave()
        elif not self.intro.isHidden():
            self.intro.finish()
        elif self.coach.isVisible():
            self.coach.leave()
        else:
            self.stop()

    # ── saved chats ──
    def language_name(self) -> str:
        if self.only_koshur:
            return "کٲشر"
        if self.auto:
            return "Auto"
        return "Hinglish" if self.reply_style == "hi" else "English"

    def switch_language(self):
        if self.auto and kspeech.available():
            self.auto, self.only_koshur = False, True
        elif self.auto or self.only_koshur:
            self.auto, self.only_koshur, self.reply_style = False, False, "hi"
        elif self.reply_style == "hi":
            self.reply_style = "en"
        else:
            self.auto, self.reply_style = True, "hi"
        self.retitle()
        self.set_state(self.state)
        self.adapt()

    def show_chat(self):
        self.pages.setCurrentWidget(self.scroll)

    def toggle_history(self):
        if self.pages.currentWidget() is self.saved:
            self.pages.setCurrentWidget(self.scroll)
        else:
            self.stop()
            self.show_saved()

    def show_saved(self):
        body = QWidget()
        body.setObjectName("clear")
        rows = QVBoxLayout(body)
        rows.setContentsMargins(20, 12, 20, 12)
        rows.setSpacing(10)
        chats = self.store.chats()
        title = QLabel(home(self.language())["history" if chats else "empty"])
        title.setObjectName("muted")
        title.setWordWrap(True)
        rows.addWidget(title)
        for chat, question, date in chats:
            row = QHBoxLayout()
            short = question if len(question) <= 44 else question[:43] + "…"
            opener = Tile(short, date, "mdi6.message-text-outline", PRIMARY)
            if arabic(short):
                opener.setMinimumHeight(92)
            opener.clicked.connect(lambda _, c=chat: self.open_chat(c))
            delete = self._button("", "control", "mdi6.trash-can-outline", PRIMARY)
            delete.setMinimumHeight(68)
            delete.setAccessibleName("Delete chat")
            delete.clicked.connect(lambda _, c=chat: self.delete_chat(c))
            row.addWidget(opener, 1)
            row.addWidget(delete)
            rows.addLayout(row)
        rows.addStretch()
        self.saved.setWidget(body)
        self.pages.setCurrentWidget(self.saved)

    def save_chat(self):
        bubbles = [self.chat.itemAt(i).widget() for i in range(1, self.chat.count())]
        messages = [[b.objectName(), b.text(), b.note.text()] for b in bubbles if b.objectName() != "offer"]
        if not any(kind == "user" for kind, _, _ in messages):
            return
        try:
            self.chat_id = self.store.save(self.chat_id, messages)
        except OSError:
            log.exception("save chat")

    def open_chat(self, chat: str):
        try:
            messages = self.store.load(chat)
        except (OSError, ValueError):
            log.exception("open chat")
            return
        self.new_chat()
        self.chat_id = chat
        for kind, text, note in messages:
            self.add_bubble(text, kind, note)
        self.history = [{"role": "user" if kind == "user" else "assistant", "content": text}
                        for kind, text, _ in messages][-llm.REMEMBER:]

    def delete_chat(self, chat: str):
        self.store.delete(chat)
        if chat == self.chat_id:
            self.new_chat()
        self.show_saved()

    def closeEvent(self, event):
        self._new_turn()  # silences the voice and stops the model at once
        self.coach.voice.stop()
        self.intro.music.stop()
        self.coach.music.stop()
        self.save_chat()
        super().closeEvent(event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.coach.setGeometry(self.rect())
        self.settings.setGeometry(self.rect())
        if not self.keyboard.isHidden():
            self.keyboard.place()
        self.intro.setGeometry(self.rect())
        self.adapt()

    def adapt(self):
        """Keep everything on screen, from a small 800x480 panel to a full monitor."""
        self.language_button.setText(self.language_name())
        self.language_button.setStyleSheet("font-size: 16px; min-height: 62px;"
                                           if arabic(self.language_name()) else "")
        for i in range(1, self.chat.count()):
            bubble = self.chat.itemAt(i).widget()
            bubble.fit(self.widest(), full=bubble.objectName() == "bot")

    def add_bubble(self, text: str, kind: str, note: str = "") -> Bubble:
        self.welcome.hide()
        self.pages.setCurrentWidget(self.scroll)
        bubble = Bubble(text, kind, note)
        side = Qt.AlignmentFlag.AlignRight if kind == "user" else Qt.AlignmentFlag.AlignLeft
        self.chat.addWidget(bubble, 0, side)
        bubble.fit(self.widest())
        while self.chat.count() - 1 > _MAX_BUBBLES:
            self.remove_oldest()
        return bubble

    def widest(self) -> int:
        return max(320, min(900, self.width() - self.side.width() - 60)) if self.isVisible() else 700

    def remove_oldest(self):
        widget = self.chat.takeAt(1).widget()
        widget.hide()  # deletion happens later; do not leave it painted over new bubbles
        widget.deleteLater()

    def set_state(self, state: str):
        if not self.ready:
            state = "loading"
        self.state = state
        self.talk_button.muted = not self.has_mic
        self.talk_button.set_state(state)
        spoken = self.koshur and state == "listening"
        ks = self.only_koshur
        self.hint.setText(HINTS_KS[state] if ks else KOSHUR_HINTS[state] if spoken else HINTS[state])
        self.koshur_button.setEnabled((state in ("idle", "speaking") and self.has_mic) or spoken)
        self.stop_button.setText(home(self.language())["cancel" if state == "listening" else "stop"])
        self.stop_button.setEnabled(state in ("listening", "thinking", "speaking"))
        self.repeat_button.setEnabled(state == "idle" and bool(self.last))
        if state == "listening":  # the microphone takes a moment to open: say when to start
            self.mic_live = False
            self.hint.setText(HINTS_KS["opening"] if ks else "Opening the mic…  /  Zara rukiye")
        self.stop_button.setVisible(self.stop_button.isEnabled())
        self.repeat_button.setVisible(self.repeat_button.isEnabled())
        self.hint.setVisible(state != "idle")
        if not self.has_mic and state in ("idle", "speaking"):
            self.hint.setText(NO_MIC[self.language()])
            self.hint.setVisible(True)
        self.koshur_button.setMinimumWidth(76 if self.has_mic else 112)  # room for the muted icon
        self.koshur_button.setIcon(qta.icon("mdi6.microphone-off", color="#8A94A3", color_disabled="#8A94A3")
                                   if not self.has_mic else QIcon())

    # ── signals from worker threads ──
    def on_state(self, turn: int, state: str):
        if turn == self.turn or self.state == "loading":
            self.set_state(state)
            if state == "idle":
                self.save_chat()

    def on_heard(self, turn: int, text: str):
        if turn == self.turn:
            self.add_bubble(text, "user")

    def on_offer(self, turn: int, routine: str, language: str):
        if turn != self.turn:
            return
        if self.bot_bubble is None:
            self.show_answer("")  # the button goes under the answer, not above it
        title = ROUTINE_NAMES[language][routine][0]
        button = OfferButton(OFFERS[language][0].format(title.replace("&", "&&")))
        button.clicked.connect(lambda: self.open_coach(routine, language))
        self.chat.addWidget(button, 0, Qt.AlignmentFlag.AlignLeft)
        button.fit(self.widest())

    def on_note(self, turn: int, text: str):
        if turn == self.turn:
            self.add_bubble(text, "bot")

    def on_level(self, level: float):
        if self.state == "listening":
            if not self.mic_live:  # sound is arriving
                self.mic_live = True
                self.hint.setText(HINTS_KS["listening"] if self.only_koshur else
                                  KOSHUR_HINTS["listening"] if self.koshur else HINTS["listening"])
            self.talk_button.set_level(level)

    def on_chunk(self, turn: int, show: str, speech: str, style: str, kind: str):
        if turn != self.turn:
            return
        self.parts.append(show)
        self.kind = kind
        if kind == "alert":  # a warning must be readable at once
            self.show_answer(" ".join(self.parts))
        self.last.append((speech, style))
        if style == "ks":  # speech is only the clip's name; remember the words shown
            speech = show
        if self.history and self.history[-1]["role"] == "assistant":
            self.history[-1]["content"] += " " + speech
        else:
            self.history.append({"role": "assistant", "content": speech})

    def on_reveal(self, turn: int, index: int, fraction: float):
        if turn == self.turn and self.kind != "alert" and index < len(self.parts):
            self.show_answer(" ".join(self.parts[:index] + [reveal(self.parts[index], fraction)]))

    def show_answer(self, text: str):
        if self.bot_bubble is None:
            self.bot_bubble = self.add_bubble(text, "alert" if self.kind == "alert" else "bot", NOTES[self.kind])
        else:
            self.bot_bubble.setText(text)
        # Full width from the start, so the card does not jump as words arrive.
        self.bot_bubble.fit(self.widest(), full=self.kind != "alert")

    # ── actions ──
    def _new_turn(self) -> tuple[int, threading.Event]:
        if self.parts:  # whatever was not spoken yet stays readable
            self.show_answer(" ".join(self.parts))
        self.parts = []
        self.cancel.set()
        self.cancel = threading.Event()
        self.finish_recording = threading.Event()
        self.turn += 1
        self.bot_bubble = None
        return self.turn, self.cancel

    def check_mic(self):
        found = recorder.connected()
        if found == self.has_mic:
            return
        self.has_mic = found
        if not found and self.state == "listening":
            self.stop()  # what was being recorded is not worth guessing at
        else:
            self.set_state(self.state)

    def talk_koshur(self):
        """Speaking Kashmiri chooses Kashmiri: it stays until another language is picked."""
        self.check_mic()
        if not self.has_mic:
            return
        if self.ready and self.state in ("idle", "speaking") and not self.only_koshur:
            self.auto, self.only_koshur = False, True
            self.adapt()
        self.talk(koshur=True)

    def talk(self, _checked=False, koshur=False):
        if self.state == "listening":
            # A double tap on a touch screen must not end the recording at once.
            if time.monotonic() - self.listening_since > 0.7:
                self.finish_recording.set()
            return
        if self.state == "thinking":
            return
        self.check_mic()  # it may have been pulled out a moment ago
        if not self.has_mic:
            self.set_state(self.state)
            return
        self.keyboard.hide()
        self.pages.setCurrentWidget(self.scroll)
        turn, cancel = self._new_turn()
        self.listening_since = time.monotonic()
        self.koshur = koshur
        if koshur:
            threading.Thread(target=self._load_koshur, daemon=True).start()
        self.set_state("listening")
        threading.Thread(target=self._listen, args=(turn, cancel, self.finish_recording, self.koshur or self.only_koshur),
                         daemon=True).start()

    def send_typed(self):
        if self.ready and self.input.text().strip():
            self.ask(self.input.text())
            self.input.clear()

    def style_for(self, spoken: str) -> str:
        """The question's own language, unless one has been chosen."""
        return spoken if self.auto else self.reply_style

    def ask(self, text: str, shown: str = ""):
        text = text.strip()[:500]
        if not text or not self.ready:
            return
        turn, cancel = self._new_turn()
        self.add_bubble(shown or text, "user")
        self.set_state("thinking")
        threading.Thread(target=self._answer, args=(turn, cancel, text, self.style_for(detect_style(text))),
                         daemon=True).start()

    def stop(self):
        self._new_turn()
        self.save_chat()
        self.set_state("idle")

    def repeat(self):
        parts = list(self.last)
        turn, cancel = self._new_turn()
        self.set_state("speaking")

        def run():
            try:
                for speech, style in parts:
                    self.speaker.say(speech, style, cancel.is_set)
            except Exception:
                log.exception("speak")
            self.signals.state.emit(turn, "idle")

        threading.Thread(target=run, daemon=True).start()

    def new_chat(self):
        self.stop()
        self.chat_id = None
        self.history.clear()
        self.last.clear()
        while self.chat.count() > 1:
            self.remove_oldest()
        self.season_card.setText(season_line(self.language()))  # the day may have changed
        self.welcome.show()
        self.set_state("idle")

    # ── workers ──
    def _warm_up(self):
        for name, load in (("speech recognition", stt.load), ("voice", lambda: self.speaker.load("hi")),
                           ("English voice", lambda: self.speaker.load("en")), ("answer model", llm.warm_up),
                           ("Kashmiri listening", lambda: kspeech.available() and kspeech.load())):
            try:
                load()
            except Exception:
                log.exception("could not load %s", name)
                self.signals.note.emit(self.turn, f"Could not start the {name}.")
        try:
            self.speaker.keep_awake()
        except Exception:
            log.exception("could not keep the speaker awake")
        self.ready = True
        self.signals.state.emit(self.turn, "idle")

    def _load_koshur(self):
        try:
            kspeech.load()
        except Exception:
            log.exception("could not load Kashmiri speech")
            self.signals.note.emit(self.turn, "Could not start Kashmiri listening. Please type instead.")

    def _listen(self, turn, cancel, finish, koshur=False):
        try:
            samples = recorder.record(lambda: finish.is_set() or cancel.is_set(), self.signals.level.emit)
        except Exception:
            log.exception("record")
            self.signals.note.emit(turn, "Mic nahi mil raha, check karein. / I cannot use the microphone.")
            self.signals.state.emit(turn, "idle")
            return
        if cancel.is_set():
            return
        if samples is None:
            log.info("recording: no voice")
        else:
            log.info("recording: %.1fs peak %.3f", len(samples) / recorder.RATE, float(abs(samples).max()))
        self.signals.state.emit(turn, "thinking")
        if koshur:
            self._hear_koshur(turn, cancel, samples)
            return
        # Kashmiri is recognised whichever button was used: the Hindi and English listeners mangle it
        if samples is not None and kspeech.available():
            heard = ""
            try:
                heard = kspeech.transcribe(samples)
            except Exception:
                log.exception("hear Kashmiri")
            if kspeech.sounds_kashmiri(heard):
                self._hear_koshur(turn, cancel, samples, heard)
                return
        text, style = "", "hi"
        try:
            if samples is not None:
                text, style = stt.transcribe(samples)
        except Exception:
            log.exception("hear")
        if not text:
            missed = NOT_HEARD["hi"] + "\n" + NOT_HEARD["en"] if self.auto else NOT_HEARD[self.reply_style]
            self.signals.note.emit(turn, missed)
            self.signals.state.emit(turn, "idle")
            return
        self.signals.heard.emit(turn, romanize(text) if style == "hi" else text)
        self._answer(turn, cancel, text, self.style_for(style))

    def _hear_koshur(self, turn, cancel, samples, heard=""):
        try:
            if samples is not None and not heard:
                heard = kspeech.transcribe(samples)
        except Exception:
            log.exception("hear Kashmiri")
        question = kspeech.question_from(heard)  # shown, so a wrong guess is plain to see
        log.info("heard Kashmiri: %r -> %s", heard, question or "not sure")
        if not question:
            self._ask_again(turn, cancel, heard)
            return
        self.signals.heard.emit(turn, kashmiri.plain_script(heard) or question)
        self._answer(turn, cancel, question, self.reply_style)

    def _ask_again(self, turn, cancel, heard):
        """Say in Kashmiri that it was not understood, naming the words that were new."""
        lines = [kashmiri.reply_line("koshur_unknown")]
        words = kspeech.unknown_words(heard)
        if words:
            lines.append(f"یم لفظ تور نہ فکر: {'، '.join(words)}")
        elif heard:
            lines.append(heard)
        lines.append(kashmiri.URGENT)
        self.signals.note.emit(turn, kashmiri.plain_script("\n".join(lines)))
        if tts.has_clip("koshur_unknown"):
            self.signals.state.emit(turn, "speaking")
            try:
                self.speaker.say("koshur_unknown", "ks", cancel.is_set)
            except Exception:
                log.exception("speak")
        self.signals.state.emit(turn, "idle")

    def _answer(self, turn, cancel, text, style):
        history = list(self.history)
        self.history.append({"role": "user", "content": text})
        self.last = []
        sentences: queue.Queue = queue.Queue()

        def speak():
            failed = False
            index = 0
            while (item := sentences.get()) is not None:
                speech, voice_style = item
                if cancel.is_set():
                    continue
                if not failed:
                    self.signals.state.emit(turn, "speaking")
                    try:
                        self.speaker.say(speech, voice_style, cancel.is_set,
                                         lambda done, i=index: self.signals.reveal.emit(turn, i, done))
                    except Exception:
                        failed = True
                        log.exception("speak")
                        self.signals.note.emit(turn, "Awaaz nahi chal rahi, speaker check karein. / I cannot play sound.")
                if not cancel.is_set():
                    self.signals.reveal.emit(turn, index, 1.0)
                index += 1

        voice = threading.Thread(target=speak, daemon=True)
        voice.start()
        koshur = self.only_koshur or kashmiri.is_kashmiri(text)
        self.spoke = "ks" if koshur else ""
        offer = None
        try:
            for chunk in engine.reply(text, style, history, cancel.is_set, koshur,
                                      profile.current(profile.load())):
                if cancel.is_set():
                    break
                kind = "alert" if chunk.emergency else "ready" if chunk.ready else "model"
                # a Kashmiri question is answered aloud in Kashmiri when its clip has been made
                if koshur and tts.has_clip(chunk.id):
                    parts, voice_style = [(chunk.display, chunk.id)], "ks"
                else:
                    parts, voice_style = self.sentences_of(chunk), style
                for show, speech in parts:
                    self.signals.chunk.emit(turn, show, speech, voice_style, kind)
                    sentences.put((speech, voice_style))
                routine = exercise.SUGGEST.get(chunk.id) if chunk.ready and not chunk.emergency else None
                if routine:
                    offer = (routine, "ks" if self.spoke == "ks" else style)
            if offer and not cancel.is_set():
                self.signals.offer.emit(turn, *offer)
                sentences.put((OFFERS[offer[1]][1], offer[1]))
        except Exception:
            log.exception("answer")
            self.signals.note.emit(turn, "Jawab nahi ban paya, dobara poochiye. / I could not answer. Please try again.")
        sentences.put(None)
        voice.join()
        self.signals.state.emit(turn, "idle")

    @staticmethod
    def sentences_of(chunk) -> list[tuple[str, str]]:
        """Split a ready answer so each sentence keeps pace with its own audio."""
        shown = list(split_sentences([chunk.display]))
        spoken = list(split_sentences([chunk.speech]))
        if chunk.emergency or "\n" in chunk.display or len(shown) != len(spoken):
            return [(chunk.display, chunk.speech)]
        return list(zip(shown, spoken))

def setup_logging():
    handler = logging.handlers.RotatingFileHandler(Path.home() / "sehat.log", maxBytes=500_000, backupCount=1, encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[handler, logging.StreamHandler()])
    sys.excepthook = lambda *error: log.error("unexpected error", exc_info=error)


def main():
    setup_logging()
    app = QApplication(sys.argv)
    lock = QLockFile(str(Path.home() / ".sehat-saathi.lock"))
    if not lock.tryLock(100):
        log.info("already running")
        return
    app.setStyleSheet(STYLE)
    app.setWindowIcon(QIcon(str(Path(__file__).parent / "data" / "icon.svg")))
    window = Window()
    window.showFullScreen() if "--fullscreen" in sys.argv else window.showMaximized()
    if profile.load()["guide"]:
        window.intro.open()
    code = app.exec()
    window.cancel.set()
    sys.exit(code)


if __name__ == "__main__":
    main()
