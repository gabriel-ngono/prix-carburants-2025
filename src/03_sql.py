# -*- coding: utf-8 -*-
"""Étape 3 – Charge les données propres dans SQLite, exécute sql/indicateurs.sql
   et vérifie que SQL et pandas donnent les mêmes résultats."""
import re, sqlite3
import pandas as pd
from commun import RACINE, DONNEES, SORTIE

BASE = DONNEES / "carburants.db"


def charger():
    BASE.unlink(missing_ok=True)
    con = sqlite3.connect(BASE)
    pd.read_csv(DONNEES / "dim_station.csv", dtype={"station_id": str, "cp": str, "departement": str}).to_sql("station", con, index=False)
    for morceau in pd.read_csv(DONNEES / "prix_propres.csv.gz", dtype={"station_id": str}, chunksize=500_000):
        morceau.to_sql("prix", con, index=False, if_exists="append")
    con.execute("CREATE INDEX ix_prix_station ON prix(station_id)")
    con.execute("CREATE UNIQUE INDEX ix_station ON station(station_id)")
    con.commit()
    return con


def requetes():
    texte = (RACINE / "sql" / "indicateurs.sql").read_text(encoding="utf-8")
    for bloc in re.split(r"^-- @", texte, flags=re.M)[1:]:
        entete, sql = bloc.split("\n", 1)
        yield entete.split()[1], sql.strip().rstrip(";")


def main():
    con = charger()
    resultats = {}
    for nom, sql in requetes():
        df = pd.read_sql_query(sql, con)
        df.to_csv(SORTIE / f"sql_{nom}.csv", index=False, encoding="utf-8")
        resultats[nom] = df
        print(f"\n== {nom} ({len(df)} lignes)\n{df.head(8).to_string(index=False)}")

    # Contrôle croisé SQL / pandas
    pd_m = pd.read_csv(SORTIE / "ind_mensuel.csv")
    sq_m = resultats["prix_mensuel"].merge(pd_m, on=["mois", "carburant"], suffixes=("_sql", "_pandas"))
    ecart_m = (sq_m["prix_moyen_sql"] - sq_m["prix_moyen_pandas"]).abs().max()
    pd_a = pd.read_csv(SORTIE / "ind_autoroute.csv")
    sq_a = resultats["surcout_autoroute"].merge(pd_a, on="carburant")
    ecart_a = (sq_a["surcout_eur_litre_x"] - sq_a["surcout_eur_litre_y"]).abs().max()
    print(f"\nContrôle SQL = pandas : écart max mensuel {ecart_m:.5f} €, autoroute {ecart_a:.5f} €")
    assert ecart_m < 1e-3 and ecart_a < 1e-3, "SQL et pandas divergent"
    print("OK : les deux méthodes donnent les mêmes résultats.")


if __name__ == "__main__":
    main()
