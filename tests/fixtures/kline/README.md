# K-line stage fixtures

Machines for RealityEngine_CI's `kline-boundaries` stage (SURFACE_SPEC
"Windows: what bounds a K-line", order of work, phase 1). They are not corpus
machines: nothing loads them at boot. The stage POSTs them to each voter,
drives them with explicit vectors through `POST /api/perceive`, reads the
K-lines and deletes them. They omit the corpus metadata (`governance`,
`triggerConfig`) for that reason.

They sit in the band `[17800:17847]`, which no corpus or localAI machine's
region overlaps (checked 2026-12-20). The band is no longer above the corpus:
the corpus has grown past it (its highest region ends at 20206), so a new
region in the band must be checked against the corpus.

| fixture | regions (in, out) | what it exercises |
|---|---|---|
| `KLFX-RS1`, `KLFX-RS2` | `[17800:2]→[17802:1]`, `[17802:1]→[17801:1]` | RS1's milestone writes cell 17802, which RS2's initial event reads, so RS1's K-line splices into RS2's; RS2's output returns on RS1's input cell 17801, read by RS1's `rs1-c`, so RS2's K-line splices back into RS1's, which runs on and completes (`re-kline/3`, RealityEngine_CI#1103; nothing closes `fed-back`) |
| `KLFX-TWO` | `[17842:2]→[17843:1]` | two CESs of one machine (`klfx-alpha`): `two-p` writes cell 17843, which `two-q` reads, a splice with `change: "sequence"` |
| `KLFX-D1`, `KLFX-D2` | `[17845:1]→[17846:1]`, `[17846:1]→[17847:1]` | D1 (`klfx-alpha`) writes cell 17846, which D2 (`klfx-beta`) reads, a splice with `change: "domain"` |
| `KLFX-LOOP` | `[17810:2]→[17812:1]` | `a → (b \| c)`, `b → (b \| a)`, `c` final: the drive `[1,1] [1,0] [1,0] [1,1] [0,1]` reads `a b b a c`, a dwell and a return to the initial event inside one K-line |
| `KLFX-SELF` | `[17820:2]→[17821:1]` | a milestone whose output cell is inside its own input: held on `[1,1]`, it stays one member, closes nothing `fed-back`, and records one run |
| `KLFX-LONG` | `[17830:2]→[17832:1]` | a six-event path, longer than a small `klineMaxSpan`: it closes `windowed`, and its continuation is contiguous |
| `KLFX-FLOW` | `[17838:2]→[17840:1]` | flow windows (phase 2): one cell moving alone matches nothing, so a flow K-line opens with no episode and quiet steps close it `quiescent`; a path through `f1` and `f2` lies inside one flow K-line, which lists the episode |
| `invalid/KLFX-NOT-DISJOINT` | `[17836:1]→[17837:1]` | CESs that are not disjoint: refused by `scripts/check-ces-disjoint.py`, at an engine's boot, and with 422 on POST |
