-- Quelle est la part de chaque catégorie ?
-- sum(count(*)) OVER () calcule le total général sans perdre le détail par ligne.
SELECT
    c.label,
    count(*) AS incidents,
    round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS share_pct
FROM incident AS i
JOIN incident_category AS c ON c.id = i.category_id
GROUP BY c.id, c.label
ORDER BY incidents DESC;
