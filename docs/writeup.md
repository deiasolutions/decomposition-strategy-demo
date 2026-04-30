# Decomposition strategy — empirical witness for substrate self-composition

A working composition of one PRISM-IR program whose resolution is more
PRISM-IR programs that the same substrate then runs. The meta-program
emits three child PRISM-IR programs as its resolution payload; the
orchestrator authors them as tier-1 (I, R) records via the kernel's
canonical authoring path; a second factory tick dispatches them; a final
phase compares their outputs side-by-side. Four named phases, manually
dispatched, observable end-to-end in the kernel ledger.

This is Demo #3 in the publish-track demo trio. Demo #1
([`lsystem-demo`](https://github.com/deiasolutions/lsystem-demo))
witnesses composition across independently-built systems with a
deterministic decomposer and a browser-driven outside-call adapter.
Demo #2 (the SCAN dogfood, in
[`deiasolutions/8os/ir/dogfood-scan/`](https://github.com/deiasolutions/8os/tree/v1.1.0-dev.6/ir/dogfood-scan))
witnesses LLM-mediated decomposition with real HTTP fetches. Demo #3
witnesses self-composition: the substrate observing the resolutions of
one of its programs become the intentions of three more.

## Composing primitives

Demo #3 has no external system on the demo's edge. The composition
happens inside the substrate.

| Primitive | Role in the demo | Source |
|---|---|---|
| **PRISM-IR v1.1** | Declares both the meta-program and the three child strategy programs. The same Level-1 grammar describes the workflow that emits programs and the workflows the emissions become. | [`deiasolutions/prism-ir`](https://github.com/deiasolutions/prism-ir) (language spec) |
| **8OS v1.1.0-dev.6** | Hosts every PRISM-IR program in the demo as an (I, R) graph. Materializes via the demo's deterministic decomposer; the factory walks the records in topological order; resolution events land on the tier-3 ledger; `kernel.ir.new` is the canonical authoring path for each new program (including the three that don't exist until Phase 2). | [`deiasolutions/8os`](https://github.com/deiasolutions/8os) at tag `v1.1.0-dev.6` |
| **Demo's resolvers** | Five small Python files (≈600 lines total): a deterministic decomposer, the meta-emit resolver, three chunker resolvers, the comparison reporter. None of them know about each other; all communicate through the kernel ledger. | [`harness/resolvers/`](../harness/resolvers/) |

No outside-call bridge. No LLM. No external network. The composition is
entirely between the substrate and programs the substrate hosts —
including programs that did not exist at the start of the run.

## The decomposer slot, filled deterministically (again)

8OS does not parse PRISM-IR directly. The kernel's pattern, established
by Block 3's SCAN demo, is to register a **decomposer resolver** that
reads a PRISM-IR document body and emits a graph specification the
kernel's materializer authors as (I, R) records. The factory's walker
then processes those records uniformly.

Three demos exercise the same decomposer slot with three different
fills:

- **SCAN** fills it with an LLM-bridged decomposer (Anthropic Messages
  API + vendored prompt + JSON parse).
- **L-system** fills it with a deterministic in-process Python
  translator that reads PRISM-IR YAML and unrolls back-edges using the
  program's `params.target_iterations`. The decomposer slot generality
  framing is laid out in detail in
  [`lsystem-demo/docs/koch-snowflake.md`](https://github.com/deiasolutions/lsystem-demo/blob/main/docs/koch-snowflake.md);
  this writeup extends rather than restates that argument.
- **Demo #3** fills it with another deterministic in-process Python
  translator
  ([`harness/resolvers/prism_decomposer.py`](../harness/resolvers/prism_decomposer.py)) —
  ported from L-system's, with one bug fix (the namespacing block now
  runs in both back-edge and no-back-edge code paths). All four
  PRISM-IR programs in this demo (the meta-program plus the three
  child strategies) are decomposed by it.

The third fill is not the witness. The witness is the next paragraph.

## The new claim: the (I, R) graph as both intermediate and output

In Demo #1 and Demo #2, the (I, R) graph is the substrate's
**intermediate representation** of a workload: the kernel hosts the
graph; the workload's *output* is something else — a PNG, a briefing
markdown, an artifact with a different shape from the (I, R) records
that produced it.

In Demo #3, the (I, R) graph is also the substrate's output. Phase 1's
resolution payloads ARE three PRISM-IR programs; Phase 2's
`kernel.ir.new` calls turn those payloads INTO new (I, R) records; the
records the kernel ends up hosting at the end of Phase 2 are
structurally indistinguishable from the meta-program that produced
them. Both are tier-1 PRISM-IR programs in the same scope, authored
through the same SDK call, observable in the same JSONL ledger.

This is what "the substrate composes itself" cashes out to: the
substrate's own primitive (the (I, R) record) is sufficient to carry
the work product of one program back into the substrate as the
intention of another, with no privileged path and no asymmetry between
human-authored and program-authored records. The kernel does not know
which is which; nothing in the records' shape distinguishes them; the
factory dispatches both the same way.

## The four phases

The demo runs in four named phases. The phase boundaries are
manually-dispatched on purpose: each is a separate, citable beat in
the trace. Reading the trace below you can see exactly when one phase
hands off to the next.

### Phase 1 — Run 1: meta-composition

The orchestrator triggers `factory.tick(scope='decomposition-strategy')`.
The kernel's selector finds the deterministic decomposer (matched by
the meta-program's `domain: decomposition-strategy-prism-decomposer`
frontmatter field). The decomposer materializes one task child:
`decomposition-meta-emit_strategies`. The factory ticks again; the task
dispatches to `meta.emit-strategies`, which reads the seed and
constructs three child program bodies. The resolution lands on disk
with the three emissions JSON-encoded into `resolution_text`.

```
[bootstrap] Installed meta-program at ir/decomposition-strategy/decomposition-meta.prism.md

=== Phase 1 — Run 1: meta-composition ===
  tick 1: leaves=1
    decomposition-meta :: materialized 1 children
  tick 2: leaves=1
    decomposition-meta-emit_strategies :: resolved
  tick 3: leaves=0
```

### Phase 2 — Intermediate authoring

The orchestrator reads the meta-program's terminal resolution_text,
parses the emissions list (3 entries, each ~2500 chars of PRISM-IR
program body), and authors each as a tier-1 (I, R) via `kernel.ir.new`.
Each authoring produces its own tier-3 creation event with full
provenance (`authored_by: meta.emit-strategies`, `authored_via:
outside`, plus an iso-8601 `authored_on`). The records appear in the
ledger like any other tier-1 program.

```
=== Phase 2 — Intermediate authoring ===
Meta-program emitted 3 child programs:
  - authoring strategy.token-count (discriminator=token-count, body_chars=2509)
  - authoring strategy.structural (discriminator=structural, body_chars=2519)
  - authoring strategy.density (discriminator=density, body_chars=2499)
  authored 3 tier-1 (I, R) records via kernel.ir.new
```

### Phase 3 — Run 2: child execution

`factory.tick(scope='decomposition-strategy')` resumes. The three new
programs are independent (no `depends_on` between them), so the
kernel's selector runs the same deterministic decomposer against each
in parallel within the same tick. Each program decomposes into a
single child task (`strategy.<discriminator>-chunk`). The factory ticks
again; the three chunkers dispatch in parallel; each reads the seed
text, applies its strategy, and emits a chunks list as
`resolution_value`.

```
=== Phase 3 — Run 2: child execution ===
  tick 1: leaves=3
    strategy.density :: materialized 1 children
    strategy.structural :: materialized 1 children
    strategy.token-count :: materialized 1 children
  tick 2: leaves=3
    strategy.density-chunk :: resolved
    strategy.structural-chunk :: resolved
    strategy.token-count-chunk :: resolved
  tick 3: leaves=0
```

### Phase 4 — Comparison

The orchestrator authors a final tier-1 (I, R) (`comparison`) with
`depends_on: [strategy.token-count-chunk, strategy.structural-chunk,
strategy.density-chunk]` and a body carrying an embedded
`prism_operator: { resolver: meta.compare-strategies }`. The factory
dispatches it. The comparison resolver reads the three chunks records
via `read_upstream_resolution_value`, formats a Markdown table of
metrics + boundary maps, writes it to `output/comparison.md`, and
returns `{path, summary}` as its resolution.

```
=== Phase 4 — Comparison ===
  authored comparison intention; depends_on=['strategy.token-count-chunk', 'strategy.structural-chunk', 'strategy.density-chunk']
  tick 1: leaves=1
    comparison :: resolved
  tick 2: leaves=0

✔ Comparison artifact: output/comparison.md  (3277 bytes)
```

## The (I, R) graph at end of run

Records on disk after Phase 4 completes:

```
ir/decomposition-strategy/
├── decomposition-meta.prism.md                       (root, expanded)
├── decomposition-meta.prism/
│   ├── _node.md                                      (root, expanded)
│   └── decomposition-meta-emit_strategies.md         (resolved; emissions in resolution_text)
├── strategy.token-count.prism.md                     (resolved; child of meta-program emission)
├── strategy.token-count.prism/
│   ├── _node.md
│   └── strategy.token-count-chunk.md                 (resolved; chunks in resolution_text)
├── strategy.structural.prism.md
├── strategy.structural.prism/
│   ├── _node.md
│   └── strategy.structural-chunk.md
├── strategy.density.prism.md
├── strategy.density.prism/
│   ├── _node.md
│   └── strategy.density-chunk.md
└── comparison.md                                     (resolved; comparison.md path in resolution)
```

Twelve records total. The four PRISM-IR root programs (one written by
the demo's author, three written by the meta-program's resolver) sit at
the top level and are structurally identical — same projection_types,
same scope, same shape. Nothing in their on-disk form indicates which
were authored by humans and which by other programs.

## Real numbers (from the publishable run)

| Quantity | Value |
|---|---:|
| Total wall-clock | < 1 second |
| Total Anthropic API spend | $0 |
| Total external network requests | 0 |
| Phases | 4 |
| `factory.tick` invocations | 9 (3 Phase 1 + 3 Phase 3 + 2 Phase 4 + 1 zero-leaves terminator per phase) |
| Tier-1 PRISM-IR programs hosted at end | 4 (meta + three strategies) |
| Tier-1 (I, R) records authored via `kernel.ir.new` in Phase 2 | 3 |
| Tier-3 creation events for Phase-2 authorings | 3 |
| Seed input | 6,793 chars / ~1,100 words |
| Token-count strategy boundaries | 6 chunks (mean 1132 chars) |
| Structural strategy boundaries | 5 chunks (mean 1358 chars; aligned to `#`/`##` headings) |
| Density strategy boundaries | 4 chunks (mean 1696 chars; aligned to vocabulary-shift signals) |
| Comparison artifact size | 3,277 bytes |

The total spend is zero because every resolver in this demo is
in-process Python. The demo runs offline. The reproduction story is
correspondingly small: clone the repo, run one command, check the
output.

## The artifact

The comparison artifact at
[`output/comparison.md`](../output/comparison.md) shows the three
strategies' boundary maps side-by-side:

| Strategy | Chunk count | Mean chunk chars | Min | Max |
|---|---|---|---|---|
| `token-count` | 6 | 1132 | 622 | 1309 |
| `structural` | 5 | 1358 | 885 | 1588 |
| `density` | 4 | 1696 | 434 | 3150 |

The strategies disagree, as expected, in the dimensions you would
expect: token-count produces equal-sized chunks ignoring structure;
structural respects authored hierarchy at the cost of unequal sizes;
density produces variable sizes (smallest 434 chars at a vocabulary
shift; largest 3150 chars where vocabulary stayed broad). The
strategies are illustrative, not principled. The witness is not in the
strategies' chunk choices; it is in the substrate hosting all three
strategies' records, generating their resolutions, and comparing them
without distinguishing their authorial origin.

## Reproduce

The demo runs against pinned versions of the kernel and the demo
itself.

| System | Pin |
|---|---|
| 8OS binary | tag `v1.1.0-dev.6`; demo-registration commits in `ir/_kernel/scope/decomposition-strategy.md` and `ir/_kernel/resolver/decomposition-strategy-*.md`, `meta.*.md`, `chunker.*.md` |
| decomposition-strategy-demo | _PLACEHOLDER — final run commit_ |

Steps:

```bash
# 1. Clone both
mkdir -p ~/decomposition-strategy-run && cd ~/decomposition-strategy-run
git clone https://github.com/deiasolutions/8os.git
git clone https://github.com/deiasolutions/decomposition-strategy-demo.git

# 2. Pin to the published versions
( cd 8os && git checkout v1.1.0-dev.6 )
( cd decomposition-strategy-demo && git checkout <PLACEHOLDER> )

# 3. Install the kernel as an editable Python package
( cd 8os && uv venv && uv pip install -e . )

# 4. Run the demo
( cd 8os && .venv/bin/python ../decomposition-strategy-demo/harness/run_demo.py )
```

The harness writes the comparison artifact to
`decomposition-strategy-demo/output/comparison.md` and prints the
per-tick trace to stdout. There is no external service to start; no
API key to provision; no browser to install. The demo runs in seconds.

## Friction surfaced and fixed

Three small bugs surfaced during initial dry-run; all three were
committed before the publishable run.

- **L-system decomposer's namespacing path was incomplete.** The port
  from `lsystem-demo/harness/resolvers/prism_decomposer.py` revealed
  that the namespacing block (which prefixes child node ids with the
  parent program's id) only ran in the back-edge code path. Demo #3's
  programs have no back-edges, so the unnamespaced ids would have
  collided across the three child programs (all three would emit a
  task named `chunk`). Fix: moved the namespacing block to run in both
  paths. Documented in
  [`docs/contract.md`](contract.md) and
  [`harness/resolvers/prism_decomposer.py`](../harness/resolvers/prism_decomposer.py)
  ("Namespacing" comment block).

- **Phase 2 mechanic — file-write vs `kernel.ir.new`.** The contract's
  initial draft had the orchestrator write child programs to disk
  directly + `kernel.reindex`, citing the L-system bootstrap and SCAN
  bootstrap patterns as precedents. On review the precedent applied
  only to *infrastructure* installations (scopes, resolvers, the
  workload root before the kernel was online). Demo #3's children are
  tier-1 programs authored *after* the kernel is fully online, by
  another program. The canonical authoring path (`kernel.ir.new`) is
  what tier-1 application authoring is for, and it produces the
  per-record tier-3 creation events that strengthen the witness. Fix:
  contract revised; orchestrator switched to `kernel.ir.new`. The
  reasoning is preserved in
  [`docs/contract.md`'s "Authoring discipline" section](contract.md#authoring-discipline-phase-2).

- **`resolution_value` is not stored on the (I, R) record.** The
  meta-resolver initially returned a small JSON summary in
  `resolution_text` and the full emissions list in `resolution_value`.
  This worked at dispatch time (the tier-3 event got the full
  emissions) but failed at the orchestrator's read step
  (`resolution_value` is event-only; the (I, R) record stores only
  `resolution_text`). Fix: meta-resolver's `adapt()` now JSON-encodes
  the full emissions payload into `resolution_text`. Standard pattern
  for inter-resolver structured data; documented in L-system's
  resolvers; just hadn't bitten this demo until Phase 2's read.

Neither fix touches the kernel; all three are demo-side. The 8OS
binary is the v1.1.0-dev.6 release verbatim.

## What this demo witnesses (and what it does not)

This demo witnesses **substrate self-composition**: that the kernel
and factory machinery host programs that emit programs that the same
machinery then runs, with no kernel features added between the two
runs and no on-disk asymmetry between human-authored and
program-authored records. The empirical witness is the trace above
plus the comparison artifact: the meta-program ran, three programs
were emitted as resolution payloads and authored via the canonical
SDK path, the three programs ran, the comparison resolved.

This demo does **not** witness:

- LLM-mediated self-composition. Demo #3's strategy generation is
  deterministic by design; the question of whether an LLM-mediated
  meta-program could emit programs the substrate would host the same
  way is unanswered here. (Likely yes; not demonstrated.)
- Recursive self-composition (programs emitting programs that emit
  programs). The meta-program's children do not themselves emit more
  programs; they each terminate in a single chunker task. Whether the
  substrate scales to deeper composition is not what this demo
  measures.
- Composition across heterogeneous languages or runtimes. All
  resolvers are Python; all programs are PRISM-IR Level-1. The L-system
  demo's three-system composition (PRISM-IR + 8OS + simdecisions
  React/p5.js) makes the heterogeneity claim with more reach.

The trio cashes out three structurally distinct composition properties
from the same substrate. Demo #3's contribution is the smallest of the
three but the most foundational: that the loop closes at the
substrate's primitive level. Without it, the other two demos are
elaborations of one-shot dispatch; with it, they are instances of a
substrate that knows how to host its own outputs as its own
intentions.

---

*Reciprocal references in the trio: this writeup is paired with
[`lsystem-demo/docs/koch-snowflake.md`](https://github.com/deiasolutions/lsystem-demo/blob/main/docs/koch-snowflake.md)
(Demo #1, decomposer-slot generality framed in detail there) and the
SCAN dogfood writeup at
[`8os/docs/demos/scan.md`](https://github.com/deiasolutions/8os/blob/v1.1.0-dev.6/docs/demos/scan.md)
(Demo #2, LLM-mediated decomposer fill).*
