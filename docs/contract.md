# Self-composition contract

**Substrate:** the 8OS kernel binary at `1.1.0-dev.6`, plus the factory machinery at `8os/src/eightos/factory/`. Both are unchanged by this demo.
**Hosted in:** the host 8OS repo. Kernel records are authored under `ir/decomposition-strategy/`; the `_kernel.scope` record for that scope is authored once at translator initialization if it does not already exist; resolvers register through `_kernel.resolver` records as in prior demos.
**Reachable via:** `eightos.factory.tick(repo, scope='decomposition-strategy')` and `eightos.sdk._runner.run('kernel.ir.new', ...)`. Both are public Python APIs already exercised by the L-system and SCAN demos.

This document fixes the contract between this demo and the substrate. Pieces 2–5 are written against these facts and against nothing else. Demo #3's claim — *the substrate composes itself* — only cashes out if the contract is observable phase-by-phase rather than buried in a single auto-materializing dispatch. That shape is the load-bearing decision below.

## Phases

The demo runs in four named, manually-dispatched phases. Each phase is a separate, observable, citable step in the writeup's trace.

| Phase | Name | What runs | Output |
|---|---|---|---|
| 1 | **Run 1 — meta-composition** | `factory.tick(scope='decomposition-strategy')` walks the meta-program. The meta-resolver emits child PRISM-IR programs as resolution payloads. | One resolved meta-program record with N child-program emissions in its `resolution_value`. |
| 2 | **Intermediate authoring** | The orchestrator (`harness/run_demo.py`) reads the meta-program's resolutions and authors each child PRISM-IR program as a fresh tier-1 `(I, R)` via `kernel.ir.new`. The canonical authoring path produces a tier-3 creation event per child, with full provenance, observable in the trace. | N tier-1 PRISM-IR records under `ir/decomposition-strategy/strategy.<discriminator>.prism.md`, plus N tier-3 creation events. |
| 3 | **Run 2 — child execution** | `factory.tick(scope='decomposition-strategy')` again. The N child programs are independent (no `depends_on` edges between them); each decomposes into its own sub-graph, runs its strategy against the seed input, and resolves. | Each child's terminal resolution_text carries that strategy's decomposition output. |
| 4 | **Comparison** | A small final resolver reads all N children's terminal outputs and emits a side-by-side comparison artifact. | `output/comparison.md` (Markdown table + verdicts). |

The phase boundaries are deliberate. Phase 2 is the orchestrator's job, not the kernel's. The meta-resolver does not call `kernel.ir.new` itself; resolvers do not reach into the SDK. This separation of concerns matches the SCAN dogfood pattern (decomposer returns a graph spec; the materializer authors records) but at a different point in the pipeline: here the materializer-equivalent is the orchestrator script reading resolutions and authoring fresh top-level programs.

## Emission shape (Phase 1 → Phase 2 boundary)

The meta-program's terminal resolver — `meta.emit-strategies` — produces a structured payload conforming to the shape below.

```json
{
  "meta_id": "decomposition-strategy",
  "seed_input_path": "seed/notes-on-substrate-composition.md",
  "emissions": [
    {
      "discriminator": "token-count",
      "program_id": "strategy.token-count",
      "collapsed_summary": "<one-line summary>",
      "intention_body": "<markdown body — Intention prose + fenced YAML PRISM-IR program, no 8OS frontmatter>"
    },
    {
      "discriminator": "structural",
      "program_id": "strategy.structural",
      "collapsed_summary": "<one-line summary>",
      "intention_body": "<markdown body — Intention prose + fenced YAML PRISM-IR program, no 8OS frontmatter>"
    },
    {
      "discriminator": "density",
      "program_id": "strategy.density",
      "collapsed_summary": "<one-line summary>",
      "intention_body": "<markdown body — Intention prose + fenced YAML PRISM-IR program, no 8OS frontmatter>"
    }
  ]
}
```

Each emission carries the body of a PRISM-IR program (Intention prose + fenced YAML `prism:` block) but **not** the surrounding 8OS frontmatter. `kernel.ir.new` builds the canonical frontmatter from explicit payload fields; the body carries the PRISM-IR YAML fence the decomposer reads. This split keeps the meta-resolver out of frontmatter-construction work that the SDK already does correctly.

The `discriminator` is the throughline used everywhere downstream (comparison row labels, output filenames, log lines). The `program_id` is the kernel slug used in Phase 2's `kernel.ir.new` call. The `collapsed_summary` populates the (I, R)'s collapsed_summary field.

