"""Step 5: two independent judges decide whether each small-model answer was good enough -> labels.csv.
  - main judge: Qwen 3.8 27B (Alibaba), a different model family from the gpt-oss consultant
  - second opinion: gpt-oss-120b, used to measure how far two judges agree
Then picks prompts for you to check by hand (up to half from disagreements) -> spot_check.csv.  Safe to stop and re-run."""
import csv
import os

import pandas as pd
from sklearn.metrics import cohen_kappa_score

import config
from leanllm import judge, judge2

OUT = "labels.csv"
FIELDS = ["id", "judge_ok", "judge_reason", "judge2_ok", "judge2_reason"]
df = pd.read_csv("prompts.csv").merge(pd.read_csv("answers.csv"), on="id")
new_file = not os.path.exists(OUT) or os.path.getsize(OUT) == 0
done = set() if new_file else set(pd.read_csv(OUT)["id"])
todo = df[~df["id"].isin(done)]
print(f"{len(done)} already judged, {len(todo)} to go")

with open(OUT, "a", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=FIELDS)
    if new_file:
        w.writeheader()
    for k, row in enumerate(todo.itertuples(), 1):
        ok1, why1 = judge(row.prompt, row.small_answer, row.large_answer)
        ok2, why2 = judge2(row.prompt, row.small_answer, row.large_answer)
        flag = "" if ok1 == ok2 else "   <- judges disagree"
        print(f"[{k}/{len(todo)}] prompt {row.id}: Qwen {'GOOD' if ok1 else 'NOT good'}, "
              f"gpt-oss {'GOOD' if ok2 else 'NOT good'}{flag}")
        w.writerow({"id": row.id, "judge_ok": ok1, "judge_reason": why1, "judge2_ok": ok2, "judge2_reason": why2})
        f.flush()

labels = pd.read_csv(OUT)
agree = (labels.judge_ok == labels.judge2_ok).mean()
kappa = cohen_kappa_score(labels.judge_ok, labels.judge2_ok) if labels.judge_ok.nunique() > 1 else float("nan")
print(f"\nmain judge: small model good enough on {labels.judge_ok.sum()} of {len(labels)} prompts ({labels.judge_ok.mean():.0%})")
print(f"the two judges agreed on {agree:.0%} of prompts (Cohen's kappa {kappa:.2f})")

# ---- spot-check sheet: disagreements first, then a mix of both verdicts (never overwritten) ----
if os.path.exists("spot_check.csv"):
    print("spot_check.csv already exists (left unchanged)")
else:
    m = df.merge(labels, on="id")
    n = min(config.SPOT_CHECK_N, len(m))
    disagree = m[m.judge_ok != m.judge2_ok]
    pick = disagree.sample(min(len(disagree), n // 2), random_state=config.SEED)   # up to half from disagreements
    rest = m.drop(pick.index)
    need = n - len(pick)
    if need > 0:
        good, bad = rest[rest.judge_ok == 1], rest[rest.judge_ok == 0]
        k_bad = min(len(bad), need // 2)
        pick = pd.concat([pick, bad.sample(k_bad, random_state=config.SEED),
                          good.sample(min(len(good), need - k_bad), random_state=config.SEED)])
    sheet = pick.sort_values("id")[["id", "prompt", "small_answer", "large_answer",
                                    "judge_ok", "judge_reason", "judge2_ok", "judge2_reason"]].copy()
    sheet["my_label"] = ""
    sheet.to_csv("spot_check.csv", index=False, encoding="utf-8-sig")
    print(f"wrote spot_check.csv (includes up to {n // 2} of the {len(disagree)} disagreements): in 'my_label' put "
          f"1 (small answer good enough) or 0 for each of {len(sheet)} rows")
