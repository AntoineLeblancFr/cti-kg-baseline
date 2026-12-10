"""Settings of the benchmark harness (ChronoCTI and CTINexus comparisons).

API keys are read from the environment only: export them, or write them in a `.env` file at the
repository root (see `.env.example`; `.env` is git-ignored). No key is ever stored in the code.
Keys are needed only to call a model again; scoring the cached outputs needs none.
"""
import os

# ------------------------------------------------------------------
# 1. Model (identical for our pipeline, the CTINexus baseline and the LLM judge)
# ------------------------------------------------------------------
PROVIDER = "gemini"                      # "gemini" or "claude"
MODEL = "gemini-3.1-flash-lite"
GEN_CONFIG = {"temperature": 0.0, "top_k": 1, "top_p": 0.0}   # Gemini sampling, as in the paper
MAX_OUTPUT_TOKENS = 16384
SLEEP_BETWEEN_CALLS = 0.0                # seconds after each uncached call (0: rate limits handled by retries)
MAX_WORKERS = 8                          # parallel API calls (chunks are stateless, so order does not matter)
THINKING_LEVEL = "minimal"               # Gemini 3.x internal thinking; "minimal" = gemini-3.1-flash-lite default
MAX_RETRIES = 5

# ------------------------------------------------------------------
# 2. Pipeline hyper-parameters (values of the paper)
# ------------------------------------------------------------------
CHUNK_THETA = 0.35                       # semantic split when cos(s_i, s_i+1) < theta
CHUNK_MIN_SENTENCES = 5                  # m
CHUNK_OVERLAP = 1                        # o (sentences)
CHUNK_ENCODER = "all-MiniLM-L6-v2"
FIXED_CHUNK_SENTENCES = 7                # size of the "fixed" chunking variant (= mean semantic chunk, 6.9 sentences on ChronoCTI)
RECONCILE_MODEL = "basel/ATTACK-BERT"
RECONCILE_TAU = 0.85
RECONCILE_TAU_MALWARE = 0.95
CLEANER_MAX_DEGREE = 15                  # pruning (entity graphs only, not technique graphs)

# ------------------------------------------------------------------
# 3. Evaluation
# ------------------------------------------------------------------
MATCH_ENCODER = "all-MiniLM-L6-v2"       # soft match of entity / relation strings (CTINexus)
MATCH_TAU_ENTITY = 0.75
MATCH_TAU_RELATION = 0.60
BOOTSTRAP_SAMPLES = 1000
SEED = 13

# ------------------------------------------------------------------
# 4. Paths (relative to the repository root)
# ------------------------------------------------------------------
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CHRONOCTI_DIR = os.path.join(ROOT, "data", "chronocti")      # files of the ChronoCTI release (Apache-2.0)
EXTERNAL_DIR = os.path.join(ROOT, "external")                 # filled by scripts/fetch_external.sh
CTINEXUS_DIR = os.path.join(EXTERNAL_DIR, "ctinexus")
TACTIC_DIR = os.path.join(EXTERNAL_DIR, "TACTIC-KG")
RESULTS_DIR = os.path.join(ROOT, "results")
CACHE_DIR = os.path.join(ROOT, "cache")

KEY_NAMES = ("GEMINI_API_KEY", "ANTHROPIC_API_KEY", "OPENAI_API_KEY")


def api_key(name):
    """Key from the environment or from ROOT/.env; clear error if it is missing."""
    try:
        from dotenv import load_dotenv
        load_dotenv(os.path.join(ROOT, ".env"))
    except ImportError:
        pass
    value = os.environ.get(name, "")
    if not value:
        raise RuntimeError(f"{name} is not set: export {name}=... or write it in .env (see .env.example)")
    return value
