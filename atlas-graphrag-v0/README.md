# Atlas v0 — GraphRAG core (fully local)

A minimal, runnable GraphRAG engine: give it a cultural site and it locates that
node in a small knowledge graph, traverses to **cross-civilizational
contemporaries**, and writes a grounded, **cited** "Where You Stood" narrative —
with per-step latency and token tracing, and an evaluation harness so every
iteration is comparable.

Everything runs on your machine. No cloud APIs. Optional pieces (a local
embedding model, a local Ollama LLM) upgrade quality but are never required.

## The pipeline

```
resolve (vector / fuzzy entry node)
  -> retrieve (graph traversal -> subgraph)
  -> augment  (grounded context + citations)
  -> generate (local LLM via Ollama, or deterministic template)
```

Each stage is one module under `atlas_graphrag/` — the code maps 1:1 to the
boxes in `../atlas-graphrag-v0-design.md`.

## Install & run

```bash
pip install networkx                 # only hard dependency
python demo.py "Hagia Sophia"
python demo.py "Angkor Wat" --window 100
```

Optional, still fully local:

```bash
pip install sentence-transformers    # real vector entry-point (else fuzzy match)
# install Ollama, then:  ollama run llama3.2   # local narration (else template)
python demo.py "Forbidden City"      # now uses real embeddings + local LLM
```

## Evaluate (built first, on purpose)

```bash
python eval/run_eval.py              # fast, deterministic (template generation)
python eval/run_eval.py --llm        # score the local-LLM narration too
```

Reports `resolution_top1`, contemporaries `precision/recall/F1`, `faithfulness`
(no out-of-context dates), `citation_validity`, and `avg_total_ms`. Each run is
saved to `eval/results/` and appended to `eval/results/history.jsonl`; the
runner prints a comparison against the previous run, so you can tell whether an
iteration helped. Try it: run once on the fuzzy fallback, then
`pip install sentence-transformers` and run again — watch `resolution_top1` rise
on the paraphrase cases.

## Data

`data/entities.json` — 17 monuments/sites across civilizations (~450 BCE–1450 CE)
with real Wikidata QIDs, creation year, civilization, location, and thematic
threads. `data/anchors.json` — Chinese-dynasty and European-period schemas for
anchor projection. `scripts/fetch_wikidata.py` (optional, needs network)
re-pulls the factual fields from live Wikidata.

## Layout

```
atlas_graphrag/   graph · retrieve · augment · generate · trace
data/             entities.json · anchors.json
eval/             cases.json · run_eval.py · results/
scripts/          fetch_wikidata.py (optional refresh)
demo.py
```

## Not in v0 (deferred)

Real photo ingestion, EXIF, and the full image-identification cascade
(OCR → geofence → visual match) are the next iteration. v0 takes a resolved
entity so the GraphRAG core is proven and measurable first.
