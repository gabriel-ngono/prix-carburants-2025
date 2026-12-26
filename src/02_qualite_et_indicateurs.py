# -*- coding: utf-8 -*-
"""Étape 2 – Qualité des données + indicateurs avec pandas. Écrit les résultats dans sortie/."""
import json
import numpy as np
import pandas as pd
from commun import charger_stations, charger_prix_bruts, nettoyer, SORTIE, DONNEES

IDF = ["75", "77", "78", "91", "92", "93", "94", "95"]


def moyenne_ponderee(df, cles):
    """Prix moyen pondéré par la durée pendant laquelle chaque prix a été affiché."""
    g = df.assign(pxd=df["prix"] * df["duree_jours"]).groupby(cles)
    out = (g["pxd"].sum() / g["duree_jours"].sum()).rename("prix_moyen").reset_index()
    out["nb_releves"] = g.size().values
    out["duree_jours"] = g["duree_jours"].sum().values
    return out


def main():
    s = charger_stations()
    brut = charger_prix_bruts()
    p, journal = nettoyer(brut, s)
    p = p.merge(s[["station_id", "departement", "region", "type_route", "automate_24_24"]], on="station_id")

    # ---------- Rapport qualité ----------
    qualite = {
        "stations": int(len(s)),
        "releves_bruts": int(len(brut)),
        "releves_propres": int(len(p)),
        "regles": [{"regle": r, "lignes_retirees": n} for r, n in journal],
        "stations_sans_coordonnees": int(s["latitude"].isna().sum()),
        "stations_hors_referentiel": s.loc[s["region"].isna() | s["type_route"].isna(), ["station_id", "cp", "ville"]].to_dict("records"),
        "prix_par_carburant": p.groupby("carburant")["prix"].describe().round(3).reset_index().to_dict("records"),
    }

    # ---------- Indicateurs ----------
    # 1. Évolution mensuelle nationale (pondérée vs moyenne simple des relevés)
    mensuel = moyenne_ponderee(p, ["mois", "carburant"])
    mensuel["prix_moyen_simple"] = p.groupby(["mois", "carburant"])["prix"].mean().values
    # 2. Prix annuel par région
    region = moyenne_ponderee(p, ["region", "carburant"])
    # 3. Surcoût autoroute par carburant
    route = moyenne_ponderee(p, ["carburant", "type_route"]).pivot(index="carburant", columns="type_route", values="prix_moyen")
    route["surcout_eur_litre"] = route["Autoroute"] - route["Route"]
    route["surcout_pct"] = 100 * route["surcout_eur_litre"] / route["Route"]
    route["surcout_plein_50L_eur"] = 50 * route["surcout_eur_litre"]
    route = route.reset_index()
    # 4. Départements : Gazole, classement
    dep = moyenne_ponderee(p[p["carburant"] == "Gazole"], ["departement", "region"]).sort_values("prix_moyen")
    # 5. Île-de-France par département (Gazole et E10)
    idf = moyenne_ponderee(p[p["departement"].isin(IDF) & p["carburant"].isin(["Gazole", "E10"])], ["departement", "carburant"])
    # 6. Fréquence de changement de prix par station (relevés par mois) selon le type de station
    freq = (p.groupby(["station_id", "type_route", "automate_24_24"]).size() / 12).rename("maj_par_mois").reset_index()
    freq = freq.groupby(["type_route", "automate_24_24"])["maj_par_mois"].agg(["mean", "median", "count"]).round(2).reset_index()
    # 7. Dispersion : écart entre les 10 % de stations les moins chères et les 10 % les plus chères (Gazole, 2025)
    st_gaz = moyenne_ponderee(p[p["carburant"] == "Gazole"], ["station_id"])
    st_gaz = st_gaz[st_gaz["nb_releves"] >= 20]
    d10, d90 = np.percentile(st_gaz["prix_moyen"], [10, 90])

    kpi = {
        "gazole_moyen_2025": round(float(moyenne_ponderee(p[p.carburant == "Gazole"], ["carburant"])["prix_moyen"].iloc[0]), 3),
        "e10_moyen_2025": round(float(moyenne_ponderee(p[p.carburant == "E10"], ["carburant"])["prix_moyen"].iloc[0]), 3),
        "gazole_mois_min": mensuel[mensuel.carburant == "Gazole"].nsmallest(1, "prix_moyen")[["mois", "prix_moyen"]].round(3).to_dict("records")[0],
        "gazole_mois_max": mensuel[mensuel.carburant == "Gazole"].nlargest(1, "prix_moyen")[["mois", "prix_moyen"]].round(3).to_dict("records")[0],
        "gazole_decile_10": round(float(d10), 3), "gazole_decile_90": round(float(d90), 3),
        "gazole_ecart_d90_d10_plein_50L": round(50 * float(d90 - d10), 2),
        "departement_gazole_moins_cher": dep.head(1)[["departement", "prix_moyen"]].round(3).to_dict("records")[0],
        "departement_gazole_plus_cher_metropole": dep[~dep.departement.str.startswith("97")].tail(1)[["departement", "prix_moyen"]].round(3).to_dict("records")[0],
    }

    # ---------- Écriture ----------
    (SORTIE / "qualite.json").write_text(json.dumps(qualite, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    (SORTIE / "kpi.json").write_text(json.dumps(kpi, ensure_ascii=False, indent=1), encoding="utf-8")
    for nom, df in {"mensuel": mensuel, "region": region, "autoroute": route, "departements_gazole": dep,
                    "idf": idf, "frequence_maj": freq}.items():
        df.round(4).to_csv(SORTIE / f"ind_{nom}.csv", index=False, encoding="utf-8")

    # Table propre pour SQL et Power BI : prix moyen pondéré par station, carburant et mois
    fait = moyenne_ponderee(p, ["station_id", "carburant", "mois"])
    fait.round(4).to_csv(DONNEES / "fait_prix_mensuel.csv", index=False, encoding="utf-8")
    s.to_csv(DONNEES / "dim_station.csv", index=False, encoding="utf-8")
    p[["station_id", "carburant", "date_maj", "prix", "duree_jours", "mois"]].to_csv(
        DONNEES / "prix_propres.csv.gz", index=False, encoding="utf-8")

    print(json.dumps({"releves": [qualite["releves_bruts"], qualite["releves_propres"]], "regles": qualite["regles"]}, ensure_ascii=False, indent=1))
    print(json.dumps(kpi, ensure_ascii=False, indent=1))
    print(route.round(3).to_string())
    print(freq.to_string())


if __name__ == "__main__":
    main()
