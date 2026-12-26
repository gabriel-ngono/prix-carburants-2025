# -*- coding: utf-8 -*-
"""Étape 5 – Écrit le modèle sémantique Power BI (format TMDL du projet .pbip) :
   2 tables importées depuis les CSV (Power Query), 1 relation (schéma en étoile), des mesures DAX."""
import pathlib

RACINE = pathlib.Path(__file__).resolve().parents[1]
DONNEES = RACINE / "donnees"
DEF = RACINE / "power_bi" / "Carburants_2025.SemanticModel" / "definition"
(DEF / "tables").mkdir(parents=True, exist_ok=True)
T = "\t"


def colonne(nom, type_tmdl, resume="none", fmt=None, categorie=None):
    l = [f"{T}column {nom}", f"{T*2}dataType: {type_tmdl}"]
    if fmt:
        l.append(f"{T*2}formatString: {fmt}")
    if categorie:
        l.append(f"{T*2}dataCategory: {categorie}")
    l += [f"{T*2}summarizeBy: {resume}", f"{T*2}sourceColumn: {nom}", ""]
    return "\n".join(l)


def partition(table, m_lignes):
    corps = "\n".join(f"{T*4}{x}" for x in m_lignes)
    return f"{T}partition {table} = m\n{T*2}mode: import\n{T*2}source =\n{corps}\n"


def csv_m(fichier, nb_col, types):
    chemin = str(DONNEES / fichier).replace("\\", "\\\\").replace("\\\\", "\\")
    t = ", ".join('{"%s", %s}' % (c, ty) for c, ty in types)
    return [
        "let",
        f'    Source = Csv.Document(File.Contents("{chemin}"), [Delimiter=",", Columns={nb_col}, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
        "    Entetes = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),",
        f'    Types = Table.TransformColumnTypes(Entetes, {{{t}}}, "en-US")',
    ]


# ---------- dim_station ----------
st_types = [("station_id", "type text"), ("cp", "type text"), ("ville", "type text"), ("type_route", "type text"),
            ("latitude", "type number"), ("longitude", "type number"), ("nb_services", "Int64.Type"),
            ("automate_24_24", "Int64.Type"), ("departement", "type text"), ("region", "type text")]
m = csv_m("dim_station.csv", 10, st_types) + ["in", "    Types"]
dim = "\n".join([
    "table dim_station", "",
    colonne("station_id", "string"), colonne("cp", "string"), colonne("ville", "string", categorie="City"),
    colonne("type_route", "string"),
    colonne("latitude", "double", categorie="Latitude"), colonne("longitude", "double", categorie="Longitude"),
    colonne("nb_services", "int64", resume="sum"), colonne("automate_24_24", "int64", resume="sum"),
    colonne("departement", "string"), colonne("region", "string", categorie="StateOrProvince"),
    partition("dim_station", m),
])

# ---------- fait_prix_mensuel ----------
f_types = [("station_id", "type text"), ("carburant", "type text"), ("mois", "type text"),
           ("prix_moyen", "type number"), ("nb_releves", "Int64.Type"), ("duree_jours", "type number")]
m = csv_m("fait_prix_mensuel.csv", 6, f_types)
m[-1] += ","
m = m + [
    '    AvecDate = Table.AddColumn(Types, "date_mois", each Date.FromText([mois] & "-01"), type date)',
    "in", "    AvecDate"]

MESURES = [
    ("Prix moyen", "DIVIDE ( SUMX ( fait_prix_mensuel, fait_prix_mensuel[prix_moyen] * fait_prix_mensuel[duree_jours] ), SUM ( fait_prix_mensuel[duree_jours] ) )", '0.000 "€"'),
    ("Prix Gazole", 'CALCULATE ( [Prix moyen], fait_prix_mensuel[carburant] = "Gazole" )', '0.000 "€"'),
    ("Prix E10", 'CALCULATE ( [Prix moyen], fait_prix_mensuel[carburant] = "E10" )', '0.000 "€"'),
    ("Nb stations", "DISTINCTCOUNT ( fait_prix_mensuel[station_id] )", "#,0"),
    ("Relevés", "SUM ( fait_prix_mensuel[nb_releves] )", "#,0"),
    ("Surcoût autoroute gazole plein 50 L",
     'VAR pa = CALCULATE ( [Prix Gazole], dim_station[type_route] = "Autoroute" ) VAR pr = CALCULATE ( [Prix Gazole], dim_station[type_route] = "Route" ) RETURN 50 * ( pa - pr )',
     '0.00 "€"'),
]
mes = "\n".join(f"{T}measure '{n}' = {e}\n{T*2}formatString: {f}\n" for n, e, f in MESURES)
fait = "\n".join([
    "table fait_prix_mensuel", "",
    mes,
    colonne("station_id", "string"), colonne("carburant", "string"), colonne("mois", "string"),
    colonne("prix_moyen", "double", resume="none", fmt="0.000"),
    colonne("nb_releves", "int64", resume="sum"), colonne("duree_jours", "double", resume="sum"),
    f"{T}column date_mois\n{T*2}dataType: dateTime\n{T*2}formatString: mmm yyyy\n{T*2}summarizeBy: none\n{T*2}sourceColumn: date_mois\n",
    partition("fait_prix_mensuel", m),
])

(DEF / "tables" / "dim_station.tmdl").write_text(dim, encoding="utf-8")
(DEF / "tables" / "fait_prix_mensuel.tmdl").write_text(fait, encoding="utf-8")
(DEF / "relationships.tmdl").write_text(
    "relationship fait_vers_station\n\tfromColumn: fait_prix_mensuel.station_id\n\ttoColumn: dim_station.station_id\n", encoding="utf-8")

model = (DEF / "model.tmdl").read_text(encoding="utf-8")
# Pas de tables de dates automatiques : l'axe des mois suffit
model = model.replace("__PBI_TimeIntelligenceEnabled = 1", "__PBI_TimeIntelligenceEnabled = 0")
model = "\n".join(l for l in model.split("\n") if "DateTableTemplate_" not in l and "LocalDateTable_" not in l)
for f in (DEF / "tables").glob("*DateTable*.tmdl"):
    f.unlink()
for t in ("dim_station", "fait_prix_mensuel"):
    if f"ref table {t}" not in model:
        model = model.rstrip("\n") + f"\n\nref table {t}\n"
(DEF / "model.tmdl").write_text(model, encoding="utf-8")
print("Modèle écrit dans", DEF)
