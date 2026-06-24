"""Atlas v0 -- GraphRAG demo. Runs fully locally.

    python demo.py "Hagia Sophia"                    # basic mode (structured facts only)
    python demo.py "Hagia Sophia" --rag               # full RAG (graph + vector retrieval)
    python demo.py "Angkor Wat" --rag --no-llm         # RAG context without LLM generation
    python demo.py "Forbidden City" --window 100       # wider contemporary window
"""
import argparse

from atlas_graphrag import graph as G
from atlas_graphrag.augment import build_context, build_rag_context, load_anchors
from atlas_graphrag.generate import synthesize
from atlas_graphrag.retrieve import EntityResolver, retrieve_subgraph
from atlas_graphrag.trace import Tracer


def main():
    ap = argparse.ArgumentParser(description="Atlas v0 GraphRAG demo")
    ap.add_argument("query", nargs="?", default="Hagia Sophia")
    ap.add_argument("--window", type=int, default=80, help="contemporary year window")
    ap.add_argument("--no-llm", action="store_true", help="skip local LLM, use template")
    ap.add_argument("--rag", action="store_true", help="full RAG: graph + vector retrieval")
    args = ap.parse_args()

    tr = Tracer()
    with tr.step("load graph"):
        g = G.load_graph()
        anchors = load_anchors()

    retriever = None
    if args.rag:
        with tr.step("load vector index"):
            from atlas_graphrag.search import TextRetriever
            retriever = TextRetriever()

    with tr.step("resolve (entry node)"):
        resolver = EntityResolver(g)
        eid, score = resolver.resolve(args.query)
    with tr.step("retrieve (graph traversal)"):
        sub = retrieve_subgraph(g, eid, window=args.window)

    if args.rag and retriever:
        with tr.step("augment (graph + vector RAG)"):
            context, cites = build_rag_context(sub, anchors, retriever)
        with tr.step("generate (synthesis)"):
            narrative, meta = synthesize(
                context, sub, prefer_llm=not args.no_llm, rag_mode=True
            )
            tr.meta = meta
    else:
        with tr.step("augment (context + cites)"):
            context, cites = build_context(sub, anchors)
        with tr.step("generate (synthesis)"):
            narrative, meta = synthesize(context, sub, prefer_llm=not args.no_llm)
            tr.meta = meta

    e = sub["entity"]
    print(f'\nQuery: "{args.query}"')
    print(
        f'Resolved -> {e["label"]} ({e["civilization"]}, {e["year"]})  '
        f"[{resolver.backend}, score {score:.2f}]"
    )
    print("\n- retrieved subgraph -")
    print(context)
    print("\n- Where You Stood -")
    print(narrative)
    print("\n- sources -")
    for i, c in enumerate(cites, 1):
        print(f"  [{i}] {c['label']}: {c['url']}")
    tr.report()


if __name__ == "__main__":
    main()
