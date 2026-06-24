"""Fetch Wikipedia article text for all verified entities.

Two-step process:
  1. Look up Wikipedia article titles from Wikidata QIDs (via sitelinks)
  2. Fetch article extracts from Wikipedia API

Output: data/corpus.json — list of {id, qid, title, text, url}

Usage:
    python scripts/fetch_wikipedia.py              # dry-run (print stats)
    python scripts/fetch_wikipedia.py --write       # write corpus.json
    python scripts/fetch_wikipedia.py --write --skip-existing  # resume interrupted run
"""
import argparse
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERIFIED = ROOT / "data" / "entities_verified.json"
CORPUS = ROOT / "data" / "corpus.json"
USER_AGENT = "atlas-v0/0.1 (research demo; https://github.com/atlas-graphrag)"


def wikidata_to_wikipedia_titles(qids):
    """Look up Wikipedia article titles for a batch of QIDs via Wikidata sitelinks.

    Returns dict of {qid: wikipedia_title}.
    """
    # Wikidata API accepts up to 50 IDs per request
    out = {}
    params = urllib.parse.urlencode({
        "action": "wbgetentities",
        "ids": "|".join(qids),
        "props": "sitelinks",
        "sitefilter": "enwiki",
        "format": "json",
    })
    url = f"https://www.wikidata.org/w/api.php?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read())
    for qid, entity in data.get("entities", {}).items():
        sitelinks = entity.get("sitelinks", {})
        if "enwiki" in sitelinks:
            out[qid] = sitelinks["enwiki"]["title"]
    return out


def fetch_wikipedia_extract(title):
    """Fetch the intro extract of a Wikipedia article.

    Returns (text, url) or (None, None) on failure.
    """
    params = urllib.parse.urlencode({
        "action": "query",
        "prop": "extracts|info",
        "exintro": True,
        "explaintext": True,
        "inprop": "url",
        "titles": title,
        "format": "json",
    })
    url = f"https://en.wikipedia.org/w/api.php?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read())
    pages = data.get("query", {}).get("pages", {})
    for page_id, page in pages.items():
        if page_id == "-1":
            return None, None
        text = page.get("extract", "")
        page_url = page.get("fullurl", f"https://en.wikipedia.org/wiki/{urllib.parse.quote(title)}")
        return text, page_url
    return None, None


def main():
    ap = argparse.ArgumentParser(description="Fetch Wikipedia text corpus for entities")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--skip-existing", action="store_true", help="Resume interrupted run")
    ap.add_argument("--batch-size", type=int, default=50, help="QIDs per Wikidata sitelink request")
    args = ap.parse_args()

    entities = json.loads(VERIFIED.read_text(encoding="utf-8"))
    print(f"Loaded {len(entities)} verified entities", flush=True)

    # Load existing corpus if resuming
    existing = {}
    if args.skip_existing and CORPUS.exists():
        corpus = json.loads(CORPUS.read_text(encoding="utf-8"))
        existing = {c["id"]: c for c in corpus}
        print(f"  loaded {len(existing)} existing corpus entries", flush=True)

    # Step 1: batch lookup Wikipedia titles from Wikidata
    print("\nStep 1: looking up Wikipedia titles from Wikidata...", flush=True)
    qid_to_entity = {}
    qids_to_lookup = []
    for e in entities:
        qid_to_entity[e["qid"]] = e
        if e["id"] not in existing:
            qids_to_lookup.append(e["qid"])

    qid_to_title = {}
    unique_qids = list(set(qids_to_lookup))
    for i in range(0, len(unique_qids), args.batch_size):
        batch = unique_qids[i:i + args.batch_size]
        n = min(i + args.batch_size, len(unique_qids))
        print(f"  sitelinks {i+1}-{n} of {len(unique_qids)}...", end=" ", flush=True)
        try:
            titles = wikidata_to_wikipedia_titles(batch)
            qid_to_title.update(titles)
            print(f"found {len(titles)}/{len(batch)}", flush=True)
        except Exception as exc:
            print(f"ERROR: {exc}", flush=True)
        time.sleep(1)

    no_article = [q for q in unique_qids if q not in qid_to_title]
    print(f"\n  Wikipedia articles found: {len(qid_to_title)}/{len(unique_qids)}", flush=True)
    if no_article:
        print(f"  No Wikipedia article: {len(no_article)}", flush=True)

    # Step 2: fetch article extracts
    print("\nStep 2: fetching Wikipedia extracts...", flush=True)
    corpus_entries = list(existing.values())
    fetched = 0
    failed = 0

    for e in entities:
        if e["id"] in existing:
            continue

        qid = e["qid"]
        title = qid_to_title.get(qid)
        if not title:
            # Fallback: try entity label as title
            title = e["label"]

        try:
            text, page_url = fetch_wikipedia_extract(title)
            if text and len(text) > 50:
                corpus_entries.append({
                    "id": e["id"],
                    "qid": qid,
                    "label": e["label"],
                    "wikipedia_title": title,
                    "text": text,
                    "url": page_url,
                })
                fetched += 1
            else:
                # Try with entity label as fallback
                if title != e["label"]:
                    text, page_url = fetch_wikipedia_extract(e["label"])
                    if text and len(text) > 50:
                        corpus_entries.append({
                            "id": e["id"],
                            "qid": qid,
                            "label": e["label"],
                            "wikipedia_title": e["label"],
                            "text": text,
                            "url": page_url,
                        })
                        fetched += 1
                    else:
                        failed += 1
                else:
                    failed += 1
        except Exception as exc:
            print(f"  ERROR {e['label']}: {exc}", flush=True)
            failed += 1
            time.sleep(2)

        if (fetched + failed) % 50 == 0:
            print(f"  progress: {fetched} fetched, {failed} failed of {len(entities) - len(existing)}", flush=True)
            # Save intermediate results
            if args.write:
                CORPUS.write_text(json.dumps(corpus_entries, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        time.sleep(0.5)  # polite rate limit

    # Stats
    texts = [c["text"] for c in corpus_entries]
    total_chars = sum(len(t) for t in texts)
    avg_chars = total_chars // len(texts) if texts else 0
    print(f"\nDone.", flush=True)
    print(f"  Corpus entries: {len(corpus_entries)}", flush=True)
    print(f"  Fetched this run: {fetched}", flush=True)
    print(f"  Failed: {failed}", flush=True)
    print(f"  Total text: {total_chars:,} chars ({total_chars // 1000}K)", flush=True)
    print(f"  Avg per entity: {avg_chars:,} chars", flush=True)

    if args.write:
        CORPUS.write_text(json.dumps(corpus_entries, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"\nWrote corpus to {CORPUS}", flush=True)


if __name__ == "__main__":
    main()
