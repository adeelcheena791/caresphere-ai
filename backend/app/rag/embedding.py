import hashlib, math
from functools import lru_cache
from .text import tokens

DIM = 256
MODEL_NAME = "local-hash-ngram-v1"

@lru_cache(maxsize=60000)  # the same word pieces come back in almost every text
def _slot(feature: str) -> tuple[int, float]:
    h = int(hashlib.md5(feature.encode()).hexdigest(), 16)
    return h % DIM, 1.0 if (h >> 8) % 2 == 0 else -1.0

def embed(text: str) -> list[float]:
    """Deterministic local embedding: word + character n-gram hashing.
    Free, offline, no API. Interface allows swapping a real multilingual
    embedding model later after a measured bake-off."""
    vec = [0.0] * DIM
    words = tokens(text)
    features = list(words)
    for w in words:
        features += [w[i:i+3] for i in range(max(0, len(w)-2))]
    for feat in features:
        place, sign = _slot(feat)
        vec[place] += sign
    norm = math.sqrt(sum(v*v for v in vec)) or 1.0
    return [v / norm for v in vec]

def cosine(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    return sum(x*y for x, y in zip(a, b))
