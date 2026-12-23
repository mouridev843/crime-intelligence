# Contexte du projet

## Vision

Crime Intelligence est une plateforme d'analyse statistique et géospatiale d'incidents criminels. Contexte géographique initial : le Sénégal, notamment Dakar.

C'est un projet personnel qui met en pratique : Python, SQL/PostgreSQL, analyse de données, statistiques, Machine Learning et architecture backend.

## Fonctionnalités visées

- **Tableau de bord** : totaux, catégories, évolution mensuelle, régions et départements, comparaison de périodes.
- **Données** : import CSV, validation, nettoyage, valeurs manquantes, doublons, historique des imports.
- **Carte** : agrégats géographiques, heatmap, filtres par période et catégorie, comparaison de zones.
- **Machine Learning** : DBSCAN, HDBSCAN, KDE.
- **Analyse temporelle** : heures, jours, mois, tendances.
- **Rapports PDF** : statistiques, graphiques, cartes, observations et limites.

L'interface doit être sobre, professionnelle, utilisable sur ordinateur et mobile, avec une place importante donnée à la carte.

## Règles de responsabilité

- Données synthétiques uniquement au départ, signalées comme telles dans l'interface.
- Aucune donnée personnelle, aucun profilage, aucune prédiction individuelle.
- Résultats présentés uniquement sous forme agrégée.
- Ne jamais présenter une zone comme dangereuse sur la seule base d'un algorithme.

## Limites méthodologiques à rappeler

- Les données synthétiques ne disent rien de la criminalité réelle : les algorithmes retrouvent les structures créées par le générateur.
- Un nombre brut d'incidents reflète en partie la population ; il doit être complété par un taux pour 100 000 habitants.
- Un incident enregistré n'est pas un incident survenu : le sous-signalement et la présence policière biaisent les données.

## Méthode de travail

1. L'assistant écrit le code et les tests, phase par phase.
2. Il explique brièvement ce qu'il fait et pourquoi.
3. `DEVELOPMENT_STATUS.md` est mis à jour.

Pas de génération du projet en une fois, pas d'abstraction prématurée.
