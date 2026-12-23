-- Quels jours de la semaine comptent le plus d'incidents, en moyenne ?
-- generate_series liste tous les jours : ceux sans incident comptent bien pour 0.
WITH bounds AS (
    SELECT
        min(occurred_at AT TIME ZONE 'Africa/Dakar')::date AS first_day,
        max(occurred_at AT TIME ZONE 'Africa/Dakar')::date AS last_day
    FROM incident
),
daily AS (
    SELECT day::date AS day, count(i.id) AS incidents
    FROM bounds
    CROSS JOIN generate_series(first_day, last_day, interval '1 day') AS day
    LEFT JOIN incident AS i ON (i.occurred_at AT TIME ZONE 'Africa/Dakar')::date = day::date
    GROUP BY 1
)
SELECT
    extract(isodow FROM day)::int AS iso_weekday, -- 1 = lundi, 7 = dimanche
    round(avg(incidents), 1) AS per_day
FROM daily
GROUP BY 1
ORDER BY 1;
