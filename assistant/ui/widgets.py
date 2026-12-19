"""Look and custom controls: the talk bar and the message cards."""

import math
from pathlib import Path

import qtawesome as qta
from PyQt6.QtCore import QPointF, QRect, QRectF, QSize, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QFontDatabase, QPainter, QPen, QPolygonF
from PyQt6.QtWidgets import QAbstractButton, QFrame, QLabel, QSizePolicy, QVBoxLayout, QWidget

# Kashmir in Chillai Kalan, in the blues of thepijam.org: deep lake navy, steel blue and ice on snow.
# Crimson is kept for emergencies.
# Chillai Kalan's snow, glacier and night blue, warmed with the muted rose and sage of everyday modern apps.
PRIMARY, PRIMARY_DOWN, LISTEN, BUSY, ALERT = "#34507A", "#263C5E", "#4F7568", "#5D7396", "#B3263A"
DEEP, INK, MUTED, PAGE, PAPER, LINE, TINT = "#232B42", "#232B42", "#636B80", "#F5F7F9", "#FFFFFF", "#DEE6ED", "#E7EFF5"
VIOLET, LAKE, ICE = "#7A6C9D", "#4F7568", "#34507A"
SKY, FROST = "#3B6EA8", "#DCE9F7"  # Chillai Kalan blues: the microphone, and what you said
FONT = "Cantarell"
SCRIPT_FONT = "Noto Nastaliq Urdu"  # the style Kashmiri is printed in; used for any letter FONT lacks
HEAD = "'URW Gothic', 'Century Gothic', 'Trebuchet MS', 'Noto Nastaliq Urdu'"  # round, geometric headings
# One corner scale everywhere: controls 16, cards 18.

def arabic(text: str) -> bool:
    """Kashmiri and Urdu letters. A line of Nastaliq is about two and a half times as tall as its
    pixel size, so it needs far more room than the same size in English."""
    return any("\u0600" <= c <= "\u06ff" for c in text)


def ui_font() -> QFont:
    font = QFont()
    font.setFamilies([FONT, "Trebuchet MS", SCRIPT_FONT])
    return font


def load_fonts():
    """Make the bundled Kashmiri font available. Needs the application to exist."""
    QFontDatabase.addApplicationFont(str(Path(__file__).parents[1] / "data" / "fonts" / "NotoNastaliqUrdu.ttf"))


