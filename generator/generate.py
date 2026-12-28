"""Create made-up therapy sessions with the kinds of mess found in hand-kept records.

Every child, therapist, goal and note here is invented.
"""

import argparse
import csv
import random
from datetime import date, timedelta
from pathlib import Path

FIELDS = [
    "row_id", "date", "time", "child", "therapist", "therapy", "goals",
    "attempts", "correct", "help_level", "note",
]
THERAPISTS = {
    "Speech": ["Maya Okafor", "Daniel Reyes"],
    "Occupational": ["Priya Shah"],
    "Special education": ["Hannah Lindqvist", "Omar Haddad"],
}
GOALS = {
    "Speech": ["Request with a full sentence", "Answer who and what questions", "Take turns talking"],
    "Occupational": ["Button a shirt", "Use scissors on a line", "Hold a pencil with three fingers"],
    "Special education": ["Count to 50", "Read 20 sight words", "Sort by two features"],
}
ABSENCES = ["Class not taken - holiday", "No session, child unwell", "Session cancelled"]
UNREADABLE = {"date": "last Tuesday", "time": "morning", "therapist": "Substitute"}
CHILDREN = [f"C{n:02d}" for n in range(1, 7)]


def messy_date(day: date, rng: random.Random, error_rate: float) -> str:
    if rng.random() >= error_rate:
        return day.isoformat()
    return rng.choice(["{d}/{m}/{y}", "{m}/{d}/{y}", "{d}-{m}-{y}"]).format(
        d=day.day, m=day.month, y=day.year
    )


def messy_time(hour: int, minutes: int, rng: random.Random) -> str:
    end = hour * 60 + minutes
    sep = rng.choice([".", ":"])
    return f"{hour}{sep}00 - {end // 60}{sep}{end % 60:02d}"


def messy_name(name: str, rng: random.Random, error_rate: float) -> str:
    if rng.random() >= error_rate:
        return name
    first, last = name.split()
    return rng.choice([first, first.upper(), f"{first} {last[0]}.", f" {first.lower()} {last.lower()} "])


def generate(rows: int, seed: int = 7, error_rate: float = 0.25) -> list[dict]:
    rng = random.Random(seed)
    start = date(2026, 1, 5)
    out = []
    for i in range(rows):
        progress = i / max(rows - 1, 1)
        day = start + timedelta(days=int(progress * 330))
        therapy = rng.choice(list(THERAPISTS))
        row = {
            "row_id": i + 1,
            "date": messy_date(day, rng, error_rate),
            "time": messy_time(rng.randint(9, 16), rng.choice([30, 45, 60]), rng),
            "child": rng.choice(CHILDREN),
            "therapist": messy_name(rng.choice(THERAPISTS[therapy]), rng, error_rate),
            "therapy": therapy,
            "goals": "", "attempts": "", "correct": "", "help_level": "", "note": "",
        }
        if rng.random() < 0.09:
            row["note"] = rng.choice(ABSENCES)
        else:
            picked = rng.sample(GOALS[therapy], rng.choice([1, 1, 2]))
            row["goals"] = " ".join(f"{n}. {g}" for n, g in enumerate(picked, 1))
            if rng.random() > error_rate / 2:
                attempts = rng.randint(5, 12)
                skill = 0.4 + 0.4 * progress
                row["attempts"] = attempts
                row["correct"] = sum(rng.random() < skill for _ in range(attempts))
                row["help_level"] = min(4, max(0, round(1 + 3 * progress + rng.uniform(-1, 1))))
        if rng.random() < error_rate / 6:  # some rows can only be settled by a person
            field = rng.choice(list(UNREADABLE))
            row[field] = UNREADABLE[field]
        out.append(row)
    return out


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rows", type=int, default=500)
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--error-rate", type=float, default=0.25)
    p.add_argument("--out", type=Path, default=Path("data/sample_sessions.csv"))
    a = p.parse_args()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("w", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(generate(a.rows, a.seed, a.error_rate))
    print(f"Wrote {a.rows} made-up sessions to {a.out}")


if __name__ == "__main__":
    main()
