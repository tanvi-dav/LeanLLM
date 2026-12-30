"""Step 8: the demo for your video.  Run:  streamlit run app.py"""
import os
import pickle

import pandas as pd
import streamlit as st

import config
import leanllm

st.set_page_config(page_title="LeanLLM", layout="centered")


@st.cache_resource
def load_router():
    with open("router.pkl", "rb") as f:
        return pickle.load(f)


@st.cache_resource
def warm_encoder():
    leanllm.embed(["warm up"])
    return True


st.title("LeanLLM")
st.caption("Every prompt goes to the smallest model that can answer it well.")

if not os.path.exists("router.pkl"):
    st.error("router.pkl not found. Run `python evaluate.py` first.")
    st.stop()
router = load_router()
warm_encoder()

with st.sidebar:
    st.subheader("Feasibility test")
    if os.path.exists("results.csv"):
        r = pd.read_csv("results.csv").set_index("Router")
        if "LeanLLM ML router" in r.index:
            me = r.loc["LeanLLM ML router"]
            st.metric("Correct routing", f"{me['Correct routing']:.0%}")
            st.metric("Handled locally", f"{me['Handled locally']:.0%}")
            st.metric("Quality vs large model", f"{me['Quality vs large']:.0%}")
    st.caption(f"Small: {config.SMALL_MODEL} (on this laptop)  \nLarge: {config.LARGE_MODEL} (cloud API)")

prompt = st.text_area("Your prompt", height=140, placeholder="e.g. Reword this email to sound friendlier: ...")
if st.button("Send", type="primary") and prompt.strip():
    pii = leanllm.contains_pii(prompt)
    if pii:
        route, why = "small", f"Personal data detected ({pii}): kept on this device"
    else:
        p = float(router["clf"].predict_proba(leanllm.embed([prompt]))[0, 1])
        route = "large" if p >= router["threshold"] else "small"
        conf = p if route == "large" else 1 - p
        why = f"Router: {'complex' if route == 'large' else 'simple'} task ({conf:.0%} confident)"

    label = "Small local model" if route == "small" else "Large cloud model"
    with st.spinner(f"Routing to the {label.lower()}..."):
        out = leanllm.call_small(prompt) if route == "small" else leanllm.call_large(prompt)

    if route == "small":
        st.success(f"Routed to **{label}**  ·  {why}")
    else:
        st.warning(f"Routed to **{label}**  ·  {why}")
    st.markdown(out["answer"])

    # cost and energy: what this answer cost, versus the large model for the same tokens
    big_cost = leanllm.large_cost_gbp(out["in_tokens"], out["out_tokens"])
    cost = 0.0 if route == "small" else big_cost
    wh = leanllm.small_energy_wh(out["seconds"]) if route == "small" else config.LARGE_WH_PER_PROMPT
    st.divider()
    c1, c2, c3 = st.columns(3)
    c1.metric("Response time", f"{out['seconds']:.1f} s")
    c2.metric("Cost", f"£{cost:.4f}", None if route == "large" else f"vs £{big_cost:.4f} on large", delta_color="off")
    c3.metric("Est. energy", f"{wh:.2f} Wh", None if route == "large" else f"vs {config.LARGE_WH_PER_PROMPT} Wh on large",
              delta_color="off")
