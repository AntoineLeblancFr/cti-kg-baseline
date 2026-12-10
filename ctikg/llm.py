"""One LLM call function for every system of the benchmark, with a disk cache.

    llm = LLM()                      # provider / model from config.py
    text = llm(prompt, run_id=0)     # cached in cache/<model>/<hash>.json

The cache key contains the provider, model, sampling settings, prompt and run_id, so
- re-running an experiment never pays twice for the same call;
- repeated runs (run_id = 0, 1, 2...) are distinct calls, to measure run-to-run variance.
"""
import hashlib
import json
import os
import re
import threading
import time

from . import config as C

# errors that no retry can fix: the whole run stops at once instead of saving empty extractions
FATAL_MARKERS = ("credits are depleted", "api key not valid", "api_key_invalid", "permission_denied",
                 "is not set: write it", "404 not_found", "not_found_error", "is not found for api version")
# rate / quota limits (429): retried with a longer back-off, never fatal by themselves
RATE_MARKERS = ("429", "resource_exhausted", "rate_limit", "rate limit", "overloaded", "529")
_QUOTA_SHOWN = set()
REFUSAL = "__REFUSAL__"   # cached answer of a refused call: "__REFUSAL__:<category>" (never retried)


class FatalAPIError(RuntimeError):
    pass


# Internal reasoning of each model, set to the LOWEST level it accepts, so that "CoT vs few-shot" compares
# prompts and not hidden thinking budgets. A model absent from this table runs with its default
# (gemini-3.1-flash-lite: default thinking = minimal, the setting of the first runs).
#   Gemini 3.1 Pro: thinking_level low / medium / high (no minimal; default high)
#   Claude 5.5:     output_config.effort low / medium / high... (default medium on Opus 5.5 and Haiku 5.5)
MODEL_SETTINGS = {
    "gemini-3.1-pro-preview": {"thinking_level": "low"},
    "gemini-4-neon": {"thinking_level": "low"},       # levels low / medium / high (default) / extra high
    "gemini-4-hydrogen": {"thinking_level": "low"},
    "claude-haiku-5-5": {"effort": "low"},
    "claude-sonnet-5-5": {"effort": "low"},
    "claude-opus-5-5": {"effort": "low"},
}

# one limit on simultaneous API calls per process, shared by every configuration run in parallel
_SEMAPHORES = {}


def set_max_concurrency(n):
    _SEMAPHORES["api"] = threading.BoundedSemaphore(max(1, n))


