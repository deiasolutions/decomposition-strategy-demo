"""meta.emit-strategies — the headline resolver.

Reads the meta-program's params (seed input path + the three strategies'
configurations), constructs three complete child PRISM-IR program
bodies, and returns them as the meta-program's resolution. Phase 2 of
the demo (orchestrator-driven) authors each emission as a tier-1 (I, R)
via `kernel.ir.new`.

Self-composition witness: the resolution of one PRISM-IR program is
three more PRISM-IR programs.

Deterministic. Same params → identical emissions every run.
"""

from __future__ import annotations

import hashlib
import json
import time
from typing import Any

import yaml

from eightos.factory.workload_helpers import read_parent_prism_params

from .._seed_loader import load_seed_text


_DOMAIN_FOR_STRATEGIES = "decomposition-strategy-prism-decomposer"


def resolve(intention_id: str) -> dict[str, Any]:
    start = time.monotonic()
    params = read_parent_prism_params(intention_id)
    seed_input_path = params["seed_input_path"]
    strategies = list(params.get("strategies") or [])
    if not strategies:
        raise ValueError("meta.emit-strategies: params.strategies is empty")

    # Confirm seed exists; capture metadata for the witness trace.
    seed_text = load_seed_text(seed_input_path)
    seed_bytes = len(seed_text.encode("utf-8"))
    seed_sha256 = hashlib.sha256(seed_text.encode("utf-8")).hexdigest()

    emissions: list[dict[str, Any]] = []
    for strategy in strategies:
        discriminator = strategy["discriminator"]
        program_id = f"strategy.{discriminator}"
        # Strategy-specific params, copied verbatim into the child program.
        child_params = {"seed_input_path": seed_input_path}
        for k, v in strategy.items():
            if k != "discriminator":
                child_params[k] = v
        intention_body = _build_child_program_body(
            discriminator=discriminator,
            program_id=program_id,
            child_params=child_params,
        )
        emissions.append(
            {
                "discriminator": discriminator,
                "program_id": program_id,
                "collapsed_summary": (
                    f"{discriminator} decomposition strategy — "
                    f"emitted by meta.emit-strategies for seed "
                    f"{seed_input_path}"
                ),
                "intention_body": intention_body,
            }
        )

    elapsed_ms = (time.monotonic() - start) * 1000.0
    return {
        "meta_id": "decomposition-strategy",
        "seed_input_path": seed_input_path,
        "seed_bytes": seed_bytes,
        "seed_sha256": seed_sha256,
        "domain_for_strategies": _DOMAIN_FOR_STRATEGIES,
        "emissions": emissions,
        "elapsed_ms": elapsed_ms,
    }


def adapt(structured: dict[str, Any]) -> dict[str, Any]:
    # The full emissions list is JSON-encoded into resolution_text so the
    # orchestrator can read it via standard `read_upstream_resolution_value`
    # (which reads resolution_text and json.loads it). resolution_text is
    # the only field stored on the (I, R) record; resolution_value goes
    # to the tier-3 event.
    payload = {
        "meta_id": structured["meta_id"],
        "seed_input_path": structured["seed_input_path"],
        "seed_bytes": structured["seed_bytes"],
        "seed_sha256": structured["seed_sha256"],
        "domain_for_strategies": structured["domain_for_strategies"],
        "emissions": structured["emissions"],
    }
    return {
        "resolution_text": json.dumps(payload),
        "resolution_value": payload,
        "cost_actual": {
            "clock_ms": float(structured.get("elapsed_ms") or 0.0),
            "coin_usd": 0.0,
            "carbon_g": 0.0001,
        },
    }


def _build_child_program_body(
    *,
    discriminator: str,
    program_id: str,
    child_params: dict[str, Any],
) -> str:
    """Construct the markdown body of a child strategy program.

    The body has Intention prose + a fenced YAML PRISM-IR program. No
    8OS frontmatter — the orchestrator's `kernel.ir.new` call builds the
    canonical frontmatter from explicit payload fields. The body's
    fenced YAML is what the decomposer reads at Phase 3.
    """
    chunker_resolver = f"chunker.{discriminator}"
    program = {
        "v": "1.1.0",
        "prism": program_id,
        "version": "1.1.0",
        "conformance": "level-1",
        "id": program_id,
        "name": f"{discriminator.replace('-', ' ').title()} decomposition strategy",
        "domain": f"decomposition-strategy/{discriminator}",
        "intention": (
            f"Decompose the seed input at {child_params['seed_input_path']!r} "
            f"into chunks using the {discriminator} strategy. Emit chunk "
            "boundaries as character offsets into the seed plus per-chunk "
            "summaries. The chunks are not interpreted further by this "
            "program; the comparison resolver consumes them downstream."
        ),
        "failure_tolerance": {"chunk": "retry"},
        "constraints": [
            {"sla": "total flow under 5s", "fail": "drop", "priority": "low"}
        ],
        "params": child_params,
        "entities": [
            {"id": "chunk_state", "fields": ["chunks"]}
        ],
        "nodes": [
            {"id": "start", "t": "start"},
            {
                "id": "chunk",
                "t": "task",
                "o": {"op": "script", "resolver": chunker_resolver},
                "out": ["chunks"],
            },
            {"id": "end", "t": "end"},
        ],
        "edges": [
            {"s": "start", "t": "chunk"},
            {"s": "chunk", "t": "end"},
        ],
        "metrics": [
            {"id": "chunk_count", "expr": "length(chunk_state.chunks) at end"}
        ],
    }
    program_yaml = yaml.safe_dump(program, sort_keys=False, default_flow_style=False)

    return (
        "# Intention\n\n"
        f"Apply the {discriminator} decomposition strategy to a fixed "
        "seed input. This program was emitted by `meta.emit-strategies` "
        "as part of the decomposition-strategy demo's self-composition "
        "trace. The 8OS frontmatter (above this Intention section, "
        "authored by the orchestrator at Phase 2) and the PRISM-IR body "
        f"`id` (below) match exactly per v1.1 identity discipline: both "
        f"are `{program_id}`.\n\n"
        f"The chunker resolver `{chunker_resolver}` is registered in the "
        "host 8OS instance as a deterministic Python implementation. "
        "Calling it with the params declared below produces a list of "
        "chunk-boundary records as `resolution_value.chunks`, in a fixed "
        "shape shared across all three strategies (so the comparison "
        "resolver can read them uniformly).\n\n"
        "```yaml\n"
        f"{program_yaml.rstrip()}\n"
        "```\n\n"
        "## Resolver semantics (informational)\n\n"
        f"The single `op: script, resolver: {chunker_resolver}` "
        "declaration above binds to a deterministic Python implementation "
        f"registered as a `_kernel.resolver` record at "
        f"`8os/ir/_kernel/resolver/{chunker_resolver}.md`. The "
        "implementation lives in the demo repo's `harness/resolvers/` "
        "directory. The chunker reads the seed text from disk, applies "
        "its strategy, and returns the chunks as `resolution_value`.\n\n"
        "## Hosting note\n\n"
        "This program was emitted by `meta.emit-strategies` and authored "
        "as a tier-1 (I, R) by the demo's orchestrator at Phase 2. It "
        "did not exist before Run 1; it was the resolution of another "
        "PRISM-IR program. Run 2 (executed after this record was "
        "authored) decomposes and dispatches it.\n"
    )


__all__ = ["adapt", "resolve"]
