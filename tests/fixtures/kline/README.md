# K-line stage fixtures

Machines for RealityEngine_CI's `kline-boundaries` stage (SURFACE_SPEC
"Windows: what bounds a K-line", order of work, phase 1). They are not corpus
machines: nothing loads them at boot. The stage POSTs them to each voter,
drives them with explicit vectors through `POST /api/perceive`, reads the
K-lines and deletes them. They omit the corpus metadata (`governance`,
`triggerConfig`) for that reason.

They sit in the band `[17800:17841]`, above every region the corpus and the
factory domains use (the highest ends at 17710 on 2026-11-29).

| fixture | regions (in, out) | what it exercises |
|---|---|---|
| `KLFX-RS1`, `KLFX-RS2` | `[17800:2]→[17802:1]`, `[17802:1]→[17801:1]` | RS1's dwelling milestone feeds RS2, so RS2's K-line joins RS1's chain; RS2's output returns on RS1's input cell 17801, which closes RS1's member `fed-back` and opens a `feedback` K-line rooting a new chain |
| `KLFX-LOOP` | `[17810:2]→[17812:1]` | `a → (b \| c)`, `b → (b \| a)`, `c` final: the drive `[1,1] [1,0] [1,0] [1,1] [0,1]` reads `a b b a c`, a dwell and a return to the initial event inside one K-line |
| `KLFX-SELF` | `[17820:2]→[17821:1]` | a milestone whose output cell is inside its own input: held on `[1,1]`, it stays one member, closes nothing `fed-back`, and records one run |
| `KLFX-LONG` | `[17830:2]→[17832:1]` | a six-event path, longer than a small `klineMaxSpan`: it closes `windowed`, and its continuation is contiguous |
| `KLFX-FLOW` | `[17838:2]→[17840:1]` | flow windows (phase 2): one cell moving alone matches nothing, so a flow K-line opens with no episode and quiet steps close it `quiescent`; a path through `f1` and `f2` lies inside one flow K-line, which lists the episode |
| `invalid/KLFX-NOT-DISJOINT` | `[17836:1]→[17837:1]` | CESs that are not disjoint: refused by `scripts/check-ces-disjoint.py`, at an engine's boot, and with 422 on POST |
