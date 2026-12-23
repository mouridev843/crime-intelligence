-- À quelle heure chaque catégorie est-elle la plus fréquente ?
-- DISTINCT ON garde la première ligne de chaque catégorie, selon l'ordre du ORDER BY.
SELECT DISTINCT ON (c.label)
    c.label,
    extract(hour FROM i.occurred_at AT TIME ZONE 'Africa/Dakar')::int AS peak_hour,
    count(*) AS incidents
FROM incident AS i
JOIN incident_category AS c ON c.id = i.category_id
GROUP BY c.label, 2
ORDER BY c.label, incidents DESC, peak_hour;
