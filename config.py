"""Settings for the LeanLLM feasibility test. Edit these, not the scripts."""

# --- small model: runs on your laptop through Ollama ---------------------------
SMALL_MODEL = "llama3.2:3b"          # if your laptop is very slow, try "llama3.2:1b"
OLLAMA_URL = "http://localhost:11434"

# --- cloud models: all on Cerebras (key in keys.txt) ----------------------------
CEREBRAS_URL = "https://api.cerebras.ai/v1/chat/completions"
LARGE_MODEL = "gpt-oss-120b"          # the consultant (OpenAI's open-weight model); also the LLM router
JUDGE_MODEL = "qwen-3.8-27b"          # main judge: Alibaba's Qwen, a different family from the consultant
JUDGE2_MODEL = "gpt-oss-120b"         # second-opinion judge
SECONDS_BETWEEN_CALLS = 1.0           # be gentle with rate limits

MAX_TOKENS = 600                      # cap on each answer's length

# --- cost: the consultant's price on Cerebras (check the Models page in your dashboard)
LARGE_PRICE_IN_PER_M = 0.35           # US$ per 1 million input tokens (gpt-oss-120b)
LARGE_PRICE_OUT_PER_M = 0.75          # US$ per 1 million output tokens (gpt-oss-120b)
USD_TO_GBP = 0.78                     # check today's rate

# --- energy assumptions: state these on your limitations slide ------------------
LARGE_WH_PER_PROMPT = 0.24            # Google (2025): median Gemini text prompt, 0.24 Wh
SMALL_DEVICE_WATTS = 20               # MacBook Air M3 under load (estimate, or measure with powermetrics)

# --- router -------------------------------------------------------------------
EMBED_MODEL = "all-MiniLM-L6-v2"      # sentence-transformers embedding model
THRESHOLD = 0.5                       # send to large if P(needs large) >= this
CV_FOLDS = 5                          # cross-validation folds
SPOT_CHECK_N = 20                     # labels you check by hand
SEED = 0
