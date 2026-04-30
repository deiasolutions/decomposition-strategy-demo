# decomposition-strategy-demo

A working composition of programs producing programs at runtime, hosted by the same substrate. The composition is the demonstration.

This is **Demo #3 in the publish-track demo trio.** See the [8OS overview](https://github.com/deiasolutions/8os/blob/main/docs/8OS-OVERVIEW-v3.md) for context on the trio. The full writeup is at [`docs/writeup.md`](docs/writeup.md).

## What this demo witnesses (and what it does not)

This demo witnesses **self-composition under runtime substrate hosting** — that the kernel hosts a [PRISM-IR](https://github.com/deiasolutions/prism-ir) program whose resolution is more PRISM-IR programs the same kernel then runs, with no kernel changes between phases and no distinguishing treatment for human-authored vs program-authored records.

It does not witness LLM mediation (Demo #2 / SCAN does that), outside-call adapter integration (Demo #1 / L-system does that), or richer composition patterns. It witnesses the bare property that the substrate's primitives suffice for the loop to close.

## The trio

- **Demo #1 — [`lsystem-demo`](https://github.com/deiasolutions/lsystem-demo)** — deterministic decomposer + browser-driven outside-call adapter. Renders Lindenmayer fractals.
- **Demo #2 — [SCAN dogfood](https://github.com/deiasolutions/8os/blob/main/docs/demos/scan.md)** — LLM-mediated decomposer + real HTTP fetches. Produces a daily-briefing artifact.
- **Demo #3 — this repo** — programs producing programs. No outside calls, no LLM mediation. Self-composition witness.

Three structurally distinct uses of the same kernel. Together they demonstrate that the decomposer slot is general.

## Pinned versions

- 8OS binary: `v1.1.0-dev.6`
- PRISM-IR spec: `v1.1`
- All resolvers deterministic Python; no API spend; no external network.

## Layout

```
docs/contract.md              Piece 1 — self-composition contract.
docs/writeup.md               Piece 5 — the demo writeup (publishable artifact).
prism/decomposition-meta.prism.md
                              The meta-program. Phase 1's input.
seed/notes-on-substrate-composition.md
                              Fixed seed input (~1100 words).
harness/run_demo.py           Single-command orchestrator (4 phases).
harness/resolvers/            Five resolvers: deterministic decomposer,
                              meta-emit, three chunkers, comparison.
output/comparison.md          Final artifact produced at demo run time.
```

## Reproduce

The demo's resolver and scope records are committed in the 8OS repo at `8os/ir/_kernel/{scope,resolver}/`.

```bash
# Clone both repos side by side
git clone https://github.com/deiasolutions/8os.git
git clone https://github.com/deiasolutions/decomposition-strategy-demo.git

# Pin 8OS, install
( cd 8os && git checkout v1.1.0-dev.6 && uv venv && uv pip install -e . )

# Run the demo
( cd 8os && .venv/bin/python ../decomposition-strategy-demo/harness/run_demo.py )
```

Total wall-clock: ~1 second offline. Total API spend: $0.

The output is a Markdown artifact at `output/comparison.md` showing how the three decomposition strategies (token-count, structural, density) produce visibly different chunk boundaries on the same seed input. The strategies themselves are illustrative, not principled. The witness is not in the strategies; it is in how the substrate hosted them.

## License

Apache 2.0. See [`LICENSE`](LICENSE).
