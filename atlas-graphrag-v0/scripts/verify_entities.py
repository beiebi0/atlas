"""Verify proposed entities against live Wikidata SPARQL.

For each entity in data/entities_proposed.json, query Wikidata to:
  1. Confirm the QID exists and fetch its label
  2. Pull inception date (P571) and compare against proposed year
  3. Pull available relationships (architect, style, part-of, country, etc.)
  4. Write verified data + relationships to data/entities_verified.json
  5. Write a human-readable report to data/verification_report.md

Usage:
    python scripts/verify_entities.py                  # dry-run, print report
    python scripts/verify_entities.py --write          # write verified JSON + report
    python scripts/verify_entities.py --batch-size 25  # entities per SPARQL query
"""
import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PROPOSED = DATA / "entities_proposed.json"
VERIFIED = DATA / "entities_verified.json"
RELATIONSHIPS = DATA / "relationships.json"
REPORT = DATA / "verification_report.md"

ENDPOINT = "https://query.wikidata.org/sparql"
USER_AGENT = "atlas-v0/0.1 (research demo; https://github.com/atlas-graphrag)"


def sparql_query(query):
    """Execute a SPARQL query against Wikidata and return results."""
    url = ENDPOINT + "?" + urllib.parse.urlencode({"query": query, "format": "json"})
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())["results"]["bindings"]


def parse_year(date_str):
    """Parse a Wikidata date string into an integer year."""
    if not date_str:
        return None
    # Wikidata dates: "+0537-01-01T00:00:00Z" or "-0447-01-01T00:00:00Z"
    s = date_str.strip()
    if s.startswith("-"):
        # BCE date
        parts = s[1:].split("-")
        return -int(parts[0])
    elif s.startswith("+"):
        parts = s[1:].split("-")
        return int(parts[0])
    else:
        parts = s.split("-")
        return int(parts[0])


def fetch_basic_facts(qids):
    """Fetch label, description, inception, country, coordinates for a batch of QIDs."""
    values = " ".join(f"wd:{q}" for q in qids)
    query = f"""
    SELECT ?item ?itemLabel ?itemDescription ?inception ?countryLabel ?coord WHERE {{
      VALUES ?item {{ {values} }}
      OPTIONAL {{ ?item wdt:P571 ?inception. }}
      OPTIONAL {{ ?item wdt:P17 ?country. }}
      OPTIONAL {{ ?item wdt:P625 ?coord. }}
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
    }}"""
    results = sparql_query(query)
    out = {}
    for b in results:
        qid = b["item"]["value"].rsplit("/", 1)[-1]
        rec = {
            "label": b.get("itemLabel", {}).get("value", ""),
            "description": b.get("itemDescription", {}).get("value", ""),
            "country": b.get("countryLabel", {}).get("value", ""),
        }
        if "inception" in b:
            rec["year"] = parse_year(b["inception"]["value"])
        if "coord" in b:
            rec["coordinates"] = b["coord"]["value"]
        # Keep first result per QID (some have multiple inception dates)
        if qid not in out:
            out[qid] = rec
    return out


