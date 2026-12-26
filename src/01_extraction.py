# -*- coding: utf-8 -*-
"""Étape 1 – Extraction : lit le XML open data (prix des carburants 2025) et produit deux tables CSV.
   stations.csv : une ligne par point de vente ; prix.csv : une ligne par relevé de prix."""
import csv, gzip, pathlib, zipfile
import xml.etree.ElementTree as ET

RACINE = pathlib.Path(__file__).resolve().parents[1]
ZIP = RACINE / "data_brutes" / "PrixCarburants_annuel_2025.zip"
SORTIE = RACINE / "donnees"
SORTIE.mkdir(exist_ok=True)

def main():
    n_st = n_px = 0
    with zipfile.ZipFile(ZIP) as z, z.open("PrixCarburants_annuel_2025.xml") as f, \
         open(SORTIE / "stations.csv", "w", newline="", encoding="utf-8") as fs, \
         gzip.open(SORTIE / "prix.csv.gz", "wt", newline="", encoding="utf-8") as fp:
        ws, wp = csv.writer(fs), csv.writer(fp)
        ws.writerow(["station_id", "cp", "ville", "type_route", "latitude", "longitude", "nb_services", "automate_24_24"])
        wp.writerow(["station_id", "carburant", "date_maj", "prix"])
        # iterparse : lecture en flux, pour ne pas charger 386 Mo en mémoire
        for _, el in ET.iterparse(f, events=("end",)):
            if el.tag != "pdv":
                continue
            sid = el.get("id")
            h = el.find("horaires")
            ws.writerow([sid, el.get("cp"), (el.findtext("ville") or "").strip(), el.get("pop"),
                         el.get("latitude"), el.get("longitude"),
                         len(el.findall("services/service")),
                         1 if (h is not None and h.get("automate-24-24") == "1") else 0])
            n_st += 1
            for p in el.findall("prix"):
                wp.writerow([sid, p.get("nom"), p.get("maj"), p.get("valeur")])
                n_px += 1
            el.clear()  # libère la mémoire de l'élément traité
    print(f"{n_st} stations, {n_px} relevés de prix extraits")

if __name__ == "__main__":
    main()
