# -*- coding: utf-8 -*-
"""Fonctions partagées : chargement, référentiel géographique, nettoyage."""
import pathlib
import pandas as pd

RACINE = pathlib.Path(__file__).resolve().parents[1]
DONNEES = RACINE / "donnees"
SORTIE = RACINE / "sortie"
SORTIE.mkdir(exist_ok=True)

DUREE_MAX_JOURS = 15  # au-delà, un prix non mis à jour n'est plus considéré comme fiable

REGIONS = {
    "Auvergne-Rhône-Alpes": "01 03 07 15 26 38 42 43 63 69 73 74",
    "Bourgogne-Franche-Comté": "21 25 39 58 70 71 89 90",
    "Bretagne": "22 29 35 56",
    "Centre-Val de Loire": "18 28 36 37 41 45",
    "Corse": "2A 2B",
    "Grand Est": "08 10 51 52 54 55 57 67 68 88",
    "Hauts-de-France": "02 59 60 62 80",
    "Île-de-France": "75 77 78 91 92 93 94 95",
    "Normandie": "14 27 50 61 76",
    "Nouvelle-Aquitaine": "16 17 19 23 24 33 40 47 64 79 86 87",
    "Occitanie": "09 11 12 30 31 32 34 46 48 65 66 81 82",
    "Pays de la Loire": "44 49 53 72 85",
    "Provence-Alpes-Côte d'Azur": "04 05 06 13 83 84",
    "Outre-mer": "971 972 973 974 976",
}
DEP_REGION = {d: r for r, deps in REGIONS.items() for d in deps.split()}


def departement(cp: str) -> str:
    """Code postal -> code département (Corse : 2A si < 20200, sinon 2B ; outre-mer : 3 chiffres)."""
    if cp.startswith("97"):
        return cp[:3]
    if cp.startswith("20"):
        return "2A" if int(cp) < 20200 else "2B"
    return cp[:2]


def charger_stations() -> pd.DataFrame:
    s = pd.read_csv(DONNEES / "stations.csv", dtype={"station_id": str, "cp": str})
    s["departement"] = s["cp"].map(departement)
    s["region"] = s["departement"].map(DEP_REGION)
    s["type_route"] = s["type_route"].map({"A": "Autoroute", "R": "Route"})
    s["latitude"] = s["latitude"] / 100000   # le fichier donne les coordonnées x 100 000
    s["longitude"] = s["longitude"] / 100000
    return s


def charger_prix_bruts() -> pd.DataFrame:
    p = pd.read_csv(DONNEES / "prix.csv.gz", dtype={"station_id": str})
    p["date_maj"] = pd.to_datetime(p["date_maj"], errors="coerce")
    return p


def nettoyer(p: pd.DataFrame, s: pd.DataFrame):
    """Retourne (prix propres, journal des règles appliquées)."""
    journal = []
    def etape(nom, masque_a_retirer):
        nonlocal p
        n = int(masque_a_retirer.sum())
        journal.append((nom, n))
        p = p[~masque_a_retirer]

    etape("Relevé vide (station sans prix)", p["prix"].isna() | p["carburant"].isna() | p["date_maj"].isna())
    etape("Doublon exact station + carburant + date", p.duplicated(["station_id", "carburant", "date_maj"]))
    valides = set(s.loc[s["region"].notna() & s["type_route"].notna(), "station_id"])
    etape("Station hors référentiel (code postal 99999 ou type inconnu)", ~p["station_id"].isin(valides))
    # Valeurs aberrantes : règle de Tukey élargie (3 x écart interquartile), calculée par carburant
    q = p.groupby("carburant")["prix"].quantile([0.25, 0.75]).unstack()
    iqr = q[0.75] - q[0.25]
    bas, haut = p["carburant"].map(q[0.25] - 3 * iqr), p["carburant"].map(q[0.75] + 3 * iqr)
    etape("Prix aberrant (hors 3 x écart interquartile du carburant)", (p["prix"] < bas) | (p["prix"] > haut))

    # Durée de validité de chaque prix = temps jusqu'à la mise à jour suivante, plafonnée
    p = p.sort_values(["station_id", "carburant", "date_maj"]).copy()
    suivant = p.groupby(["station_id", "carburant"])["date_maj"].shift(-1)
    fin_annee = pd.Timestamp("2026-01-01")
    duree = (suivant.fillna(fin_annee) - p["date_maj"]).dt.total_seconds() / 86400
    p["duree_jours"] = duree.clip(upper=DUREE_MAX_JOURS)
    p["mois"] = p["date_maj"].dt.to_period("M").astype(str)
    return p.reset_index(drop=True), journal