def fetch_relationships(qids):
    """Fetch architectural style, architect, part-of, heritage status, movement."""
    values = " ".join(f"wd:{q}" for q in qids)
    query = f"""
    SELECT ?item ?prop ?propLabel ?val ?valLabel WHERE {{
      VALUES ?item {{ {values} }}
      VALUES ?prop {{
        wdt:P84    # architect
        wdt:P149   # architectural style
        wdt:P361   # part of
        wdt:P1435  # heritage designation
        wdt:P135   # movement
        wdt:P186   # material used
        wdt:P366   # has use
        wdt:P737   # influenced by
      }}
      ?item ?prop ?val.
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
    }}"""
    # Note: this query uses the property directly, so propLabel won't resolve.
    # We'll use a different approach: query each property separately or use property labels.
    # Simplified: just query the relationships and map property URIs to names.
    prop_names = {
        "http://www.wikidata.org/prop/direct/P84": "architect",
        "http://www.wikidata.org/prop/direct/P149": "architectural_style",
        "http://www.wikidata.org/prop/direct/P361": "part_of",
        "http://www.wikidata.org/prop/direct/P1435": "heritage_designation",
        "http://www.wikidata.org/prop/direct/P135": "movement",
        "http://www.wikidata.org/prop/direct/P186": "material",
        "http://www.wikidata.org/prop/direct/P737": "influenced_by",
    }
    query2 = f"""
    SELECT ?item ?propUri ?valLabel WHERE {{
      VALUES ?item {{ {values} }}
      VALUES ?propUri {{
        wdt:P84 wdt:P149 wdt:P361 wdt:P1435 wdt:P135 wdt:P186 wdt:P737
      }}
      ?item ?propUri ?val.
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
    }}"""
    results = sparql_query(query2)
    out = {}
    for b in results:
        qid = b["item"]["value"].rsplit("/", 1)[-1]
        prop_uri = b["propUri"]["value"]
        prop_name = prop_names.get(prop_uri, prop_uri)
        val_label = b.get("valLabel", {}).get("value", "")
        if qid not in out:
            out[qid] = {}
        out[qid].setdefault(prop_name, []).append(val_label)
    return out


def verify_batch(entities, batch_qids):
    """Verify a batch of entities and return results."""
    qid_to_entity = {e["qid"]: e for e in entities if e["qid"] in batch_qids}

    facts = fetch_basic_facts(batch_qids)
    rels = fetch_relationships(batch_qids)

    results = []
    for qid in batch_qids:
        proposed = qid_to_entity.get(qid)
        if not proposed:
            continue
        found = facts.get(qid)
        entity_rels = rels.get(qid, {})

        result = {
            "id": proposed["id"],
            "qid": qid,
            "proposed": proposed,
            "wikidata": found,
            "relationships": entity_rels,
            "issues": [],
        }

        if not found:
            result["issues"].append("QID_NOT_FOUND")
            results.append(result)
            continue

        # Check label similarity
        if found["label"] and proposed["label"].lower() != found["label"].lower():
            # Allow partial matches (proposed might be a common name)
            if proposed["label"].lower() not in found["label"].lower() and \
               found["label"].lower() not in proposed["label"].lower():
                result["issues"].append(
                    f"LABEL_MISMATCH: proposed='{proposed['label']}' wikidata='{found['label']}'"
                )

        # Check year
        if "year" in found and found["year"] is not None:
            delta = abs(proposed["year"] - found["year"])
            if delta > 50:
                result["issues"].append(
                    f"YEAR_MAJOR_DIFF: proposed={proposed['year']} wikidata={found['year']} delta={delta}"
                )
            elif delta > 10:
                result["issues"].append(
                    f"YEAR_MINOR_DIFF: proposed={proposed['year']} wikidata={found['year']} delta={delta}"
                )
        elif "year" not in found or found.get("year") is None:
            result["issues"].append("YEAR_NOT_IN_WIKIDATA")

        results.append(result)

    return results