The orchestrator does not interpret `intention_body` beyond passing it through to `kernel.ir.new`. The body is opaque to Phase 2; only Phase 3's `factory.tick` interprets it.

## Authoring discipline (Phase 2)

The orchestrator processes the meta-program's emissions through the canonical SDK authoring path. For each emission:

```python
run_op('kernel.ir.new', {
    'scope_id': 'decomposition-strategy',
    'slug': em['program_id'],                 # e.g. "strategy.token-count"
    'tier': 1,
    'projection_types': ['prism-ir'],
    'intention_text': em['intention_body'],
    'collapsed_summary': em['collapsed_summary'],
    'authority_level': 'convention',
    'authored_by': 'meta.emit-strategies',
    'authored_via': 'outside',
})
```

Going through `kernel.ir.new` (rather than direct file-write + reindex) is deliberate. Tier-1 program records authored after the kernel is fully running belong on the canonical authoring path: each child's creation produces a tier-3 event with full provenance (`authored_by: meta.emit-strategies`, `authored_via: outside`, `authored_on: <iso>`), observable in the JSONL ledger and citable in the writeup. The trace gets to show *the kernel observing itself receiving programs as the resolutions of a program* — which is the headline.

The SDK builds the canonical frontmatter from the explicit payload fields above; the meta-resolver does not duplicate that work. After all emissions are authored, no manual `kernel.reindex` is needed — `kernel.ir.new` updates indexes per-write as part of its atomic commit.

The L-system bootstrap pattern (file-write + reindex) and SCAN's bootstrap script use that path for program installations made *before* the kernel is fully online, when the kernel infrastructure (scopes, resolvers) is itself being installed. Demo #3's children are authored *after* the kernel is online, by another program already running on it. Different timing, different right path. (`kernel.ir.new` is what application-level tier-1 authoring is for.)

## Idempotency

`run_demo.py` clears prior demo state at start: deletes `ir/decomposition-strategy/strategy.*.prism.md` files and their `.prism/` subdirectories (containing materialized children from any prior Phase 3), deletes the comparison intention record, refreshes indexes. Each run begins from a clean kernel state and produces identical artifacts.

Clean-then-rerun is preferred over catch-on-conflict: simpler code, more reproducible witness, and `kernel.ir.new`'s `ID_CONFLICT` rejection is a real failure mode best signaled honestly when it happens (e.g., if two demo runs accidentally race) rather than caught silently. The orchestrator runs sequentially, single-process; `ID_CONFLICT` should not occur in the happy path.

## Dispatch shape (Phase 3)

`factory.tick(scope='decomposition-strategy')` is called repeatedly until no leaves remain, exactly as in the L-system and SCAN demos. The N child programs decompose, materialize, and resolve concurrently in tick rounds; their sub-graphs are independent. No new tick semantics are needed.

Each child program's terminal node emits the strategy's decomposition of the seed input as `resolution_value`. The shape is fixed across strategies for the comparison reporter:

```json
{
  "strategy_id": "<strategy>",
  "seed_input_path": "seed/notes-on-substrate-composition.md",
  "chunks": [
    { "ordinal": 0, "char_offset_start": 0, "char_offset_end": 412, "summary": "<one-line>" },
    ...
  ],
  "metrics": {
    "chunk_count": <int>,
    "mean_chunk_chars": <int>,
    "min_chunk_chars": <int>,
    "max_chunk_chars": <int>
  }
}
```

Each chunk references the seed by character offset, not by inlined text — keeps the (I, R) records small and the comparison reporter's job mechanical (read the offsets, slice the seed text). All three strategies produce the same chunk shape; only the boundaries differ.

## Comparison shape (Phase 4)

A final resolver — `meta.compare-strategies` — runs against a tier-1 (I, R) authored by the orchestrator after Phase 3 completes. The resolver reads the three child programs' terminal resolution_values via `kernel.ir.get`, formats a Markdown table of metrics + boundary maps (one row per discriminator: `token-count`, `structural`, `density`), writes it to `output/comparison.md`, and returns `{path, summary}` as its resolution.

The comparison artifact is not a PRISM-IR program. It is a final output, a peer to the L-system's PNG render and SCAN's briefing markdown. Its shape is fixed in Piece 5 (writeup) so the trace can cite it.

## Reachability and runbook

The demo runs offline. No API keys, no external network, no auth. All composition is deterministic.

