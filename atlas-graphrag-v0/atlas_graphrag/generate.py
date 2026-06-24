"""Stage C / step 3: synthesize a grounded, cited narrative. Fully local.

Backends (tried in order):
  1. MLX (Apple Silicon native, fastest on Mac)
  2. Ollama (local LLM server)
  3. Deterministic template (zero-dep fallback)

Every sentence is built only from the retrieved facts — the model is told
never to add new facts, and eval/run_eval.py checks that it didn't.
"""
import json
import os
import urllib.request

SYSTEM_BASIC = (
    "You are Atlas. Using ONLY the facts provided, write a short, vivid "
    "'Where You Stood' paragraph (<= 110 words) for a traveler who photographed "
    "the FOCUS site. Surface 1-2 cross-civilizational contemporaries to spark an "
    "'oh!' moment. Keep each citation marker [n] attached to its fact. Do NOT "
    "introduce any name, date, or place that is not in the facts."
)

SYSTEM_RAG = (
    "You are Atlas, a cross-civilizational history narrator. A traveler has "
    "photographed the FOCUS site. Using the retrieved text and facts below, "
    "write a vivid 'Where You Stood' passage (150-250 words) that:\n"
    "1. Grounds the traveler at the FOCUS site with a specific architectural or "
    "historical detail from the retrieved text.\n"
    "2. Draws a surprising, concrete comparison with 1-2 contemporaries — not "
    "just 'they were built at the same time' but HOW they differ (construction "
    "technique, purpose, cultural meaning) using details from the text.\n"
    "3. Keeps every claim traceable: attach [n] citation markers to facts.\n"
    "4. Do NOT invent facts, dates, or details not present in the provided text.\n"
    "Write in second person ('You stood at...'). Be specific and vivid, not generic."
)

DEFAULT_MLX_MODEL = "mlx-community/Llama-3.2-3B-Instruct-4bit"


def _mlx(context, model_name, system=None):
    """Generate using MLX on Apple Silicon."""
    from mlx_lm import load, generate

    system = system or SYSTEM_BASIC
    model, tokenizer = load(model_name)

    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": f"FACTS:\n{context}\n\nParagraph:"},
    ]
    prompt = tokenizer.apply_chat_template(messages, add_generation_prompt=True)
    if isinstance(prompt, list):
        prompt = tokenizer.decode(prompt)

    response = generate(
        model, tokenizer, prompt=prompt,
        max_tokens=512, verbose=False,
    )
    return response.strip(), {"prompt_tokens": len(prompt.split()), "gen_tokens": len(response.split())}


def _ollama(context, model, host, system=None):
    system = system or SYSTEM_BASIC
    prompt = f"{system}\n\nFACTS:\n{context}\n\nParagraph:"
    body = json.dumps({"model": model, "prompt": prompt, "stream": False}).encode()
    req = urllib.request.Request(
        f"{host}/api/generate", data=body, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read())
    return data.get("response", "").strip(), data


def _template(subgraph):
    e = subgraph["entity"]
    yr = f"{abs(e['year'])} {'BCE' if e['year'] < 0 else 'CE'}"
    parts = [f'You stood at {e["label"]} [1] -- raised around {yr} in the {e["civilization"]} world.']
    cs = subgraph["contemporaries"]
    if cs:
        names = " and ".join(f'{c["label"]} [{i + 2}]' for i, c in enumerate(cs[:2]))
        parts.append(
            f"When it rose, other civilizations were building {names} at almost the "
            f"same moment in history."
        )
    return " ".join(parts)


def synthesize(context, subgraph, prefer_llm=True, rag_mode=False):
    """Return (narrative, meta). meta = {backend, tokens}.

    Tries MLX first (fastest on Apple Silicon), then Ollama, then template.
    """
    system = SYSTEM_RAG if rag_mode else SYSTEM_BASIC

    if prefer_llm:
        # Try MLX first
        mlx_model = os.environ.get("MLX_MODEL", DEFAULT_MLX_MODEL)
        try:
            text, raw = _mlx(context, mlx_model, system=system)
            if text:
                tokens = raw.get("prompt_tokens", 0) + raw.get("gen_tokens", 0)
                return text, {"backend": f"mlx:{mlx_model}", "tokens": tokens}
        except Exception:
            pass

        # Try Ollama
        ollama_model = os.environ.get("OLLAMA_MODEL", "llama3.2")
        host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
        try:
            text, raw = _ollama(context, ollama_model, host, system=system)
            if text:
                tokens = raw.get("prompt_eval_count", 0) + raw.get("eval_count", 0)
                return text, {"backend": f"ollama:{ollama_model}", "tokens": tokens}
        except Exception:
            pass

    return _template(subgraph), {"backend": "template (offline)", "tokens": 0}
