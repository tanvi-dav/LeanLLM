"""Shared helpers: model calls, the judge, the rules router, the privacy check and embeddings."""
import json
import os
import re
import time

import requests

import config


# ---------------------------------------------------------------- API keys
def get_key(name):
    """Reads an API key from keys.txt in this folder (or from an environment variable of the same name)."""
    if os.environ.get(name):
        return os.environ[name].strip()
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "keys.txt")
    if os.path.exists(path):
        with open(path, encoding="utf-8-sig") as f:
            for line in f:
                if "=" in line and line.split("=", 1)[0].strip() == name:
                    value = line.split("=", 1)[1].strip().strip('"').strip("'")
                    if value and not value.lower().startswith("paste"):
                        return value
    raise SystemExit(f"{name} is missing. Open keys.txt in this folder and paste your key after {name}=")


# ---------------------------------------------------------------- model calls
def check_ollama():
    try:
        tags = requests.get(f"{config.OLLAMA_URL}/api/tags", timeout=5).json()
    except requests.RequestException:
        raise SystemExit("Can't reach Ollama. Open the Ollama app (or run `ollama serve`) and try again.")
    names = [m["name"] for m in tags.get("models", [])]
    if not any(n.startswith(config.SMALL_MODEL) for n in names):
        raise SystemExit(f"Model {config.SMALL_MODEL} not found. Run: ollama pull {config.SMALL_MODEL}")


def call_small(prompt):
    t0 = time.time()
    r = requests.post(f"{config.OLLAMA_URL}/api/chat", timeout=900, json={
        "model": config.SMALL_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "options": {"num_predict": config.MAX_TOKENS, "temperature": 0},
    })
    r.raise_for_status()
    d = r.json()
    return {"answer": d["message"]["content"], "seconds": round(time.time() - t0, 2),
            "in_tokens": d.get("prompt_eval_count", 0), "out_tokens": d.get("eval_count", 0)}


def _cerebras(messages, model, max_tokens):
    """All cloud calls go through Cerebras. Returns (response JSON, seconds the call took)."""
    key = get_key("CEREBRAS_API_KEY")
    body = {"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": 0,
            "reasoning_effort": "low"}           # reasoning models think before answering; keep that short
    for attempt in range(6):
        t0 = time.time()
        r = requests.post(config.CEREBRAS_URL, headers={"Authorization": f"Bearer {key}"}, json=body, timeout=300)
        if r.status_code == 400 and "reasoning_effort" in body:
            body.pop("reasoning_effort")         # this model doesn't take the option: try without it
            continue
        if r.status_code == 429 or r.status_code >= 500:
            wait = 5 * (attempt + 1)
            print(f"   Cerebras busy ({r.status_code}), waiting {wait}s...")
            time.sleep(wait)
            continue
        if r.status_code == 401:
            raise SystemExit("Cerebras rejected the API key. Check CEREBRAS_API_KEY in keys.txt.")
        if r.status_code == 402:
            raise SystemExit("Cerebras says your credit has run out. Top up in the Cerebras dashboard, then re-run.")
        if r.status_code == 404:
            raise SystemExit(f"Cerebras doesn't recognise model '{model}'. Check the model names in config.py "
                             "against the Models page in your Cerebras dashboard.")
        if r.status_code >= 400:
            raise SystemExit(f"Cerebras returned an error {r.status_code}: {r.text[:300]}")
        seconds = time.time() - t0
        time.sleep(config.SECONDS_BETWEEN_CALLS)
        return r.json(), seconds
    raise RuntimeError("Cerebras kept failing. Wait a few minutes and run the script again (it resumes).")


def _final_text(text):
    """Drops any visible 'thinking' a model writes before its final answer."""
    text = (text or "").strip()
    if "</think>" in text:
        text = text.split("</think>")[-1].strip()
    return text


def _ask(messages, model, budgets):
    """Calls a model, giving it more room if its reasoning used up the budget before it answered.
    Returns (final text, total seconds, input tokens, output tokens)."""
    seconds = in_tok = out_tok = 0
    for budget in budgets:
        d, s = _cerebras(messages, model, budget)
        u = d.get("usage", {})
        seconds += s
        in_tok += u.get("prompt_tokens", 0)
        out_tok += u.get("completion_tokens", 0)    # includes any reasoning tokens, which you also pay for
        text = _final_text(d["choices"][0]["message"].get("content"))
        if text:
            return text, seconds, in_tok, out_tok
    raise RuntimeError(f"{model} returned an empty answer. Run the script again (it resumes).")


def call_large(prompt):
    """The consultant: gpt-oss-120b on Cerebras."""
    text, seconds, i, o = _ask([{"role": "user", "content": prompt}], config.LARGE_MODEL,
                               (config.MAX_TOKENS + 1000, config.MAX_TOKENS + 4000))
    return {"answer": text, "seconds": round(seconds, 2), "in_tokens": i, "out_tokens": o}


JUDGE_INSTRUCTIONS = """You are checking whether a smaller AI model's answer is good enough for a workplace user.
You will see the user's request, a reference answer from a stronger model, and the smaller model's answer.

The smaller answer is GOOD_ENOUGH if a typical employee could use it as-is or with trivial edits:
it is correct, addresses every part of the request, and has no factual, calculation or code errors.
It does NOT need to match the reference's wording, style or length.
Otherwise it is NOT_GOOD_ENOUGH.

Reply only with JSON: {"verdict": "GOOD_ENOUGH" or "NOT_GOOD_ENOUGH", "reason": "<one short sentence>"}"""


