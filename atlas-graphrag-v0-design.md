# Atlas v0 — GraphRAG Engine Design

**Status:** Working design for the Phase 0 prototype. Companion to `atlas-prd-v0.2.md`.
**Author:** Longjun Tan · **Last updated:** June 16, 2026
**v0 decision:** a *runnable Python repo* that implements the **GraphRAG core only** — entity in, cited cross-civilizational contemporaries out. **This iteration runs fully on a local machine** — local embeddings, in-memory graph, and a local LLM (Ollama) for narration, all with zero-setup fallbacks. No cloud APIs. An evaluation harness is built alongside the engine so iterations are comparable from day one.

---

## 1. What v0 is (and isn't)

**v0 is** the smallest end-to-end slice that makes the architecture concrete: you give it an entity (e.g. `"Hagia Sophia"`), it locates that node, walks a small knowledge graph, and returns the cross-civilizational contemporaries plus a grounded, **cited** narrative — with per-step timing and token/cost tracing.

**v0 is not** the full product. Real photo ingestion, EXIF reading, the full identification cascade, and the iOS app are documented here as the *target* architecture but are deferred. v0 takes a resolved entity as input so the part that felt most abstract — the graph + retrieval + synthesis — is the part we build first.

---

## 2. Core principle: GraphRAG = assembly, not training

You do **not** train a model. You assemble existing pieces with Python glue:

1. **Data sources** (build the graph) — Wikidata SPARQL + museum open APIs.
2. **Graph store** (nodes + edges) — NetworkX in v0; Neo4j / Spanner Graph in production.
3. **Embedding model** (encode → vector) — used off-the-shelf, frozen. Inference, not training.
4. **Vector index** (nearest-neighbor over those vectors) — FAISS/Chroma → Vertex AI Vector Search.
5. **LLM** (narrate over retrieved facts) — only at the final step.

Three rules carried from the PRD (§9, §15):

