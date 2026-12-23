-- Combien d'incidents par département de la région de Dakar ?
-- LEFT JOIN conserve les départements sans incident, affichés à 0.
SELECT
    d.name,
    count(i.id) AS incidents
FROM department AS d
JOIN region AS r ON r.id = d.region_id
LEFT JOIN incident AS i ON i.department_id = d.id
WHERE r.name = 'Dakar'
GROUP BY d.id, d.name
ORDER BY incidents DESC;
