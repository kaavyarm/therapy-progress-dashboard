# Therapy Progress Dashboard

[![CI](https://github.com/kaavyarm/therapy-progress-dashboard/actions/workflows/ci.yml/badge.svg)](https://github.com/kaavyarm/therapy-progress-dashboard/actions/workflows/ci.yml)

Turns messy, hand-kept therapy session records into numbers a team can use to plan each month.

**[Open the demo](https://kaavyarm.github.io/therapy-progress-dashboard/)** · **Status: in progress**

> Everything in this repository is made up. No real child, therapist or session appears here, and real records will never be added.

## Working now

- **Data generator:** creates sessions with swapped dates, inconsistent names, several goals in one cell, and absences hidden in notes.
- **Cleaning rules:** fix what can be settled from the row or its neighbors. Anything else goes to a review list instead of being guessed.
- **Totals check:** every row must end up either clean or in review, or the run stops.
- **PostgreSQL tables:** five dimensions and two fact tables, plus raw and review tables. CI creates them, but the pipeline does not load them yet.
- **Demo page:** attendance, progress and record quality.

## Planned

- [ ] Load PostgreSQL, with reruns that never create duplicates
- [ ] dbt model and data tests
- [ ] Daily Airflow run with failure alerts
- [ ] Power BI dashboard and Tableau Public version
- [ ] Cloud versions on AWS S3, Snowflake and Databricks
- [ ] Session scoring form
- [ ] Note reader, tested against hand labels and simple rules

## Run it

Needs Python 3.12 or later. The pipeline has no other dependencies.

```bash
python -m generator.generate          # add --rows 5000 for more data
python pipeline.py
python -m http.server -d docs         # then open http://localhost:8000
```

Tests: `pip install pytest && python -m pytest`

## How unclear dates are handled

`3/4/2026` could be March 4 or April 3. The pipeline looks at the dated rows before and after it, and accepts a reading only if exactly one fits. Otherwise a person decides.

## Layout

| Path | What it holds |
|---|---|
| `generator/` | Made-up session data |
| `cleaning/` | Rules for dates, times, names, goals and absences |
| `pipeline.py` | Cleans the data and writes the demo's numbers |
| `sql/schema.sql` | PostgreSQL tables |
| `docs/` | Demo page |