```bash
# One-time setup
cd 8os
uv sync

# Demo run (from this repo)
cd decomposition-strategy-demo/harness
.venv/bin/python run_demo.py
```

`run_demo.py` orchestrates the four phases as a single command. Each phase prints its own boundary line; the writeup's trace is a literal extract of the script's stdout.

## Worked example (Python skeleton)

```python
from eightos.factory import tick as factory_tick
from eightos.sdk._runner import run as run_op

_clean_prior_run(repo)                   # idempotency: delete prior strategy.* records + comparison

# Phase 1 — Run 1: meta-composition
while factory_tick(repo, scope='decomposition-strategy')['leaves_found']:
    pass

# Phase 2 — Intermediate authoring (canonical SDK authoring path)
emissions = _read_meta_emissions(repo)   # reads meta-program's resolution_value
for em in emissions:
    run_op('kernel.ir.new', {
        'scope_id': 'decomposition-strategy',
        'slug': em['program_id'],
        'tier': 1,
        'projection_types': ['prism-ir'],
        'intention_text': em['intention_body'],
        'collapsed_summary': em['collapsed_summary'],
        'authority_level': 'convention',
        'authored_by': 'meta.emit-strategies',
        'authored_via': 'outside',
    })

# Phase 3 — Run 2: child execution
while factory_tick(repo, scope='decomposition-strategy')['leaves_found']:
    pass

# Phase 4 — Comparison
_author_comparison_intention(repo)       # tier-1 (I, R), depends_on the three children
while factory_tick(repo, scope='decomposition-strategy')['leaves_found']:
    pass
print(_load_comparison_artifact(repo))
```

This skeleton is the entire orchestration layer. Phases 1, 3, and 4 are the same `factory.tick` call against the same scope; the only thing that changes between them is the set of unresolved leaves the kernel sees, which is in turn determined by what records exist on disk. Phase 2 is the bridge that turns Phase 1's resolutions into Phase 3's intentions — the moment of self-composition.

## Pinned references

- 8OS kernel binary: `1.1.0-dev.6` (this demo runs against it unchanged).
- Factory tick: `8os/src/eightos/factory/tick.py`.
- `kernel.ir.new` schema: `8os/src/eightos/schemas/kernel.ir.new.v1.input.json`.
- Decomposer pattern (graph-producing resolver): `8os/src/eightos/factory/decomposer.py` and `8os/src/eightos/factory/materializer.py` — the pattern this demo's meta-resolver does *not* use, deliberately.
- L-system bootstrap pattern (program installation by file write + reindex): `8os/scripts/run-scan-dogfood.py` and `lsystem-demo/harness/run_demo.py:_bootstrap_root_record`.
- Strategy chunker resolvers (one each, registered as `_kernel.resolver` records): `chunker.token-count`, `chunker.structural`, `chunker.density`. Implementations at `harness/resolvers/chunker_token_count.py`, `chunker_structural.py`, `chunker_density.py` (Piece 3).
- Meta-resolver: `meta.emit-strategies`. Implementation at `harness/resolvers/meta_emit_strategies.py` (Piece 3).
- Comparison resolver: `meta.compare-strategies`. Implementation at `harness/resolvers/meta_compare_strategies.py` (Piece 3).
- Identifier convention: program ids are `strategy.<discriminator>`; chunker resolver ids are `chunker.<discriminator>`; meta resolvers are `meta.<role>`. The discriminator (`token-count`, `structural`, `density`) is the throughline used as comparison row labels and emission tags.

The 8OS commit hash this contract was derived against will be pinned in the writeup at demo run time.

## Out-of-scope items

- **LLM-mediated child decomposers.** Deterministic Python only. The LLM-mediated decomposer slot is witnessed by SCAN. Demo #3 deliberately holds that variable fixed so the self-composition claim stands on its own.
- **Autonomous dispatch.** The orchestrator runs each phase explicitly. Autonomy (a kernel that rolls Phase 1 → Phase 2 → Phase 3 → Phase 4 without intervention) is a separate witness, deferred.
- **New kernel features.** No new SDK ops, no new projection types, no spec amendments. If a need surfaces during Pieces 2–5, the resolution is logged in `docs/findings.md` and routed back to the 8OS project rather than worked around in this demo.
- **More than three strategies.** The witness is "the substrate composes itself"; it is not "exhaustive coverage of decomposition algorithms." Three illustrative strategies suffice.

If any of these proves load-bearing during Pieces 2–5, the resolution is logged in `docs/findings.md` and surfaced back rather than worked around.
