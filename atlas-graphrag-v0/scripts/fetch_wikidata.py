"""OPTIONAL: refresh entity facts (label, inception year) from live Wikidata.

Requires network access. The demo and eval run fully offline from the seed
data/entities.json; this script just lets you re-pull the factual fields so the
seed stays honest. Curatorial fields (civilization, threads) are left untouched.

    python scripts/fetch_wikidata.py            # dry-run: print what it found
    python scripts/fetch_wikidata.py --write    # update data/entities.json
"""
import argparse
import json
import urllib.parse
import urllib.request
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "entities.json"
ENDPOINT = "https://query.wikidata.org/sparql"


def fetch(qids):
    values = " ".join(f"wd:{q}" for q in qids)
    query = f"""
    SELECT ?item ?itemLabel ?inception WHERE {{
      VALUES ?item {{ {values} }}
      OPTIONAL {{ ?item wdt:P571 ?inception. }}
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
    }}"""
    url = ENDPOINT + "?" + urllib.parse.urlencode({"query": query, "format": "json"})
    req = urllib.request.Request(url, headers={"User-Agent": "atlas-v0/0.1 (research demo)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.loads(r.read())
    out = {}
    for b in data["results"]["bindings"]:
        qid = b["item"]["value"].rsplit("/", 1)[-1]
        rec = {"label": b.get("itemLabel", {}).get("value")}
        if "inception" in b:
            rec["year"] = int(b["inception"]["value"][:5].lstrip("+").split("-")[0]
                              ) if not b["inception"]["value"].startswith("-") \
                else -int(b["inception"]["value"][1:5])
        out[qid] = rec
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    records = json.loads(DATA.read_text())
    qids = [r["qid"] for r in records]
    found = fetch(qids)
    for r in records:
        f = found.get(r["qid"], {})
        print(f'{r["qid"]:>10}  seed_year={r["year"]:>6}  wikidata={f}')
    if args.write:
        for r in records:
            if r["qid"] in found and "year" in found[r["qid"]]:
                r["year"] = found[r["qid"]]["year"]
        DATA.write_text(json.dumps(records, indent=2) + "\n")
        print("updated", DATA)


if __name__ == "__main__":
    main()
