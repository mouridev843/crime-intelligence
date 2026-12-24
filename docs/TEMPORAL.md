# Analyse temporelle

La page « Rythmes » compare chaque heure, jour de la semaine et mois à la moyenne de la période, et la période à la même un an plus tôt. Le calcul est dans `backend/src/crime_intel/analytics/temporal.py`.

## Distinguer un écart du hasard

Chaque écart a une marge d'erreur (intervalle de Clopper-Pearson). Il est dit « distinct » si sa marge ne contient pas zéro. La marge tient compte de :

- **la durée observée** : février est comparé par jour, pas en total ;
- **le nombre de créneaux comparés** : l'erreur de 5 % est partagée entre les 24 heures, les 7 jours ou les 12 mois (correction de Bonferroni) ;
- **les vagues d'incidents** : si les effectifs varient plus d'un jour à l'autre que le hasard ne le prévoit, la marge s'élargit d'autant (surdispersion).

## Contrôle

Depuis `backend/`, `.venv/bin/python -m crime_intel.analytics` refait ces mesures (100 tirages).

**Face aux rythmes connus du générateur**, sur un an (≈ 6 000 incidents) :

| Profil | Toujours détectés | Souvent manqués | Annoncés dans le mauvais sens |
|---|---|---|---|
| Heures | Écarts de plus de 32 % (sauf hasard rare) | Écarts de moins de 17 % | 0 sur 2 400 |
| Jours | Samedi (+22 %) | Jeudi (-6 %), dimanche (+3 %) | 0 sur 700 |
| Mois | Aucun | Tous sauf décembre (+14 %, détecté 69 fois sur 100) | 0 sur 1 200 |

Le vrai écart se trouve dans la marge plus de 99 fois sur 100.

**Sans aucun rythme**, au moins un écart est annoncé à tort dans 0 à 8 % des tirages selon le volume et le profil, pour 5 % visés. Une fausse évolution annuelle apparaît dans 7 % des tirages.

## Limites

- Un écart « compatible avec le hasard » n'est pas une absence d'écart : les données ne permettent pas de trancher.
- Avec une ou deux années, un écart mensuel ne prouve pas une saison.
- La comparaison annuelle suppose les jours indépendants. Un événement long ou un changement de méthode d'enregistrement peut produire un écart « distinct » sans évolution réelle.
- L'heure enregistrée peut être celle de la déclaration plutôt que celle des faits.
- Ces profils décrivent des enregistrements passés, ils ne prédisent rien.
- Les données de test sont synthétiques, avec des rythmes réguliers. De vraies données seraient plus irrégulières.
