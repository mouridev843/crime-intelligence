-- Quelle évolution par catégorie entre 2024 et 2025 ?
-- FILTER compte deux périodes en une seule lecture de la table.
SELECT
    c.label,
    count(*) FILTER (WHERE i.occurred_at < '2025-01-01+00') AS incidents_2024,
    count(*) FILTER (WHERE i.occurred_at >= '2025-01-01+00') AS incidents_2025,
    round(
        100.0 * count(*) FILTER (WHERE i.occurred_at >= '2025-01-01+00')
        / nullif(count(*) FILTER (WHERE i.occurred_at < '2025-01-01+00'), 0) - 100,
        1
    ) AS change_pct
FROM incident AS i
JOIN incident_category AS c ON c.id = i.category_id
WHERE i.occurred_at >= '2024-01-01+00' AND i.occurred_at < '2026-01-01+00'
GROUP BY c.id, c.label
ORDER BY c.label;
