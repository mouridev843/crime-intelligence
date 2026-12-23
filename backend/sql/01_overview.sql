-- Combien d'incidents, sur quelle période, et quelle part sans position ?
-- count(colonne) ignore les NULL, contrairement à count(*).
SELECT
    count(*) AS incidents,
    min(occurred_at)::date AS first_day,
    max(occurred_at)::date AS last_day,
    round(100.0 * (count(*) - count(location)) / nullif(count(*), 0), 1) AS unlocated_pct
FROM incident;
