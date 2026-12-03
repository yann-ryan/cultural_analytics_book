"""Make data/nobel_birthplaces.csv from the Nobel Prize API (one row per prize to a person).
Data: Nobel Prize Outreach, https://api.nobelprize.org (CC0).
First download the data:  curl -s "https://api.nobelprize.org/2.1/laureates?limit=1200" -o nobel.json
then run:                 python3 _scripts/make-nobel-birthplaces.py nobel.json"""
import csv, json, sys
d = json.load(open(sys.argv[1]))
rows = []
for p in d["laureates"]:
    if "knownName" not in p:  # organisations
        continue
    place = p.get("birth", {}).get("place", {})
    city = place.get("cityNow", {})
    for prize in p["nobelPrizes"]:
        rows.append(dict(
            name=p["knownName"]["en"], gender=p.get("gender", ""),
            category=prize["category"]["en"], year=prize["awardYear"],
            birth_city=city.get("en", ""), birth_country=place.get("countryNow", {}).get("en", ""),
            birth_continent=place.get("continent", {}).get("en", ""),
            latitude=city.get("latitude", ""), longitude=city.get("longitude", "")))
rows.sort(key=lambda r: (r["year"], r["category"], r["name"]))
with open("data/nobel_birthplaces.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(rows), "rows;", sum(1 for r in rows if not r["latitude"]), "without coordinates")