STYLE = f"""
QWidget {{ background: {PAGE}; color: {INK}; font-family: '{FONT}', 'Trebuchet MS', '{SCRIPT_FONT}'; font-size: 17px; }}
QWidget#side {{ background: {PAPER}; border-right: 1px solid {LINE}; }}
QToolButton {{ background: transparent; border: 2px solid transparent; border-radius: 12px; min-height: 46px;
    min-width: 62px; padding: 3px 0 1px 0; font-size: 12px; color: {MUTED}; }}
QToolButton:pressed, QToolButton#navOn {{ background: {TINT}; color: {INK}; }}
QToolButton:focus {{ border: 2px solid {PRIMARY}; }}
QToolButton#sos {{ background: {ALERT}; color: white; font-weight: 800; }}
QScrollArea, QScrollArea > QWidget > QWidget, QWidget#chatbody, QStackedWidget, QWidget#clear, QWidget#dock {{ background: transparent; }}
QWidget#welcome, QWidget#welcome QLabel {{ background: transparent; }}
QLabel#brand {{ font-family: {HEAD}; font-size: 40px; color: {DEEP}; font-weight: 700; }}
QLabel#hello {{ font-size: 17px; color: {INK}; }}
QLabel#muted {{ background: transparent; color: {MUTED}; font-size: 14px; }}
QLabel#hint {{ background: transparent; color: {MUTED}; font-size: 15px; }}
QPushButton {{ background: {PAPER}; border: 1px solid {LINE}; border-radius: 14px; padding: 0 14px; min-height: 44px; }}
QPushButton:pressed {{ background: {TINT}; }}
QPushButton:focus, QLineEdit:focus {{ border: 2px solid {PRIMARY}; }}
QPushButton:disabled {{ color: #9AA3B5; }}
QPushButton#window {{ background: rgba(255, 255, 255, 225); padding: 0; min-height: 38px; }}
QPushButton#season {{ background: rgba(59, 110, 168, 235); border: none; border-radius: 14px; min-height: 28px; color: white; font-size: 14px; }}
QPushButton#chip {{ background: rgba(255, 255, 255, 225); font-size: 15px; min-height: 36px; }}
QPushButton#control {{ background: {PAPER}; font-weight: 700; }}
QPushButton#send {{ background: {PRIMARY}; border: none; min-width: 48px; padding: 0; }}
QLineEdit {{ background: {PAPER}; border: 1px solid {LINE}; border-radius: 22px; padding: 0 18px; min-height: 44px; }}
QFrame#user {{ background: {FROST}; border-radius: 16px; }}
QFrame#bot {{ background: {PAPER}; border: 1px solid {LINE}; border-radius: 16px; }}
QFrame#alert {{ background: {ALERT}; border-radius: 16px; }}
QFrame#user QLabel, QFrame#bot QLabel {{ background: transparent; }}
QFrame#bot QLabel {{ font-size: 18px; }}
QFrame#alert QLabel {{ background: transparent; color: white; font-weight: 700; font-size: 19px; }}
QFrame#bot QLabel#note {{ color: {MUTED}; font-size: 13px; }}
QFrame#alert QLabel#note {{ color: white; font-size: 24px; font-weight: 800; }}
QScrollArea {{ border: none; }}
QScrollBar:vertical {{ width: 8px; background: transparent; }}
QScrollBar::handle:vertical {{ background: #C6D1DC; border-radius: 4px; min-height: 40px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
"""


def _font(pixels: int, weight=QFont.Weight.Bold) -> QFont:
    font = ui_font()
    font.setPixelSize(pixels)
    font.setWeight(weight)
    return font


def flake(p: QPainter, x: float, y: float, r: float, colour: QColor, turn: float = 0.0):
    """A six-armed snowflake; the small ones are just a dot, which is all that shows."""
    if r < 4:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(colour)
        p.drawEllipse(QPointF(x, y), r, r)
        return
    p.setPen(QPen(colour, max(1.2, r / 7), cap=Qt.PenCapStyle.RoundCap))
    for arm in range(6):
        a = turn + arm * math.pi / 3
        dx, dy = math.cos(a), math.sin(a)
        p.drawLine(QPointF(x, y), QPointF(x + dx * r, y + dy * r))
        bx, by = x + dx * r * .55, y + dy * r * .55
        for side in (-.8, .8):
            p.drawLine(QPointF(bx, by), QPointF(bx + math.cos(a + side) * r * .34, by + math.sin(a + side) * r * .34))


def _scatter(count: int):
    """Flake places as fractions, the same every time so nothing jumps about."""
    return [((i * .6180339) % 1, (i * .7548776 + .13) % 1, i) for i in range(1, count + 1)]


class Header(QWidget):
    """A winter evening: snow falling over two snow ridges, the nearer one running into the page."""

    # peaks as (across, up) fractions of the ridge height
    FAR = ((0, .5), (.09, 1.2), (.17, .7), (.28, 1.5), (.37, .8), (.5, 1.25), (.62, .6), (.74, 1.45),
           (.85, .75), (.93, 1.1), (1, .6))
    NEAR = ((0, .2), (.13, .75), (.23, .25), (.34, .6), (.45, .15), (.57, .8), (.68, .3), (.8, .65),
            (.9, .2), (1, .55))
    RIDGE = 14
    FLAKES = _scatter(22)

    def __init__(self):
        super().__init__()
        self._fallen = 0.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._fall)
        self._timer.start(125)  # slow snow: eight frames a second keeps the Pi cool

    def _fall(self):
        if self.isVisible():
            self._fallen += .006
            self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        width, height = self.width(), self.height()
        p.fillRect(self.rect(), QColor(DEEP))
        for x, y, i in self.FLAKES:
            size = (2, 1.5, 7, 2.5, 5)[i % 5]
            down = (y + self._fallen * (1 + size / 6)) % 1
            sway = math.sin(self._fallen * 9 + i) * 8
            flake(p, x * width + sway, down * height, size, QColor(141, 227, 246, 70 + 14 * (i % 5)), self._fallen * 3 + i)
        p.setPen(Qt.PenStyle.NoPen)
        for peaks, colour in ((self.FAR, "#4282A4"), (self.NEAR, PAGE)):
            points = [QPointF(x * width, height - up * self.RIDGE) for x, up in peaks]
            p.setBrush(QColor(colour))
            p.drawPolygon(QPolygonF([QPointF(0, height), *points, QPointF(width, height)]))


