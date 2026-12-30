"""Step 7: compares four routing strategies and writes results.csv, results.md, results_chart.png,
routing_errors.csv, and trains the final router (router.pkl) for the demo app."""
import pickle
import os

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import cohen_kappa_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict

import config
import leanllm


def read_csv_any(path):
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return pd.read_csv(path, encoding=enc)
        except UnicodeDecodeError:
            continue


df = (pd.read_csv("prompts.csv").merge(pd.read_csv("answers.csv"), on="id").merge(pd.read_csv("labels.csv"), on="id"))

# ---- final labels: your hand label where you gave one, otherwise the judge's -------------
df["final_ok"] = df["judge_ok"]
agreement = None
if os.path.exists("spot_check.csv"):
    sc = read_csv_any("spot_check.csv")
    sc["my_label"] = pd.to_numeric(sc["my_label"], errors="coerce")
    sc = sc.dropna(subset=["my_label"])
    if len(sc):
        mine = dict(zip(sc["id"], sc["my_label"].astype(int)))
        agreement = float(np.mean([mine[i] == j for i, j in zip(df.id, df.judge_ok) if i in mine]))
        df["final_ok"] = [mine.get(i, j) for i, j in zip(df.id, df.judge_ok)]
        print(f"you checked {len(sc)} labels; you agreed with the judge on {agreement:.0%}")
if agreement is None:
    print("note: no hand labels found in spot_check.csv yet (README step 6)")
judges_agree = kappa = None
if "judge2_ok" in df:
    judges_agree = float((df.judge_ok == df.judge2_ok).mean())
    kappa = float(cohen_kappa_score(df.judge_ok, df.judge2_ok)) if df.judge_ok.nunique() > 1 else float("nan")
    print(f"the two AI judges agreed on {judges_agree:.0%} of prompts (Cohen's kappa {kappa:.2f})")

y = (1 - df["final_ok"]).astype(int).to_numpy()            # 1 = needs the large model
n, n_large = len(y), int(y.sum())
print(f"{n} prompts: small model good enough on {n - n_large}, large model needed on {n_large}")
if min(n_large, n - n_large) < 2:
    raise SystemExit("Need at least 2 prompts in each group to train a router. Check labels.csv.")

# ---- ML router, tested with cross-validation (every prompt predicted by a model that never saw it) ----
X = leanllm.embed(df["prompt"])
folds = min(config.CV_FOLDS, n_large, n - n_large)
clf = LogisticRegression(class_weight="balanced", max_iter=2000)
cv = StratifiedKFold(n_splits=folds, shuffle=True, random_state=config.SEED)
p_large = cross_val_predict(clf, X, y, cv=cv, method="predict_proba")[:, 1]
ml_large = p_large >= config.THRESHOLD
rules_large = (df["prompt"].map(leanllm.rules_route) == "large").to_numpy()

# ---- metrics ------------------------------------------------------------------------------
cost_large = np.array([leanllm.large_cost_gbp(i, o) for i, o in zip(df.large_in_tokens, df.large_out_tokens)])
wh_small = leanllm.small_energy_wh(df["small_seconds"].to_numpy())
wh_large = np.full(n, config.LARGE_WH_PER_PROMPT)
ok = df["final_ok"].to_numpy()

zero = np.zeros(n)
# each strategy: (sent to large?, routing overhead: cost £, energy Wh, seconds per prompt)
strategies = {
    "All to large model": (np.ones(n, bool), zero, zero, zero),
    "All to small model": (np.zeros(n, bool), zero, zero, zero),
    "Rules-based router": (rules_large, zero, zero, zero),
}
if os.path.exists("llm_routes.csv"):   # the general-LLM router pays a large-model call just to decide
    lr = df[["id"]].merge(pd.read_csv("llm_routes.csv"), on="id", how="left")
    if lr["llm_route"].isna().any():
        print("note: llm_routes.csv is incomplete; run llm_router.py again to include the LLM router")
    else:
        over_cost = np.array([leanllm.large_cost_gbp(i, o) for i, o in zip(lr.route_in_tokens, lr.route_out_tokens)])
        strategies["General LLM as router"] = ((lr["llm_route"] == "large").to_numpy(), over_cost,
                                               np.full(n, config.LARGE_WH_PER_PROMPT), lr["route_seconds"].to_numpy())
strategies["LeanLLM ML router"] = (ml_large, zero, zero, zero)

rows = []
for name, (to_large, o_cost, o_wh, o_sec) in strategies.items():
    rows.append({
        "Router": name,
        "Correct routing": float(np.mean(to_large == y)),
        "Handled locally": float(np.mean(~to_large)),
        "Quality vs large": float(np.mean(np.where(to_large, 1, ok))),
        "Hard prompts missed": int(np.sum(~to_large & (y == 1))),
        "Cost per 1,000 prompts (£)": float(np.mean(np.where(to_large, cost_large, 0) + o_cost) * 1000),
        "Energy per 1,000 prompts (Wh)": float(np.mean(np.where(to_large, wh_large, wh_small) + o_wh) * 1000),
        "Avg response time (s)": float(np.mean(np.where(to_large, df.large_seconds, df.small_seconds) + o_sec)),
    })
