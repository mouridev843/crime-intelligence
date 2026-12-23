# Décisions techniques

Statuts : **Proposée** (en attente de validation), **Acceptée**, **Remplacée**.

| N° | Date | Décision | Raison | Statut |
|---|---|---|---|---|
| 001 | 2026-12-23 | Regrouper toute la documentation dans `docs/`, `DEVELOPMENT_STATUS.md` compris | Un seul endroit à consulter | Acceptée |
| 002 | 2026-12-23 | Monolithe modulaire | Des microservices n'apporteraient que de la complexité | Acceptée |
| 003 | 2026-12-23 | PostgreSQL 18 + PostGIS via Homebrew, à côté de la version 17 | La formule PostGIS de Homebrew cible PostgreSQL 18 et 19, pas 17. Docker est absent et plus lourd à apprendre maintenant | Acceptée |
| 004 | 2026-12-23 | SQLAlchemy synchrone avec psycopg 3 | Plus simple à apprendre et à déboguer à cette échelle | Acceptée |
| 005 | 2026-12-23 | HDBSCAN de scikit-learn | Évite une dépendance supplémentaire | Acceptée |
| 006 | 2026-12-23 | PDF avec Jinja2 et WeasyPrint | Réutilise HTML et CSS | Acceptée |
| 007 | 2026-12-23 | Données et SQL avant l'interface | Correspond aux objectifs d'apprentissage | Acceptée |
| 008 | 2026-12-23 | Le développeur écrit Python, SQL et ML ; l'assistant fait la configuration répétitive et aide davantage sur le frontend | Apprendre en construisant | Remplacée par 010 |
| 009 | 2026-12-23 | PostgreSQL 18 écoute sur le port 5433 | Laisse le 5432 à la version 17 | Acceptée |
| 010 | 2026-12-23 | L'assistant écrit le code et explique ce qu'il fait, sans exercices | Avancer plus vite, à la demande du développeur | Acceptée |
| 011 | 2026-12-23 | La vérité du générateur est écrite dans un fichier séparé des incidents | Les algorithmes ne doivent jamais y avoir accès | Acceptée |
| 012 | 2026-12-23 | Regroupements synthétiques numérotés, à des positions arbitraires | Ne pas associer un quartier réel à une criminalité inventée | Acceptée |
| 013 | 2026-12-23 | Limites administratives COD-AB d'OCHA plutôt que geoBoundaries | 46 départements à jour, contre 45 en 2019 | Acceptée |
| 014 | 2026-12-23 | Population et taux au niveau régional (`region_population`) | La source retenue ne descend pas au département | Acceptée |
| 015 | 2026-12-23 | `import_batch` et `import_error` créées en phase 3 seulement | Ne pas créer de tables vides | Acceptée |
| 016 | 2026-12-23 | Tests sur une base séparée, recréée à chaque session | Ne jamais modifier la base de travail | Acceptée |

## Points d'attention

- **003** : `brew link postgresql@18` est à éviter, la commande `psql` reste celle de la version 17.

## Ajouter une décision

Ajouter une ligne avec le numéro suivant. Ne pas réécrire une ancienne décision : la passer en « Remplacée » et indiquer le numéro de la nouvelle.
