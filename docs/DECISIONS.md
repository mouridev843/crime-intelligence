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
| 017 | 2026-12-23 | `import_error` devient `import_issue`, avec une gravité | Un doublon probable est une alerte, pas une erreur | Acceptée |
| 018 | 2026-12-23 | Les messages d'anomalie ne citent jamais la valeur fautive | Une colonne mal remplie peut contenir une donnée personnelle | Acceptée |
| 019 | 2026-12-23 | Une date sans heure est rejetée | Minuit par défaut fausserait l'analyse horaire | Acceptée |
| 020 | 2026-12-23 | Le chargement synthétique passe par le même import que les autres fichiers | Un seul chemin à tester et à maintenir | Acceptée |
| 021 | 2026-12-23 | Comparer à la même période un an plus tôt, en moyenne quotidienne | Neutralise la saison et les années bissextiles | Acceptée |
| 022 | 2026-12-23 | Masquer les effectifs de 1 à 4 et leurs taux | Éviter de décrire des cas presque individuels | Acceptée |
| 023 | 2026-12-23 | Filtres dans l'URL et appels à l'API depuis le serveur Next.js | Vues partageables, API non exposée au navigateur | Acceptée |
| 024 | 2026-12-23 | Types TypeScript générés depuis OpenAPI | Le frontend et l'API ne peuvent pas diverger en silence | Acceptée |
| 025 | 2026-12-23 | Évolutions affichées sans rouge ni vert | Une hausse des enregistrements n'est pas forcément une hausse des faits | Acceptée |
| 026 | 2026-12-23 | Hexagones agrégés à la place d'une heatmap lissée | Chaque maille porte un nombre vérifiable ; une heatmap change avec le rayon choisi et demanderait d'envoyer les positions | Acceptée |
| 027 | 2026-12-23 | Mailles limitées à 250, 500 ou 1 000 m, celles de 1 à 4 incidents non renvoyées | Une maille trop fine reviendrait à montrer des positions | Acceptée |
| 028 | 2026-12-23 | Fond de carte OpenStreetMap, sans clé | Gratuit ; convient à un usage personnel, pas à un fort trafic | Acceptée |
| 029 | 2026-12-23 | Seuils de DBSCAN et KDE fixés par un test de Poisson, en plus du double de la moyenne | Un seuil fixe trouvait jusqu'à 18 regroupements dans du bruit pur | Acceptée |
| 030 | 2026-12-23 | Regroupements renvoyés sous forme d'ellipses | Le contour exact d'un regroupement passerait par des positions réelles | Acceptée |
| 031 | 2026-12-23 | Pas de table `analysis_run` | Le calcul prend moins d'une seconde et l'URL suffit à le reproduire | Acceptée |
| 032 | 2026-12-23 | Positions approximatives exclues des regroupements | Des incidents placés au même point par défaut formeraient un faux regroupement | Acceptée |
| 033 | 2026-12-23 | Écarts temporels affichés avec une marge d'erreur, corrigée du nombre de créneaux et des vagues d'incidents | Sans correction, une heure sur 24 paraît presque toujours inhabituelle | Acceptée |
| 034 | 2026-12-23 | Tendance mesurée face à la même période un an plus tôt, pas par une droite sur les mois | Une droite confondrait la saison et l'évolution | Acceptée |
| 035 | 2026-12-23 | Carte démontée quand sa page est masquée | Next.js garde les pages en mémoire et Leaflet plantait au retour | Acceptée |

## Points d'attention

- **003** : `brew link postgresql@18` est à éviter, la commande `psql` reste celle de la version 17.

## Ajouter une décision

Ajouter une ligne avec le numéro suivant. Ne pas réécrire une ancienne décision : la passer en « Remplacée » et indiquer le numéro de la nouvelle.
