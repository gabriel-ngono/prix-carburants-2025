-- Indicateurs du projet, écrits en SQL (SQLite).
-- Tables : station(station_id, cp, ville, type_route, departement, region, automate_24_24, ...)
--          prix(station_id, carburant, date_maj, prix, duree_jours, mois)
-- Le prix moyen est pondéré par la durée d'affichage : SUM(prix * durée) / SUM(durée).

-- @Q1 prix_mensuel : évolution mensuelle nationale par carburant
SELECT mois, carburant,
       ROUND(SUM(prix * duree_jours) / SUM(duree_jours), 4) AS prix_moyen,
       COUNT(*) AS nb_releves
FROM prix
GROUP BY mois, carburant
ORDER BY carburant, mois;

-- @Q2 prix_region : prix moyen 2025 par région et carburant
SELECT s.region, p.carburant,
       ROUND(SUM(p.prix * p.duree_jours) / SUM(p.duree_jours), 4) AS prix_moyen
FROM prix p JOIN station s ON s.station_id = p.station_id
GROUP BY s.region, p.carburant
ORDER BY p.carburant, prix_moyen;

-- @Q3 surcout_autoroute : écart autoroute / route par carburant (en € par litre et pour un plein de 50 L)
WITH moy AS (
  SELECT p.carburant, s.type_route,
         SUM(p.prix * p.duree_jours) / SUM(p.duree_jours) AS prix_moyen
  FROM prix p JOIN station s ON s.station_id = p.station_id
  GROUP BY p.carburant, s.type_route
)
SELECT a.carburant,
       ROUND(a.prix_moyen, 4) AS autoroute,
       ROUND(r.prix_moyen, 4) AS route,
       ROUND(a.prix_moyen - r.prix_moyen, 4) AS surcout_eur_litre,
       ROUND(50 * (a.prix_moyen - r.prix_moyen), 2) AS surcout_plein_50l
FROM moy a JOIN moy r ON r.carburant = a.carburant
WHERE a.type_route = 'Autoroute' AND r.type_route = 'Route'
ORDER BY surcout_eur_litre DESC;

-- @Q4 top_departements_gazole : les 5 départements où le gazole est le moins cher
SELECT s.departement, s.region,
       ROUND(SUM(p.prix * p.duree_jours) / SUM(p.duree_jours), 4) AS prix_moyen,
       COUNT(DISTINCT p.station_id) AS nb_stations
FROM prix p JOIN station s ON s.station_id = p.station_id
WHERE p.carburant = 'Gazole'
GROUP BY s.departement, s.region
ORDER BY prix_moyen
LIMIT 5;

-- @Q5 classement_idf : rang de chaque département d'Île-de-France (fonction de fenêtrage RANK)
SELECT departement, carburant, prix_moyen,
       RANK() OVER (PARTITION BY carburant ORDER BY prix_moyen) AS rang
FROM (
  SELECT s.departement, p.carburant,
         ROUND(SUM(p.prix * p.duree_jours) / SUM(p.duree_jours), 4) AS prix_moyen
  FROM prix p JOIN station s ON s.station_id = p.station_id
  WHERE s.region = 'Île-de-France' AND p.carburant IN ('Gazole', 'E10')
  GROUP BY s.departement, p.carburant
)
ORDER BY carburant, rang;
