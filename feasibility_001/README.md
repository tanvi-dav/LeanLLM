# LeanLLM feasibility test: step by step

Total time: about 4–5 hours, most of it waiting while the models run.
Work through the steps in order. Every script can be stopped and re-run: it picks up where it left off.

---

## Step 1. Install the tools (20–30 min)

1. **Python 3.11 or 3.12** from python.org.
   On Windows, tick **"Add Python to PATH"** in the installer.
2. **Ollama** from ollama.com. Install it and open it; it runs in the background.
3. Open a terminal (Mac: Terminal; Windows: PowerShell) and download the small model (about 2 GB):
   ```
   ollama pull llama3.2:3b
   ```
   Check that it works:
   ```
   ollama run llama3.2:3b "Say hello"
   ```
   If it takes more than about 30 seconds to answer, use the 1B model instead: run `ollama pull llama3.2:1b` and change `SMALL_MODEL` in `config.py`.

## Step 2. Set up the project (10–15 min)

Unzip this folder, then in the terminal go into it and install the libraries:

**Mac**
```
cd path/to/leanllm
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Windows (PowerShell)**
```
cd path\to\leanllm
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
The install downloads about 1 GB, mostly PyTorch, so it can take a few minutes.
If PowerShell refuses to activate the environment, run this once:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

**Every time you open a new terminal**, go into the folder and run the `activate` line again.

## Step 3. Add your Cerebras API key (5 min)

All the cloud models run on Cerebras, using the key you already have:
- **Consultant** (large model) and **LLM router:** `gpt-oss-120b` (OpenAI's open-weight model)
- **Main judge:** `qwen-3.8-27b` (Alibaba), a different model family
- **Second-opinion judge:** `gpt-oss-120b`

The whole test should cost roughly $0.35 of Cerebras credit.

1. Open `keys.txt` in this folder (TextEdit or Notepad) and paste your key after the `=`, with no spaces or quote marks:
   ```
   CEREBRAS_API_KEY=your-cerebras-key
   ```
   Save the file. Keep it private: don't share it or upload it anywhere.
2. Check the two model names in `config.py` match the **Models** page in your Cerebras dashboard.
3. Test that both cloud models work:
   ```
   python test_cloud.py
   ```

## Step 4. Run every prompt through both models (40–60 min, mostly waiting)

Test with 3 prompts first:
```
python run_models.py --limit 3
```
If that works, run the rest:
```
python run_models.py
```
→ `answers.csv`. Keep the laptop plugged in and awake.

## Step 5. Judge the small model's answers (20–35 min, waiting)

Two judges mark every answer:
- **Main judge:** Qwen 3.8 27B (Alibaba), a different model family from the gpt-oss consultant, so it isn't marking its own homework.
- **Second opinion:** gpt-oss-120b. The script reports how often the two agree (plus Cohen's kappa, a standard agreement score that allows for chance).

Up to half of your 20 hand checks are prompts where the judges disagreed.

```
python judge.py
```
→ `labels.csv`, which says for each prompt whether the small model's answer was good enough, and `spot_check.csv`.

## Step 5b. The general-LLM router: your professor's suggestion (5–10 min, waiting)

```
python llm_router.py
```
→ `llm_routes.csv`. This asks the large model itself to decide where each prompt should go.
`evaluate.py` includes it automatically and adds the cost and energy of that extra decision call. That's the "crazy for cost and environment" point, now measured.

## Step 6. Check 20 labels yourself (30–40 min)

Open `spot_check.csv` in Excel. For each row, read the prompt and both answers, then type in the `my_label` column:
- **1** if the small model's answer was good enough to use
- **0** if it wasn't

Save it as **CSV UTF-8**. Your labels override the judges', and the script reports how often you agreed with the main judge. Put both figures on your limitations slide (judge–judge agreement and your agreement); they show the labels are trustworthy.

## Step 7. Compare the routers (2–5 min)

```
python evaluate.py
```
It prints the results table and a **HEADLINE** sentence, and saves:
- `results.md`: the numbers for slide 12
- `results_chart.png`: a chart you can drop onto slide 12
- `routing_errors.csv`: prompts the routers got wrong, useful examples for your limitations line
- `router.pkl`: the trained router, used by the demo app

## Step 8. Record the demo clip (20–30 min)

```
streamlit run app.py
```
A browser tab opens. Screen-record yourself sending two or three prompts (Mac: Cmd+Shift+5; Windows: Win+Alt+R):
1. An easy one, e.g. `Reword this email to sound friendlier: "Send me the report by 5pm. I need it today."` → small model
2. A hard one, e.g. `Analyse this sales data and explain the trend: Jan 120, Feb 135, Mar 128, Apr 160` → large model
3. Optional privacy demo: `Reword this: "Please update my NI number to AB 12 34 56 C"` → kept on-device

Trim the clip to 10–15 seconds and insert it on slide 11.

## Step 9. Put the results into the slides (30 min)

- **Slide 12:** fill in the table from `results.md`, or swap the table for `results_chart.png`, and rewrite the title as your headline.
- **Slide 10:** check the numbers in the method match what you ran.
- **Slide 13:** adjust the decision-matrix scores if your results suggest different ones.
- **Speaker notes on slides 10–12:** replace every [ ] with your numbers.

---

## If the rules router beats the ML router

That can happen with only 80 prompts. **Report it honestly**; don't change anything to make the ML router win. Say what it means:
"With 80 examples, simple rules were competitive. The ML router needs more data, so the full version trains on each organisation's real prompts. That is exactly what Assessment 002 will test."
Markers reward honest findings far more than suspiciously perfect ones.

## Troubleshooting

| Problem | Fix |
|---|---|
| `Can't reach Ollama` | Open the Ollama app, or run `ollama serve` in another terminal |
| `... is missing. Open keys.txt` | Paste that key into `keys.txt` after the `=` sign and save |
| `Cerebras busy (429)` | Normal; the script waits and retries |
| `credit has run out` | Top up a little in the Cerebras dashboard, then re-run (the script resumes) |
| The script stopped halfway | Run the same command again; it resumes |
| `ModuleNotFoundError` | You're outside the virtual environment; run the `activate` line from step 2 |
