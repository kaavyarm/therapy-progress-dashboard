-- PostgreSQL tables: five dimensions, two fact tables, plus raw and review tables.
CREATE TABLE raw_session (
    raw_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_tab text NOT NULL,
    source_row integer NOT NULL,
    row_hash text NOT NULL UNIQUE,   -- loading the same row twice adds nothing
    cells jsonb NOT NULL,
    loaded_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE dim_child (child_id integer PRIMARY KEY, child_code text NOT NULL UNIQUE);
CREATE TABLE dim_therapist (
    therapist_id integer PRIMARY KEY, therapist_code text NOT NULL UNIQUE, active boolean NOT NULL
);
CREATE TABLE dim_therapy (therapy_id integer PRIMARY KEY, name text NOT NULL UNIQUE);
CREATE TABLE dim_date (date_day date PRIMARY KEY, week_start date NOT NULL, month_start date NOT NULL);
CREATE TABLE dim_goal (
    goal_id integer PRIMARY KEY,
    child_id integer NOT NULL REFERENCES dim_child,
    therapy_id integer NOT NULL REFERENCES dim_therapy,
    name text NOT NULL,
    started_on date,
    mastered_on date,
    CHECK (mastered_on >= started_on)
);
CREATE TABLE fact_session (
    session_id bigint PRIMARY KEY,
    raw_id bigint NOT NULL UNIQUE REFERENCES raw_session,
    date_day date NOT NULL REFERENCES dim_date,
    child_id integer NOT NULL REFERENCES dim_child,
    therapy_id integer NOT NULL REFERENCES dim_therapy,
    therapist_id integer NOT NULL REFERENCES dim_therapist,
    minutes integer CHECK (minutes BETWEEN 10 AND 180),
    attended boolean NOT NULL,
    absence_reason text
);
CREATE TABLE fact_goal_session (
    session_id bigint NOT NULL REFERENCES fact_session,
    goal_id integer NOT NULL REFERENCES dim_goal,
    attempts integer CHECK (attempts >= 0),
    correct integer CHECK (correct BETWEEN 0 AND attempts),
    help_level smallint CHECK (help_level BETWEEN 0 AND 4),
    origin text NOT NULL CHECK (origin IN ('form', 'history', 'ai')),
    PRIMARY KEY (session_id, goal_id, origin)
);
CREATE TABLE review_queue (
    review_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    raw_id bigint NOT NULL REFERENCES raw_session,
    problem text NOT NULL,
    suggested_fix text,
    decision text,
    decided_by text
);