def _judge_messages(prompt, small_answer, large_answer):
    msg = (f"USER REQUEST:\n{prompt}\n\nREFERENCE ANSWER (stronger model):\n{large_answer}\n\n"
           f"SMALLER MODEL'S ANSWER:\n{small_answer}")
    return [{"role": "system", "content": JUDGE_INSTRUCTIONS}, {"role": "user", "content": msg}]


def _parse_verdict(text):
    found = re.findall(r'\{[^{}]*"verdict"[^{}]*\}', text)
    if found:
        try:
            out = json.loads(found[-1])
            verdict, reason = str(out.get("verdict", "")), str(out.get("reason", ""))
            return (0 if "NOT" in verdict.upper() else 1), reason
        except json.JSONDecodeError:
            pass
    upper = text.upper()
    return (0 if "NOT_GOOD_ENOUGH" in upper else int("GOOD_ENOUGH" in upper)), text[:200]


def judge(prompt, small_answer, large_answer):
    """Main judge: Qwen 3.8 27B, a different model family from the gpt-oss consultant."""
    text, *_ = _ask(_judge_messages(prompt, small_answer, large_answer), config.JUDGE_MODEL, (2000, 6000))
    return _parse_verdict(text)


def judge2(prompt, small_answer, large_answer):
    """Second-opinion judge: gpt-oss-120b. Same model as the consultant, so used only to measure agreement."""
    text, *_ = _ask(_judge_messages(prompt, small_answer, large_answer), config.JUDGE2_MODEL, (2000, 6000))
    return _parse_verdict(text)


LLM_ROUTER_INSTRUCTIONS = """You are a router for a workplace AI assistant. Two models are available:
- SMALL: a 3-billion-parameter model running on the user's laptop. Free, private, good at simple writing tasks
  (rewording, summarising, translating, short messages, simple facts).
- LARGE: a powerful cloud model. Costs money; needed for multi-step reasoning, analysis, calculations, code,
  legal or policy questions.

Decide which model should answer the user's request. Prefer SMALL whenever it would give a good-enough answer.
Reply only with JSON: {"route": "SMALL" or "LARGE"}"""


def llm_route(prompt):
    """The 'general LLM as router' comparison: ask the large model itself to make the routing decision."""
    text, seconds, i, o = _ask([{"role": "system", "content": LLM_ROUTER_INSTRUCTIONS},
                                {"role": "user", "content": prompt}], config.LARGE_MODEL, (500, 2000))
    found = re.findall(r'"route"\s*:\s*"(SMALL|LARGE)"', text, flags=re.I)
    choice = found[-1].upper() if found else ("LARGE" if "LARGE" in text.upper() else "SMALL")
    return {"route": choice.lower(), "seconds": round(seconds, 2), "in_tokens": i, "out_tokens": o}


# ---------------------------------------------------------------- routing
SMALL_WORDS = ["reword", "rewrite", "rephrase", "paraphrase", "summarise", "summarize", "shorten", "proofread",
               "grammar", "spelling", "punctuation", "translate", "polite", "friendlier", "bullet", "subject line",
               "title for", "tidy", "format"]
LARGE_WORDS = ["analyse", "analyze", "explain", "compare", "recommend", "plan", "strategy", "code", "python",
               "sql", "javascript", "debug", "calculate", "risk", "legal", "evaluate", "design", "estimate"]


def rules_route(prompt):
    """The simple baseline: keyword rules, checked in this order."""
    p = prompt.lower()
    if any(w in p for w in SMALL_WORDS):
        return "small"
    if any(w in p for w in LARGE_WORDS):
        return "large"
    return "large" if len(p.split()) > 60 else "small"


PII_PATTERNS = {
    "email address": r"[\w.+-]+@[\w-]+\.[\w.-]+",
    "National Insurance number": r"\b[A-Z]{2}\s?\d{2}\s?\d{2}\s?\d{2}\s?[A-D]\b",
    "UK phone number": r"(?:\+44\s?7\d{3}|\b07\d{3})\s?\d{3}\s?\d{3}\b",
}


def contains_pii(prompt):
    """Returns the kind of personal data found, or None."""
    for kind, pat in PII_PATTERNS.items():
        if re.search(pat, prompt, flags=re.I):
            return kind
    return None


_encoder = None


def embed(texts):
    global _encoder
    if _encoder is None:
        from sentence_transformers import SentenceTransformer
        _encoder = SentenceTransformer(config.EMBED_MODEL, device="cpu")
    return _encoder.encode(list(texts), normalize_embeddings=True, show_progress_bar=False)


# ---------------------------------------------------------------- cost and energy
def large_cost_gbp(in_tokens, out_tokens):
    usd = in_tokens * config.LARGE_PRICE_IN_PER_M / 1e6 + out_tokens * config.LARGE_PRICE_OUT_PER_M / 1e6
    return usd * config.USD_TO_GBP


def small_energy_wh(seconds):
    return config.SMALL_DEVICE_WATTS * seconds / 3600
