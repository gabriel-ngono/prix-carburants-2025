# Prix des carburants en France en 2025

Analyse de **5,3 millions de prix** publiés par les stations-service françaises : collecte, nettoyage, indicateurs en Python et en SQL, tableau de bord web et rapport Power BI.

![Rapport Power BI](captures/power_bi.jpg)

## Ce que disent les données

| Question | Réponse (2025) |
|---|---|
| Prix moyen du gazole / du SP95-E10 | 1,641 €/L / 1,703 €/L |
| Mois le plus cher / le moins cher pour le gazole | janvier (1,722 €) / mai (1,564 €) |
| Région la moins chère / la plus chère pour le gazole | Bretagne (1,60 €) / Corse (1,75 €) |
| Surcoût d'un plein de 50 L de gazole sur autoroute | 8,42 € (+10,3 %) |
| Écart entre les 10 % de stations les plus chères et les 10 % les moins chères | 7,73 € par plein de 50 L |

## Le point de méthode qui change le résultat

Le fichier officiel contient des **changements** de prix, pas un prix par jour. Une moyenne simple donne trop de poids aux stations qui changent souvent leurs prix, surtout celles d'autoroute, qui sont aussi les plus chères.

Chaque prix est donc **pondéré par la durée pendant laquelle il est resté affiché** (15 jours au maximum). Une moyenne simple surestime le prix d'environ 1 centime par litre.

## Les étapes

| Étape | Script | Résultat |
|---|---|---|
| 1. Extraction | `src/01_extraction.py` | lecture en flux d'un XML de 386 Mo : 14 420 stations, 5 302 458 relevés |
| 2. Qualité et indicateurs | `src/02_qualite_et_indicateurs.py` | 4 règles de nettoyage, 5 289 177 relevés gardés, indicateurs pandas |
| 3. SQL | `src/03_sql.py`, `sql/indicateurs.sql` | 5 requêtes (jointure, CTE, fenêtrage) comparées automatiquement à pandas |
| 4. Tableau de bord web | `src/04_tableau_de_bord.py` | page Plotly avec carte des stations |
| 5 et 6. Power BI | `src/05_…`, `src/06_…`, `power_bi/` | modèle en étoile et 6 mesures DAX |

Règles de nettoyage :

| Règle | Relevés retirés |
|---|---|
| Relevé vide | 4 658 |
| Doublon exact (station, carburant, date) | 1 |
| Station hors référentiel | 0 |
| Prix aberrant : hors de 3 fois l'écart interquartile, **carburant par carburant** | 8 622 |

Le seuil est calculé par carburant parce que l'E85 vaut environ 0,76 € et le gazole 1,65 € : avec un seuil unique, tout l'E85 aurait été supprimé.

![Tableau de bord web](captures/tableau_de_bord.png)

## Refaire l'analyse

1. Télécharger le fichier annuel 2025 sur [prix-carburants.gouv.fr](https://www.prix-carburants.gouv.fr/rubrique/opendata/) et le placer ici : `data_brutes/PrixCarburants_annuel_2025.zip`.
2. Lancer les scripts :

```bash
pip install -r requirements.txt
cd src
python 01_extraction.py
python 02_qualite_et_indicateurs.py
python 03_sql.py
python 04_tableau_de_bord.py
python 05_modele_power_bi.py   # écrit le modèle Power BI avec le chemin de votre dossier
```

3. Ouvrir `power_bi/Carburants_2025.pbip` avec Power BI Desktop.

Les données et la base SQLite ne sont pas dans ce dépôt (plus de 400 Mo). Les résultats calculés sont dans `resultats/`.

## Limites

- Le plafond de 15 jours est un choix : un prix resté affiché plus longtemps n'est compté que 15 jours.
- Seules 20 stations d'autoroute vendent du SP95 : la comparaison route / autoroute n'est pas fiable pour ce carburant, elle est exclue du graphique.
- Le fichier officiel ne donne pas l'enseigne des stations.

## Source et auteur

Données : prix des carburants en France, flux annuel 2025, Licence Ouverte.

Gabriel Ngono, élève ingénieur à l'ESEO. [LinkedIn](https://www.linkedin.com/in/gabriel-ngono)
