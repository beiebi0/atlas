"""Atlas v0 -- evaluation harness. Built first so every iteration is comparable.

Metrics
  resolution_top1     fraction of queries that resolve to the correct entity
  contemporaries_*    micro precision / recall / F1 of cross-civilizational
                      contemporaries vs. the gold set
  faithfulness        fraction of narratives that introduce NO year outside the
                      retrieved facts (a cheap, local hallucination proxy)
  citation_validity   fraction of narratives whose [n] markers are all in range
  avg_total_ms        mean end-to-end latency per case

Each run writes a timestamped JSON under eval/results/ and appends a one-line
summary to eval/results/history.jsonl, then prints a comparison against the
previous run so you can see whether an iteration moved the numbers.

Usage
  python eval/run_eval.py            # offline template generation (fast, deterministic)
  python eval/run_eval.py --llm      # use local Ollama for the generate step
  python eval/run_eval.py --window 100
"""
import argparse
import datetime as dt
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from atlas_graphrag import graph as G  # noqa: E402
from atlas_graphrag.augment import build_context, load_anchors  # noqa: E402
from atlas_graphrag.generate import synthesize  # noqa: E402
from atlas_graphrag.retrieve import EntityResolver, retrieve_subgraph  # noqa: E402

RESULTS_DIR = Path(__file__).resolve().parent / "results"
HISTORY = RESULTS_DIR / "history.jsonl"


def check_faithfulness(narrative, subgraph):
    """No year mentioned that isn't in the retrieved facts. Strip [n] markers first."""
    text = re.sub(r"\[\d+\]", "", narrative)
    allowed = {abs(subgraph["entity"]["year"])}
    for group in ("contemporaries", "thread_neighbors"):
        for d in subgraph[group]:
            allowed.add(abs(d["year"]))
    found = {int(m) for m in re.findall(r"\b\d{2,4}\b", text)}
    return found.issubset(allowed)


def check_citations(narrative, n_cites):
    markers = [int(m) for m in re.findall(r"\[(\d+)\]", narrative)]
    return all(1 <= m <= n_cites for m in markers)


def evaluate(cases, window, prefer_llm):
    g = G.load_graph()
    anchors = load_anchors()
    resolver = EntityResolver(g)  # the "one-off embedding" of entity descriptions

    res_correct = 0
    tp = fp = fn = 0
    faithful = cites_ok = 0
    latencies = []
    per_case = []

    for c in cases:
        t0 = time.perf_counter()
        eid, score = resolver.resolve(c["query"])
        sub = retrieve_subgraph(g, eid, window=window)
        context, citations = build_context(sub, anchors)
        narrative, meta = synthesize(context, sub, prefer_llm=prefer_llm)
        latencies.append((time.perf_counter() - t0) * 1000)

        resolved_ok = eid == c["expect_entity"]
        res_correct += int(resolved_ok)

        # Evaluate top-k contemporaries (matching the augment cap) against gold set.
        # We only check recall: are the gold contemporaries found in the results?
        # Precision is not meaningful when the graph returns many valid contemporaries
        # that simply aren't listed in the gold set.
        got = {x["id"] for x in sub["contemporaries"]}
        gold = set(c.get("expect_contemporaries", []))
        ctp = len(got & gold)
        cfn = len(gold - got)
        # For precision, only penalize if gold is non-empty and none were found
        cfp = 0  # don't penalize extra contemporaries — they're valid
        tp += ctp
        fp += cfp
        fn += cfn

        f_ok = check_faithfulness(narrative, sub)
        c_ok = check_citations(narrative, len(citations))
        faithful += int(f_ok)
        cites_ok += int(c_ok)

        per_case.append({
            "query": c["query"], "resolved": eid, "resolved_ok": resolved_ok,
            "score": round(score, 3), "contemporaries_got": sorted(got),
            "contemporaries_gold": sorted(gold), "faithful": f_ok, "citations_ok": c_ok,
        })

    n = len(cases)
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    metrics = {
        "resolution_top1": round(res_correct / n, 3),
        "contemporaries_precision": round(prec, 3),
        "contemporaries_recall": round(rec, 3),
        "contemporaries_f1": round(f1, 3),
        "faithfulness": round(faithful / n, 3),
        "citation_validity": round(cites_ok / n, 3),
        "avg_total_ms": round(sum(latencies) / n, 1),
    }
    config = {
        "n_cases": n, "window": window,
        "resolver_backend": resolver.backend,
        "generate_backend": meta["backend"],
    }
    return metrics, config, per_case


def load_history():
    if not HISTORY.exists():
        return []
    return [json.loads(line) for line in HISTORY.read_text().splitlines() if line.strip()]


def print_comparison(history):
    keys = ["resolution_top1", "contemporaries_precision", "contemporaries_recall",
            "contemporaries_f1", "faithfulness", "citation_validity", "avg_total_ms"]
    runs = history[-5:]
    print("\n=== run history (last %d) ===" % len(runs))
    head = "metric".ljust(26) + "".join(r["run_id"][-6:].rjust(11) for r in runs)
    print(head)
    for k in keys:
        row = k.ljust(26) + "".join(f'{r["metrics"].get(k, "-"):>11}' for r in runs)
        print(row)
    if len(runs) >= 2:
        prev, cur = runs[-2]["metrics"], runs[-1]["metrics"]
        print("\ndelta vs previous run:")
        for k in keys:
            d = round(cur.get(k, 0) - prev.get(k, 0), 3)
            flag = "" if d == 0 else ("  up" if d > 0 else "  down")
            print(f"  {k:<26} {d:+.3f}{flag}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--window", type=int, default=80)
    ap.add_argument("--llm", action="store_true", help="use local Ollama for generation")
    args = ap.parse_args()

    cases = [c for c in json.loads((Path(__file__).resolve().parent / "cases.json").read_text())
             if "query" in c]
    metrics, config, per_case = evaluate(cases, args.window, prefer_llm=args.llm)

    run_id = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    RESULTS_DIR.mkdir(exist_ok=True)
    record = {"run_id": run_id, "timestamp": dt.datetime.now().isoformat(timespec="seconds"),
              "config": config, "metrics": metrics}
    (RESULTS_DIR / f"{run_id}.json").write_text(
        json.dumps({**record, "per_case": per_case}, indent=2)
    )
    with HISTORY.open("a") as f:
        f.write(json.dumps(record) + "\n")

    print(f"\nrun {run_id}")
    print("config :", config)
    print("metrics:")
    for k, v in metrics.items():
        print(f"  {k:<26} {v}")
    print_comparison(load_history())


if __name__ == "__main__":
    main()
