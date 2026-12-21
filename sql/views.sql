-- Step 3 – Views that summarise the skill data.
-- A view is a saved query: it always shows fresh results from the tables.
-- They are dropped and recreated so that changes in this file take effect.

-- How many ads mention each skill, and what share of all ads is that?
DROP VIEW IF EXISTS v_skill_counts;
CREATE VIEW v_skill_counts AS
SELECT
    sm.skill,
    sm.category,
    COUNT(DISTINCT sm.ad_id) AS ads,
    ROUND(100.0 * COUNT(DISTINCT sm.ad_id) / (SELECT COUNT(*) FROM ads), 1) AS share_pct
FROM skill_mentions AS sm
GROUP BY sm.skill, sm.category
ORDER BY ads DESC;

-- The most requested skills per region
DROP VIEW IF EXISTS v_skill_by_region;
CREATE VIEW v_skill_by_region AS
SELECT
    COALESCE(a.region, 'Unknown') AS region,
    sm.skill,
    COUNT(DISTINCT sm.ad_id) AS ads
FROM skill_mentions AS sm
JOIN ads AS a ON a.ad_id = sm.ad_id
GROUP BY region, sm.skill
ORDER BY region, ads DESC;

-- How demand for each skill changes week by week (by publication date)
DROP VIEW IF EXISTS v_skill_by_week;
CREATE VIEW v_skill_by_week AS
SELECT
    STRFTIME('%Y-W%W', a.published_at) AS week,
    sm.skill,
    COUNT(DISTINCT sm.ad_id) AS ads
FROM skill_mentions AS sm
JOIN ads AS a ON a.ad_id = sm.ad_id
GROUP BY week, sm.skill
ORDER BY week, ads DESC;

-- Which skills appear together in the same ad? (e.g. Azure + Databricks)
DROP VIEW IF EXISTS v_skill_pairs;
CREATE VIEW v_skill_pairs AS
SELECT
    s1.skill AS skill_a,
    s2.skill AS skill_b,
    COUNT(*) AS ads
FROM skill_mentions AS s1
JOIN skill_mentions AS s2
  ON s1.ad_id = s2.ad_id
 AND s1.skill < s2.skill          -- each pair once, never a skill with itself
GROUP BY s1.skill, s2.skill
ORDER BY ads DESC;
