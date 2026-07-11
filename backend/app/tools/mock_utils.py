"""
File: app/tools/mock_utils.py
Purpose: Shared deterministic pseudo-randomness for mock tool adapters, so
the same indicator (IP, hash, domain, CVE) always returns the same mock
verdict across runs - important for reproducible demos and tests.
"""
import hashlib


def deterministic_ratio(seed: str) -> float:
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()
    return int(digest[:8], 16) / 0xFFFFFFFF


def deterministic_bool(seed: str, true_probability: float = 0.35) -> bool:
    return deterministic_ratio(seed) < true_probability
