-- Star schema: one fact table with the numbers, two dimension tables that describe them.
-- Grain of the fact table: ONE well at ONE time point.
PRAGMA foreign_keys = ON;

CREATE TABLE DimCondition (
    condition_id   INTEGER PRIMARY KEY,
    condition_name TEXT NOT NULL UNIQUE,
    role           TEXT NOT NULL CHECK (role IN ('blank', 'control', 'test')),
    sort_order     INTEGER NOT NULL
);

CREATE TABLE DimSample (
    well         TEXT PRIMARY KEY,
    condition_id INTEGER NOT NULL REFERENCES DimCondition(condition_id),
    replicate    INTEGER NOT NULL CHECK (replicate >= 1)
);

CREATE TABLE FactMeasurement (
    well             TEXT NOT NULL REFERENCES DimSample(well),
    time_h           REAL NOT NULL CHECK (time_h >= 0),
    raw_signal       REAL,                 -- NULL when the instrument gave no number
    background       REAL,
    corrected_signal REAL,
    is_valid         INTEGER NOT NULL CHECK (is_valid IN (0, 1)),
    flag_reason      TEXT NOT NULL,        -- '' when the point is valid
    PRIMARY KEY (well, time_h),
    CHECK (is_valid = 0 OR (corrected_signal IS NOT NULL AND flag_reason = ''))
);

CREATE INDEX fact_time ON FactMeasurement(time_h);
