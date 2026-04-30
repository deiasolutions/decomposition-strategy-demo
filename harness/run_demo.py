"""run_demo — single-command entry point for the decomposition-strategy demo.

Orchestrates the four phases of Demo #3:

    Phase 1 — Run 1: meta-composition
    Phase 2 — Intermediate authoring
    Phase 3 — Run 2: child execution
    Phase 4 — Comparison

The substrate (8OS kernel + factory) is unchanged across phase
boundaries; only the records on disk change. The witness is in the
phase-by-phase trace this script prints.

Configuration via env (all optional):
    EIGHTOS_REPO       — path to the 8OS repo (default: peer dir 8os/)
    LSYSTEM_OUTPUT_DIR — unused by this demo (kept for parity with sibling)

Idempotency: each run begins with a clean-then-rerun. Prior strategy.*
records, the meta-program's children, and the comparison record are
all deleted at start. Re-runs produce identical artifacts.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any


# Demo repo root — directory containing prism/, harness/, seed/, output/.
# Added to sys.path BEFORE importing eightos so the kernel's resolver
# dispatch can later import `harness.resolvers.X` (which is how the
# `_kernel.resolver` records' `implementation:` fields refer to them).
DEMO_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(DEMO_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(DEMO_REPO_ROOT))

from eightos.factory import tick as factory_tick  # noqa: E402
from eightos.sdk._runner import run as run_op  # noqa: E402
from eightos._frontmatter import parse_file  # noqa: E402


SCOPE = "decomposition-strategy"
META_PROGRAM_ID = "decomposition-meta"
META_PROGRAM_FILENAME = f"{META_PROGRAM_ID}.prism.md"
META_EMIT_TASK_ID = f"{META_PROGRAM_ID}-emit_strategies"  # namespacing prefix from decomposer
COMPARISON_INTENTION_ID = "comparison"


def main() -> int:
    eightos_repo = _resolve_eightos_repo()
    if not eightos_repo.exists():
        print(f"ERROR: 8OS repo not found at {eightos_repo}", file=sys.stderr)
        print("Set EIGHTOS_REPO or place 8os/ as a peer directory.", file=sys.stderr)
        return 1
    if not (eightos_repo / "ir" / "_kernel" / "scope" / f"{SCOPE}.md").exists():
        print(
            f"ERROR: scope {SCOPE!r} not registered at "
            f"ir/_kernel/scope/{SCOPE}.md",
            file=sys.stderr,
        )
        return 1

    original_cwd = Path.cwd()
    os.chdir(eightos_repo)
    try:
        # Setup
        _bootstrap_meta_program(eightos_repo)
        _clean_prior_run_state(eightos_repo)
        run_op("kernel.reindex", {"mode": "full"})

        # Phase 1
        print("\n=== Phase 1 — Run 1: meta-composition ===")
        _tick_until_quiescent(eightos_repo, max_ticks=10)

        # Phase 2
        print("\n=== Phase 2 — Intermediate authoring ===")
        emissions = _read_meta_emissions(eightos_repo)
        print(f"Meta-program emitted {len(emissions)} child programs:")
        for em in emissions:
            print(
                f"  - authoring {em['program_id']} "
                f"(discriminator={em['discriminator']}, "
                f"body_chars={len(em['intention_body'])})"
            )
            run_op(
                "kernel.ir.new",
                {
                    "scope_id": SCOPE,
                    "slug": em["program_id"],
                    "tier": 1,
                    "projection_types": ["prism-ir"],
                    "intention_text": em["intention_body"],
                    "collapsed_summary": em["collapsed_summary"],
                    "authority_level": "convention",
                    "authored_by": "meta.emit-strategies",
                    "authored_via": "outside",
                    "domain": "decomposition-strategy-prism-decomposer",
                },
            )
        print(
            f"  authored {len(emissions)} tier-1 (I, R) records via kernel.ir.new"
        )

        # Phase 3
        print("\n=== Phase 3 — Run 2: child execution ===")
        _tick_until_quiescent(eightos_repo, max_ticks=20)

        # Phase 4
        print("\n=== Phase 4 — Comparison ===")
        chunk_ids = [
            f"{em['program_id']}-chunk" for em in emissions
        ]
        _author_comparison_intention(chunk_ids)
        _tick_until_quiescent(eightos_repo, max_ticks=5)

    finally:
        os.chdir(original_cwd)

    artifact = DEMO_REPO_ROOT / "output" / "comparison.md"
    if artifact.exists():
        print()
        print(
            f"✔ Comparison artifact: "
            f"{artifact.relative_to(DEMO_REPO_ROOT)}  "
            f"({artifact.stat().st_size} bytes)"
        )
        return 0
    print(
        f"\n✗ Demo finished but no comparison.md at {artifact}",
        file=sys.stderr,
    )
    return 2


def _resolve_eightos_repo() -> Path:
    return Path(
        os.environ.get("EIGHTOS_REPO") or DEMO_REPO_ROOT.parent / "8os"
    ).resolve()


def _bootstrap_meta_program(eightos_repo: Path) -> None:
    src = DEMO_REPO_ROOT / "prism" / META_PROGRAM_FILENAME
    dst = eightos_repo / "ir" / SCOPE / META_PROGRAM_FILENAME
    dst.parent.mkdir(parents=True, exist_ok=True)
    needs_copy = not dst.exists() or src.read_bytes() != dst.read_bytes()
    if needs_copy:
        shutil.copy2(src, dst)
        print(
            f"[bootstrap] Installed meta-program at "
            f"{dst.relative_to(eightos_repo)}"
        )
    else:
        print(
            f"[bootstrap] Meta-program already in place at "
            f"{dst.relative_to(eightos_repo)}"
        )


def _clean_prior_run_state(eightos_repo: Path) -> None:
    """Idempotency: remove prior strategy.* records, comparison record,
    and the meta-program's children (so the meta decomposes fresh)."""
    scope_dir = eightos_repo / "ir" / SCOPE
    if not scope_dir.exists():
        return

    meta_children_dir = scope_dir / f"{META_PROGRAM_ID}.prism"
    if meta_children_dir.exists():
        shutil.rmtree(meta_children_dir)
        print(f"[clean] removed {meta_children_dir.relative_to(eightos_repo)}/")

    for path in scope_dir.glob("strategy.*"):
        if path.is_dir():
            shutil.rmtree(path)
            print(f"[clean] removed {path.relative_to(eightos_repo)}/")
        else:
            path.unlink()
            print(f"[clean] removed {path.relative_to(eightos_repo)}")

    for name in (f"{COMPARISON_INTENTION_ID}.md",):
        path = scope_dir / name
        if path.exists():
            path.unlink()
            print(f"[clean] removed {path.relative_to(eightos_repo)}")


