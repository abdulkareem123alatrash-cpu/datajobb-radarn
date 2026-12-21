-- Example questions to ask the database

-- 1. How many ads are there in total?
SELECT COUNT(*) AS ads FROM ads;

-- 2. Which municipalities have the most data jobs?
SELECT municipality, COUNT(*) AS ads
FROM ads
GROUP BY municipality
ORDER BY ads DESC
LIMIT 10;

-- 3. Which employers hire the most?
SELECT employer, COUNT(*) AS ads
FROM ads
GROUP BY employer
ORDER BY ads DESC
LIMIT 10;

-- 4. Which skills are required most often?
SELECT skill, COUNT(*) AS ads
FROM ad_skills
WHERE requirement = 'must'
GROUP BY skill
ORDER BY ads DESC
LIMIT 15;

-- 5. Ads whose deadline has not passed yet
SELECT headline, employer, municipality, deadline
FROM ads
WHERE deadline >= DATE('now')
ORDER BY deadline;
