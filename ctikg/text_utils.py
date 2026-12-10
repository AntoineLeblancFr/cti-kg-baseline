"""Sentence splitting, chunking strategies and string similarity.

`semantic_chunks` reproduces CTISemanticChunker.chunk_report (ctikg/reference) line for line (same
boundaries, same tail merge, same overlap rule) but takes the encoder as an argument, so the
chunking can be tested offline. selftest.py checks the equivalence with the original class when
sentence-transformers is installed.
"""
import difflib
import re
import threading

import numpy as np

from . import config as C

_ENCODERS = {}
_CHUNKS = {}
_LOCK = threading.RLock()     # configurations run in parallel threads: load models / chunk once, safely


# ------------------------------------------------------------------ sentences
def split_sentences(text):
    """nltk punkt, as in the original chunker (regex fallback when nltk is missing)."""
    text = " ".join(text.split())
    try:
        import nltk
        try:
            return nltk.sent_tokenize(text)
        except LookupError:
            nltk.download("punkt", quiet=True)
            nltk.download("punkt_tab", quiet=True)
            return nltk.sent_tokenize(text)
    except ImportError:
        return [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(\[])", text) if s]


# ------------------------------------------------------------------ encoders
class HashEncoder:
    """Offline stand-in for a sentence encoder (bag of hashed words). Tests only."""
    dim = 512

    def encode(self, sentences, **_):
        out = np.zeros((len(sentences), self.dim))
        for i, s in enumerate(sentences):
            for w in re.findall(r"[a-z0-9]+", s.lower()):
                out[i, hash(w) % self.dim] += 1.0
        n = np.linalg.norm(out, axis=1, keepdims=True)
        return out / np.where(n == 0, 1, n)


def get_encoder(name, offline=False):
    if offline:
        return HashEncoder()
    with _LOCK:
        if name not in _ENCODERS:
            from sentence_transformers import SentenceTransformer
            _ENCODERS[name] = SentenceTransformer(name, device="cpu")
        return _ENCODERS[name]


# ------------------------------------------------------------------ chunking
def semantic_chunks(sentences, encoder, theta=C.CHUNK_THETA, min_sentences=C.CHUNK_MIN_SENTENCES,
                    overlap=C.CHUNK_OVERLAP):
    """Chunks (lists of sentences) of the original CTISemanticChunker."""
    if not sentences:
        return []
    if len(sentences) <= min_sentences:
        return [list(sentences)]
    emb = np.asarray(encoder.encode(sentences, batch_size=32, show_progress_bar=False, convert_to_numpy=True))
    a, b = emb[:-1], emb[1:]
    sims = (a * b).sum(1) / (np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1) + 1e-12)

    boundaries, last = [], 0
    for i, s in enumerate(sims):
        if s < theta and (i + 1) - last >= min_sentences:
            boundaries.append(i + 1)
            last = i + 1
    if boundaries and (len(sentences) - boundaries[-1]) < min_sentences:
        if len(boundaries) > 1 or boundaries[0] >= min_sentences:
            boundaries.pop()
    boundaries.append(len(sentences))

    chunks, start = [], 0
    for end in boundaries:
        chunks.append(sentences[start:end])
        start = max(start + 1, end - overlap)
        if start >= end:
            start = end
    return chunks


def fixed_chunks(sentences, size=C.FIXED_CHUNK_SENTENCES, overlap=C.CHUNK_OVERLAP):
    """Same overlap, fixed size: isolates the effect of *semantic* boundaries."""
    if len(sentences) <= size:
        return [list(sentences)]
    chunks, start = [], 0
    while start < len(sentences):
        end = min(start + size, len(sentences))
        chunks.append(sentences[start:end])
        if end == len(sentences):
            break
        start = end - overlap
    return chunks


def make_chunks(text, mode, offline=False):
    """mode: 'semantic' (paper), 'fixed' (same overlap, fixed size) or 'none' (whole document).
    Memoised: every configuration that uses the same chunking gets the same chunks, computed once."""
    key = (mode, offline, text)
    with _LOCK:
        if key not in _CHUNKS:
            _CHUNKS[key] = _make_chunks(text, mode, offline)
        return list(_CHUNKS[key])


def _make_chunks(text, mode, offline=False):
    if mode == "none":
        return [" ".join(text.split())]
    sentences = split_sentences(text)
    if mode == "semantic":
        parts = semantic_chunks(sentences, get_encoder(C.CHUNK_ENCODER, offline))
    elif mode == "fixed":
        parts = fixed_chunks(sentences)
    else:
        raise ValueError(f"unknown chunking mode {mode}")
    return [" ".join(p) for p in parts]


# ------------------------------------------------------------------ similarity
class Similarity:
    """Cosine similarity of a sentence-transformers model; difflib ratio when offline."""

    def __init__(self, model_name, offline=False):
        self.model = None
        if not offline:
            try:
                self.model = get_encoder(model_name)
            except Exception as e:
                print(f"[similarity] cannot load {model_name} ({e}); difflib fallback")
        self.backend = model_name if self.model is not None else "difflib"
        self._cache = {}

    def _emb(self, texts):
        todo = [t for t in texts if t not in self._cache]
        if todo:
            for t, e in zip(todo, self.model.encode(todo, convert_to_numpy=True, show_progress_bar=False)):
                self._cache[t] = e / (np.linalg.norm(e) + 1e-12)
        return np.stack([self._cache[t] for t in texts])

    def matrix(self, xs, ys):
        xs = [x.lower().strip() for x in xs]
        ys = [y.lower().strip() for y in ys]
        if not xs or not ys:
            return np.zeros((len(xs), len(ys)))
        if self.model is None:
            return np.array([[1.0 if x == y else difflib.SequenceMatcher(None, x, y).ratio() for y in ys] for x in xs])
        m = self._emb(xs) @ self._emb(ys).T
        for i, x in enumerate(xs):
            for j, y in enumerate(ys):
                if x == y:
                    m[i, j] = 1.0
        return m

    def __call__(self, a, b):
        return float(self.matrix([a], [b])[0, 0])
