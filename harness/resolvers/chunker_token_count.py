"""chunker.token-count — token-count decomposition strategy.

Mechanical fixed-N split: walk the seed text by whitespace tokens; emit a
chunk boundary whenever the running token count crosses a multiple of
`params.tokens_per_chunk`. The boundary is rounded back to the nearest
whitespace so chunks don't split mid-word.

Deterministic: same input + same tokens_per_chunk → same chunk
boundaries every run. No randomness, no model calls, no external
network.
"""

from __future__ import annotations

import json
import re
import time
from typing import Any

from eightos.factory.workload_helpers import read_parent_prism_params

from .._seed_loader import load_seed_text


_TOKEN_RE = re.compile(r"\S+")


def resolve(intention_id: str) -> dict[str, Any]:
    start = time.monotonic()
    params = read_parent_prism_params(intention_id)
    seed_input_path = params["seed_input_path"]
    tokens_per_chunk = int(params.get("tokens_per_chunk", 200))

    text = load_seed_text(seed_input_path)
    chunks = _chunk_by_token_count(text, tokens_per_chunk)
    elapsed_ms = (time.monotonic() - start) * 1000.0
    return {
        "strategy_id": "token-count",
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


def _chunk_by_token_count(text: str, tokens_per_chunk: int) -> list[dict[str, Any]]:
    """Walk tokens; emit chunk boundaries every `tokens_per_chunk` tokens.

    Boundary alignment: each chunk ends at the END of the last token in
    its window. Next chunk begins where the next non-whitespace token
    starts. Result: chunks don't overlap, no word is split, no whitespace
    between chunks is lost (it lives at the END of one chunk).
    """
    chunks: list[dict[str, Any]] = []
    matches = list(_TOKEN_RE.finditer(text))
    if not matches:
        return chunks

    n = len(text)
    ordinal = 0
    i = 0
    while i < len(matches):
        chunk_start = matches[i].start()
        end_token_idx = min(i + tokens_per_chunk - 1, len(matches) - 1)
        chunk_end = matches[end_token_idx].end()
        # Extend trailing whitespace to the start of the NEXT token (if any)
        # so the next chunk starts cleanly.
        if end_token_idx + 1 < len(matches):
            chunk_end = matches[end_token_idx + 1].start()
        else:
            chunk_end = n
        body = text[chunk_start:chunk_end]
        chunks.append(
            {
                "ordinal": ordinal,
                "char_offset_start": chunk_start,
                "char_offset_end": chunk_end,
                "summary": _summarize(body),
            }
        )
        ordinal += 1
        i = end_token_idx + 1
    return chunks


def _summarize(body: str) -> str:
    """One-line summary: first sentence or first 80 chars, whichever shorter."""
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
