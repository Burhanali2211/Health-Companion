"""A touch keyboard in Kashmiri and English letters, drawn by the app so that it always appears."""

from PyQt6.QtCore import QEvent, QObject, Qt
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from .widgets import INK, LINE, MUTED, PAPER, PRIMARY

ENGLISH = ("1234567890", "qwertyuiop", "asdfghjkl'", "zxcvbnm,.?")
KASHMIRI = ("ا آ أ ٲ ب پ ت ٹ ث ج چ ح", "خ د ڈ ذ ر ڑ ز ژ س ش ص ض", "ط ظ ع غ ف ق ک گ ل م ن ں",
            "و ۄ ۆ ؤ ہ ھ ء ی ے ۍ ؠ ؟", "\u064e \u0650 \u064f \u0655 \u0654 \u065a \u0656 \u0657 \u065f ۔ ،")
MARKS = "\u064e\u0650\u064f\u0655\u0654\u065a\u0656\u0657\u065f"  # vowel marks sit on a letter

STYLE = f"""
QWidget#keys {{ background: #E3EAF1; border-top: 1px solid {LINE}; }}
QLabel#typed {{ background: {PAPER}; border: 2px solid {PRIMARY}; border-radius: 12px; padding: 0 14px;
               font-size: 20px; color: {INK}; }}
QPushButton#key {{ background: {PAPER}; border: 1px solid {LINE}; border-radius: 8px; padding: 0;
                  font-family: "Noto Naskh Arabic", "Noto Sans Arabic", "Segoe UI", sans-serif; font-size: 21px;
                  color: {INK}; min-height: 46px; max-height: 46px; min-width: 40px; }}
QPushButton#key:pressed {{ background: {PRIMARY}; color: white; }}
"""


class Keyboard(QWidget):
    def __init__(self, window):
        super().__init__(window)
        self.window_ = window
        self.target = None
        self.kashmiri = False
        self.setObjectName("keys")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(STYLE)
        self.layout_ = QVBoxLayout(self)
        self.layout_.setContentsMargins(8, 8, 8, 8)
        self.layout_.setSpacing(5)
        self.typed = QLabel()
        self.typed.setObjectName("typed")
        self.typed.setFixedHeight(46)
        self.layout_.addWidget(self.typed)
        self.pages = {}
        for kashmiri, rows in ((False, ENGLISH), (True, KASHMIRI)):
            page = self.pages[kashmiri] = QWidget()
            column = QVBoxLayout(page)
            column.setContentsMargins(0, 0, 0, 0)
            column.setSpacing(5)
            for letters in rows:
                line = QHBoxLayout()
                line.setSpacing(5)
                for letter in (letters.split() if kashmiri else letters):
                    label = "\u062f" + letter if letter in MARKS else letter  # shown on a dal, which has no dots
                    line.addWidget(self._key(label, lambda t=letter: self.type(t)), 1)
                column.addLayout(line)
            if kashmiri:
                page.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
            self.layout_.addWidget(page)
        bottom = QHBoxLayout()
        bottom.setSpacing(5)
        self.switch = self._key("", self.other_letters)
        self.space = self._key("space", lambda: self.type(" "))
        self.delete = self._key("⌫", self.backspace)
        self.delete.setAutoRepeat(True)
        self.enter = self._key("✓", self.accept)
        self.close_key = self._key("✕", self.hide)
        for key, share in ((self.switch, 2), (self.space, 6), (self.delete, 2), (self.enter, 2), (self.close_key, 1)):
            bottom.addWidget(key, share)
        self.layout_.addLayout(bottom)
        self.hide()

    def _key(self, label, action):
        key = QPushButton(label)
        key.setObjectName("key")
        key.setFocusPolicy(Qt.FocusPolicy.NoFocus)  # the text box keeps the cursor
        key.clicked.connect(lambda _=False: action())
        return key

    def open(self, target):
        self.target = target
        self.show_letters(self.window_.language() == "ks")
        self.refresh()
        self.show()
        self.place()
        self.raise_()

    def place(self):
        self.layout_.activate()
        height = self.sizeHint().height()
        self.setGeometry(0, self.window_.height() - height, self.window_.width(), height)

    def show_letters(self, kashmiri: bool):
        self.kashmiri = kashmiri
        for which, page in self.pages.items():
            page.setVisible(which == kashmiri)
        self.switch.setText("ABC" if kashmiri else "کٲشر")
        if self.isVisible():
            self.place()

    def other_letters(self):
        self.show_letters(not self.kashmiri)

    def type(self, text: str):
        self.target.insert(text)
        self.refresh()

    def backspace(self):
        self.target.backspace()
        self.refresh()

    def accept(self):
        target = self.target
        self.hide()
        target.returnPressed.emit()

    def refresh(self):
        text = self.target.text()
        self.typed.setText(text or self.target.placeholderText())
        self.typed.setStyleSheet("" if text else f"color: {MUTED};")


class OpenOnTap(QObject):
    """Tapping a text box brings the keyboard up."""

    def __init__(self, keyboard, box):
        super().__init__(box)
        self.keyboard = keyboard
        box.setAttribute(Qt.WidgetAttribute.WA_InputMethodEnabled, False)  # no second, system keyboard
        box.installEventFilter(self)

    def eventFilter(self, box, event):
        if event.type() == QEvent.Type.MouseButtonRelease:
            self.keyboard.open(box)
        return False
