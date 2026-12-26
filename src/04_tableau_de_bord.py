# -*- coding: utf-8 -*-
"""Étape 4 – Tableau de bord interactif (Plotly) : sortie/tableau_de_bord.html."""
import json
import pandas as pd
import plotly.express as px
from commun import DONNEES, SORTIE

COULEURS = {"Gazole": "#1f2937", "E10": "#c9a227", "SP98": "#7c5e10", "SP95": "#9ca3af", "E85": "#4d7c0f", "GPLc": "#2563eb"}
GABARIT = dict(template="plotly_white", font=dict(family="Segoe UI, Arial", size=13), margin=dict(l=40, r=20, t=60, b=40))


def nb(x):
    return f"{x:,}".replace(",", "\u202f")


def main():
    kpi = json.loads((SORTIE / "kpi.json").read_text(encoding="utf-8"))
    q = json.loads((SORTIE / "qualite.json").read_text(encoding="utf-8"))
    mensuel = pd.read_csv(SORTIE / "ind_mensuel.csv")
    region = pd.read_csv(SORTIE / "ind_region.csv")
    auto = pd.read_csv(SORTIE / "ind_autoroute.csv")
    dep = pd.read_csv(SORTIE / "ind_departements_gazole.csv", dtype={"departement": str})
    idf = pd.read_csv(SORTIE / "ind_idf.csv", dtype={"departement": str})
    fait = pd.read_csv(DONNEES / "fait_prix_mensuel.csv", dtype={"station_id": str})
    st = pd.read_csv(DONNEES / "dim_station.csv", dtype={"station_id": str, "departement": str})

    figs = []
    f = px.line(mensuel, x="mois", y="prix_moyen", color="carburant", markers=True, color_discrete_map=COULEURS,
                title="Prix moyen mensuel par carburant en 2025 (€/L, pondéré par la durée d'affichage)",
                labels={"mois": "", "prix_moyen": "€ / litre", "carburant": "Carburant"})
    figs.append(f)

    r = region[region.carburant.isin(["Gazole", "E10"])].sort_values("prix_moyen")
    f = px.bar(r, x="prix_moyen", y="region", color="carburant", barmode="group", orientation="h", color_discrete_map=COULEURS,
               title="Prix moyen 2025 par région – Gazole et E10 (€/L)", labels={"prix_moyen": "€ / litre", "region": ""})
    f.update_xaxes(range=[1.5, 1.9])
    figs.append(f)

    a = auto[auto.carburant != "SP95"].sort_values("surcout_plein_50L_eur", ascending=False)
    f = px.bar(a, x="carburant", y="surcout_plein_50L_eur", text_auto=".2f", color="carburant", color_discrete_map=COULEURS,
               title="Surcoût d'un plein de 50 L sur autoroute par rapport à la route (€) – SP95 exclu : 20 stations d'autoroute seulement",
               labels={"surcout_plein_50L_eur": "€ par plein de 50 L", "carburant": ""})
    f.update_layout(showlegend=False)
    figs.append(f)

    d = pd.concat([dep.head(10).assign(groupe="10 moins chers"),
                   dep[~dep.departement.str.startswith("97")].tail(10).assign(groupe="10 plus chers")])
    f = px.bar(d, x="departement", y="prix_moyen", color="groupe", color_discrete_sequence=["#c9a227", "#1f2937"],
               title="Gazole 2025 : départements les moins chers et les plus chers (€/L)",
               labels={"departement": "Département", "prix_moyen": "€ / litre", "groupe": ""}, hover_data=["region", "nb_releves"])
    f.update_yaxes(range=[1.55, 1.8])
    figs.append(f)

    f = px.bar(idf.sort_values("prix_moyen"), x="departement", y="prix_moyen", color="carburant", barmode="group",
               color_discrete_map=COULEURS, title="Île-de-France : prix moyen 2025 par département (€/L)",
               labels={"departement": "Département", "prix_moyen": "€ / litre"})
    f.update_yaxes(range=[1.55, 1.9])
    figs.append(f)

    g = fait[fait.carburant == "Gazole"].groupby("station_id")["prix_moyen"].mean().rename("gazole").reset_index()
    g = g.merge(st, on="station_id").dropna(subset=["latitude", "longitude"])
    g = g[(g.latitude.between(41, 52)) & (g.longitude.between(-5.5, 10))]
    f = px.scatter(g, x="longitude", y="latitude", color="gazole", color_continuous_scale="YlOrBr", range_color=[1.55, 1.85],
                   hover_data=["ville", "departement", "type_route"], opacity=0.7,
                   title="Carte des stations (métropole) : prix moyen du gazole en 2025",
                   labels={"gazole": "€ / L"})
    f.update_traces(marker=dict(size=4))
    f.update_yaxes(scaleanchor="x", scaleratio=1.45, visible=False)
    f.update_xaxes(visible=False)
    f.update_layout(height=700)
    figs.append(f)

    for f in figs:
        f.update_layout(**GABARIT)

    regles = "".join(f"<tr><td>{x['regle']}</td><td>{x['lignes_retirees']:,}</td></tr>".replace(",", " ") for x in q["regles"])
    cartes = [("Gazole – moyenne 2025", f"{kpi['gazole_moyen_2025']:.3f} €/L"),
              ("E10 – moyenne 2025", f"{kpi['e10_moyen_2025']:.3f} €/L"),
              ("Gazole – mois le plus cher", f"{kpi['gazole_mois_max']['mois']} · {kpi['gazole_mois_max']['prix_moyen']:.3f} €"),
              ("Gazole – mois le moins cher", f"{kpi['gazole_mois_min']['mois']} · {kpi['gazole_mois_min']['prix_moyen']:.3f} €"),
              ("Écart entre stations (D90 – D10)", f"{kpi['gazole_ecart_d90_d10_plein_50L']:.2f} € / plein 50 L"),
              ("Relevés analysés", f"{q['releves_propres']:,}".replace(",", " "))]
    html_cartes = "".join(f"<div class='kpi'><div class='l'>{a}</div><div class='v'>{b}</div></div>" for a, b in cartes)
    corps = "<!--SEP-->".join(f.to_html(full_html=False, include_plotlyjs=(i == 0)) for i, f in enumerate(figs))
    page = f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>Prix des carburants 2025 – tableau de bord</title>
