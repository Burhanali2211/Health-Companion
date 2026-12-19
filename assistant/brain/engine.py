"""Turns a question into answer chunks: (text to show, text to speak)."""

from dataclasses import dataclass
from typing import Iterator

from . import answers, care, guard, llm
from .textnorm import romanize


@dataclass
class Chunk:
    display: str
    speech: str
    emergency: bool = False
    ready: bool = False  # checked answer, not written by the model
    id: str = ""


def reply(text: str, style: str, history: list[dict], cancelled=lambda: False, koshur: bool = False,
          who: dict | None = None) -> Iterator[Chunk]:
    ready = answers.find(text, style, koshur)
    if not koshur and not (ready and ready.emergency):
        ready = guard.small_talk(text, style) or ready
        if not ready and not guard.for_the_model(text, history):
            ready = guard.reply("off_topic", style)
    if ready:
        yield Chunk(ready.display, ready.speech, ready.emergency, True, ready.id)
        name = care.about(who, ready.id) if who and not ready.emergency else ""
        if name:
            shown, speech = care.line(name, style, koshur)
            if not any(speech in m["content"] for m in history):  # once in a conversation
                yield Chunk(shown, speech, ready=True, id=name)
        return
    for sentence in llm.stream(text, style, history, cancelled, care.about_me(who, style) if who else ""):
        if sentence:
            shown = romanize(sentence) if style == "hi" else sentence
            yield Chunk(shown[:1].upper() + shown[1:], sentence)
