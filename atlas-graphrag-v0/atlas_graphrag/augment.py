"""Stage C / step 2: assemble grounded context + citations from the subgraph.

Two modes:
  - build_context(): structured facts only (fast, no vector search)
  - build_rag_context(): structured facts + retrieved Wikipedia text (full RAG)

Selective by design: we feed the generator ONLY the retrieved facts, each
tagged with a citation index that points back to its source. Keeping this
block tight is what controls Generate cost -- fewer input tokens.
"""
import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def load_anchors(path=None):
    p = Path(path) if path else DATA_DIR / "anchors.json"
    return json.loads(p.read_text(encoding="utf-8"))


def anchor_projection(year, anchors):
    out = {}
    for schema in anchors:
        for p in schema["periods"]:
            if p["start"] <= year <= p["end"]:
                out[schema["name"]] = p["name"]
                break
    return out


def fmt_year(y):
    return f"{abs(y)} {'BCE' if y < 0 else 'CE'}"


def build_context(subgraph, anchors, max_contemporaries=8, max_thread_neighbors=6):
    """Return (context_text, citations) where citations is a 1-based list.

    Caps contemporaries and thread neighbors to keep the context tight.
    Contemporaries are already sorted by |delta| (closest in time first).
    """
    e = subgraph["entity"]
    cites = []

    def cite(d):
        cites.append({"label": d["label"], "url": d.get("wikidata_url", "")})
        return len(cites)

    lines = []
    n = cite(e)
    lines.append(
        f'FOCUS: {e["label"]} -- built {fmt_year(e["year"])}, {e["civilization"]}, '
        f'{e.get("location", "")}. [{n}]'
    )

    proj = anchor_projection(e["year"], anchors)
    if proj:
        lines.append("ANCHOR: " + "; ".join(f"{k}: {v}" for k, v in proj.items()))

    contemporaries = subgraph["contemporaries"][:max_contemporaries]
    if contemporaries:
        total = len(subgraph["contemporaries"])
        header = "CROSS-CIVILIZATIONAL CONTEMPORARIES (built nearby in time, different civilization):"
        if total > max_contemporaries:
            header += f" (showing {max_contemporaries} of {total})"
        lines.append(header)
        for c in contemporaries:
            n = cite(c)
            lines.append(f'  - {c["label"]} -- {fmt_year(c["year"])}, {c["civilization"]} [{n}]')

    thread_neighbors = subgraph["thread_neighbors"][:max_thread_neighbors]
    if thread_neighbors:
        total = len(subgraph["thread_neighbors"])
        header = "SHARED-THREAD WORKS:"
        if total > max_thread_neighbors:
            header += f" (showing {max_thread_neighbors} of {total})"
        lines.append(header)
        for t in thread_neighbors:
            n = cite(t)
            lines.append(f'  - {t["label"]} ({", ".join(t["shared"])}) [{n}]')

    return "\n".join(lines), cites


def build_rag_context(subgraph, anchors, retriever, max_contemporaries=5,
                      max_thread_neighbors=4, max_text_chars=800):
    """Build context with retrieved Wikipedia text for full RAG.

    Fetches text passages for the focus entity and its top contemporaries,
    adding depth that the structured fields alone can't provide.

    Returns (context_text, citations).
    """
    e = subgraph["entity"]
    cites = []

    def cite(label, url=""):
        cites.append({"label": label, "url": url})
        return len(cites)

    lines = []

    # Focus entity — structured facts
    n = cite(e["label"], e.get("wikidata_url", ""))
    lines.append(
        f'FOCUS: {e["label"]} -- built {fmt_year(e["year"])}, {e["civilization"]}, '
        f'{e.get("location", "")}. [{n}]'
    )

    proj = anchor_projection(e["year"], anchors)
    if proj:
        lines.append("ANCHOR: " + "; ".join(f"{k}: {v}" for k, v in proj.items()))

    # Retrieve text for focus + top contemporaries
    contemporaries = subgraph["contemporaries"][:max_contemporaries]
    entity_ids = [e["id"]] + [c["id"] for c in contemporaries]
    retrieved = retriever.search_for_entities(entity_ids)

    # Focus entity text
    if e["id"] in retrieved:
        text = retrieved[e["id"]]["text"][:max_text_chars]
        url = retrieved[e["id"]].get("url", "")
        n = cite(f'{e["label"]} (Wikipedia)', url)
        lines.append(f"\nABOUT {e['label'].upper()}:")
        lines.append(f"  {text} [{n}]")

    # Contemporaries with text
    if contemporaries:
        total = len(subgraph["contemporaries"])
        header = "\nCROSS-CIVILIZATIONAL CONTEMPORARIES:"
        if total > max_contemporaries:
            header += f" (showing {max_contemporaries} of {total})"
        lines.append(header)

        for c in contemporaries:
            n = cite(c["label"], c.get("wikidata_url", ""))
            lines.append(
                f'  - {c["label"]} -- {fmt_year(c["year"])}, {c["civilization"]} [{n}]'
            )
            # Add retrieved text for this contemporary
            if c["id"] in retrieved:
                text = retrieved[c["id"]]["text"][:max_text_chars]
                url = retrieved[c["id"]].get("url", "")
                tn = cite(f'{c["label"]} (Wikipedia)', url)
                lines.append(f"    {text} [{tn}]")

    # Thread neighbors (compact, no text)
    thread_neighbors = subgraph["thread_neighbors"][:max_thread_neighbors]
    if thread_neighbors:
        total = len(subgraph["thread_neighbors"])
        header = "\nSHARED-THREAD WORKS:"
        if total > max_thread_neighbors:
            header += f" (showing {max_thread_neighbors} of {total})"
        lines.append(header)
        for t in thread_neighbors:
            n = cite(t["label"], t.get("wikidata_url", ""))
            lines.append(f'  - {t["label"]} ({", ".join(t["shared"])}) [{n}]')

    return "\n".join(lines), cites