def build_report(all_results):
    """Build a markdown verification report."""
    lines = ["# Entity Verification Report\n"]

    # Summary
    total = len(all_results)
    clean = sum(1 for r in all_results if not r["issues"])
    not_found = sum(1 for r in all_results if "QID_NOT_FOUND" in r["issues"])
    year_major = sum(1 for r in all_results if any("YEAR_MAJOR_DIFF" in i for i in r["issues"]))
    year_minor = sum(1 for r in all_results if any("YEAR_MINOR_DIFF" in i for i in r["issues"]))
    label_mismatch = sum(1 for r in all_results if any("LABEL_MISMATCH" in i for i in r["issues"]))
    year_missing = sum(1 for r in all_results if "YEAR_NOT_IN_WIKIDATA" in r["issues"])

    lines.append(f"## Summary\n")
    lines.append(f"- **Total entities:** {total}")
    lines.append(f"- **Clean (no issues):** {clean}")
    lines.append(f"- **QID not found:** {not_found}")
    lines.append(f"- **Year major diff (>50yr):** {year_major}")
    lines.append(f"- **Year minor diff (10-50yr):** {year_minor}")
    lines.append(f"- **Year not in Wikidata:** {year_missing}")
    lines.append(f"- **Label mismatch:** {label_mismatch}")

    # Civilization balance
    lines.append(f"\n## Civilization Balance\n")
    civ_counts = {}
    for r in all_results:
        civ = r["proposed"].get("civilization", "Unknown")
        civ_counts[civ] = civ_counts.get(civ, 0) + 1
    for civ, count in sorted(civ_counts.items(), key=lambda x: -x[1]):
        lines.append(f"- {civ}: {count}")

    # Time distribution
    lines.append(f"\n## Time Distribution\n")
    era_counts = {}
    for r in all_results:
        y = r["proposed"]["year"]
        if y < -500:
            era = "Before 500 BCE"
        elif y < 0:
            era = "500 BCE - 1 CE"
        elif y < 500:
            era = "1 - 500 CE"
        elif y < 1000:
            era = "500 - 1000 CE"
        elif y < 1500:
            era = "1000 - 1500 CE"
        else:
            era = "After 1500 CE"
        era_counts[era] = era_counts.get(era, 0) + 1
    for era in ["Before 500 BCE", "500 BCE - 1 CE", "1 - 500 CE",
                "500 - 1000 CE", "1000 - 1500 CE", "After 1500 CE"]:
        lines.append(f"- {era}: {era_counts.get(era, 0)}")

    # Issues detail
    if not_found:
        lines.append(f"\n## QID Not Found\n")
        for r in all_results:
            if "QID_NOT_FOUND" in r["issues"]:
                lines.append(f"- `{r['id']}` ({r['qid']}): {r['proposed']['label']}")

    if year_major:
        lines.append(f"\n## Year Major Differences (>50 years)\n")
        lines.append("| Entity | Proposed | Wikidata | Delta |")
        lines.append("|--------|----------|----------|-------|")
        for r in all_results:
            for issue in r["issues"]:
                if "YEAR_MAJOR_DIFF" in issue:
                    p = r["proposed"]["year"]
                    w = r["wikidata"]["year"] if r["wikidata"] and "year" in r["wikidata"] else "?"
                    lines.append(f"| {r['proposed']['label']} | {p} | {w} | {abs(p - w) if isinstance(w, int) else '?'} |")

    if label_mismatch:
        lines.append(f"\n## Label Mismatches\n")
        for r in all_results:
            for issue in r["issues"]:
                if "LABEL_MISMATCH" in issue:
                    lines.append(f"- `{r['id']}`: {issue}")

    # Relationship coverage
    lines.append(f"\n## Relationship Coverage\n")
    rel_counts = {}
    entities_with_rels = 0
    for r in all_results:
        if r["relationships"]:
            entities_with_rels += 1
        for rel_type in r["relationships"]:
            rel_counts[rel_type] = rel_counts.get(rel_type, 0) + 1
    lines.append(f"- Entities with any relationships: {entities_with_rels}/{total}")
    for rel, count in sorted(rel_counts.items(), key=lambda x: -x[1]):
        lines.append(f"- {rel}: {count} entities")

    return "\n".join(lines)