<style>body{{font-family:'Segoe UI',Arial;margin:0;background:#f6f4ef;color:#1f2937}}header{{background:#1f2937;color:#fff;padding:22px 40px}}
header h1{{margin:0;font-size:24px}}header p{{margin:6px 0 0;color:#e5d9b6}}main{{padding:20px 40px;max-width:1300px;margin:auto}}
.kpis{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-bottom:18px}}.kpi{{background:#fff;border-left:5px solid #c9a227;padding:12px 16px;border-radius:6px}}
.kpi .l{{font-size:13px;color:#6b7280}}.kpi .v{{font-size:21px;font-weight:600;margin-top:4px}}
.bloc{{background:#fff;border-radius:6px;padding:8px;margin-bottom:18px}}table{{border-collapse:collapse;width:100%}}td,th{{border-bottom:1px solid #eee;padding:6px 10px;text-align:left}}
footer{{font-size:12px;color:#6b7280;padding:10px 40px 30px}}</style></head><body>
<header><h1>Prix des carburants en France – année 2025</h1><p>Open data officiel (Licence Ouverte) · {nb(q['stations'])} points de vente · analyse Python (pandas), SQL (SQLite), Plotly</p></header>
<main><div class="kpis">{html_cartes}</div>
{''.join(f"<div class='bloc'>{c}</div>" for c in corps.split('<!--SEP-->'))}
<div class="bloc"><h3>Qualité des données : règles de nettoyage appliquées</h3><table><tr><th>Règle</th><th>Lignes retirées</th></tr>{regles}</table>
<p>{nb(q['releves_bruts'])} relevés bruts → {nb(q['releves_propres'])} relevés propres.</p></div></main>
<footer>Source : donnees.roulez-eco.fr (prix des carburants, flux annuel 2025). Prix moyen = moyenne pondérée par la durée pendant laquelle chaque prix est resté affiché (plafonnée à 15 jours).</footer></body></html>"""
    (SORTIE / "tableau_de_bord.html").write_text(page, encoding="utf-8")
    print("tableau_de_bord.html écrit,", len(page) // 1024, "Ko")


if __name__ == "__main__":
    main()
