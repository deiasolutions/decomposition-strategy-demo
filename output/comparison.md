# Decomposition-strategy comparison

Output of the decomposition-strategy demo — three strategies applied to the same fixed seed input, side by side. Each strategy is a tier-1 PRISM-IR program emitted by the meta-program (Run 1) and dispatched by the factory (Run 2). This comparison artifact is itself the resolution of a tier-1 (I, R) authored by the orchestrator at Phase 4.

**Seed input:** `seed/notes-on-substrate-composition.md` (6793 chars)

## Metrics

| Strategy | Chunk count | Mean chunk chars | Min | Max |
|---|---|---|---|---|
| `token-count` | 6 | 1132 | 622 | 1309 |
| `structural` | 5 | 1358 | 885 | 1588 |
| `density` | 4 | 1696 | 434 | 3150 |

## Boundary maps

Each row shows where one strategy placed its chunk boundaries as character offsets into the seed. The summary is the first sentence (or 80 chars) of each chunk.

### `token-count` (6 chunks)

| # | Start | End | Chars | Summary |
|---|---|---|---|---|
| 0 | 0 | 1192 | 1192 | # Notes on substrate composition  A substrate, in the sense used here, is a s... |
| 1 | 1192 | 2409 | 1217 | and the compiler does not need to know what the source language was used for. |
| 2 | 2409 | 3718 | 1309 | compositions it permits. |
| 3 | 3718 | 4927 | 1209 | to the hardware directly, generates code outside the IR, sends messages witho... |
| 4 | 4927 | 6171 | 1244 | failure cascades. |
| 5 | 6171 | 6793 | 622 | can carry the work product of a program back into the substrate as the intent... |

### `structural` (5 chunks)

| # | Start | End | Chars | Summary |
|---|---|---|---|---|
| 0 | 0 | 885 | 885 | # Notes on substrate composition |
| 1 | 885 | 2435 | 1550 | ## What a substrate is |
| 2 | 2435 | 4023 | 1588 | ## What composition looks like |
| 3 | 4023 | 5554 | 1531 | ## Why the substrate-vs-program distinction matters |
| 4 | 5554 | 6793 | 1239 | ## Closing observation |

### `density` (4 chunks)

| # | Start | End | Chars | Summary |
|---|---|---|---|---|
| 0 | 0 | 434 | 434 | # Notes on substrate composition  A substrate, in the sense used here, is a s... |
| 1 | 436 | 1899 | 1463 | This document is a short essay on substrate composition for use as a fixed se... |
| 2 | 1900 | 5050 | 3150 | If the substrate took positions on values, every program built on it would in... |
| 3 | 5052 | 6792 | 1740 | This asymmetry shapes the design space. |

## Self-composition trace

This artifact is the terminal output of a four-phase demo whose middle phase (Phase 2) authored three of the (I, R) records this comparison reads. Run 1 dispatched the meta-program; the meta-program's resolver emitted three child PRISM-IR programs as resolution payloads. The orchestrator authored those emissions as tier-1 (I, R) records via `kernel.ir.new`. Run 2 dispatched them. Phase 4 (this resolver) reads their terminal chunk records and produced this Markdown.

The substrate hosting all four phases is unchanged across phase boundaries. Demo #3's witness is that the kernel and factory machinery do not distinguish between programs authored by humans (the meta-program, originally) and programs authored by other programs (the three strategies, in Phase 2). They are tier-1 (I, R) records of the same shape; they go through the same `kernel.ir.new` path; their resolutions land in the same ledger.
