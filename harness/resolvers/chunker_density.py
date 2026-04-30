"""chunker.density — vocabulary-density decomposition strategy.

Walks the seed text sentence-by-sentence over a sliding window of
`window_sentences`. Computes the unique-word ratio of the window
(`unique_words / total_words`, lowercased, alphanumeric tokens only).
When the ratio drops below `unique_word_ratio_threshold`, emits a
boundary at the end of the LAST sentence in the window — heuristic
signal for "the local vocabulary just got repetitive, something is
wrapping up here."

Deterministic: same input + same window_sentences + same threshold →
same boundaries every run. No randomness.

The strategy is illustrative, not principled. The chunk boundaries it
produces are visibly different from the token-count and structural
strategies' boundaries, which is the demo's only requirement.
"""

from __future__ import annotations

import json
import re
import time
from typing import Any

from eightos.factory.workload_helpers import read_parent_prism_params

from .._seed_loader import load_seed_text


_SENTENCE_END_RE = re.compile(r"(?<=[.!?])\s+")
_WORD_RE = re.compile(r"[A-Za-z0-9]+")


def resolve(intention_id: str) -> dict[str, Any]:
    start = time.monotonic()
    params = read_parent_prism_params(intention_id)
    seed_input_path = params["seed_input_path"]
    window_sentences = int(params.get("window_sentences", 5))
    threshold = float(params.get("unique_word_ratio_threshold", 0.55))

    text = load_seed_text(seed_input_path)
    chunks = _chunk_by_density(text, window_sentences, threshold)
    elapsed_ms = (time.monotonic() - start) * 1000.0
    return {
        "strategy_id": "density",
        "seed_input_path": seed_input_path,
        "chunks": chunks,
        "metrics": _metrics(chunks),
        "elapsed_ms": elapsed_ms,
    }


def adapt(structured: dict[str, Any]) -> dict[str, Any]:
    return {
        "resolution_text": json.dumps(
            {k: v for k, v in structured.items() if k != "elapsed_ms"}
        ),
        "resolution_value": {
            "strategy_id": structured["strategy_id"],
            "seed_input_path": structured["seed_input_path"],
            "chunks": structured["chunks"],
            "metrics": structured["metrics"],
        },
        "cost_actual": {
            "clock_ms": float(structured.get("elapsed_ms") or 0.0),
            "coin_usd": 0.0,
            "carbon_g": 0.0001,
        },
    }


def _chunk_by_density(
    text: str, window_sentences: int, threshold: float
) -> list[dict[str, Any]]:
    sentences = _split_sentences(text)
    if not sentences:
        return []

    chunks: list[dict[str, Any]] = []
    chunk_start_idx = 0
    ordinal = 0
    i = 0
    while i < len(sentences):
        # Need enough sentences in the current chunk for a window.
        if i - chunk_start_idx + 1 < window_sentences:
            i += 1
            continue
        window = sentences[i - window_sentences + 1 : i + 1]
        ratio = _unique_word_ratio(text, window)
        if ratio < threshold:
            cstart = sentences[chunk_start_idx]["start"]
            cend = sentences[i]["end"]
            chunks.append(
                {
                    "ordinal": ordinal,
                    "char_offset_start": cstart,
                    "char_offset_end": cend,
                    "summary": _summarize(text[cstart:cend]),
                }
            )
            ordinal += 1
            chunk_start_idx = i + 1
        i += 1

    # Trailing chunk: whatever's left after the last density boundary.
    if chunk_start_idx < len(sentences):
        cstart = sentences[chunk_start_idx]["start"]
        cend = sentences[-1]["end"]
        body = text[cstart:cend]
        if body.strip():
            chunks.append(
                {
                    "ordinal": ordinal,
                    "char_offset_start": cstart,
                    "char_offset_end": cend,
                    "summary": _summarize(body),
                }
            )
    return chunks


def _split_sentences(text: str) -> list[dict[str, int]]:
    """Return list of {start, end} for each sentence in text. Sentence
    boundary = whitespace following a `.`, `!`, or `?`."""
    sentences: list[dict[str, int]] = []
    pos = 0
    n = len(text)
    while pos < n:
        m = _SENTENCE_END_RE.search(text, pos)
        if m:
            sentences.append({"start": pos, "end": m.start()})
            pos = m.end()
        else:
            tail = text[pos:].rstrip()
            if tail:
                sentences.append({"start": pos, "end": pos + len(tail)})
            break
    return sentences


def _unique_word_ratio(text: str, window: list[dict[str, int]]) -> float:
    """unique_words / total_words across the window's sentences."""
    words: list[str] = []
    for s in window:
        for tok in _WORD_RE.findall(text[s["start"] : s["end"]]):
            words.append(tok.lower())
    if not words:
        return 1.0
    return len(set(words)) / len(words)


def _summarize(body: str) -> str:
    body = body.strip()
    sentence_end = re.search(r"[.!?]\s", body)
    candidate = body[: sentence_end.end()] if sentence_end else body
    candidate = candidate.replace("\n", " ").strip()
    if len(candidate) > 80:
        candidate = candidate[:77].rstrip() + "..."
    return candidate


def _metrics(chunks: list[dict[str, Any]]) -> dict[str, int]:
    if not chunks:
        return {"chunk_count": 0, "mean_chunk_chars": 0, "min_chunk_chars": 0, "max_chunk_chars": 0}
    sizes = [c["char_offset_end"] - c["char_offset_start"] for c in chunks]
    return {
        "chunk_count": len(chunks),
        "mean_chunk_chars": sum(sizes) // len(sizes),
        "min_chunk_chars": min(sizes),
        "max_chunk_chars": max(sizes),
    }


__all__ = ["adapt", "resolve"]
