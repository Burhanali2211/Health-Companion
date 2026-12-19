"""The first thing seen: a winter dawn with a Start button, then a short tour of what each control does.

The tour paints a still picture of the real screen, dims it and lights one control at a time, so nothing
underneath is redrawn while it moves.
"""

import math
import random
import wave

from PyQt6.QtCore import QPoint, QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QPushButton, QWidget

from ..voice import tts
from ..brain import profile
from ..brain.kashmiri import plain_script
from ..voice.music import Music
from .words import GUIDE_BUTTONS, GUIDE_KS
from .intro_voice import LINES
from .scene import picture
from .widgets import ALERT, HEAD, INK, LINE, LISTEN, MUTED, PRIMARY, SKY, flake, ui_font

# control on the screen, title, what to do, why it helps (in the everyday mix people speak)
STEPS = (
    ("talk_button", "Speak your question", "Tap the mic, say it, tap again.",
     "Mic dabayein, boliye, phir dabayein. Hindi ya English."),
    ("koshur_button", "Speak in Kashmiri", "Use this button for Kashmiri.",
     "Kashmiri mein poochein, jawab bhi Kashmiri mein."),
    ("input", "Type instead", "Write here and press Enter.",
     "Shor ho to likh kar poochein. Jawab sunayi bhi dega."),
    ("exercise_button", "Exercise coach", "Pick where it hurts, then follow along.",
     "Gardan, kamar, ghutne: awaaz ke saath dheere dheere."),
    ("language_button", "Language", "Tap to change how it answers.",
     "Auto, Kashmiri, Hinglish ya English."),
    ("history_button", "History and New", "Old chats stay here. New starts afresh.",
     "Aapki baatein isi device par rehti hain."),
    ("sos_button", "SOS: emergency", "Shows 108, 104 and Tele MANAS.",
     "Seene mein dard ya saans mein takleef ho to foran call karein."),
    (None, "Your winter companion", "Health help in your own language, without internet.",
     "Thand mein sehat ka khayal, ghar baithe. Yeh doctor nahi hai."),
)
FRAME_MS = 40
GREET_AT = 3.5  # seconds of music alone before the voice says salaam


def _ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def _font(pixels, weight=QFont.Weight.Normal, family=None) -> QFont:
    font = QFont(family) if family else ui_font()
    font.setPixelSize(pixels)
    font.setWeight(weight)
    return font


