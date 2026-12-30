"""Step 4: runs every prompt through the small and the large model and saves answers.csv.
Safe to stop and re-run: it skips prompts already done.  Test first with:  python run_models.py --limit 3"""
import argparse
import csv
import os

import pandas as pd

from leanllm import call_large, call_small, check_ollama

OUT = "answers.csv"
FIELDS = ["id", "small_answer", "small_seconds", "small_in_tokens", "small_out_tokens",
          "large_answer", "large_seconds", "large_in_tokens", "large_out_tokens"]

ap = argparse.ArgumentParser()
ap.add_argument("--limit", type=int, default=None, help="only run the first N prompts (for testing)")
args = ap.parse_args()

check_ollama()
prompts = pd.read_csv("prompts.csv")
if args.limit:
    prompts = prompts.head(args.limit)
new_file = not os.path.exists(OUT) or os.path.getsize(OUT) == 0
done = set() if new_file else set(pd.read_csv(OUT)["id"])
todo = prompts[~prompts["id"].isin(done)]
print(f"{len(done)} already done, {len(todo)} to go")

with open(OUT, "a", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=FIELDS)
    if new_file:
        w.writeheader()
    for k, row in enumerate(todo.itertuples(), 1):
        print(f"[{k}/{len(todo)}] prompt {row.id}: {row.prompt[:60]!r}")
        s = call_small(row.prompt)
        print(f"   small: {s['seconds']}s, {s['out_tokens']} tokens")
        l = call_large(row.prompt)
        print(f"   large: {l['seconds']}s, {l['out_tokens']} tokens")
        w.writerow({"id": row.id,
                    "small_answer": s["answer"], "small_seconds": s["seconds"],
                    "small_in_tokens": s["in_tokens"], "small_out_tokens": s["out_tokens"],
                    "large_answer": l["answer"], "large_seconds": l["seconds"],
                    "large_in_tokens": l["in_tokens"], "large_out_tokens": l["out_tokens"]})
        f.flush()
print(f"done: answers saved to {OUT}")
