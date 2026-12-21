-- Step 2 – Storage: database schema for Datajobb-radarn (SQLite)

-- One row per job ad
CREATE TABLE IF NOT EXISTS ads (
    ad_id            TEXT PRIMARY KEY,   -- The ad's id from the API
    headline         TEXT,
    employer         TEXT,
    occupation       TEXT,
    municipality     TEXT,
    region           TEXT,
    published_at     TEXT,               -- ISO date-time from the API
    deadline         TEXT,
    url              TEXT,
    description      TEXT,
    experience_required INTEGER,         -- 1 = yes, 0 = no, NULL = not stated
    is_junior        INTEGER NOT NULL DEFAULT 0,  -- 1 = junior / entry-level job
    first_seen       TEXT NOT NULL,      -- The day we first fetched the ad
    last_seen        TEXT NOT NULL       -- The latest day the ad was still listed
);

-- One row per skill per ad (an ad can have many skills)
CREATE TABLE IF NOT EXISTS ad_skills (
    ad_id        TEXT NOT NULL REFERENCES ads(ad_id),
    skill        TEXT NOT NULL,
    requirement  TEXT NOT NULL CHECK (requirement IN ('must', 'nice')),
    PRIMARY KEY (ad_id, skill, requirement)
);

-- Step 3: skills found in the ad text (rebuilt by extract_skills.py)
CREATE TABLE IF NOT EXISTS skill_mentions (
    ad_id     TEXT NOT NULL REFERENCES ads(ad_id),
    skill     TEXT NOT NULL,
    category  TEXT NOT NULL,
    PRIMARY KEY (ad_id, skill)
);

CREATE INDEX IF NOT EXISTS idx_ads_published ON ads (published_at);
CREATE INDEX IF NOT EXISTS idx_skills_skill  ON ad_skills (skill);
