CREATE EXTENSION pgcrypto;

CREATE TABLE households (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    tariff_plan TEXT NOT NULL,
    margin NUMERIC NOT NULL
);

CREATE TABLE appliances (
    id INTEGER PRIMARY KEY,
    household_id INTEGER NOT NULL REFERENCES households (id),
    name TEXT NOT NULL,
    power_kw NUMERIC NOT NULL,
    duration_minutes INTEGER NOT NULL,
    interruptible BOOLEAN NOT NULL
);

CREATE TABLE users (
    username TEXT PRIMARY KEY,
    password_hash TEXT NOT NULL,
    household_id INTEGER NOT NULL REFERENCES households (id),
    role TEXT NOT NULL CHECK (role IN ('owner', 'member'))
);

INSERT INTO households VALUES
    (1, 'Sodų g. 5 namas', 'two_zones', 0.01),
    (2, 'Liepų g. 12 butas', 'one_zone', 0.015);

INSERT INTO appliances VALUES
    (1, 1, 'Indaplovė', 2, 30, FALSE),
    (2, 1, 'Skalbyklė', 2.2, 100, FALSE),
    (3, 1, 'Elektromobilis', 7.4, 360, TRUE),
    (4, 1, 'Boileris', 3, 45, TRUE),
    (5, 2, 'Indaplovė', 1.8, 45, FALSE),
    (6, 2, 'Boileris', 2, 60, TRUE);

INSERT INTO users VALUES
    ('jonas', crypt('jonas123', gen_salt('bf')), 1, 'owner'),
    ('ona', crypt('ona123', gen_salt('bf')), 1, 'member'),
    ('petras', crypt('petras123', gen_salt('bf')), 2, 'owner');