class Intro(QWidget):
    def __init__(self, window):
        super().__init__(window)
        self.window_ = window
        self.step, self.clock, self.title = -1, 0.0, ""
        self._steps, self._still, self._since = [], None, 0.0
        self._from = self._to = None
        self.music, self.sound = Music(), True
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        rng = random.Random(7)
        self._flakes = [(rng.random(), rng.random(), rng.uniform(1.5, 5), rng.uniform(.03, .09)) for _ in range(46)]
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self.start_button = self._make("Start", SKY, 22, self.next)
        self.next_button = self._make("Next", PRIMARY, 17, self.next)
        self.back_button = self._make("Back", None, 16, self.back)
        self.skip_button = self._make("Skip guide", None, 16, self.finish)
        self.screen_buttons = window.window_buttons()
        for button in self.screen_buttons:
            button.setParent(self)
        self.sound_button = self._make("Sound on", None, 14, self.toggle_sound)
        self.hide()

    def _make(self, text, colour, size, action):
        button = QPushButton(text, self)
        fill = f"background: {colour}; color: white; border: none;" if colour else \
            f"background: white; color: {INK}; border: 1px solid {LINE};"
        button.setStyleSheet(f"QPushButton {{ {fill} border-radius: 22px; font-size: {size}px; font-weight: 700; "
                             f"min-height: 44px; }} QPushButton:focus {{ border: 2px solid {INK}; }}")
        button.clicked.connect(lambda _: action())
        button.hide()
        return button

    # ── opening and closing ──
    def open(self):
        """The dawn and the Start button."""
        self.setGeometry(self.window_.rect())
        self.sound = profile.load()["music"]
        self._words()
        self.step, self.clock, self.title = -1, 0.0, ""
        for button in (self.next_button, self.back_button, self.skip_button):
            button.hide()
        self.show()
        self.raise_()
        self.setFocus()
        self._timer.start(FRAME_MS)
        self._place()
        self.sound_button.show()
        if self.sound:
            self.music.start()
        self._greeted = False
        self.update()

    def tour(self):
        """The guide alone, as from the Guide button."""
        self.open()
        self.next()

    def _words(self):
        """The buttons, in the language the app is in."""
        ks = self.window_.language() == "ks"
        words = {k: plain_script(v) if ks else v for k, v in GUIDE_BUTTONS["ks" if ks else "en"].items()}
        last = self.step >= 0 and self.step == len(self._steps) - 1
        self.start_button.setText(words["start"])
        self.next_button.setText(words["begin" if last else "next"])
        self.back_button.setText(words["back"])
        self.skip_button.setText(words["skip"])
        self.sound_button.setText(words["on" if self.sound else "off"])

    def _speak(self, clip: str):
        """The Kashmiri voice; the music steps back while it talks."""
        self.window_.coach.voice.stop()
        if not self.sound or not tts.has_clip(clip):
            return
        with wave.open(str(tts.CLIPS / f"{clip}.wav")) as made:
            self.music.duck(made.getnframes() / made.getframerate() + .3)
        self.window_.coach.voice.say(clip, "ks")

    def toggle_sound(self):
        self.sound = not self.sound
        self._words()
        if self.sound:
            self.music.start()
            if self.step >= 0:
                self._speak(self._clip())
            else:
                self._greeted = False  # the next tick greets, once the music has had its moment
        else:
            self.music.stop()
            self.window_.coach.voice.stop()

    def _clip(self) -> str:
        name = self._steps[self.step][0]
        return f"intro_{name}" if name else "intro_end"

    def finish(self):
        self._timer.stop()
        self.music.stop()
        self.window_.coach.voice.stop()
        self._still = None
        self.hide()

    def next(self):
        if self.step < 0:
            self._photograph()
            self._go(0)
        elif self.step + 1 < len(self._steps):
            self._go(self.step + 1)
        else:
            self.finish()

    def back(self):
        if self.step > 0:
            self._go(self.step - 1)

    def _photograph(self):
        window = self.window_
        window.new_chat()
        window.pages.setCurrentWidget(window.scroll)
        self.hide()  # keep this screen out of its own picture
        self._still = window.centralWidget().grab()
        self.show()
        self.raise_()
        # a control that is not there (no Kashmiri models) is not explained
        self._steps = [s for s in STEPS if s[0] is None or getattr(window, s[0]).isVisibleTo(window.centralWidget())]

    def _go(self, step: int):
        self._from = self.target_rect()
        self.step, self._since = step, self.clock
        self.title = self._steps[step][1]
        self._speak(self._clip())
        self._to = self.target_rect()
        self.start_button.hide()
        self._words()
        self.next_button.show()
        self.back_button.setVisible(step > 0)
        self.skip_button.setVisible(step < len(self._steps) - 1)
        self._place()
        self.setFocus()
        self._timer.start(FRAME_MS)
        self.update()

    # ── where things go ──
    def target_rect(self) -> QRectF | None:
        if self.step < 0 or not self._steps or self._steps[self.step][0] is None:
            return None
        window, name = self.window_, self._steps[self.step][0]
        widgets = [getattr(window, name)] + ([window.new_button] if name == "history_button" else [])
        rect = QRectF()
        for widget in widgets:
            corner = widget.mapTo(window, QPoint(0, 0))
            rect = rect.united(QRectF(corner.x(), corner.y(), widget.width(), widget.height()))
        return rect.adjusted(-5, -5, 5, 5)

    def card_rect(self) -> QRectF:
        w, h = self.width(), self.height()
        width, height = 420.0, 236.0
        target = self.target_rect()
        if target is None:
            return QRectF((w - 500) / 2, (h - 280) / 2, 500, 280)
        if target.right() < 130:  # beside the side rail
            x, y = target.right() + 22, target.center().y() - height / 2
        else:  # above the bottom row
            x, y = target.center().x() - width / 2, target.top() - height - 22
        return QRectF(max(12, min(w - width - 12, x)), max(12, min(h - height - 12, y)), width, height)

    def _place(self):
        w, h = self.width(), self.height()
        self.start_button.setGeometry(int(w / 2 - 110), int(h - 112), 220, 52)
        self.sound_button.setGeometry(w - 222, 8, 110, 44)
        smaller, full = self.screen_buttons
        smaller.move(w - 106, 8)
        full.move(w - 56, 8)
        if self.step < 0:
            return
        card = self.card_rect()
        y = int(card.bottom() - 60)
        self.next_button.setGeometry(int(card.right() - 160), y, 140, 44)
        self.back_button.setGeometry(int(card.right() - 252), y, 84, 44)
        self.skip_button.setGeometry(int(card.left() + 20), y, 124, 44)

    def resizeEvent(self, _):
        self._place()

    # ── movement ──
    def _tick(self):
        self.clock += self._timer.interval() / 1000
        if self.step < 0:
            self.start_button.setVisible(self.clock >= 2.4)
            if self.clock >= GREET_AT and not self._greeted:
                self._greeted = True
                self._speak("intro_welcome")
        elif self.clock - self._since > .5 and self._timer.interval() == FRAME_MS:
            self._timer.start(90)  # only the ring breathes now
        self.update()

    def mousePressEvent(self, _):
        if self.step < 0 and self.clock < 2.4:  # a tap skips to the Start button
            self.clock = 3.4
            self.start_button.show()
            self.update()

    def keyPressEvent(self, event):
        key = event.key()
        if key in (Qt.Key.Key_Right, Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.next()
        elif key == Qt.Key.Key_Left:
            self.back()
        else:
            super().keyPressEvent(event)

    # ── painting ──
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        if self.step < 0:
            self._paint_dawn(p)
        else:
            self._paint_tour(p)

    def _text(self, p, rect, text, font, colour, alpha=1.0, rise=0.0, align=Qt.AlignmentFlag.AlignCenter):
        if alpha <= 0:
            return
        p.save()
        p.setOpacity(min(1.0, alpha))
        p.setFont(font)
        p.setPen(QColor(colour))
        p.drawText(rect.translated(0, rise), int(align) | int(Qt.TextFlag.TextWordWrap), text)
        p.restore()

    def _paint_dawn(self, p):
        w, h, t = self.width(), self.height(), self.clock
        p.fillRect(self.rect(), QColor("#C3D6EC"))
        p.drawPixmap(0, int((1 - _ease(t / 2.2)) * 46), picture(w, h))  # the valley rises into view
        for i, (x, y, r, speed) in enumerate(self._flakes):
            down = (y + t * speed) % 1
            flake(p, x * w + math.sin(t * .9 + i) * 10, down * h, r, QColor(255, 255, 255, 225), t * .5 + i)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, int(190 * _ease((t - .3) / .8))))
        p.drawRoundedRect(QRectF(w / 2 - 300, 20, 600, 306), 28, 28)

        grow = _ease((t - .4) / 1.1)  # a snowflake opens above the name
        if grow > 0:
            p.setBrush(QColor(SKY))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawEllipse(QPointF(w / 2, 78), 36 * grow, 36 * grow)
            flake(p, w / 2, 78, 25 * grow, QColor("white"), (1 - grow) * 2.5)
        step = lambda at: _ease((t - at) / .7)
        self._text(p, QRectF(0, 114, w, 60), "Chillai Kalan", _font(46, QFont.Weight.Bold, "Trebuchet MS"), INK,
                   step(.9), (1 - step(.9)) * 16)
        self._text(p, QRectF(0, 172, w, 68), "چلہ کلان", _font(24), SKY, step(1.3), (1 - step(1.3)) * 10)
        self._text(p, QRectF(0, 244, w, 28), "Your health companion for Kashmir's forty coldest days",
                   _font(18), INK, step(1.6), (1 - step(1.6)) * 10)
        p.save()
        p.setOpacity(step(2.0))
        p.setFont(_font(14, QFont.Weight.Bold))
        x = w / 2 - 248
        for text, colour in (("Speaks Kashmiri", SKY), ("Works offline", PRIMARY), ("Winter exercises", LISTEN)):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(colour))
            p.drawRoundedRect(QRectF(x, 282, 156, 28), 14, 14)
            p.setPen(QColor("white"))
            p.drawText(QRectF(x, 282, 156, 28), Qt.AlignmentFlag.AlignCenter, text)
            x += 170
        p.restore()
        if t >= 2.4:  # a ring invites the tap
            pulse = (t * .8) % 1
            ring = QColor(SKY)
            ring.setAlpha(int(150 * (1 - pulse)))
            p.setPen(QPen(ring, 3))
            p.setBrush(Qt.BrushStyle.NoBrush)
            box = QRectF(self.start_button.geometry()).adjusted(-14 * pulse, -14 * pulse, 14 * pulse, 14 * pulse)
            p.drawRoundedRect(box, box.height() / 2, box.height() / 2)
        self._text(p, QRectF(0, h - 50, w, 30), "In an emergency call 108", _font(14, QFont.Weight.Bold), ALERT,
                   step(2.4))

    def _paint_tour(self, p):
        p.drawPixmap(0, 0, self._still)
        moved = _ease((self.clock - self._since) / .45)
        target, card = self.target_rect(), self.card_rect()
        dim = QPainterPath()
        dim.addRect(QRectF(self.rect()))
        if target is not None:
            if self._from is not None:  # the light glides from one control to the next
                a, b = self._from, self._to
                target = QRectF(a.x() + (b.x() - a.x()) * moved, a.y() + (b.y() - a.y()) * moved,
                                a.width() + (b.width() - a.width()) * moved,
                                a.height() + (b.height() - a.height()) * moved)
            hole = QPainterPath()
            hole.addRoundedRect(target, 16, 16)
            dim = dim.subtracted(hole)
        p.fillPath(dim, QColor(18, 26, 48, 175))
        if target is not None:
            pulse = 2 + 2 * math.sin(self.clock * 4)
            p.setPen(QPen(QColor("white"), 3))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(target.adjusted(-pulse, -pulse, pulse, pulse), 18, 18)

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("white"))
        p.drawRoundedRect(card, 20, 20)
        name, title, how, why = self._steps[self.step]
        kashmiri = self.window_.language() == "ks"
        if kashmiri:
            (title, how), why = map(plain_script, GUIDE_KS[name]), ""
        left = (Qt.AlignmentFlag.AlignRight if kashmiri else Qt.AlignmentFlag.AlignLeft) | Qt.AlignmentFlag.AlignTop
        x, y, width = card.x() + 22, card.y() + 18, card.width() - 44
        self._text(p, QRectF(x, y - 4 if kashmiri else y, width, 52 if kashmiri else 34), title, _font(23, QFont.Weight.Bold), INK, moved, align=left)
        self._text(p, QRectF(x, y + (52 if kashmiri else 40), width, 64 if kashmiri else 48), how, _font(17), INK, moved, align=left)
        self._text(p, QRectF(x, y + (94 if target is not None else 104), width, 56), why, _font(15), MUTED, moved,
                   align=left)
        for i in range(len(self._steps)):  # how far along
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(SKY if i == self.step else LINE))
            p.drawEllipse(QPointF(x + 4 + i * 14, card.bottom() - 72), 4, 4)