class SnowField(QWidget):
    """The page behind the chat: a few still flakes, faint enough to read over."""

    FLAKES = _scatter(16)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor(PAGE))
        for x, y, i in self.FLAKES:
            flake(p, x * self.width(), y * self.height(), 6 + (i % 4) * 5, QColor(66, 130, 164, 34), i)


class Tile(QAbstractButton):
    """A large choice: a picture or icon, what it is, and a line about it."""

    def __init__(self, title: str, subtitle: str = "", icon: str = "", colour: str = PRIMARY, preview=None):
        super().__init__()
        self.title, self.subtitle, self.colour, self.preview = title, subtitle, colour, preview
        self.icon = qta.icon(icon, color="white").pixmap(64, 64) if icon else None
        self.chevron = qta.icon("mdi6.chevron-right", color=colour).pixmap(32, 32)
        self.setText(title)
        self.setAccessibleName(title)
        self.setMinimumHeight(68)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Minimum)

    def set_title(self, title: str):
        self.title = title
        self.setText(title)
        self.setAccessibleName(title)
        self.update()

    def sizeHint(self):
        return QSize(320, self.minimumHeight() + 2)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        box = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        p.setPen(QPen(QColor(self.colour), 3) if self.isDown() or self.hasFocus() else QPen(QColor(LINE), 2))
        p.setBrush(QColor(TINT if self.isDown() else PAPER))
        p.drawRoundedRect(box, 18, 18)
        height = self.height()
        left = 14.0
        p.setPen(Qt.PenStyle.NoPen)
        if self.preview:  # a drawing of the exercise itself
            side = min(height - 16.0, self.width() * 0.4)
            art = QRectF(10, (height - side) / 2, side, side)
            p.setBrush(QColor(TINT))
            p.drawRoundedRect(art, 14, 14)
            self.preview(p, art)
            left = art.right() + 16
        elif self.icon:
            side = min(48.0, height - 18.0)
            disc = QRectF(left, (height - side) / 2, side, side)
            p.setBrush(QColor(self.colour))
            p.drawEllipse(disc)
            inner = side * 0.5
            p.drawPixmap(QRectF(disc.center().x() - inner / 2, disc.center().y() - inner / 2, inner, inner),
                         self.icon, QRectF(self.icon.rect()))
            left = disc.right() + 14
        width = self.width() - left - 34
        wrap = int(Qt.TextFlag.TextWordWrap)
        big = bool(self.preview) and height >= 110
        p.setFont(_font(25 if big else 20, QFont.Weight.ExtraBold))
        title = p.fontMetrics().boundingRect(QRect(0, 0, int(width), height), wrap, self.title)
        small = _font(17 if big else 15, QFont.Weight.Normal)
        p.setFont(small)
        below = p.fontMetrics().height() if self.subtitle else 0
        top = (height - title.height() - below) / 2
        p.setFont(_font(25 if big else 20, QFont.Weight.ExtraBold))
        p.setPen(QColor(INK))
        p.drawText(QRectF(left, top, width, title.height()), wrap, self.title)
        if self.subtitle:
            p.setFont(small)
            p.setPen(QColor(MUTED))
            shown = p.fontMetrics().elidedText(self.subtitle, Qt.TextElideMode.ElideRight, int(width))
            p.drawText(QRectF(left, top + title.height(), width, below), shown)
        p.drawPixmap(QRectF(self.width() - 28, height / 2 - 8, 16, 16), self.chevron, QRectF(self.chevron.rect()))


