"""Cleaning rules. Each returns a value, or None when a person should decide."""

import re
from datetime import date, datetime

ABSENCE = re.compile(r"not taken|no session|cancelled|absent", re.I)


def read_date(text: str) -> tuple[date | None, bool]:
    """Return (date, is_certain). If day and month could be swapped, the date is None."""
    text = text.strip()
    try:
        return date.fromisoformat(text), True
    except ValueError:
        pass
    m = re.fullmatch(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", text)
    if not m:
        return None, False
    a, b, year = map(int, m.groups())
    if a > 12 and b <= 12:
        day, month = a, b
    elif b > 12 and a <= 12:
        day, month = b, a
    elif a == b:
        day, month = a, b
    else:
        return None, False
    try:
        return date(year, month, day), True
    except ValueError:
        return None, False


def date_options(text: str) -> list[date]:
    """Both readings of a day/month date, for choosing by neighboring rows."""
    m = re.fullmatch(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", text.strip())
    if not m:
        return []
    a, b, year = map(int, m.groups())
    found = []
    for day, month in ((a, b), (b, a)):
        try:
            found.append(date(year, month, day))
        except ValueError:
            continue
    return found


def resolve_date(text: str, before: date | None, after: date | None, slack: int = 3) -> date | None:
    """Pick the one reading that fits between the dated rows around it, if only one does."""
    if before is None or after is None:
        return None
    fits = [
        d for d in set(date_options(text))
        if (d - before).days >= -slack and (after - d).days >= -slack
    ]
    return fits[0] if len(fits) == 1 else None


def read_minutes(text: str) -> int | None:
    """Session length from text such as '9.30 - 10.15'. None if outside 10 to 180 minutes."""
    parts = re.findall(r"(\d{1,2})[.:](\d{2})", text)
    if len(parts) != 2:
        return None
    try:
        start, end = (datetime(2000, 1, 1, int(h), int(m)) for h, m in parts)
    except ValueError:
        return None
    minutes = int((end - start).total_seconds() // 60)
    return minutes if 10 <= minutes <= 180 else None


def match_name(text: str, known: list[str]) -> str | None:
    """Match a spelling to one known name. None if it fits zero or several."""
    words = text.lower().replace(".", "").split()
    if not words:
        return None
    hits = [
        n for n in known
        if n.lower().split()[0] == words[0]
        and (len(words) == 1 or n.lower().split()[-1].startswith(words[-1]))
    ]
    return hits[0] if len(hits) == 1 else None


def split_goals(text: str) -> list[str]:
    """Split '1. Goal one 2. Goal two' into separate goals."""
    parts = re.split(r"(?:^|\s)\d+\.\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def is_absence(note: str) -> bool:
    return bool(ABSENCE.search(note))
