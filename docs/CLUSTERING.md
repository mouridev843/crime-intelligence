# Regroupements spatiaux

Trois méthodes cherchent les endroits où les incidents enregistrés sont anormalement denses. Le code est dans `backend/src/crime_intel/ml/`, l'affichage sur la carte dans la couche « Regroupements ».

## Méthodes et paramètres

| Méthode | Principe | Paramètres |
|---|---|---|
| DBSCAN | Relie les incidents qui ont assez de voisins dans un rayon fixe | Rayon de 500 m ; nombre de voisins calculé |
| HDBSCAN | Compare les densités entre elles, sans rayon fixe | Taille minimale de 5 % des incidents (au moins 25) ; densité d'au moins 2 fois la moyenne |
| KDE | Lisse les incidents en une surface, puis garde les zones denses | Lissage de 300 m ; seuil de densité calculé |

Le seuil de DBSCAN et de KDE s'adapte aux filtres. Il est à la fois :

- au moins double de la densité moyenne de la zone étudiée ;
- improbable (1 % sur l'ensemble des points testés, loi de Poisson) si les incidents étaient répartis au hasard.

Un regroupement compte toujours au moins 10 incidents. Seules les positions exactes sont utilisées.

## Comparaison à la vérité connue

Depuis `backend/`, `.venv/bin/python -m crime_intel.ml` produit ce tableau. Moyennes de trois jeux synthétiques neufs (graines 1, 2 et 3) ; les paramètres ont été choisis sur d'autres graines (42, 7 et 99).

| Échantillon | Méthode | Retrouvés sur 5 | Précision | Rappel | Rand ajusté |
|---|---|---|---|---|---|
| 2 ans (≈ 11 700 incidents) | DBSCAN | 5 | 0,95 | 0,99 | 0,89 |
| | HDBSCAN | 5 | 0,91 | 1,00 | 0,83 |
| | KDE | 5 | 0,96 | 0,97 | 0,89 |
| 1 an (≈ 5 800) | DBSCAN | 5 | 0,95 | 0,98 | 0,89 |
| | HDBSCAN | 5 | 0,91 | 1,00 | 0,83 |
| | KDE | 5 | 0,97 | 0,96 | 0,88 |
| 1 an, vandalisme (≈ 570) | DBSCAN | 4,3 | 0,98 | 0,87 | 0,77 |
| | HDBSCAN | 5 | 0,88 | 1,00 | 0,77 |
| | KDE | 5 | 0,98 | 0,86 | 0,77 |
| 1 mois (≈ 460) | DBSCAN | 4 | 0,97 | 0,83 | 0,74 |
| | HDBSCAN | 5 | 0,89 | 1,00 | 0,79 |
| | KDE | 4,7 | 0,97 | 0,86 | 0,75 |

- **Retrouvé** : un regroupement trouvé partage au moins la moitié de ses incidents avec le vrai (indice de Jaccard).
- **Précision** : part des incidents regroupés qui appartiennent vraiment à un regroupement.
- **Rappel** : part des incidents vraiment groupés que la méthode a retenus.
- **Rand ajusté** : accord global, 1 si parfait, 0 si dû au hasard. Le 1 est hors d'atteinte ici : du bruit tombe aussi dans les vrais regroupements.

Appliquées au bruit seul des mêmes jeux, les trois méthodes ne trouvent rien.

**À retenir** : DBSCAN et KDE se valent sur un gros volume. HDBSCAN manque moins de regroupements quand les données sont rares, mais y inclut davantage d'incidents isolés. DBSCAN est la méthode par défaut.

## Limites

- Ces résultats valent pour des regroupements ronds, sur un bruit uniforme. De vraies données suivent les rues et la population : les scores n'y seraient pas transposables.
- La référence est une densité moyenne, sans tenir compte de la population. Sur de vraies données, les méthodes désigneraient surtout les quartiers peuplés.
- Un regroupement décrit des incidents enregistrés. Ce n'est ni une zone dangereuse, ni une prédiction.
- L'ellipse affichée résume le centre et l'étalement ; elle ne restitue pas une forme allongée ou courbe.
- Le garde-fou de HDBSCAN est une simple densité minimale, sans test statistique : dans du bruit pur, une fausse alerte reste possible.
- Le calcul est refait à chaque affichage (moins de 0,4 s pour 5 900 incidents). DBSCAN et HDBSCAN deviendraient lourds au-delà de quelques dizaines de milliers.
