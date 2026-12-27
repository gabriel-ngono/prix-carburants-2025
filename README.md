# Le prix des carburants en France en 2025

Où et quand le plein coûtait-il le moins cher en 2025 ? Pour le savoir, j'ai analysé 5,3 millions de prix affichés par les stations-service françaises, avec Python et SQL, puis j'ai mis les résultats dans un rapport Power BI.

![Rapport Power BI](captures/power_bi.jpg)

## Ce qu'on apprend

- Le gazole a coûté 1,641 € le litre en moyenne, et le SP95-E10 1,703 €.
- Pour le gazole, janvier a été le mois le plus cher (1,722 €) et mai le moins cher (1,564 €).
- La Bretagne est la région où le gazole est le moins cher (1,60 €). La Corse est la plus chère (1,75 €).
- Sur l'autoroute, un plein de 50 litres de gazole coûte 8,42 € de plus, soit 10,3 %.
- Entre les 10 % de stations les plus chères et les 10 % les moins chères, l'écart est de 7,73 € pour un plein de 50 litres.

## Le piège dans les données

Le fichier officiel note chaque changement de prix. Si on fait une simple moyenne, une station qui change ses prix tous les jours compte beaucoup plus que sa voisine. C'est surtout le cas sur l'autoroute, où les prix sont aussi les plus élevés.

J'ai donc donné à chaque prix un poids selon le temps où il est resté affiché, avec un maximum de 15 jours. Sans cette correction, le prix moyen est surestimé d'environ 1 centime par litre.

## Le tri

Au départ, il y avait 5 302 458 prix relevés dans 14 420 stations. J'ai retiré 4 658 relevés vides, un doublon et 8 622 prix aberrants. Il en reste 5 289 177.

Pour repérer les prix aberrants, chaque carburant a sa propre limite. L'E85 vaut environ 0,76 € et le gazole 1,65 € : avec une limite commune, tout l'E85 aurait disparu.

Les résultats ont été calculés avec pandas, puis recalculés en SQL pour vérifier qu'ils sont identiques. Le rapport Power BI repose sur un modèle en étoile et 6 mesures DAX. Il existe aussi une page web avec la carte des stations :

![Page web avec la carte des stations](captures/tableau_de_bord.png)

## Ce qu'il faut garder en tête

Le maximum de 15 jours est mon choix : un prix resté affiché plus longtemps ne compte que pour 15 jours. Seules 20 stations d'autoroute vendent du SP95 : c'est trop peu pour comparer, donc ce carburant n'apparaît pas dans la comparaison avec l'autoroute. Enfin, le fichier officiel ne dit pas à quelle enseigne appartient chaque station.

Les données viennent de [prix-carburants.gouv.fr](https://www.prix-carburants.gouv.fr/rubrique/opendata/) (fichier annuel 2025, Licence Ouverte). Elles sont trop lourdes pour être copiées ici, mais tout le monde peut les télécharger.

Gabriel Ngono, élève ingénieur à l'ESEO. Vous pouvez m'écrire sur [LinkedIn](https://www.linkedin.com/in/gabriel-ngono).
