"""Where today falls in the Kashmiri winter: Chillai Kalan, then Chillai Khurd, then Chillai Bachha."""

import datetime


def season(today: datetime.date | None = None) -> tuple[str, int]:
    """("kalan"|"khurd"|"bachha", day number), or ("before", days until 21 December)."""
    today = today or datetime.date.today()
    year = today.year if today.month == 12 else today.year - 1
    day = (today - datetime.date(year, 12, 21)).days + 1
    if day >= 1 and today < datetime.date(year + 1, 3, 1):
        if day <= 40:
            return "kalan", day
        return ("khurd", day - 40) if day <= 60 else ("bachha", day - 60)
    return "before", (datetime.date(today.year, 12, 21) - today).days


def banner(style: str, today: datetime.date | None = None) -> str:
    name, number = season(today)
    hindi = style == "hi"
    if name == "before":
        if number == 1:
            return "Chillai Kalan kal se shuru" if hindi else "Chillai Kalan starts tomorrow"
        return f"Chillai Kalan {number} din mein shuru" if hindi else f"Chillai Kalan starts in {number} days"
    title, length = {"kalan": ("Chillai Kalan", 40), "khurd": ("Chillai Khurd", 20),
                     "bachha": ("Chillai Bachha", 10)}[name]
    length = max(length, number)  # leap day
    return f"{title}: din {number} / {length}" if hindi else f"{title}: day {number} of {length}"
