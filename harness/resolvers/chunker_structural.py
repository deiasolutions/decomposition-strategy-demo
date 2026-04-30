"""chunker.structural — markdown-heading decomposition strategy.

Splits the seed at every line that starts with one of the configured
heading prefixes (`#`, `##`, `###` by default). Each chunk runs from one
heading line through the line BEFORE the next heading. The first chunk
starts at character 0 (so any preamble before the first heading is part
of chunk 0).

Deterministic: same input + same heading_levels → same boundaries every
run. No randomness, no model calls.
"""

from __future__ import annotations

import json
import time
from typing import Any

from eightos.factory.workload_helpers import read_parent_prism_params

from .._seed_loader import load_seed_text


def resolve(intention_id: str) -> dict[str, Any]:
    start = time.monotonic()
    params = read_parent_prism_params(intention_id)
    seed_input_path = params["seed_input_path"]
    heading_levels = list(params.get("heading_levels") or ["#", "##", "###"])

    text = load_seed_text(seed_input_path)
    chunks = _chunk_by_structure(text, heading_levels)
    elapsed_ms = (time.monotonic() - start) * 1000.0
    return {
        "strategy_id": "structural",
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


def _chunk_by_structure(text: str, heading_levels: list[str]) -> list[dict[str, Any]]:
    """Find each heading line; emit a chunk per heading section.

    A heading is a line whose first non-whitespace tokens are one of
    `heading_levels` followed by a space (e.g., `# `, `## `, `### `).
    Chunk boundaries are at the START of each heading line. Anything
    before the first heading (preamble) is chunk 0.
    """
    n = len(text)
    boundary_offsets: list[int] = [0]
    valid_prefixes = tuple(p + " " for p in heading_levels)

    pos = 0
    while pos < n:
        line_end = text.find("\n", pos)
        line_end = n if line_end == -1 else line_end
        line = text[pos:line_end]
        stripped = line.lstrip()
        if any(stripped.startswith(p) for p in valid_prefixes) and pos != 0:
            boundary_offsets.append(pos)
        pos = line_end + 1

    boundary_offsets.append(n)
    chunks: list[dict[str, Any]] = []
    for ordinal, (cstart, cend) in enumerate(
        zip(boundary_offsets[:-1], boundary_offsets[1:])
    ):
        body = text[cstart:cend]
        if not body.strip():
            continue
        chunks.append(
            {
                "ordinal": ordinal,
                "char_offset_start": cstart,
                "char_offset_end": cend,
                "summary": _summarize(body),
            }
        )
    return chunks


def _summarize(body: str) -> str:
    """Use the heading line itself as the summary when present, else first sentence."""
    stripped = body.lstrip()
    nl = stripped.find("\n")
    first_line = stripped if nl == -1 else stripped[:nl]
    first_line = first_line.strip()
    if first_line.startswith("#"):
        return first_line[:80] if len(first_line) > 80 else first_line
    # Preamble case: first sentence-ish.
    sentence_end = body.find(". ")
    candidate = body[: sentence_end + 1] if sentence_end > 0 else body[:80]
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
