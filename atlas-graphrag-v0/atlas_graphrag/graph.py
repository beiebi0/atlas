"""Stage B + traversal: load the knowledge graph and walk it.

The graph has three node types:
  - Entity   (monuments/artworks) — from entities_verified.json
  - Thread   (thematic lenses)    — from entity "threads" fields
  - Style    (architectural styles, architects, etc.) — from relationships.json

Edge types:
  - entity  --part_of_thread-->  thread
  - entity  --architect-->       style node
  - entity  --architectural_style--> style node
  - entity  --influenced_by-->   style node
  - entity  --material-->        style node

"Same-era contemporaries" is deliberately NOT an edge walk — it is a temporal
filter over node attributes (see retrieve.py), exactly as a real GraphRAG would
express it as a structured query rather than a similarity match.
"""
import json
from pathlib import Path

import networkx as nx

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Relationship types that create graph edges (shared nodes enable traversal).
# heritage_designation and part_of are metadata, not useful for traversal.
EDGE_RELATIONS = {"architect", "architectural_style", "influenced_by", "movement"}


def load_graph(entities_path=None, relationships_path=None):
    """Load the knowledge graph from verified entities + Wikidata relationships.

    Falls back to the original entities.json if verified data is not available.
    """
    if entities_path:
        epath = Path(entities_path)
    elif (DATA_DIR / "entities_verified.json").exists():
        epath = DATA_DIR / "entities_verified.json"
    else:
        epath = DATA_DIR / "entities.json"

    rpath = Path(relationships_path) if relationships_path else DATA_DIR / "relationships.json"

    records = json.loads(epath.read_text(encoding="utf-8"))
    g = nx.Graph()

    # Add entity nodes + thread edges
    for e in records:
        g.add_node(e["id"], kind="entity", **e)
        for thread in e.get("threads", []):
            tnode = f"thread:{thread}"
            if not g.has_node(tnode):
                g.add_node(tnode, kind="thread", label=thread)
            g.add_edge(e["id"], tnode, rel="part_of_thread")

    # Add relationship edges from Wikidata
    if rpath.exists():
        rels = json.loads(rpath.read_text(encoding="utf-8"))
        for r in rels:
            if r["relation"] not in EDGE_RELATIONS:
                continue
            source = r["source"]
            if source not in g:
                continue
            target_label = r["target_label"]
            tnode = f"{r['relation']}:{target_label}"
            if not g.has_node(tnode):
                g.add_node(tnode, kind=r["relation"], label=target_label)
            g.add_edge(source, tnode, rel=r["relation"])

    return g


def entities(g):
    return [n for n, d in g.nodes(data=True) if d.get("kind") == "entity"]


def get_entity(g, eid):
    d = g.nodes[eid]
    if d.get("kind") != "entity":
        raise KeyError(f"{eid} is not an entity node")
    return dict(d)


def thread_neighbors(g, eid):
    """Walk entity -> thread -> other entities. Returns {entity_id: [threads]}."""
    out = {}
    for tnode in g.neighbors(eid):
        if g.nodes[tnode].get("kind") != "thread":
            continue
        thread = g.nodes[tnode]["label"]
        for other in g.neighbors(tnode):
            if other == eid or g.nodes[other].get("kind") != "entity":
                continue
            out.setdefault(other, []).append(thread)
    return out


def style_neighbors(g, eid):
    """Walk entity -> style/architect -> other entities sharing that attribute.

    Returns {entity_id: [(relation, label), ...]}.
    """
    out = {}
    for tnode in g.neighbors(eid):
        node_kind = g.nodes[tnode].get("kind", "")
        if node_kind not in EDGE_RELATIONS:
            continue
        label = g.nodes[tnode]["label"]
        for other in g.neighbors(tnode):
            if other == eid or g.nodes[other].get("kind") != "entity":
                continue
            out.setdefault(other, []).append((node_kind, label))
    return out


def graph_stats(g):
    """Return a summary dict of graph composition."""
    kinds = {}
    for _, d in g.nodes(data=True):
        k = d.get("kind", "unknown")
        kinds[k] = kinds.get(k, 0) + 1
    rel_types = {}
    for _, _, d in g.edges(data=True):
        r = d.get("rel", "unknown")
        rel_types[r] = rel_types.get(r, 0) + 1
    return {"nodes": dict(kinds), "edges": dict(rel_types), "total_nodes": g.number_of_nodes(), "total_edges": g.number_of_edges()}
