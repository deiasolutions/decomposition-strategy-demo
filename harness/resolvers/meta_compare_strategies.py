"""meta.compare-strategies — final-phase comparison reporter.

Reads the three strategy programs' terminal chunk records via
`kernel.ir.get`, formats a Markdown comparison artifact (metrics table
+ chunk-boundary maps), writes it to the demo repo's `output/` dir, and
returns `{path, summary}` as its resolution.

Deterministic. Same three child resolutions → same comparison.md.
"""

from __future__ import annotations

import json
import time
from typing import Any

from eightos.factory.workload_helpers import (
    load_intention_record,
    read_upstream_resolution_value,
)

from .._seed_loader import demo_repo_root, load_seed_text


_STRATEGY_DISCRIMINATORS = ("token-count", "structural", "density")


def resolve(intention_id: str) -> dict[str, Any]:
    start = time.monotonic()
    rec = load_intention_record(intention_id)
    deps = list(rec.frontmatter.get("depends_on") or [])
    if len(deps) != 3:
        raise ValueError(
            f"meta.compare-strategies expects exactly 3 depends_on "
            f"(the three strategy chunk records); got {len(deps)}"
        )

    # Pull each upstream's resolution_value. Each is a chunker's output:
    # {strategy_id, seed_input_path, chunks, metrics}.
    upstreams: dict[str, dict[str, Any]] = {}
    seed_path: str | None = None
    for dep in deps:
        rv = read_upstream_resolution_value(intention_id, dep)
        sid = rv.get("strategy_id")
        if sid not in _STRATEGY_DISCRIMINATORS:
            raise ValueError(
                f"unexpected strategy_id {sid!r} on upstream {dep!r}"
            )
        upstreams[sid] = rv
        seed_path = rv.get("seed_input_path") or seed_path

    if not seed_path:
        raise ValueError("no seed_input_path on any upstream resolution")
    seed_text = load_seed_text(seed_path)

    artifact_path = demo_repo_root() / "output" / "comparison.md"
    artifact_path.parent.mkdir(parents=True, exist_ok=True)
    artifact_text = _build_comparison_artifact(seed_path, seed_text, upstreams)
    artifact_path.write_text(artifact_text, encoding="utf-8")

    elapsed_ms = (time.monotonic() - start) * 1000.0
    return {
        "comparison_path": str(artifact_path.relative_to(demo_repo_root())),
        "comparison_bytes": len(artifact_text.encode("utf-8")),
        "strategies_compared": list(_STRATEGY_DISCRIMINATORS),
        "elapsed_ms": elapsed_ms,
    }


def adapt(structured: dict[str, Any]) -> dict[str, Any]:
    return {
        "resolution_text": json.dumps(
            {k: v for k, v in structured.items() if k != "elapsed_ms"}
        ),
        "resolution_value": {
            "comparison_path": structured["comparison_path"],
            "comparison_bytes": structured["comparison_bytes"],
            "strategies_compared": structured["strategies_compared"],
        },
        "cost_actual": {
            "clock_ms": float(structured.get("elapsed_ms") or 0.0),
            "coin_usd": 0.0,
            "carbon_g": 0.0001,
        },
    }


def _build_comparison_artifact(
    seed_path: str,
    seed_text: str,
    upstreams: dict[str, dict[str, Any]],
) -> str:
    seed_chars = len(seed_text)
    lines: list[str] = []

    lines.append("# Decomposition-strategy comparison")
    lines.append("")
    lines.append(
        "Output of the decomposition-strategy demo — three strategies "
        "applied to the same fixed seed input, side by side. Each "
        "strategy is a tier-1 PRISM-IR program emitted by the "
        "meta-program (Run 1) and dispatched by the factory (Run 2). "
        "This comparison artifact is itself the resolution of a "
        "tier-1 (I, R) authored by the orchestrator at Phase 4."
    )
    lines.append("")
    lines.append(f"**Seed input:** `{seed_path}` ({seed_chars} chars)")
    lines.append("")

    lines.append("## Metrics")
    lines.append("")
    lines.append(
        "| Strategy | Chunk count | Mean chunk chars | Min | Max |"
    )
    lines.append("|---|---|---|---|---|")
    for sid in _STRATEGY_DISCRIMINATORS:
        if sid not in upstreams:
            continue
        m = upstreams[sid].get("metrics") or {}
        lines.append(
            f"| `{sid}` | {m.get('chunk_count', 0)} | "
            f"{m.get('mean_chunk_chars', 0)} | "
            f"{m.get('min_chunk_chars', 0)} | "
            f"{m.get('max_chunk_chars', 0)} |"
        )
    lines.append("")

    lines.append("## Boundary maps")
    lines.append("")
    lines.append(
        "Each row shows where one strategy placed its chunk boundaries "
        "as character offsets into the seed. The summary is the "
        "first sentence (or 80 chars) of each chunk."
    )
    lines.append("")

    for sid in _STRATEGY_DISCRIMINATORS:
        if sid not in upstreams:
            continue
        chunks = upstreams[sid].get("chunks") or []
        lines.append(f"### `{sid}` ({len(chunks)} chunks)")
        lines.append("")
        lines.append("| # | Start | End | Chars | Summary |")
        lines.append("|---|---|---|---|---|")
        for c in chunks:
            cstart = c.get("char_offset_start", 0)
            cend = c.get("char_offset_end", 0)
            summary = (c.get("summary") or "").replace("|", "\\|")
            lines.append(
                f"| {c.get('ordinal', 0)} | {cstart} | {cend} | "
                f"{cend - cstart} | {summary} |"
            )
        lines.append("")

    lines.append("## Self-composition trace")
    lines.append("")
    lines.append(
        "This artifact is the terminal output of a four-phase "
        "demo whose middle phase (Phase 2) authored three of the "
        "(I, R) records this comparison reads. Run 1 dispatched the "
        "meta-program; the meta-program's resolver emitted three "
        "child PRISM-IR programs as resolution payloads. The "
        "orchestrator authored those emissions as tier-1 (I, R) "
        "records via `kernel.ir.new`. Run 2 dispatched them. Phase 4 "
        "(this resolver) reads their terminal chunk records and "
        "produced this Markdown."
    )
    lines.append("")
    lines.append(
        "The substrate hosting all four phases is unchanged across "
        "phase boundaries. Demo #3's witness is that the kernel and "
        "factory machinery do not distinguish between programs "
        "authored by humans (the meta-program, originally) and "
        "programs authored by other programs (the three strategies, "
        "in Phase 2). They are tier-1 (I, R) records of the same "
        "shape; they go through the same `kernel.ir.new` path; their "
        "resolutions land in the same ledger."
    )
    lines.append("")

    return "\n".join(lines)


__all__ = ["adapt", "resolve"]
