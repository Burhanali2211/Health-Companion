"""The profile and settings screen. Touch only: every choice is a button, a name is optional."""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import QButtonGroup, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

from ..brain import profile
from .scene import picture
from .widgets import DEEP, HEAD, LINE, MUTED, PAPER, PRIMARY, arabic
from .words import settings_words

LANGUAGE_NAMES = {"ks": "کٲشُر", "hi": "Hinglish", "en": "English", "auto": "Auto"}

STYLE = f"""
QWidget#settings QLabel {{ background: transparent; }}
QLabel#heading {{ font-family: {HEAD}; font-size: 24px; font-weight: 700; color: {DEEP}; }}
QLabel#field {{ font-size: 16px; font-weight: 700; color: {DEEP}; }}
QLabel#small {{ font-size: 14px; color: {MUTED}; }}
QPushButton#choice {{ background: {PAPER}; border: 2px solid {LINE}; min-height: 40px; font-size: 16px; }}
QPushButton#choice:checked {{ background: {PRIMARY}; border-color: {PRIMARY}; color: white; font-weight: 700; }}
QPushButton#step {{ font-size: 24px; font-weight: 700; min-width: 56px; min-height: 40px; }}
QLineEdit#name {{ min-height: 40px; max-width: 230px; }}
"""


class Settings(QWidget):
    def __init__(self, window):
        super().__init__(window)
        self.window_ = window
        self.setObjectName("settings")
        self.data = profile.load()
        self.setStyleSheet(STYLE)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(22, 8, 12, 10)
        top = QHBoxLayout()
        self.heading = QLabel()
        self.heading.setObjectName("heading")
        self.heading.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignVCenter)
        top.addWidget(self.heading, 1)
        self.done_button = self._button("", self.leave)
        top.addWidget(self.done_button)
        for button in window.window_buttons():
            top.addWidget(button)
        outer.addLayout(top)

        self.form = QWidget()
        self.form.setObjectName("clear")
        grid = QGridLayout(self.form)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(10)
        grid.setColumnStretch(1, 1)
        outer.addWidget(self.form)
        self.fields = []
        for row in range(6):
            label = QLabel()
            label.setObjectName("field")
            grid.addWidget(label, row, 0)
            self.fields.append(label)
        self.people_row = self._row(grid, 0)
        row = self._row(grid, 1)
        self.name = QLineEdit()
        self.name.setObjectName("name")
        self.name.setMaxLength(24)
        self.name.textEdited.connect(self._rename)
        row.addWidget(self.name)
        row.addSpacing(24)
        self.age_label = QLabel()
        self.age_label.setObjectName("field")
        row.addWidget(self.age_label)
        self.younger = self._step("−", -1)
        self.age = QLabel()
        self.age.setObjectName("field")
        self.age.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.age.setMinimumWidth(80)
        self.older = self._step("+", 1)
        for widget in (self.younger, self.age, self.older):
            row.addWidget(widget)
        row.addStretch()

        health = QGridLayout()
        health.setSpacing(8)
        grid.addLayout(health, 2, 1)
        self.condition_buttons = {}
        for i, key in enumerate(profile.CONDITIONS):
            button = self._choice(lambda on, k=key: self._condition(k, on))
            health.addWidget(button, i // 4, i % 4)
            self.condition_buttons[key] = button

        row = self._row(grid, 3)
        self.language_buttons = self._group(row, profile.LANGUAGES, lambda key: self._set("language", key))
        for key, button in self.language_buttons.items():
            button.setText(LANGUAGE_NAMES[key])
        row = self._row(grid, 4)
        self.guide_buttons = self._group(row, (True, False), lambda on: self._set("guide", on))
        row = self._row(grid, 5)
        self.music_buttons = self._group(row, (True, False), lambda on: self._set("music", on))
        outer.addStretch()
        self.private = QLabel()
        self.private.setObjectName("small")
        self.private.setWordWrap(True)
        outer.addWidget(self.private)
        self.hide()

    # ── building ──
    def _button(self, text, action, name=""):
        button = QPushButton(text)
        button.setObjectName(name)
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        button.clicked.connect(lambda _=False: action())
        return button

    def _choice(self, action):
        button = QPushButton()
        button.setObjectName("choice")
        button.setCheckable(True)
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        button.clicked.connect(action)
        return button

    def _step(self, sign, by):
        button = self._button(sign, lambda: self._age(by), "step")
        button.setAutoRepeat(True)  # hold to run through the years
        return button

    def _row(self, grid, row):
        layout = QHBoxLayout()
        layout.setSpacing(8)
        grid.addLayout(layout, row, 1)
        return layout

    def _group(self, row, keys, action):
        group = QButtonGroup(self)
        buttons = {}
        for key in keys:
            button = self._choice(lambda _, k=key: action(k))
            button.setMinimumWidth(110)
            group.addButton(button)
            row.addWidget(button)
            buttons[key] = button
        row.addStretch()
        return buttons

    # ── showing ──
    def open(self):
        self.data = profile.load()
        self.setGeometry(self.window_.rect())
        self.refresh()
        self.show()
        self.raise_()

    def refresh(self):
        words = settings_words(self.data["language"])
        who = profile.current(self.data)
        self.heading.setText(words["title"])
        self.done_button.setText(words["done"])
        for label, key in zip(self.fields, ("person", "name", "health", "language", "guide", "music")):
            label.setText(words[key])
        while self.people_row.count():
            item = self.people_row.takeAt(0)
            if item.widget():
                item.widget().hide()
                item.widget().deleteLater()
        for i, person in enumerate(self.data["people"]):
            chip = self._choice(lambda _, n=i: self._pick(n))
            chip.setText(person["name"] or words["person_n"].format(i + 1))
            chip.setChecked(i == self.data["current"])
            self.people_row.addWidget(chip)
        if len(self.data["people"]) < profile.MAX_PEOPLE:
            self.people_row.addWidget(self._button("+ " + words["add"], self._add))
        if len(self.data["people"]) > 1:
            self.people_row.addWidget(self._button(words["remove"], self._remove))
        self.people_row.addStretch()
        if self.name.text().strip() != who["name"]:  # a space being typed must stay
            self.name.setText(who["name"])
        self.name.setPlaceholderText(words["name"])
        self.age_label.setText(words["age"])
        self.age.setText(str(who["age"]) if who["age"] else words["unknown"])
        for (key, button), text in zip(self.condition_buttons.items(), words["conditions"]):
            button.setText(text)
            button.setChecked(key in who["conditions"])
        self.language_buttons[self.data["language"]].setChecked(True)
        for buttons, key in ((self.guide_buttons, "guide"), (self.music_buttons, "music")):
            buttons[True].setText(words["on"])
            buttons[False].setText(words["off"])
            buttons[self.data[key]].setChecked(True)
        self.private.setText(words["private"])
        kashmiri = arabic(words["title"])
        self.form.setLayoutDirection(Qt.LayoutDirection.RightToLeft if kashmiri else Qt.LayoutDirection.LeftToRight)
        self.private.setAlignment(Qt.AlignmentFlag.AlignRight if kashmiri else Qt.AlignmentFlag.AlignLeft)

    # ── changes, saved as they are made ──
    def _save(self):
        try:
            profile.save(self.data)
        except OSError:
            pass  # a full or read-only card must not stop the app
        self.refresh()

    def _set(self, key, value):
        self.data[key] = value
        self._save()

    def _pick(self, number):
        self.data["current"] = number
        self._save()

    def _add(self):
        self.data["people"].append(profile.person())
        self.data["current"] = len(self.data["people"]) - 1
        self._save()

    def _remove(self):
        del self.data["people"][self.data["current"]]
        self.data["current"] = 0
        self._save()

    def _rename(self, text):
        profile.current(self.data)["name"] = text.strip()
        self._save()

    def _age(self, by):
        who = profile.current(self.data)
        age = (who["age"] + by) if who["age"] else 40  # the first tap starts in the middle
        who["age"] = max(5, min(110, age))
        self._save()

    def _condition(self, key, on):
        who = profile.current(self.data)
        chosen = set(who["conditions"]) | {key} if on else set(who["conditions"]) - {key}
        who["conditions"] = [c for c in profile.CONDITIONS if c in chosen]
        self._save()

    def leave(self):
        self.window_.keyboard.hide()
        self.hide()
        self.window_.apply_settings()

    def paintEvent(self, _):
        p = QPainter(self)
        p.drawPixmap(0, 0, picture(self.width(), self.height()))
        p.fillRect(self.rect(), QColor(245, 247, 249, 225))
