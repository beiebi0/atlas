"""Fetch and refresh entity data from live Wikidata SPARQL.

Subcommands:
    python scripts/fetch_wikidata.py facts              # refresh labels + years
    python scripts/fetch_wikidata.py facts --write       # write updates
    python scripts/fetch_wikidata.py images              # fetch P18 image URLs
    python scripts/fetch_wikidata.py images --write      # save image URLs to entities
    python scripts/fetch_wikidata.py build-image-index   # download images, CLIP encode, build FAISS index

Requires network access. The demo and eval run fully offline; this script
refreshes data so the seed stays honest.
"""
import argparse
import json
import os
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
ENTITIES = DATA / "entities_verified.json"
ENDPOINT = "https://query.wikidata.org/sparql"
USER_AGENT = "atlas-v0/0.1 (research demo; https://github.com/atlas-graphrag)"


def sparql_query(query):
    url = ENDPOINT + "?" + urllib.parse.urlencode({"query": query, "format": "json"})
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())["results"]["bindings"]


def fetch_facts(qids):
    """Fetch labels + inception years for a batch of QIDs."""
    values = " ".join(f"wd:{q}" for q in qids)
    query = f"""
    SELECT ?item ?itemLabel ?inception WHERE {{
      VALUES ?item {{ {values} }}
      OPTIONAL {{ ?item wdt:P571 ?inception. }}
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
    }}"""
    results = sparql_query(query)
    out = {}
    for b in results:
        qid = b["item"]["value"].rsplit("/", 1)[-1]
        rec = {"label": b.get("itemLabel", {}).get("value")}
        if "inception" in b:
            val = b["inception"]["value"]
            if val.startswith("-"):
                rec["year"] = -int(val[1:5])
            else:
                rec["year"] = int(val[:5].lstrip("+").split("-")[0])
        out[qid] = rec
    return out


def fetch_image_urls(qids):
    """Fetch P18 (image) URLs for a batch of QIDs.

    Returns dict of {qid: wikimedia_commons_url}.
    """
    values = " ".join(f"wd:{q}" for q in qids)
    query = f"""
    SELECT ?item ?image WHERE {{
      VALUES ?item {{ {values} }}
      OPTIONAL {{ ?item wdt:P18 ?image. }}
    }}"""
    results = sparql_query(query)
    out = {}
    for b in results:
        qid = b["item"]["value"].rsplit("/", 1)[-1]
        if "image" in b:
            out[qid] = b["image"]["value"]
    return out


