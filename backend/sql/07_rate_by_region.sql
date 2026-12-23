-- Combien d'incidents par an pour 100 000 habitants ?
-- Limites : population de 2022 appliquée à chaque année ; incidents sans position exclus.
SELECT
    r.name,
    extract(year FROM i.occurred_at AT TIME ZONE 'Africa/Dakar')::int AS year,
    count(*) AS incidents,
    p.population,
    round(100000.0 * count(*) / p.population, 1) AS per_100k
FROM incident AS i
JOIN department AS d ON d.id = i.department_id
JOIN region AS r ON r.id = d.region_id
JOIN region_population AS p ON p.region_id = r.id AND p.year = 2022
GROUP BY r.id, r.name, 2, p.population
ORDER BY r.name, 2;
