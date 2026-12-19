"""Drive the real screen through awkward button sequences. Run with QT_QPA_PLATFORM=offscreen."""

import logging
import sys
import time

# The app is imported first, as in a real launch, so library load order matches.
from assistant import app as screen  # isort: skip
from assistant.brain import exercise as coach_data, history  # isort: skip
from assistant.voice import tts  # isort: skip
import tempfile
from pathlib import Path
from PyQt6.QtWidgets import QApplication

def silent_say(self, text, style, cancelled=lambda: False, on_progress=lambda fraction: None):
    for step in range(30):  # about 3 s, the length of a spoken sentence
        if cancelled():
            return
        on_progress(step / 30)
        time.sleep(0.1)


tts.Speaker.say = silent_say
chats = Path(tempfile.mkdtemp())
history.Store.__init__.__defaults__ = (chats,)

application = QApplication(sys.argv)
application.setStyleSheet(screen.STYLE)
window = screen.Window()
window.resize(1024, 600)
window.show()
failures = []


class Catch(logging.Handler):
    def emit(self, record):
        failures.append(record.getMessage())


logging.getLogger("sehat").addHandler(Catch(logging.ERROR))


def wait(seconds, until=lambda: False):
    end = time.time() + seconds
    while time.time() < end and not until():
        application.processEvents()
        time.sleep(0.02)


def check(name, condition):
    print(("PASS " if condition else "FAIL ") + name, flush=True)
    if not condition:
        failures.append(name)


def ask(text):
    window.input.setText(text)
    window.send_typed()


def bubbles():
    return [window.chat.itemAt(i).widget().text() for i in range(1, window.chat.count())]


window.new_chat()
window.stop()
check("talk stays locked while loading", not window.talk_button.isEnabled())
wait(200, lambda: window.ready and window.state == "idle")
check("becomes ready", window.state == "idle" and window.talk_button.isEnabled())

ask("sar mein dard hai")
wait(20, lambda: window.bot_bubble is not None)
partial = window.bot_bubble.text() if window.bot_bubble else ""
wait(40, lambda: window.state == "idle")
check("words appear gradually", 0 < len(partial) < len(bubbles()[-1]) / 2)
check("ready answer shown", "Paani" in bubbles()[-1])
window.repeat()
check("repeat speaks", window.state == "speaking")
wait(1)
window.stop()
check("stop ends repeat", window.state == "idle")

ask("how can I keep my heart healthy")
wait(2)
window.stop()
check("stop while thinking", window.state == "idle")
count = len(bubbles())
wait(12)
check("stopped answer never appears", len(bubbles()) == count)

ask("hichki kyun aati hai")
wait(1)
ask("mujhe saans nahi aa rahi")
wait(40, lambda: window.state == "idle")
check("new question replaces old", "108" in bubbles()[-1] and bubbles()[-2] == "mujhe saans nahi aa rahi")

window.talk()
wait(1.5)
check("listening", window.state == "listening")
window.talk()
check("done sends the recording", not window.cancel.is_set())
wait(1, lambda: window.state == "thinking")
turn = window.turn
if window.state == "thinking":
    window.talk()
check("tap while thinking keeps the question", window.turn == turn)
wait(20, lambda: window.state in ("idle", "speaking"))
check("done speaking returns", window.state in ("idle", "speaking"))
window.stop()

for _ in range(15):
    window.talk()
    wait(0.1)
window.stop()
wait(3)
check("rapid tapping settles", window.state == "idle")

for _ in range(30):
    window.stop()
    window.add_bubble("x " * 200, "bot")
    window.add_bubble("y", "user")
wait(1)
check("chat is capped", len(bubbles()) <= screen._MAX_BUBBLES)
window.new_chat()
wait(0.5)
check("new chat clears", len(bubbles()) == 0 and window.history == [])