- **KG-first, LLM second.** Every fact (dates, attributions, eras) comes from the structured KG. The LLM only narrates over retrieved facts and never invents them. Every claim is clickable to its source.
- **Division of labor — no monolithic "world-art model."** *Vision* models do perception/identification, the *knowledge graph* holds the world-art knowledge (it's a database, not a neural net), and the *LLM* does narration. The instinct to build "one model that looks at a photo and tells you everything" is exactly what we avoid — it's unverifiable and hallucinates.
- **Why this beats vanilla vector RAG here.** The core value ("same era, different civilization") is a *structured/graph query*, not a similarity match. Embeddings only find the entry node; the precise reasoning runs on exact graph edges.

---

## 3. End-to-end architecture (target)

Top-to-bottom flow. The **v0 boundary** is marked.

### Stage A — Ingest & Identify  *(deferred past v0)*

`photo → read EXIF → identification cascade → resolved entity (QID)`

- **Read EXIF (no AI):** capture **time** and **GPS** are read directly from photo metadata — not inferred by a model. Capture time ≠ the artwork's historical date (which comes from the KG once identified).
- **Identification cascade** — a *funnel*, cheapest + most reliable first, **stop as soon as confident**; each step narrows candidates for the next:
  1. **Label / placard OCR** — read the wall label (title, artist, date, accession #). The accession # is a near-direct key into the museum API. Highest-leverage, most reliable.
  2. **GPS geofence** — coordinates → "you're at the Met" → candidates shrink from millions to thousands (often resolves outdoor monuments outright).
  3. **Visual vector match** — embed the photo, nearest-neighbor against the pre-embedded catalog. Because geofence already narrowed the field, this competes against thousands, not millions.
  4. **Cross-reference & rank vs KG** — score candidates on date agreement, geofence consistency, ≥2-source agreement; pick top + confidence + method.
  5. **Selective cloud VLM** — only for low-confidence long tail; batched, opt-in, costs money.
- **Crop / ROI preprocessing** (inside step 3, before embedding): detect and crop the artwork so the messy user photo matches the *clean* catalog-image distribution. `bbox` (cheap) → `segmentation`/SAM (precise). Also handles multi-object photos (a wall of paintings → several boxes). Often run conditionally (try whole image first, crop on low confidence).

### Stage B — Stores

- **Knowledge Graph (Layer 1):** Wikidata + museum APIs. Universal, standalone value (cold-start solution).
- **Personal corpus (Layer 2):** each user photo is resolved *at ingestion* and stored locally as `Photo → entity → era`. "Your photos from the same era" is a structured filter over these stored tags, **not** a vector search.
- **Vector index:** catalog images embedded **offline, once, by us** (museums provide only raw images + metadata). **Iron rule:** catalog and query photos must use the *same* embedding model — vectors are only comparable in one shared space. You can only visually match entities you've embedded → candidate-index coverage drives long-tail accuracy.

### Stage C — RAG  *(this is v0)*

- **① Retrieve** — resolve the query to an entry node (vector nearest-neighbor), then **traverse the graph**: follow typed edges (`belongs_to_era`, `part_of_thread`, `located_in`) 1–3 hops, query-directed, to pull a relevant **subgraph**. Contemporaries = `|Δyear| ≤ window AND civilization ≠ self` (a temporal join).
- **② Augment** — assemble the retrieved facts into the LLM context **with citations**, kept *selective*. This indirectly controls cost: more context = more input tokens = slower + pricier.
- **③ Generate** — LLM writes the grounded, cited narrative. **Most expensive RAG step** (tokens/sec, cost-per-request); Retrieve and Augment are near-free.

---

## 4. Key concept clarifications (the backbone)

- **Embedding model vs embedding.** The *model* (CLIP, sentence-transformers) is the function; the *embedding* is its output — a fixed-length **vector** like `[0.02, -0.51, …]`. "Embed" = run the model = inference. All embeddings are vectors; not all vectors are embeddings.
- **Building a vector index ≠ training.** Encoding is inference over a frozen model (no weight updates). FAISS's `.train()` is k-means/quantization *calibration* over your vectors (no labels, no loss, no task) — closer to `StandardScaler.fit()` than to training a network.
- **Graph traversal traverses relationship edges**, walking outward from a start node a bounded number of hops — not scanning the whole graph. In code it's a Cypher query (Neo4j) / SPARQL (Wikidata) / adjacency lookup (NetworkX) — conceptually a multi-hop JOIN.

---

## 5. v0 scope detail

- **Domain slice:** monuments/sites across civilizations, ~450 BCE – 1650 CE, chosen for rich cross-civilizational contemporaries — e.g. **530s:** Hagia Sophia ‖ San Vitale ‖ Yungang Grottoes; **~700–800:** Dome of the Rock ‖ Borobudur ‖ Córdoba Mosque; **~1150:** Angkor Wat ‖ Chartres; **1420–1450:** Forbidden City ‖ Florence Duomo ‖ Machu Picchu.
- **Data:** `data/entities.json` — each node has `qid, label, description, year, civilization, location, threads, wikidata_url`. `data/anchors.json` — Chinese dynasties + European periods for **anchor projection** (`year ∈ period`). Refreshable via `scripts/fetch_wikidata.py` (a real SPARQL query).
- **Retrieval logic:** contemporaries by temporal window + different civilization; thread neighbors via shared `part_of_thread` edges; anchor projection by period lookup.
- **Synthesis:** strict-grounding prompt, cite each fact `[n]`. **Fully local + graceful:** if a local **Ollama** server is running → narrate with a local model (`OLLAMA_MODEL`, default `llama3.2`) and capture token usage; else → deterministic template synthesis. The demo always runs.
- **Vector entry-point:** sentence-transformers if installed; otherwise a fuzzy string-match fallback (so the repo runs with zero heavy deps).
- **Instrumentation:** per-step timing + LLM tokens and estimated cost printed as a trace table.

---

## 6. Artwork scope & the long-tail strategy

**The distribution is a power law (Zipf / Pareto).** Tourist attention concentrates on a tiny *head*: the Mona Lisa alone draws ~80% of the Louvre's visitors (~7M of 8.7M a year). A small set of globally iconic works accounts for most photos people actually take; everything else is a long, sparse *tail*. Serving that tail well is the classic **long-tail problem** (popularity bias).

**Sizing the head.** There is no authoritative "famous artworks" list, but proxies bound it: the standard survey textbooks each illustrate ~1,300 works (Gardner ≈ 1,306, Janson ≈ 1,326), so the strict cross-cultural canon is on the order of **1–2k unique works**, and the looser "tourists photograph it" envelope is **~10k**. Implication: a reference index of even ~1,500 canonical works already covers most real photos — v0's one-off index need not chase the whole of art history.

**Strategic consequence (matches PRD A1, §6, §11.3).** Cover the dense head **cheaply and reliably** with a pre-built, curated reference index; reserve the expensive cascade steps (OCR, geofence, VLM fallback) for the sparse tail. Always report identification hit-rate **split by fame**, never blended — the long-tail number is the make-or-break metric.

**Starting data for the head index.**
- *Monuments / sites* (current entities): Wikidata `P18` image → Wikimedia Commons — image **and** QID in one query, so the KG join is free. (Already the path `fetch_wikidata.py` uses.)
- *Artworks / objects* (when expanding): open-access museum APIs, mostly CC0 — Met, Smithsonian, Art Institute of Chicago, Cleveland; region-specific — Smithsonian National Museum of Asian Art (East Asia), Khalili / David Collection (Islamic), V&A / British Museum (South Asia), Met Ancient Americas.
- *Canon "reading lists"* per civilization (to decide *which* works are head, not to copy): Smarthistory (free, global, organized by region); survey series — Oxford History of Art, Thames & Hudson *World of Art*, Pelican History of Art; Gardner (now subtitled *A Global History*).

**Licensing policy — facts vs. expression.** Copyright protects *expression*, not *facts*. Curated sources are used only as a **reading list** to decide which works are canonical. Note Smarthistory is **CC BY-NC-SA** (non-commercial + share-alike), so its **text** is off-limits for a commercial product. Therefore: store only independently-sourced **facts** (Wikidata facts aren't copyrightable; the data is CC0) and **CC0 / public-domain images**; **generate all narrative ourselves** and never reuse placard or essay text; cross-reference ≥ 2 sources so the selection isn't a clone of one compilation (mind the EU *sui generis* database right); keep a per-entity `license` + `source` field. *This is not legal advice — get IP counsel before any commercial launch.*

---

## 7. Repo structure

```
atlas-graphrag-v0/
  README.md
  requirements.txt
  data/
    entities.json        # seed graph: real Wikidata QIDs, year, civilization, threads
    anchors.json         # anchor schemas (Chinese dynasties, European periods)
  atlas_graphrag/
    graph.py             # load JSON → NetworkX graph + traversal helpers
    retrieve.py          # vector/fuzzy entry-point + graph traversal → subgraph
    augment.py           # assemble grounded context + citation map
    generate.py          # LLM synthesis (local Ollama) w/ offline template fallback
    trace.py             # timing + token/cost instrumentation
  scripts/
    fetch_wikidata.py    # OPTIONAL: SPARQL to regenerate/expand entities.json
  demo.py                # CLI: python demo.py "Hagia Sophia"
```

Each module maps to one box in the system diagram — the code *is* the explanation.

---

## 8. Tech choices: v0 local → production (GCP)

| Component | v0 (local, ~free) | Production (GCP-native) |
| :-- | :-- | :-- |
| Graph store | NetworkX (in-memory) | Neo4j / Spanner Graph |
| Embedding model | sentence-transformers (optional) | Vertex AI Embeddings |
| Vector index | FAISS / fuzzy fallback | Vertex AI Vector Search |
| Image identify (VLM) | — (deferred) | Gemini Flash / on-device Moondream |
| Synthesis LLM | Ollama (local) / template | Gemini / Claude |
| Orchestration | plain Python | ADK (multi-agent: ReAct / self-reflection / hierarchical) |
| Serving | CLI | Cloud Run |

Going GCP-native (Vertex AI Vector Search + Gemini + Cloud Run + ADK) is deliberate: it matches the target Forward-Deployed / AI-Engineer JDs.

---

## 9. Cost & latency

Within RAG, **Generate dominates** both latency and dollars; Retrieve and Augment are effectively free. **Augment controls Generate cost** — retrieve tightly, don't dump the whole subgraph into context. Outside RAG, the other big cost center is the upstream **VLM identification** (especially the cloud-VLM fallback). Track "VLM identify" and "LLM generate" as the two separate budgets.

---

## 10. Open items & next steps

- **Long-tail (PRD A1):** candidate-index coverage is the real bottleneck — entities with no published image can't be visually matched. Measure split hit-rate by fame.
- **Fine-tuning embeddings:** only if measured recall is insufficient; exhaust cheaper wins first (better crop, OCR-first, broader catalog, hybrid keyword+vector).
- **Build order:** (1) this v0 GraphRAG core → (2) add a simplified image→entity front-end → (3) full pipeline.
- **Sibling extension:** the personal multimodal *life graph* (deferred) reuses this exact engine — one engine, two demos.

---

## Appendix — How v0 maps to the target JD

- *"pipelines for structured and unstructured data using vector databases and RAG-like architectures"* → the whole engine (KG + vector index + GraphRAG).
- *"multi-agent systems (LangGraph, CrewAI, ADK) and patterns (ReAct, self-reflection, hierarchical delegation)"* → the identification cascade rebuilt as an ADK agent; ReAct = confidence-driven tool loop, self-reflection = ≥2-source verification, hierarchical delegation = orchestrator → OCR/geofence/VLM/KG sub-agents.
- *"LLM native metrics (tokens/sec, cost-per-request), state management, granular tracing"* → the `trace.py` instrumentation.
- *"architecting AI systems on GCP"* → the production column in §8.