res = pd.DataFrame(rows)
res.to_csv("results.csv", index=False)

base = res.set_index("Router").loc["All to large model"]
me = res.set_index("Router").loc["LeanLLM ML router"]
rl = res.set_index("Router").loc["Rules-based router"]
cost_cut = 1 - me["Cost per 1,000 prompts (£)"] / base["Cost per 1,000 prompts (£)"]
energy_cut = 1 - me["Energy per 1,000 prompts (Wh)"] / base["Energy per 1,000 prompts (Wh)"]

fmt = res.copy()
for c in ["Correct routing", "Handled locally", "Quality vs large"]:
    fmt[c] = fmt[c].map(lambda v: f"{v:.0%}")
fmt["Cost per 1,000 prompts (£)"] = fmt["Cost per 1,000 prompts (£)"].map(lambda v: f"£{v:.2f}")
fmt["Energy per 1,000 prompts (Wh)"] = fmt["Energy per 1,000 prompts (Wh)"].map(lambda v: f"{v:.0f} Wh")
fmt["Avg response time (s)"] = fmt["Avg response time (s)"].map(lambda v: f"{v:.1f} s")
fmt.loc[fmt.Router.isin(["All to large model", "All to small model"]), "Correct routing"] = "–"

with open("results.md", "w", encoding="utf-8") as f:
    f.write(f"# LeanLLM feasibility test\n\n{n} prompts; large model needed on {n_large}. "
            f"ML router tested with {folds}-fold cross-validation.\n")
    if agreement is not None:
        f.write(f"Hand-checked labels: {len(sc)}; agreement with the main judge: {agreement:.0%}.\n")
    if judges_agree is not None:
        f.write(f"Two AI judges (Qwen 3.8 27B, gpt-oss-120b) agreed on {judges_agree:.0%} (Cohen's kappa {kappa:.2f}).\n")
    f.write("\n" + fmt.to_markdown(index=False) + "\n")
print("\n" + fmt.to_string(index=False))

headline = (f"LeanLLM handled {me['Handled locally']:.0%} of prompts locally, cutting cost by {cost_cut:.0%} and "
            f"estimated energy by {energy_cut:.0%} versus sending everything to the large model, while answering "
            f"{me['Quality vs large']:.0%} of prompts well. Rules routed correctly {rl['Correct routing']:.0%} of the "
            f"time; the ML router {me['Correct routing']:.0%}.")
print("\nHEADLINE: " + headline)
with open("results.md", "a", encoding="utf-8") as f:
    f.write(f"\n**Headline:** {headline}\n")

# ---- routing mistakes, for your limitations slide ---------------------------------------
err = df.assign(p_large=p_large.round(2), ml_route=np.where(ml_large, "large", "small"),
                rules_route=np.where(rules_large, "large", "small"),
                needed=np.where(y == 1, "large", "small"))
err = err[(err.ml_route != err.needed) | (err.rules_route != err.needed)]
err[["id", "prompt", "needed", "ml_route", "p_large", "rules_route", "judge_reason"]].to_csv("routing_errors.csv", index=False)

# ---- chart for the slides ------------------------------------------------------------------
GREEN, GREY, INK, MUTED = "#2BB673", "#B8C4BF", "#0F1F1A", "#5B6B65"
colors = [GREEN if r == "LeanLLM ML router" else GREY for r in res.Router]
fig, axes = plt.subplots(1, 3, figsize=(13, 0.9 * len(res) + 0.7))
panels = [("Quality vs large model", res["Quality vs large"] * 100, "{:.0f}%"),
          ("Handled locally", res["Handled locally"] * 100, "{:.0f}%"),
          ("Cost per 1,000 prompts", res["Cost per 1,000 prompts (£)"], "£{:.2f}")]
for ax, (title, vals, label) in zip(axes, panels):
    bars = ax.barh(res.Router, vals, color=colors)
    ax.invert_yaxis()
    ax.set_title(title, loc="left", fontsize=13, color=INK, fontweight="bold")
    ax.bar_label(bars, labels=[label.format(v) for v in vals], padding=4, fontsize=11, color=INK)
    ax.set_xticks([])
    ax.spines[["top", "right", "bottom"]].set_visible(False)
    ax.tick_params(axis="y", labelsize=11, colors=INK)
    ax.set_xlim(0, max(vals.max(), 1e-9) * 1.3)
for ax in axes[1:]:
    ax.set_yticklabels([])
fig.text(0.01, -0.02, f"{n} workplace prompts. Quality = share answered well, with the large model as reference. "
         "Cost from Cerebras API prices for gpt-oss-120b; local model cost £0.", fontsize=9, color=MUTED)
plt.tight_layout()
plt.savefig("results_chart.png", dpi=200, bbox_inches="tight")
print("\nsaved results.csv, results.md, results_chart.png, routing_errors.csv")

# ---- final router for the demo app (trained on all prompts) --------------------------------
clf.fit(X, y)
with open("router.pkl", "wb") as f:
    pickle.dump({"clf": clf, "embed_model": config.EMBED_MODEL, "threshold": config.THRESHOLD}, f)
print("saved router.pkl (used by app.py)")
