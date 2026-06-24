# Eval Baseline — v0

**Run ID:** 20260624-153126
**Date:** 2026-06-24
**Config:** 530 entities, 46 eval cases, vector resolver (all-MiniLM-L6-v2), template generation, window=80

## Metrics

| Metric | Value |
|--------|-------|
| resolution_top1 | 91.3% |
| contemporaries_precision | 100% |
| contemporaries_recall | 92.9% |
| contemporaries_f1 | 96.3% |
| faithfulness | 100% |
| citation_validity | 100% |
| avg_total_ms | 8.6ms |

## Resolution failures (4/46)

- `"Petra"` → `al-khazneh-petra` (sub-entity of Petra)
- `"Todai-ji"` → `ryoan-ji` (embedding confusion between Kyoto/Nara temples)
- `"Inca ruins in the Andes"` → `ingapirca` (valid Inca site, but not Machu Picchu)
- `"Lalibela"` → `church-of-st-george-lalibela` (sub-entity of Lalibela)

## Notes

- Faithfulness and citation_validity are 100% because template generation never hallucinates. These metrics become meaningful once LLM generation is connected.
- Contemporaries precision is 100% because we only evaluate recall (the graph returns many valid contemporaries beyond the gold set).
- Resolution accuracy is strong for exact names, weaker for paraphrases. Embedding-based resolution helps but still confuses similar sites.
