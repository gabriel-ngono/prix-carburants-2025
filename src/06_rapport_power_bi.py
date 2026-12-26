# -*- coding: utf-8 -*-
"""Étape 6 – Écrit la page du rapport Power BI (format PBIR du projet .pbip) :
   titre, filtre région, 4 cartes KPI, évolution mensuelle, prix par région,
   route vs autoroute, classement des départements."""
import json, pathlib, shutil

RACINE = pathlib.Path(__file__).resolve().parents[1]
PAGES = RACINE / "power_bi" / "Carburants_2025.Report" / "definition" / "pages"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.15.0/schema.json"
F, D = "fait_prix_mensuel", "dim_station"


def lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def col(table, nom):
    return {"field": {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": nom}},
            "queryRef": f"{table}.{nom}", "nativeQueryRef": nom}


def mes(nom, table=F):
    return {"field": {"Measure": {"Expression": {"SourceRef": {"Entity": table}}, "Property": nom}},
            "queryRef": f"{table}.{nom}", "nativeQueryRef": nom}


def titre(texte):
    return {"title": [{"properties": {"show": lit("true"), "text": lit(f"'{texte}'"),
                                      "fontSize": lit("14D"), "bold": lit("true")}}]}


def visuel(nom, x, y, w, h, z, vtype, roles=None, tri=None, objets=None, titre_txt=None):
    v = {"visualType": vtype}
    if roles:
        v["query"] = {"queryState": {r: {"projections": p} for r, p in roles.items()}}
        if tri:
            v["query"]["sortDefinition"] = {"sort": [{"field": tri[0]["field"], "direction": tri[1]}],
                                            "isDefaultSort": True}
    if objets:
        v["objects"] = objets
    if titre_txt:
        v["visualContainerObjects"] = titre(titre_txt)
    v["drillFilterOtherVisuals"] = True
    return {"$schema": SCHEMA, "name": nom,
            "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
            "visual": v}


SANS_LIBELLE = {"categoryLabels": [{"properties": {"show": lit("false")}}]}


def axe_et_etiquettes(debut):
    return {"valueAxis": [{"properties": {"start": lit(debut)}}],
            "labels": [{"properties": {"show": lit("true"), "labelDisplayUnits": lit("1D"),
                                       "labelPrecision": lit("3L")}}]}


VISUELS = [
    {"$schema": SCHEMA, "name": "titre", "position": {"x": 20, "y": 10, "z": 0, "height": 70, "width": 1880, "tabOrder": 0},
     "visual": {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": [
         {"textRuns": [{"value": "Prix des carburants en France – 2025",
                        "textStyle": {"fontSize": "24pt", "fontWeight": "bold"}}]},
         {"textRuns": [{"value": "Source : données ouvertes prix-carburants.gouv.fr · prix moyens pondérés par la durée d'affichage",
                        "textStyle": {"fontSize": "11pt", "color": "#666666"}}]}]}}]}}},
    visuel("filtre_region", 20, 95, 360, 120, 1, "slicer", {"Values": [col(D, "region")]},
           objets={"data": [{"properties": {"mode": lit("'Dropdown'")}}], "header": [{"properties": {"show": lit("false")}}]}, titre_txt="Région"),
    visuel("kpi_gazole", 400, 95, 365, 120, 2, "card", {"Values": [mes("Prix Gazole")]}, objets=SANS_LIBELLE, titre_txt="Gazole (€/L)"),
    visuel("kpi_e10", 780, 95, 365, 120, 3, "card", {"Values": [mes("Prix E10")]}, objets=SANS_LIBELLE, titre_txt="SP95-E10 (€/L)"),
    visuel("kpi_stations", 1160, 95, 365, 120, 4, "card", {"Values": [mes("Nb stations")]}, objets=SANS_LIBELLE, titre_txt="Stations ayant publié"),
    visuel("kpi_autoroute", 1540, 95, 360, 120, 5, "card", {"Values": [mes("Surcoût autoroute gazole plein 50 L")]},
           objets=SANS_LIBELLE, titre_txt="Surcoût autoroute, plein gazole 50 L"),
    visuel("evolution", 20, 235, 1100, 410, 6, "lineChart",
           {"Category": [col(F, "date_mois")], "Y": [mes("Prix moyen")], "Series": [col(F, "carburant")]},
           titre_txt="Évolution mensuelle du prix moyen par carburant"),
    visuel("regions", 1140, 235, 760, 830, 7, "clusteredBarChart",
           {"Category": [col(D, "region")], "Y": [mes("Prix Gazole")]},
           tri=(mes("Prix Gazole"), "Ascending"), objets=axe_et_etiquettes("1.5D"),
           titre_txt="Prix moyen du gazole par région (€/L)"),
    visuel("autoroute", 20, 665, 540, 400, 8, "clusteredColumnChart",
           {"Category": [col(F, "carburant")], "Y": [mes("Prix moyen")], "Series": [col(D, "type_route")]},
           objets=axe_et_etiquettes("0.8D"),
           titre_txt="Route ou autoroute : prix moyen (€/L)"),
    visuel("departements", 580, 665, 540, 400, 9, "tableEx",
           {"Values": [col(D, "departement"), mes("Prix Gazole"), mes("Nb stations")]},
           tri=(mes("Prix Gazole"), "Ascending"), titre_txt="Départements : gazole le moins cher"),
]

page_dir = next(p for p in PAGES.iterdir() if p.is_dir())
page = json.loads((page_dir / "page.json").read_text(encoding="utf-8"))
page["displayName"] = "Tableau de bord"
(page_dir / "page.json").write_text(json.dumps(page, ensure_ascii=False, indent=2), encoding="utf-8")

vdir = page_dir / "visuals"
if vdir.exists():
    shutil.rmtree(vdir)
for v in VISUELS:
    d = vdir / v["name"]
    d.mkdir(parents=True)
    (d / "visual.json").write_text(json.dumps(v, ensure_ascii=False, indent=2), encoding="utf-8")
print(len(VISUELS), "visuels écrits dans", vdir)
