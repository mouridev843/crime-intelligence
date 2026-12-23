# Import CSV

## Format attendu

Fichier UTF-8, séparé par des virgules ou des points-virgules, avec une ligne d'en-tête.

| Colonne | Obligatoire | Contenu |
|---|---|---|
| `external_ref` | oui | Référence unique chez le fournisseur |
| `category` | oui | Code (`theft`) ou libellé français (`Vol`), sans tenir compte des majuscules |
| `occurred_at` | oui | ISO 8601 ou `JJ/MM/AAAA HH:MM` ; sans fuseau, heure de Dakar |
| `longitude`, `latitude` | colonnes oui, valeurs non | Degrés, point ou virgule décimale ; les deux ou aucune |
| `location_precision` | non | `exact` (par défaut) ou `approximate` si une position est donnée |

Les autres colonnes sont signalées, jamais enregistrées. **Ne pas importer de données personnelles.**

## Traitement

| Cas | Résultat |
|---|---|
| Fichier illisible ou colonne manquante | Import en échec, gardé dans l'historique |
| Fichier au contenu déjà importé | Refusé |
| Ligne invalide | Rejetée, avec son numéro et toutes ses erreurs |
| Référence déjà vue, dans le fichier ou pour la même source | Rejetée |
| Position hors des départements du Sénégal | Rejetée (souvent des coordonnées inversées) |
| Même catégorie, même heure, à moins de 50 m | **Acceptée**, avec une alerte |
| Position absente | Acceptée, précision `unknown` |

Les lignes valides d'un fichier sont importées même si d'autres sont rejetées. Les messages ne citent jamais la valeur fautive, qui pourrait être une donnée personnelle.

## Limites

- Une date sans heure est rejetée : la compléter par minuit créerait un faux pic à 0 h.
- Un point en mer, même proche de la côte, est rejeté.
- Un fichier Excel doit être exporté en « CSV UTF-8 ».
