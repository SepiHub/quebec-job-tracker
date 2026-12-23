CREATE TABLE roles (
    noc    TEXT PRIMARY KEY,   -- 2021 National Occupational Classification code
    family TEXT NOT NULL,
    role   TEXT NOT NULL
);
INSERT INTO roles VALUES
    ('11101', 'Analyst',     'Financial analyst'),
    ('21210', 'Analyst',     'Statistician / actuary'),
    ('21211', 'Analyst',     'Data scientist'),
    ('21221', 'Analyst',     'Business systems analyst'),
    ('21222', 'Analyst',     'IT / systems analyst'),
    ('21223', 'Analyst',     'Database / data administrator'),
    ('21220', 'IT',          'Cybersecurity specialist'),
    ('22220', 'IT',          'Network technician'),
    ('22221', 'IT',          'User support technician'),
    ('22222', 'IT',          'Software tester'),
    ('21230', 'Programming', 'Systems developer'),
    ('21231', 'Programming', 'Software engineer'),
    ('21232', 'Programming', 'Software developer'),
    ('21233', 'Programming', 'Web designer'),
    ('21234', 'Programming', 'Web developer');

-- Every Quebec posting in the file, all occupations. Context for the tech share.
CREATE TABLE monthly_totals (
    month           TEXT PRIMARY KEY,
    quebec_postings INTEGER NOT NULL
);

-- One row per posting in a tracked role. Nothing is deleted; see flags.sql.
CREATE TABLE postings (
    id            TEXT PRIMARY KEY,
    month         TEXT NOT NULL,
    posted        TEXT NOT NULL,
    title         TEXT NOT NULL,
    generic_title INTEGER NOT NULL,  -- 1 = employer's own title was missing
    noc           TEXT NOT NULL REFERENCES roles(noc),
    city          TEXT,
    region        TEXT,
    postal_code   TEXT,
    area          TEXT NOT NULL,
    remote        INTEGER NOT NULL,  -- 1 = telework or remote mentioned
    vacancies     INTEGER,
    education     TEXT,
    experience    TEXT,
    pay_text      TEXT,
    pay_low       REAL,              -- yearly, 37.5 h/week; NULL when not usable
    pay_high      REAL,
    external      INTEGER NOT NULL   -- 1 = came from a partner job board
);