class Feature(QAbstractButton):
    """One thing the app does, on the first screen: a picture, its name and a few words."""

    def __init__(self, title: str, line: str, icon: str, colour: str):
        super().__init__()
        self.title, self.line, self.colour = title, line, colour
        self.icon = qta.icon(icon, color="white").pixmap(48, 48)
        self.setText(title)
        self.setAccessibleName(f"{title}. {line}")
        self.setFixedHeight(108)
        self.setMaximumWidth(176)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)

    def sizeHint(self):
        return QSize(176, 108)

    def set_words(self, title: str, line: str):
        self.title, self.line = title, line
        self.setFixedHeight(120 if arabic(title) else 108)  # room below Nastaliq
        self.setText(title)
        self.setAccessibleName(f"{title}. {line}")
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        box = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        p.setPen(QPen(QColor(self.colour), 2) if self.isDown() or self.hasFocus() else QPen(QColor(LINE), 1))
        p.setBrush(QColor(255, 255, 255, 255 if self.isDown() else 232))
        p.drawRoundedRect(box, 16, 16)
        centre = QPointF(self.width() / 2, 31)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self.colour))
        p.drawEllipse(centre, 19, 19)
        p.drawPixmap(QRectF(centre.x() - 11, centre.y() - 11, 22, 22), self.icon, QRectF(self.icon.rect()))
        middle = Qt.AlignmentFlag.AlignCenter
        p.setFont(_font(16, QFont.Weight.Bold))
        p.setPen(QColor(INK))
        tall = arabic(self.title)  # Nastaliq needs more height
        p.drawText(QRectF(2, 50 if tall else 56, self.width() - 4, 34 if tall else 24), middle, self.title)
        p.setFont(_font(13, QFont.Weight.Normal))
        p.setPen(QColor(MUTED))
        p.drawText(QRectF(2, 79 if tall else 80, self.width() - 4, 28 if tall else 20), middle, self.line)


class Minutes(QAbstractButton):
    """A length of time, readable from across the room."""

    def __init__(self, minutes: int, colour: str = PRIMARY):
        super().__init__()
        self.minutes, self.colour = minutes, colour
        self.word, self.line = "minutes", f"{minutes} exercises"
        self.setText(f"{minutes} min")
        self.setAccessibleName(f"{minutes} minutes")
        self.setMinimumHeight(160)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        box = QRectF(self.rect()).adjusted(2, 2, -2, -2)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(PRIMARY_DOWN if self.isDown() else self.colour))
        p.drawRoundedRect(box, 22, 22)
        p.setPen(QColor("white"))
        centre = Qt.AlignmentFlag.AlignCenter
        tall = arabic(self.word)
        number, word, line = ((0, 76), (74, 46), (118, 40)) if tall else ((10, 86), (92, 28), (120, 24))
        p.setFont(_font(56 if tall else 70, QFont.Weight.ExtraBold))
        p.drawText(QRectF(0, number[0], self.width(), number[1]), centre, str(self.minutes))
        p.setFont(_font(18 if tall else 22, QFont.Weight.ExtraBold))
        p.drawText(QRectF(0, word[0], self.width(), word[1]), centre, self.word)
        p.setFont(_font(14 if tall else 16, QFont.Weight.Normal))
        p.drawText(QRectF(0, line[0], self.width(), line[1]), centre, self.line)


