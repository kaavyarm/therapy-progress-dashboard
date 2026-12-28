"""Clean the sample sessions and write the numbers the demo page shows.

    python -m generator.generate && python pipeline.py
"""

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from cleaning.rules import (
    is_absence, match_name, read_date, read_minutes, resolve_date, split_goals,
)
from generator.generate import THERAPISTS

KNOWN = [name for names in THERAPISTS.values() for name in names]


def clean(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    """Return (sessions, review). Every row lands in exactly one of them."""
    certain = [read_date(r["date"])[0] for r in rows]
    before, last = [], None
    for d in certain:
        before.append(last)
        last = d or last
    after, nxt = [], None
    for d in reversed(certain):
        after.append(nxt)
        nxt = d or nxt
    after.reverse()

    sessions, review = [], []
    for i, r in enumerate(rows):
        day = certain[i] or resolve_date(r["date"], before[i], after[i])
        minutes = read_minutes(r["time"])
        therapist = match_name(r["therapist"], KNOWN)
        problems = [
            label for label, value in
            (("Unclear date", day), ("Unclear time", minutes), ("Unknown therapist", therapist))
            if value is None
        ]
        if problems:
            review.append({"row_id": r["row_id"], "problems": problems})
            continue
        sessions.append({
            "row_id": r["row_id"], "date": day, "minutes": minutes, "therapist": therapist,
            "child": r["child"], "therapy": r["therapy"], "attended": not is_absence(r["note"]),
            "goals": split_goals(r["goals"]),
            "attempts": int(r["attempts"]) if r["attempts"] != "" else None,
            "correct": int(r["correct"]) if r["correct"] != "" else None,
        })
    return sessions, review


def pick_examples(rows: list[dict], sessions: list[dict], review: list[dict]) -> dict:
    """One real row of each kind for the demo page: a settled date, a matched name, a row for review."""
    raw = {r["row_id"]: r for r in rows}
    date_row = next(s for s in sessions if not read_date(raw[s["row_id"]]["date"])[1])
    name_row = next(s for s in sessions if raw[s["row_id"]]["therapist"] != s["therapist"])
    time_row = next(r for r in review if "Unclear time" in r["problems"])
    return {
        "date": {"raw": raw[date_row["row_id"]]["date"], "clean": date_row["date"].isoformat()},
        "name": {"raw": raw[name_row["row_id"]]["therapist"].strip(), "clean": name_row["therapist"]},
        "time": {"raw": raw[time_row["row_id"]]["time"], "clean": None},
    }


def summarize(rows: list[dict], sessions: list[dict], review: list[dict]) -> dict:
    months = defaultdict(lambda: {"held": 0, "missed": 0, "attempts": 0, "correct": 0})
    hours: Counter = Counter()
    for s in sessions:
        m = months[s["date"].strftime("%Y-%m")]
        m["held" if s["attended"] else "missed"] += 1
        if s["attended"]:
            hours[s["therapy"]] += s["minutes"] / 60
        if s["attempts"]:
            m["attempts"] += s["attempts"]
            m["correct"] += s["correct"]
    held = sum(m["held"] for m in months.values())
    return {
        "rows": len(rows), "clean": len(sessions), "review": len(review),
        "fixed_dates": sum(not read_date(r["date"])[1] for r in rows)
        - sum("Unclear date" in r["problems"] for r in review),
        "attendance_pct": round(100 * held / len(sessions), 1),
        "examples": pick_examples(rows, sessions, review),
        "goal_rows": sum(len(s["goals"]) for s in sessions),
        "months": [
            {"month": k, "held": v["held"], "missed": v["missed"],
             "correct_pct": round(100 * v["correct"] / v["attempts"], 1) if v["attempts"] else None}
            for k, v in sorted(months.items())
        ],
        "hours": [{"therapy": k, "hours": round(v, 1)} for k, v in hours.most_common()],
        "problems": [
            {"problem": k, "rows": v}
            for k, v in Counter(p for r in review for p in r["problems"]).most_common()
        ],
    }


def main() -> None:
    with Path("data/sample_sessions.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    sessions, review = clean(rows)
    if len(sessions) + len(review) != len(rows):
        raise SystemExit("Totals do not add up")
    summary = summarize(rows, sessions, review)
    Path("docs/summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(f"{len(rows)} loaded = {len(sessions)} clean + {len(review)} for review")


if __name__ == "__main__":
    main()