ask("ghutne mein dard")
wait(40, lambda: window.state == "idle")
ask("how much water should I drink")
wait(40, lambda: window.state == "idle")
ask("i have chest pain")
wait(40, lambda: window.state == "idle")
wait(1)
shown = [window.chat.itemAt(i).widget() for i in range(1, window.chat.count())]
check("no bubble is clipped", all(b.height() >= b.heightForWidth(b.width()) for b in shown))
check("no bubbles overlap", all(a.geometry().bottom() < b.geometry().top() for a, b in zip(shown, shown[1:])))
window.grab().save("/tmp/chat.png")
window.new_chat()
ask("mujhe sugar hai kya khana chahiye")
wait(40, lambda: window.state == "idle")
check("chat is saved", len(window.store.chats()) >= 1)
window.new_chat()
window.toggle_history()
wait(0.5)
window.grab().save("/tmp/history.png")
newest = window.store.chats()[0][0]
window.open_chat(newest)
wait(0.3)
check("old chat opens", len(bubbles()) == 2 and "Sugar" in bubbles()[-1])
ask("hichki kyun aati hai")
wait(60, lambda: window.state == "idle")
answer = bubbles()[-1]
check("model answer is short", 0 < sum(answer.count(c) for c in ".?!") <= 4)
print("   model said:", answer)
def choose(language):
    while window.language_name() != language:
        window.switch_language()


for language, question, wanted in (("Auto", "I have a headache", "Drink water"), ("Auto", "sar mein dard hai", "Paani"),
                                   ("English", "sar mein dard hai", "Drink water"), ("Hinglish", "I have a headache", "Paani"),
                                   ("English", "me chu kalas dod", "Aab chiv"), ("Koshur", "me chu yad dod", "Halki")):
    choose(language)
    window.new_chat()
    ask(question)
    wait(40, lambda: window.state == "idle")
    check(f"{language}: {question}", wanted in bubbles()[-1])
choose("Auto")
for width, height in ((800, 480), (1024, 600), (1600, 900)):
    window.resize(width, height)
    wait(0.5)
    check(f"fits {width}x{height}", window.width() == width and window.height() == height)
    window.grab().save(f"/tmp/size{width}.png")
window.resize(800, 480)
window.new_chat()
window.set_state("listening")
window.talk_button.set_level(0.06)
wait(0.2)
window.grab().save("/tmp/small.png")
window.set_state("idle")
window.resize(1024, 600)
window.new_chat()
wait(0.5)
window.grab().save("/tmp/home.png")
for state in ("listening", "thinking", "speaking"):
    window.set_state(state)
    window.talk_button.set_level(0.1)
    wait(0.4)
    window.talk_button.grab().save(f"/tmp/{state}.png")
window.set_state("idle")
check("still ready at the end", window.state == "idle")
window.open_coach()
wait(0.5)
coach = window.coach
check("coach covers the screen", coach.isVisible() and coach.geometry() == window.rect())
coach.grab().save("/tmp/coach_pick.png")
coach.choose(coach_data.ROUTINES[0])
wait(0.3)
coach.grab().save("/tmp/coach_time.png")
coach.start(10)
wait(2.5)
check("timer counts down", coach.session.seconds_left <= 13 and coach.session.step.phase == "ready")
coach.toggle_pause()
held = coach.session.left
wait(1.5)
check("pause holds the timer", coach.session.left == held)
coach.toggle_pause()
coach._handle(coach.session.tick(coach.session.left))
check("work follows get ready", coach.session.step.phase == "work" and coach.clock.text() == "45")
wait(1)
coach.grab().save("/tmp/coach_play.png")
coach.skip()
check("next exercise", coach.session.number == 2)
for i, routine in enumerate(coach_data.ROUTINES):
    coach.choose(routine)
    coach.start(20)
    for move in routine.moves:
        wait(0.4)
        coach.grab().save(f"/tmp/move_{i}_{routine.moves.index(move)}.png")
        coach.skip()
for width, height in ((800, 480), (1600, 900), (1024, 600)):
    window.resize(width, height)
    coach.choose(coach_data.ROUTINES[1])
    coach.start(15)
    wait(0.5)
    check(f"coach fits {width}x{height}", window.width() == width and coach.width() == width and coach.height() == height)
    coach.grab().save(f"/tmp/coach{width}.png")
while coach.session:
    coach.skip()
check("finish page", coach.pages.currentIndex() == 3)
coach.grab().save("/tmp/coach_done.png")
coach.leave()
check("back to chat", not coach.isVisible() and window.state == "idle" and not coach._timer.isActive())
ask("how can I improve my memory")
wait(20, lambda: window.state == "speaking")
speaking = window.cancel
window.close()
check("closing silences it", speaking.is_set())
print("failures:", len(failures))
window.cancel.set()
sys.exit(bool(failures))