def build_verified_output(all_results):
    """Build the verified entities and relationships JSON."""
    entities = []
    relationships = []

    for r in all_results:
        if "QID_NOT_FOUND" in r["issues"]:
            continue  # skip entities we can't verify

        proposed = r["proposed"]
        wikidata = r.get("wikidata") or {}

        # Use Wikidata year only when it's close to the proposed year.
        # Large deltas (>50yr) usually mean Wikidata has a restoration,
        # inscription, or UNESCO listing date rather than the construction date.
        year = proposed["year"]
        if "year" in wikidata and wikidata["year"] is not None:
            delta = abs(proposed["year"] - wikidata["year"])
            if delta <= 50:
                year = wikidata["year"]
            # else keep proposed year — it's likely the construction date

        entity = {
            "id": proposed["id"],
            "qid": proposed["qid"],
            "label": proposed["label"],
            "description": proposed.get("description", ""),
            "year": year,
            "year_proposed": proposed["year"],
            "civilization": proposed["civilization"],
            "location": proposed.get("location", ""),
            "threads": proposed.get("threads", []),
            "wikidata_url": proposed.get("wikidata_url", ""),
            "wikidata_label": wikidata.get("label", ""),
            "wikidata_description": wikidata.get("description", ""),
            "country": wikidata.get("country", ""),
            "verification_issues": r["issues"],
        }
        if wikidata.get("coordinates"):
            entity["coordinates"] = wikidata["coordinates"]

        entities.append(entity)

        # Build relationship edges
        for rel_type, targets in r.get("relationships", {}).items():
            for target in targets:
                relationships.append({
                    "source": proposed["id"],
                    "source_qid": proposed["qid"],
                    "relation": rel_type,
                    "target_label": target,
                })

    return entities, relationships


def main():
    ap = argparse.ArgumentParser(description="Verify proposed entities against Wikidata")
    ap.add_argument("--write", action="store_true", help="Write verified JSON + report")
    ap.add_argument("--batch-size", type=int, default=25, help="Entities per SPARQL query")
    ap.add_argument("--input", type=str, default=str(PROPOSED), help="Input JSON path")
    args = ap.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Error: {input_path} not found. Run entity generation first.", file=sys.stderr)
        sys.exit(1)

    proposed = json.loads(input_path.read_text(encoding="utf-8"))
    print(f"Loaded {len(proposed)} proposed entities")

    # Deduplicate QIDs
    seen_qids = set()
    unique = []
    for e in proposed:
        if e["qid"] not in seen_qids:
            seen_qids.add(e["qid"])
            unique.append(e)
        else:
            print(f"  duplicate QID: {e['qid']} ({e['label']})")
    proposed = unique
    print(f"  {len(proposed)} unique QIDs")

    # Process in batches
    all_results = []
    qids = [e["qid"] for e in proposed]
    for i in range(0, len(qids), args.batch_size):
        batch = qids[i : i + args.batch_size]
        n = min(i + args.batch_size, len(qids))
        print(f"  verifying {i+1}-{n} of {len(qids)}...", end=" ", flush=True)
        try:
            results = verify_batch(proposed, batch)
            all_results.extend(results)
            issues = sum(1 for r in results if r["issues"])
            print(f"done ({issues} with issues)")
        except Exception as exc:
            print(f"ERROR: {exc}")
            # Add unverified entries
            for qid in batch:
                matching = [e for e in proposed if e["qid"] == qid]
                for e in matching:
                    all_results.append({
                        "id": e["id"], "qid": qid, "proposed": e,
                        "wikidata": None, "relationships": {},
                        "issues": [f"FETCH_ERROR: {exc}"],
                    })
        time.sleep(1.5)  # be polite to Wikidata

    # Build report
    report = build_report(all_results)
    print("\n" + report)

    if args.write:
        entities, relationships = build_verified_output(all_results)

        VERIFIED.write_text(json.dumps(entities, indent=2, ensure_ascii=False) + "\n",
                           encoding="utf-8")
        print(f"\nWrote {len(entities)} verified entities to {VERIFIED}")

        RELATIONSHIPS.write_text(json.dumps(relationships, indent=2, ensure_ascii=False) + "\n",
                                encoding="utf-8")
        print(f"Wrote {len(relationships)} relationships to {RELATIONSHIPS}")

        REPORT.write_text(report + "\n", encoding="utf-8")
        print(f"Wrote report to {REPORT}")


if __name__ == "__main__":
    main()
