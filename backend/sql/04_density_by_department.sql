-- Combien d'incidents par km² ? Un grand département en compte plus, à densité égale.
-- Le type geography donne une surface en m² réels, pas en degrés.
SELECT
    d.name,
    count(*) AS incidents,
    round((ST_Area(d.geom::geography) / 1e6)::numeric, 1) AS area_km2,
    round((count(*) / (ST_Area(d.geom::geography) / 1e6))::numeric, 1) AS incidents_per_km2
FROM incident AS i
JOIN department AS d ON d.id = i.department_id
GROUP BY d.id
ORDER BY incidents_per_km2 DESC;
