# Atlas v0 — GraphRAG core (fully local)

A minimal, runnable GraphRAG engine: give it a cultural site and it locates that
node in a knowledge graph, traverses to **cross-civilizational contemporaries**,
and writes a grounded, **cited** "Where You Stood" narrative — with per-step
latency and token tracing, and an evaluation harness so every iteration is
comparable.

Everything runs on your machine. No cloud APIs. Optional pieces (a local
embedding model, a local MLX/Ollama LLM) upgrade quality but are never required.

## The pipeline

```
identify (photo -> entity)            # GPS geofence -> CLIP visual match
  -> resolve  (query -> entry node)    # vector (MiniLM) or fuzzy fallback
  -> retrieve (graph traversal -> subgraph)
  -> augment  (grounded context + citations; optional Wikipedia text RAG)
  -> generate (local LLM via MLX/Ollama, or deterministic template)
```

Each stage is one module under `atlas_graphrag/` — the code maps 1:1 to the
boxes in `../atlas-graphrag-v0-design.md`.

> Stage A (`identify.py`) is implemented and tested standalone, but not yet
> wired into `demo.py` — the demo still starts from a text query. Photo input is
> the next integration step.

## The knowledge graph

Built with NetworkX from verified Wikidata records — **819 nodes, 1,128 edges**:

| node kind            | count | edge relation        | count |
| -------------------- | ----- | -------------------- | ----- |
| entity (sites)       | 530   | part_of_thread       | 792   |
| architect            | 157   | architectural_style  | 165   |
| architectural_style  | 86    | architect            | 160   |
| thread (themes)      | 35    | movement             | 8     |
| movement             | 8     | influenced_by        | 3     |
| influenced_by        | 3     |                      |       |

The 530 sites span ~249 civilizations/cultures and roughly 30,000 BCE–2010 CE;
414 carry real coordinates (used by the photo geofence).

Retrieval mixes two styles on purpose:

- **Contemporaries** are a *structured query over node attributes* (within a year
  `window`, different civilization) — not a vector similarity and not an edge
  walk. This is the GraphRAG point: "same era" is expressed as a precise query.
- **Thread / style neighbors** are *real graph traversals* (entity → thread → other
  entities sharing that theme; entity → architect/style → others).

## Install & run

```bash
pip install networkx                 # only hard dependency
python demo.py "Hagia Sophia"                  # basic: structured facts only
python demo.py "Angkor Wat" --window 100       # wider contemporary window
```

Optional, still fully local:

```bash
pip install sentence-transformers faiss-cpu    # real vector resolver + text RAG
python demo.py "Forbidden City" --rag          # graph facts + retrieved Wikipedia text

# Local narration (else a deterministic template is used). Either backend works:
#   - MLX (Apple Silicon):  pip install mlx-lm     (tried first, fastest on Mac)
#   - Ollama:               install from ollama.com, then  ollama run llama3.2
python demo.py "Forbidden City" --rag          # now narrates with the local LLM
python demo.py "Forbidden City" --rag --no-llm # RAG context without LLM generation
```

Generate tries **MLX → Ollama → template**, falling through on any failure, so
the demo always produces output.

## Evaluate (built first, on purpose)

```bash
python eval/run_eval.py              # fast, deterministic (template generation)
python eval/run_eval.py --llm        # score the local-LLM narration too
```

Reports `resolution_top1`, contemporaries `precision/recall/F1`, `faithfulness`
(no out-of-context dates), `citation_validity`, and `avg_total_ms`. Each run is
saved to `eval/results/` and appended to `eval/results/history.jsonl`; the runner
prints a comparison against the previous run, so you can tell whether an
iteration helped.

Latest run (46 cases, vector resolver + template generation):

| metric              | value         |
| ------------------- | ------------- |
| resolution_top1     | 0.913         |
| contemporaries P/R  | 1.000 / 0.929 |
| contemporaries F1   | 0.963         |
| faithfulness        | 1.000         |
| citation_validity   | 1.000         |
| avg_total_ms        | 8.6           |

Try it: run once on the fuzzy fallback, then `pip install sentence-transformers`
and run again — watch `resolution_top1` rise on the paraphrase cases.

## Data

- `data/entities_verified.json` — 530 sites with real Wikidata QIDs, year,
  civilization, location, coordinates, image URL, and thematic threads.
- `data/relationships.json` — Wikidata relations (architect, style, movement,
  influence) that become the graph's non-temporal edges.
- `data/anchors.json` — Chinese-dynasty and European-period schemas for anchor
  projection.
- `data/index.faiss` + `index_meta.json` + `chunks.json` — Wikipedia text corpus
  embedded for the `--rag` text retriever.
- `data/image_index.faiss` + `image_index_meta.json` — CLIP embeddings of
  reference photos (8 sites so far) for the photo identifier.
- `scripts/fetch_wikidata.py` re-pulls the factual fields from live Wikidata;
  `scripts/build_index.py` rebuilds the FAISS indexes.

`data/entities.json` is the original 17-site seed set, kept as a fallback.

## Layout

```
atlas_graphrag/   identify · search · retrieve · graph · augment · generate · trace
data/             entities_verified.json · relationships.json · anchors.json · *.faiss
eval/             cases.json · run_eval.py · results/
scripts/          fetch_wikidata.py · fetch_wikipedia.py · build_index.py · verify_entities.py
demo.py
```

## Status / next

- **Photo input** — `identify.py` (GPS geofence → CLIP visual match → wider-radius
  fallback) is built and indexed for 8 reference sites; wiring it into `demo.py`
  as a `--photo` path is the next step.
- **Richer graph retrieval** — contemporaries are currently a linear attribute
  scan; promoting them to explicit edges with multi-hop traversal is on deck.
