"""Saved chats, one small JSON file each, kept only on this device."""

import json
import time
from pathlib import Path

_KEEP = 100


class Store:
    def __init__(self, folder: Path = Path.home() / ".chillai-kalan" / "chats"):
        self.folder = folder
        self.folder.mkdir(parents=True, exist_ok=True)

    def save(self, chat: str | None, messages: list[list[str]]) -> str:
        chat = chat or time.strftime("%Y%m%d-%H%M%S") + f"-{time.time_ns() % 1000:03d}"
        path = self.folder / f"{chat}.json"
        draft = path.with_suffix(".tmp")
        draft.write_text(json.dumps(messages, ensure_ascii=False), encoding="utf-8")
        draft.replace(path)  # a power cut cannot leave half a chat
        for old in sorted(self.folder.glob("*.json"))[:-_KEEP]:
            old.unlink(missing_ok=True)
        return chat

    def load(self, chat: str) -> list[list[str]]:
        return json.loads((self.folder / f"{chat}.json").read_text(encoding="utf-8"))

    def chats(self) -> list[tuple[str, str, str]]:
        """(id, first question, date), newest first. Damaged files are skipped."""
        found = []
        for path in sorted(self.folder.glob("*.json"), reverse=True):
            try:
                messages = json.loads(path.read_text(encoding="utf-8"))
                title = next((text for kind, text, _ in messages if kind == "user"), messages[0][1])
            except (ValueError, IndexError, OSError):
                continue
            s = path.stem
            found.append((s, title, f"{s[6:8]}/{s[4:6]}/{s[:4]}  {s[9:11]}:{s[11:13]}"))
        return found

    def delete(self, chat: str):
        (self.folder / f"{chat}.json").unlink(missing_ok=True)
