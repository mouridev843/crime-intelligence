-- Où sont les concentrations, sur une grille d'hexagones de 500 m de côté ?
-- Les calculs se font en mètres (EPSG:32628). Les mailles de moins de 5 incidents sont masquées.
-- La grille est demandée point par point : seules les mailles utiles sont construites.
WITH points AS (
    SELECT ST_Transform(location, 32628) AS geom
    FROM incident
    WHERE location IS NOT NULL
)
SELECT
    count(*) AS incidents,
    round(ST_X(ST_Transform(ST_Centroid(hexagon.geom), 4326))::numeric, 4) AS longitude,
    round(ST_Y(ST_Transform(ST_Centroid(hexagon.geom), 4326))::numeric, 4) AS latitude
FROM points
CROSS JOIN LATERAL ST_HexagonGrid(500, points.geom) AS hexagon
WHERE ST_Intersects(hexagon.geom, points.geom)
GROUP BY hexagon.geom
HAVING count(*) >= 5
ORDER BY incidents DESC
LIMIT 10;
