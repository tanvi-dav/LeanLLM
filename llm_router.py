"""Step 5b (your professor's suggestion): asks the large model itself to route every prompt -> llm_routes.csv.
This is the 'general LLM as router' comparison. It costs a large-model call per prompt just to decide.
Safe to stop and re-run."""
import csv
import os

import pandas as pd

from leanllm import llm_route

OUT = "llm_routes.csv"
prompts = pd.read_csv("prompts.csv")
new_file = not os.path.exists(OUT) or os.path.getsize(OUT) == 0
done = set() if new_file else set(pd.read_csv(OUT)["id"])
todo = prompts[~prompts["id"].isin(done)]
print(f"{len(done)} already routed, {len(todo)} to go")

with open(OUT, "a", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["id", "llm_route", "route_seconds", "route_in_tokens", "route_out_tokens"])
    if new_file:
        w.writeheader()
    for k, row in enumerate(todo.itertuples(), 1):
        r = llm_route(row.prompt)
        print(f"[{k}/{len(todo)}] prompt {row.id} -> {r['route']}")
        w.writerow({"id": row.id, "llm_route": r["route"], "route_seconds": r["seconds"],
                    "route_in_tokens": r["in_tokens"], "route_out_tokens": r["out_tokens"]})
        f.flush()
print(f"done: saved {OUT}")
