"""Vector retrieval over the Wikipedia text corpus using FAISS.

Loads the pre-built FAISS index and chunk metadata, embeds a query,
and returns the top-k most relevant text passages. Used by augment.py
to add retrieved text to the LLM context alongside graph facts.
"""
import json
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


class TextRetriever:
    def __init__(self, model_name=None):
        meta_path = DATA_DIR / "index_meta.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        self.model_name = model_name or meta["model"]

        self._model = SentenceTransformer(self.model_name)
        self._index = faiss.read_index(str(DATA_DIR / "index.faiss"))
        self._chunks = json.loads((DATA_DIR / "chunks.json").read_text(encoding="utf-8"))

    def search(self, query, top_k=5, entity_ids=None):
        """Search for relevant text chunks.

        Args:
            query: free-text query string
            top_k: number of chunks to return
            entity_ids: if set, only return chunks from these entity IDs

        Returns:
            list of {id, label, text, score, url, chunk_index}
        """
        qvec = self._model.encode([query], normalize_embeddings=True).astype(np.float32)

        # Search more than top_k if filtering by entity_ids, to ensure enough results
        search_k = top_k * 5 if entity_ids else top_k
        scores, indices = self._index.search(qvec, min(search_k, self._index.ntotal))

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0:
                continue
            chunk = self._chunks[idx]
            if entity_ids and chunk["id"] not in entity_ids:
                continue
            results.append({
                "id": chunk["id"],
                "label": chunk["label"],
                "text": chunk["text"],
                "score": float(score),
                "url": chunk.get("url", ""),
                "chunk_index": chunk["chunk_index"],
            })
            if len(results) >= top_k:
                break

        return results

    def search_for_entities(self, entity_ids, top_k_per_entity=1):
        """Retrieve the most relevant chunk for each entity ID.

        Useful for pulling text about specific graph-selected entities
        (e.g., the focus entity and its contemporaries).
        """
        results = {}
        for eid in entity_ids:
            # Find chunks belonging to this entity
            matching = [
                (i, c) for i, c in enumerate(self._chunks) if c["id"] == eid
            ]
            if not matching:
                continue
            # Just take the first chunk (intro paragraph) for each entity
            idx, chunk = matching[0]
            results[eid] = {
                "id": chunk["id"],
                "label": chunk["label"],
                "text": chunk["text"],
                "url": chunk.get("url", ""),
                "chunk_index": chunk["chunk_index"],
            }
        return results
