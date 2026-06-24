"""Atlas v0 — a minimal, fully-local GraphRAG engine.

Pipeline (see ../atlas-graphrag-v0-design.md):
    resolve (vector/fuzzy entry node)
      -> retrieve (graph traversal -> subgraph)
      -> augment  (grounded context + citations)
      -> generate (local LLM or template, cited)
"""
__version__ = "0.1.0"
