-- Comment évolue la moyenne quotidienne d'un mois à l'autre ?
-- On divise par le nombre de jours : février n'est pas un mois plus calme, il est plus court.
WITH monthly AS (
    SELECT
        date_trunc('month', occurred_at AT TIME ZONE 'Africa/Dakar') AS month,
        count(*) AS incidents
    FROM incident
    GROUP BY 1
),
daily AS (
    SELECT
        month,
        incidents,
        incidents / extract(day FROM month + interval '1 month' - interval '1 day') AS per_day
    FROM monthly
)
SELECT
    month::date,
    incidents,
    round(per_day, 1) AS per_day,
    round(100 * (per_day / lag(per_day) OVER (ORDER BY month) - 1), 1) AS change_pct
FROM daily
ORDER BY month;