def _tick_until_quiescent(eightos_repo: Path, max_ticks: int) -> None:
    for tick_n in range(1, max_ticks + 1):
        summary = factory_tick(eightos_repo, SCOPE)
        leaves = summary["leaves_found"]
        print(f"  tick {tick_n}: leaves={leaves}")
        if leaves == 0:
            return
        for d in summary["dispatched"]:
            iid = d["intention_id"]
            ok = d["ok"]
            if d.get("materialized_children") is not None:
                tag = f"materialized {d['materialized_children']} children"
            elif ok:
                tag = "resolved"
            else:
                tag = f"FAILED: {d.get('error')}"
            print(f"    {iid} :: {tag}")
        # Detect dispatch failures and stop early.
        if any(not d["ok"] for d in summary["dispatched"]):
            print("  dispatch failed; aborting.")
            return
    print(f"  hit max_ticks={max_ticks}; aborting.")


def _read_meta_emissions(eightos_repo: Path) -> list[dict[str, Any]]:
    """Read the meta-program's emit_strategies task resolution and extract
    the emissions list from its JSON-encoded resolution_text."""
    record_path = (
        eightos_repo
        / "ir"
        / SCOPE
        / f"{META_PROGRAM_ID}.prism"
        / f"{META_EMIT_TASK_ID}.md"
    )
    if not record_path.exists():
        raise RuntimeError(
            f"emit_strategies task record not found at {record_path}; "
            f"Phase 1 didn't materialize the meta-program's children"
        )
    rec = parse_file(record_path)
    if rec.resolution_text is None:
        raise RuntimeError(
            f"{record_path.name} has no resolution_text; "
            f"Phase 1 didn't dispatch the emit_strategies task"
        )
    payload = json.loads(rec.resolution_text)
    emissions = payload.get("emissions") or []
    if not emissions:
        raise RuntimeError(
            f"meta-program's resolution carries no emissions"
        )
    return emissions


def _author_comparison_intention(chunk_ids: list[str]) -> None:
    """Author a tier-1 (I, R) for Phase 4. depends_on the three chunk
    records; body carries embedded prism_operator pointing at
    meta.compare-strategies."""
    body = (
        "# Intention\n\n"
        "Phase 4 of the decomposition-strategy demo. Reads the three "
        "strategy chunkers' resolutions (token-count, structural, "
        "density) and emits a side-by-side comparison artifact at "
        "`output/comparison.md`. Authored by the orchestrator after "
        "Phase 3 completes.\n\n"
        "```yaml\n"
        "prism_operator:\n"
        "  op: script\n"
        "  resolver: meta.compare-strategies\n"
        "```\n"
    )
    run_op(
        "kernel.ir.new",
        {
            "scope_id": SCOPE,
            "slug": COMPARISON_INTENTION_ID,
            "tier": 1,
            "projection_types": [],
            "intention_text": body,
            "collapsed_summary": (
                "Comparison phase — read three strategy chunkers' outputs, "
                "emit side-by-side comparison.md."
            ),
            "depends_on": chunk_ids,
            "authority_level": "convention",
            "authored_by": "decomposition-strategy-orchestrator",
            "authored_via": "outside",
        },
    )
    print(f"  authored comparison intention; depends_on={chunk_ids}")


if __name__ == "__main__":
    sys.exit(main())
