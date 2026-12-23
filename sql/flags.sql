-- Labels each posting: mass_posted, copy, repost or unique.
-- Rules are checked in that order.
CREATE TABLE flags AS
WITH spread AS (
    -- How many towns the same advertised title reached in one month.
    SELECT month, title, COUNT(DISTINCT COALESCE(city, '')) AS cities
    FROM postings
    WHERE generic_title = 0
    GROUP BY month, title
),
steps AS (
    SELECT
        p.id,
        COALESCE(s.cities, 1) AS cities,
        -- One job advertised in several towns: keep one, local towns first.
        FIRST_VALUE(COALESCE(p.city, '')) OVER (
            PARTITION BY p.month, p.title, p.pay_text, p.generic_title
            ORDER BY p.area = 'Quebec City / Lévis' DESC,
                     p.area = 'Nearby' DESC, p.city IS NULL, p.city, p.id
        ) AS main_city,
        COALESCE(p.city, '') AS city,
        p.generic_title,
        -- Days since the same job was last listed in the same town.
        JULIANDAY(p.posted) - JULIANDAY(LAG(p.posted) OVER (
            PARTITION BY p.title, p.noc, p.city, p.postal_code, p.pay_text
            ORDER BY p.posted, p.id
        )) AS days_since_last
    FROM postings p
    LEFT JOIN spread s ON s.month = p.month AND s.title = p.title
                      AND p.generic_title = 0
)
SELECT
    id,
    CASE
        WHEN cities >= 20 THEN 'mass_posted'
        WHEN generic_title = 0 AND city <> main_city THEN 'copy'
        WHEN days_since_last <= 60 THEN 'repost'
        ELSE 'unique'
    END AS status
FROM steps;
CREATE UNIQUE INDEX flags_id ON flags(id);

-- What the analysis and the dashboard read from.
CREATE VIEW jobs AS
SELECT p.*, r.family, r.role, (p.pay_low + p.pay_high) / 2 AS pay_mid
FROM postings p
JOIN flags f USING (id)
JOIN roles r USING (noc)
WHERE f.status = 'unique';