class Bubble(QFrame):
    """One message. Answers carry a short note saying where they came from."""

    def __init__(self, text: str, kind: str, note: str = ""):
        super().__init__()
        self.setObjectName(kind)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 12, 20, 12)
        layout.setSpacing(4)
        self.note = QLabel(note)
        self.note.setObjectName("note")
        self.body = QLabel(text)
        self._size(text)
        self.body.setWordWrap(True)
        self.body.setTextFormat(Qt.TextFormat.PlainText)
        if kind == "alert":
            layout.addWidget(self.note)  # the number to call comes first
            layout.addWidget(self.body)
        else:
            layout.addWidget(self.body)
            layout.addWidget(self.note)
        self.note.setVisible(bool(note))
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)

    def text(self) -> str:
        return self.body.text()

    def setText(self, text: str):
        self._size(text)
        self.body.setText(text)

    def _size(self, text: str):
        """Nastaliq reads small at the English size."""
        self.body.setStyleSheet("font-size: 20px; padding: 0 12px;" if arabic(text) else "")

    def fit(self, widest: int, full: bool = False):
        """Size to the text, so wrapped lines are never clipped."""
        for label in (self, self.body, self.note):
            label.ensurePolished()  # measure with the stylesheet's font
        lines = [(self.body, line) for line in self.body.text().split("\n")]
        lines.append((self.note, self.note.text()))
        longest = max(label.fontMetrics().horizontalAdvance(line) for label, line in lines)
        room = 80 if arabic(self.body.text()) else 56  # Nastaliq needs its side padding too
        width = widest if full else min(widest, longest + room)
        self.setMinimumHeight(0)
        self.setFixedWidth(width)
        self.layout().invalidate()
        self.setMinimumHeight(self.heightForWidth(width))


class TalkButton(QAbstractButton):
    """The whole bar is the button. Its colour and words say what a tap will do."""

    LOOKS = {  # caption, icon, colour
        "loading": ("Getting ready…", "timer-sand", "#A7B1C2"),
        "idle": ("Tap to talk", "microphone", SKY),
        "listening": ("Done — send", "check", LISTEN),
        "thinking": ("Thinking…", "timer-sand", BUSY),
        "speaking": ("Ask again", "microphone", SKY),
        "nomic": ("Mic not connected", "microphone-off", "#8A94A3"),
    }

    def __init__(self):
        super().__init__()
        self.state, self.level, self._phase = "loading", 0.0, 0
        self.muted = False
        self.setFixedSize(60, 60)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._icons = {state: qta.icon(f"mdi6.{icon}", color="white").pixmap(64, 64)
                       for state, (_, icon, _) in self.LOOKS.items()}

    def set_state(self, state: str):
        if self.muted and state in ("idle", "speaking"):
            state = "nomic"  # with no microphone there is nothing a tap could record
        self.state, self.level, self._phase = state, 0.0, 0
        self.setText(self.LOOKS[state][0])
        self.setEnabled(state not in ("loading", "thinking"))  # a tap must not throw the question away
        if state in ("listening", "thinking", "speaking"):
            self._timer.start(66)  # 15 fps keeps the Pi cool
        else:
            self._timer.stop()
        self.update()

    def set_level(self, level: float):
        self.level = max(min(1.0, level * 12), self.level * 0.6)

    def _tick(self):
        self._phase += 1
        self.level *= 0.85
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        colour = PRIMARY_DOWN if self.isDown() else self.LOOKS[self.state][2]
        centre = QPointF(self.width() / 2, self.height() / 2)
        p.setPen(Qt.PenStyle.NoPen)
        if self.state in ("listening", "speaking", "thinking"):
            ring = QColor(colour)
            ring.setAlpha(70)
            p.setBrush(ring)
            grow = 6 * self.level if self.state == "listening" else 3 * abs(math.sin(self._phase * .25))
            p.drawEllipse(centre, 24 + grow, 24 + grow)
        p.setPen(QPen(QColor(INK), 2) if self.hasFocus() else Qt.PenStyle.NoPen)
        p.setBrush(QColor(colour))
        p.drawEllipse(centre, 24, 24)
        p.drawPixmap(QRectF(centre.x() - 13, centre.y() - 13, 26, 26), self._icons[self.state],
                     QRectF(self._icons[self.state].rect()))
