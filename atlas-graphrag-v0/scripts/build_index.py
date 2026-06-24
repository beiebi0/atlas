"""Build a FAISS vector index from the Wikipedia text corpus.

Chunks each entity's text into passages, embeds them with sentence-transformers,
and builds a FAISS index for semantic retrieval.

Output:
  data/chunks.json    — chunked text with metadata
  data/index.faiss    — FAISS vector index
  data/index_meta.json — index metadata (model name, chunk count, etc.)

Usage:
    python scripts/build_index.py
    python scripts/build_index.py --model all-MiniLM-L6-v2  # default
    python scripts/build_index.py --chunk-size 300 --overlap 50
"""
import argparse
import json
import time
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parent.parent
CORPUS = ROOT / "data" / "corpus.json"
CHUNKS_PATH = ROOT / "data" / "chunks.json"
INDEX_PATH = ROOT / "data" / "index.faiss"
META_PATH = ROOT / "data" / "index_meta.json"


def chunk_text(text, chunk_size=300, overlap=50):
    """Split text into overlapping word-level chunks."""
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunk = " ".join(words[start:end])
        if len(chunk.strip()) > 20:  # skip tiny fragments
            chunks.append(chunk)
        if end >= len(words):
            break
        start = end - overlap
    return chunks


def main():
    ap = argparse.ArgumentParser(description="Build FAISS vector index from corpus")
    ap.add_argument("--model", default="all-MiniLM-L6-v2", help="Sentence-transformer model")
    ap.add_argument("--chunk-size", type=int, default=300, help="Words per chunk")
    ap.add_argument("--overlap", type=int, default=50, help="Word overlap between chunks")
    args = ap.parse_args()

    # Load corpus
    corpus = json.loads(CORPUS.read_text(encoding="utf-8"))
    print(f"Loaded {len(corpus)} corpus entries", flush=True)

    # Chunk
    print(f"Chunking (size={args.chunk_size}, overlap={args.overlap})...", flush=True)
    chunks = []
    for entry in corpus:
        text_chunks = chunk_text(entry["text"], args.chunk_size, args.overlap)
        for i, chunk in enumerate(text_chunks):
            chunks.append({
                "id": entry["id"],
                "qid": entry["qid"],
                "label": entry["label"],
                "chunk_index": i,
                "text": chunk,
                "url": entry.get("url", ""),
            })

    print(f"  {len(chunks)} chunks from {len(corpus)} entities", flush=True)
    print(f"  avg {len(chunks) / len(corpus):.1f} chunks per entity", flush=True)

    # Save chunks
    CHUNKS_PATH.write_text(json.dumps(chunks, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"  wrote {CHUNKS_PATH}", flush=True)

    # Embed
    print(f"\nLoading model: {args.model}...", flush=True)
    model = SentenceTransformer(args.model)

    print(f"Embedding {len(chunks)} chunks...", flush=True)
    t0 = time.time()
    texts = [c["text"] for c in chunks]
    embeddings = model.encode(texts, show_progress_bar=True, normalize_embeddings=True)
    elapsed = time.time() - t0
    print(f"  done in {elapsed:.1f}s ({len(chunks) / elapsed:.0f} chunks/sec)", flush=True)

    # Build FAISS index
    dim = embeddings.shape[1]
    print(f"\nBuilding FAISS index (dim={dim})...", flush=True)
    index = faiss.IndexFlatIP(dim)  # inner product = cosine sim for normalized vectors
    index.add(embeddings.astype(np.float32))
    print(f"  index size: {index.ntotal} vectors", flush=True)

    # Save
    faiss.write_index(index, str(INDEX_PATH))
    print(f"  wrote {INDEX_PATH}", flush=True)

    meta = {
        "model": args.model,
        "dim": dim,
        "n_chunks": len(chunks),
        "n_entities": len(corpus),
        "chunk_size": args.chunk_size,
        "overlap": args.overlap,
    }
    META_PATH.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"  wrote {META_PATH}", flush=True)

    # Quick sanity test
    print("\n=== Sanity test ===", flush=True)
    test_queries = [
        "Byzantine dome architecture Constantinople",
        "Inca stone masonry earthquake resistant",
        "Ottoman imperial palace courtyards",
    ]
    for q in test_queries:
        qvec = model.encode([q], normalize_embeddings=True).astype(np.float32)
        scores, indices = index.search(qvec, 3)
        print(f'\n  "{q}"', flush=True)
        for score, idx in zip(scores[0], indices[0]):
            c = chunks[idx]
            print(f"    [{score:.3f}] {c['label']} (chunk {c['chunk_index']}): {c['text'][:80]}...", flush=True)


if __name__ == "__main__":
    main()