class LLM:
    def __init__(self, provider=None, model=None, cache_dir=None, mock=None):
        self.provider = (provider or C.PROVIDER).lower()
        self.model = model or C.MODEL
        self.cache_dir = os.path.join(cache_dir or C.CACHE_DIR, self.model.replace("/", "_"))
        os.makedirs(self.cache_dir, exist_ok=True)
        self._mock = mock            # callable(prompt) -> str, for offline tests
        self._client = None
        self._lock = threading.Lock()       # calls run in parallel threads (run_benchmark --workers)
        self.calls = self.cache_hits = self.refusals = 0
        self.settings = MODEL_SETTINGS.get(self.model, {})

    # ---------------------------------------------------------------- cache
    def _key(self, prompt, run_id):
        # THINKING_LEVEL is not in the key on purpose: "minimal" is the model default, so calls made before the
        # setting existed (legacy SDK, default thinking) stay valid. Change the key if you change the level.
        parts = [self.provider, self.model, C.GEN_CONFIG, prompt, run_id]
        if self.settings:                      # only for models with explicit settings (keeps old keys valid)
            parts.append(self.settings)
        blob = json.dumps(parts, ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()

    def __call__(self, prompt, run_id=0):
        path = os.path.join(self.cache_dir, self._key(prompt, run_id) + ".json")
        if os.path.exists(path):
            with self._lock:
                self.cache_hits += 1
            with open(path, encoding="utf-8") as f:
                return json.load(f)["text"]
        t0 = time.time()
        sem = _SEMAPHORES.get("api")
        if sem:
            with sem:
                text = self._call_with_retry(prompt)
        else:
            text = self._call_with_retry(prompt)
        with self._lock:
            self.calls += 1
        tmp = f"{path}.{threading.get_ident()}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"provider": self.provider, "model": self.model, "run_id": run_id,
                       "gen_config": C.GEN_CONFIG, "settings": self.settings or None,
                       "seconds": round(time.time() - t0, 1), "text": text}, f, ensure_ascii=False)
        os.replace(tmp, path)                # atomic: an interrupted run never leaves a broken cache file
        if self._mock is None and C.SLEEP_BETWEEN_CALLS:
            time.sleep(C.SLEEP_BETWEEN_CALLS)
        return text

    def _call_with_retry(self, prompt):
        if self._mock is not None:
            return self._mock(prompt)
        delay, attempt = 5, 0
        while True:
            attempt += 1
            try:
                return self._call(prompt)
            except Exception as e:  # rate limit, 5xx, network...
                msg = str(e).lower()
                if any(k in msg for k in FATAL_MARKERS):
                    raise FatalAPIError(f"{type(e).__name__}: {str(e)[:300]}") from e
                rate = any(k in msg for k in RATE_MARKERS)
                if rate:
                    self._show_quota(str(e))
                    m = re.search(r"retry(?:delay)?[^0-9]{0,12}(\d+(?:\.\d+)?)\s*s", msg)
                    delay = max(delay, float(m.group(1)) + 1) if m else delay
                if attempt >= (C.MAX_RETRIES * 3 if rate else C.MAX_RETRIES):
                    raise
                if not rate:                   # rate limits are reported once by _show_quota
                    print(f"    [llm] {type(e).__name__}: {str(e)[:120]} -> retry in {delay}s")
                time.sleep(delay)
                delay = min(delay * 2, 120)

    def _show_quota(self, err):
        """Print once which quota was hit (per minute or per day), from the API's error text."""
        m = re.search(r"quota exceeded for metric:\s*([^,\n]+)(?:,\s*limit:\s*(\d+))?", err, re.I)
        key = m.group(1) if m else "429"
        with self._lock:
            if key in _QUOTA_SHOWN:
                return
            _QUOTA_SHOWN.add(key)
        print(f"    [llm] {self.model}: quota/rate limit hit -> {m.group(0) if m else err[:200]} "
              f"(calls are retried; if this is a per-DAY quota, stop and resume tomorrow or lower --workers)")

    # ---------------------------------------------------------------- back-ends
    def _call(self, prompt):
        with self._lock:                     # build the client once, even with parallel threads
            if self._client is None:
                self._init_client()
        return self._client(prompt) or ""

    def _init_client(self):
        if self.provider == "gemini":
            self._init_gemini()
        elif self.provider == "claude":
            self._init_claude()
        else:
            raise ValueError(f"unknown provider {self.provider}")

    def _init_gemini(self):
        key = C.api_key("GEMINI_API_KEY")
        level = self.settings.get("thinking_level")
        try:                                   # current SDK (google-genai)
            from google import genai
            from google.genai import types
        except ImportError:                    # legacy SDK (google-generativeai), used by the thesis code
            if level:
                raise FatalAPIError(f"{self.model} needs thinking_level={level}, which only the current SDK can "
                                    f"set: run `poetry add google-genai` first")
            import warnings
            warnings.filterwarnings("ignore", category=FutureWarning)
            import google.generativeai as genai
            genai.configure(api_key=key)
            m = genai.GenerativeModel(self.model, generation_config=genai.GenerationConfig(
                max_output_tokens=C.MAX_OUTPUT_TOKENS, **C.GEN_CONFIG))
            print("[llm] legacy SDK google-generativeai (thinking level = model default); "
                  "`poetry add google-genai` to use the current SDK")
            self._client = lambda p: m.generate_content(p).text
            return
        # v1beta serves every model, previews included (v1 only knows the stable ones)
        # timeout (ms): a call that hangs is abandoned and retried instead of blocking the run forever
        client = genai.Client(api_key=key, http_options=types.HttpOptions(api_version="v1beta", timeout=300_000))
        extra = {}
        if level:
            try:
                extra["thinking_config"] = types.ThinkingConfig(thinking_level=level)
            except Exception as e:
                print(f"[llm] thinking_level not supported by this google-genai version ({e}); model default")
        cfg = types.GenerateContentConfig(max_output_tokens=C.MAX_OUTPUT_TOKENS, **C.GEN_CONFIG, **extra)
        self._client = lambda p: self._gemini_text(client.models.generate_content(model=self.model, contents=p,
                                                                                  config=cfg))

    def _gemini_text(self, resp):
        """Answer text, or a refusal marker when Gemini's safety filters blocked the prompt or the answer
        (default safety settings are kept, as for Claude: the models are compared as delivered)."""
        pf = getattr(resp, "prompt_feedback", None)
        br = getattr(pf, "block_reason", None) if pf else None
        text = None
        try:
            text = resp.text
        except Exception:
            pass
        if br:
            return self._refused(f"gemini-prompt-{str(br).split('.')[-1].lower()}")
        cands = getattr(resp, "candidates", None) or []
        fr = str(getattr(cands[0], "finish_reason", "") or "") if cands else ""
        if not (text or "").strip() and any(k in fr.upper() for k in ("SAFETY", "PROHIBITED", "BLOCKLIST", "SPII")):
            return self._refused(f"gemini-{fr.split('.')[-1].lower()}")
        return text or ""

    def _refused(self, category):
        with self._lock:
            self.refusals += 1
        return f"{REFUSAL}:{category}"

    def _init_claude(self):
        import anthropic
        client = anthropic.Anthropic(api_key=C.api_key("ANTHROPIC_API_KEY"), max_retries=3)

        extra = {"output_config": {"effort": self.settings["effort"]}} if self.settings.get("effort") else None

        def ask(p):
            # no temperature / top_p / top_k: recent Claude models only accept their defaults
            with client.messages.stream(model=self.model, max_tokens=C.MAX_OUTPUT_TOKENS,
                                        messages=[{"role": "user", "content": p}], extra_body=extra) as s:
                msg = s.get_final_message()
            if msg.stop_reason == "refusal":
                d = getattr(msg, "stop_details", None)
                cat = (d.get("category") if isinstance(d, dict) else getattr(d, "category", None)) or "unknown"
                return self._refused(f"claude-{cat}")
            return "".join(getattr(b, "text", "") for b in msg.content if b.type == "text")
        self._client = ask