def download_image(url, max_size_mb=5):
    """Download an image to a temp file. Returns path or None."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = r.read(max_size_mb * 1024 * 1024 + 1)
            if len(data) > max_size_mb * 1024 * 1024:
                return None
        suffix = ".jpg" if ".jpg" in url.lower() else ".png"
        tmp = tempfile.NamedTemporaryFile(suffix=suffix, delete=False)
        tmp.write(data)
        tmp.close()
        return tmp.name
    except Exception:
        return None


def cmd_facts(args):
    """Refresh labels + years from Wikidata."""
    records = json.loads(ENTITIES.read_text(encoding="utf-8"))
    qids = [r["qid"] for r in records]

    # Batch fetch
    all_facts = {}
    for i in range(0, len(qids), 50):
        batch = qids[i:i + 50]
        print(f"  fetching {i+1}-{min(i+50, len(qids))} of {len(qids)}...", flush=True)
        all_facts.update(fetch_facts(batch))
        time.sleep(1)

    for r in records:
        f = all_facts.get(r["qid"], {})
        print(f'{r["qid"]:>10}  seed_year={r["year"]:>6}  wikidata={f}')

    if args.write:
        for r in records:
            if r["qid"] in all_facts and "year" in all_facts[r["qid"]]:
                r["year"] = all_facts[r["qid"]]["year"]
        ENTITIES.write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n",
                           encoding="utf-8")
        print(f"updated {ENTITIES}")


def cmd_images(args):
    """Fetch P18 image URLs from Wikidata and save to entities."""
    records = json.loads(ENTITIES.read_text(encoding="utf-8"))
    qids = [r["qid"] for r in records]

    all_urls = {}
    for i in range(0, len(qids), 50):
        batch = qids[i:i + 50]
        n = min(i + 50, len(qids))
        print(f"  fetching image URLs {i+1}-{n} of {len(qids)}...", end=" ", flush=True)
        urls = fetch_image_urls(batch)
        all_urls.update(urls)
        print(f"found {len(urls)}/{len(batch)}", flush=True)
        time.sleep(1)

    found = sum(1 for r in records if r["qid"] in all_urls)
    print(f"\nEntities with P18 image: {found}/{len(records)}")

    if args.write:
        for r in records:
            if r["qid"] in all_urls:
                r["image_url"] = all_urls[r["qid"]]
        ENTITIES.write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n",
                           encoding="utf-8")
        print(f"updated {ENTITIES}")
    else:
        # Show sample
        for r in records[:10]:
            url = all_urls.get(r["qid"], "—")
            print(f'  {r["label"]}: {url[:80]}')


def cmd_build_image_index(args):
    """Download reference images, CLIP-encode them, build FAISS index."""
    import faiss
    import numpy as np
    import open_clip
    import torch
    from PIL import Image

    records = json.loads(ENTITIES.read_text(encoding="utf-8"))
    entities_with_images = [r for r in records if r.get("image_url")]
    print(f"{len(entities_with_images)} entities have image URLs", flush=True)

    # Load CLIP
    print("Loading CLIP model...", flush=True)
    model, _, preprocess = open_clip.create_model_and_transforms(
        "ViT-B-32", pretrained="openai"
    )
    model.eval()

    # Process each entity: download → encode → discard image
    embeddings = []
    meta = []
    failed = 0

    for i, r in enumerate(entities_with_images):
        if (i + 1) % 50 == 0:
            print(f"  processed {i+1}/{len(entities_with_images)} "
                  f"(encoded={len(embeddings)}, failed={failed})", flush=True)

        img_path = download_image(r["image_url"])
        if not img_path:
            failed += 1
            time.sleep(0.5)
            continue

        try:
            img = preprocess(Image.open(img_path).convert("RGB")).unsqueeze(0)
            with torch.no_grad():
                features = model.encode_image(img)
                features /= features.norm(dim=-1, keepdim=True)
            embeddings.append(features.squeeze().numpy())
            meta.append({
                "id": r["id"],
                "qid": r["qid"],
                "label": r["label"],
            })
        except Exception as exc:
            print(f"  encode failed {r['label']}: {exc}", flush=True)
            failed += 1
        finally:
            os.unlink(img_path)

        time.sleep(0.3)  # polite rate limit for Wikimedia

    print(f"\nEncoded: {len(embeddings)}, Failed: {failed}", flush=True)

    if not embeddings:
        print("No embeddings to index")
        return

    # Build FAISS index
    emb_array = np.array(embeddings, dtype=np.float32)
    dim = emb_array.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(emb_array)

    # Save
    index_path = DATA / "image_index.faiss"
    meta_path = DATA / "image_index_meta.json"

    faiss.write_index(index, str(index_path))
    meta_path.write_text(json.dumps({
        "model": "ViT-B-32 (openai)",
        "dim": dim,
        "n_images": len(embeddings),
        "entities": meta,
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"Wrote {index_path} ({index.ntotal} vectors)")
    print(f"Wrote {meta_path}")


def main():
    ap = argparse.ArgumentParser(description="Fetch data from Wikidata")
    sub = ap.add_subparsers(dest="command")

    p_facts = sub.add_parser("facts", help="Refresh labels + years")
    p_facts.add_argument("--write", action="store_true")

    p_images = sub.add_parser("images", help="Fetch P18 image URLs")
    p_images.add_argument("--write", action="store_true")

    p_index = sub.add_parser("build-image-index",
                             help="Download images, CLIP encode, build FAISS index")

    args = ap.parse_args()
    if args.command == "facts":
        cmd_facts(args)
    elif args.command == "images":
        cmd_images(args)
    elif args.command == "build-image-index":
        cmd_build_image_index(args)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
