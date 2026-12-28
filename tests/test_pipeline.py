from datetime import date

from cleaning.rules import (
    is_absence, match_name, read_date, read_minutes, resolve_date, split_goals,
)
from generator.generate import generate
from pipeline import KNOWN, clean, summarize


def test_certain_dates():
    assert read_date("2026-03-09") == (date(2026, 3, 9), True)
    assert read_date("25/3/2026") == (date(2026, 3, 25), True)
    assert read_date("3/25/2026") == (date(2026, 3, 25), True)


def test_swappable_date_is_not_guessed():
    assert read_date("3/4/2026") == (None, False)


def test_neighbors_settle_a_swappable_date():
    assert resolve_date("3/4/2026", date(2026, 4, 1), date(2026, 4, 6)) == date(2026, 4, 3)
    assert resolve_date("3/4/2026", date(2026, 1, 1), date(2026, 12, 1)) is None
    assert resolve_date("3/4/2026", None, date(2026, 4, 6)) is None


def test_times():
    assert read_minutes("9.30 - 10.15") == 45
    assert read_minutes("9:00 - 9:05") is None
    assert read_minutes("morning") is None


def test_names():
    assert match_name(" priya shah ", KNOWN) == "Priya Shah"
    assert match_name("MAYA", KNOWN) == "Maya Okafor"
    assert match_name("Someone", KNOWN) is None


def test_goals_and_absences():
    assert split_goals("1. Count to 50 2. Read 20 sight words") == ["Count to 50", "Read 20 sight words"]
    assert split_goals("") == []
    assert is_absence("Class not taken - holiday")


def test_every_row_is_counted_once():
    rows = generate(400, seed=3)
    sessions, review = clean(rows)
    ids = [s["row_id"] for s in sessions] + [r["row_id"] for r in review]
    assert sorted(ids) == list(range(1, 401))


def test_unreadable_rows_go_to_review():
    rows = generate(400, seed=3)
    _, review = clean(rows)
    flagged = {r["row_id"] for r in review}
    unreadable = {
        r["row_id"] for r in rows
        if r["date"] == "last Tuesday" or r["time"] == "morning" or r["therapist"] == "Substitute"
    }
    assert unreadable and unreadable <= flagged


def test_same_seed_gives_same_result():
    a, b = generate(200, seed=5), generate(200, seed=5)
    assert a == b
    assert summarize(a, *clean(a)) == summarize(b, *clean(b))


def test_resolved_dates_match_the_truth():
    messy, exact = generate(500, seed=11, error_rate=0.9), generate(500, seed=11, error_rate=0)
    sessions, _ = clean(messy)
    # Dates depend only on row position, so the error-free run holds the right answers
    truth = {r["row_id"]: date.fromisoformat(r["date"]) for r in exact}
    wrong = [s for s in sessions if s["date"] != truth[s["row_id"]]]
    assert len(wrong) / len(sessions) <= 0.02
