"""Stage C / step 1: resolve the query to an entry node, then traverse.

Entry-point resolution uses a real embedding model (sentence-transformers)
when it is installed -- the query and the entity descriptions go through the
SAME model and nearest cosine wins. With no model installed it falls back to
fuzzy string matching, so the repo runs with zero heavy dependencies. Either
way the precise work (contemporaries, threads) is done by graph / structured
queries, not by vectors.
"""
import difflib

from . import graph as G


class EntityResolver:
    def __init__(self, g):
        self.g = g
        self.ids = G.entities(g)
        self.texts = [self._text(i) for i in self.ids]
        self.backend = "fuzzy"
        self._model = None
        try:
            from sentence_transformers import SentenceTransformer
            import numpy as np

            self._np = np
            self._model = SentenceTransformer("all-MiniLM-L6-v2")
            self._emb = self._model.encode(self.texts, normalize_embeddings=True)
            self.backend = "vector (all-MiniLM-L6-v2)"
        except Exception:
            self._model = None  # stay on fuzzy fallback

    def _text(self, eid):
        d = self.g.nodes[eid]
        return f'{d["label"]}. {d.get("description", "")}'

    def resolve(self, query):
        """Return (entity_id, score)."""
        if self._model is not None:
            qv = self._model.encode([query], normalize_embeddings=True)[0]
            sims = self._emb @ qv
            idx = int(self._np.argmax(sims))
            return self.ids[idx], float(sims[idx])

        best, score = None, 0.0
        ql = query.lower()
        for eid, txt in zip(self.ids, self.texts):
            s = difflib.SequenceMatcher(None, ql, txt.lower()).ratio()
            label = self.g.nodes[eid]["label"].lower()
            if ql in label or label in ql:
                s = max(s, 0.95)
            # token-overlap nudge so paraphrases have a chance on the fallback
            q_tokens = set(ql.split())
            overlap = len(q_tokens & set(txt.lower().split())) / max(len(q_tokens), 1)
            s = max(s, 0.4 + 0.5 * overlap if overlap else s)
            if s > score:
                best, score = eid, s
        return best, score


def retrieve_subgraph(g, eid, window=80):
    """Traverse from the entry node and return the relevant subgraph."""
    e = G.get_entity(g, eid)
    year, civ = e["year"], e["civilization"]

    contemporaries = []
    for other in G.entities(g):
        if other == eid:
            continue
        od = g.nodes[other]
        if abs(od["year"] - year) <= window and od["civilization"] != civ:
            contemporaries.append((other, od["year"] - year))
    contemporaries.sort(key=lambda x: abs(x[1]))

    tneigh = G.thread_neighbors(g, eid)
    return {
        "entity": e,
        "contemporaries": [dict(g.nodes[o], delta=d) for o, d in contemporaries],
        "thread_neighbors": [dict(g.nodes[o], shared=sh) for o, sh in tneigh.items()],
        "threads": e.get("threads", []),
    }
