# Per-machine ISRE/OSRE reservation utilization (Machines#557), 2027-01-02

**Question (owner):** what percentage of the input (ISRE) and output (OSRE) cells each machine reserves does the machine actually use?

**Tool:** `scripts/static-reindex/utilization.py`, run on Machines `6336971` plus the EI factory package. The per-machine results are in `utilization.json`.

## What "used" means

| Measure | A cell counts when |
|---|---|
| **input used** | at least one CES event constrains it, meaning some element isn't the don't-care `{"value": -1}` |
| **input signal** (stricter) | some event asks more of it than 0: a non-zero letter, or a comparator or threshold |
| **output used** | some output event writes a non-zero value to it. Every output event writes the whole vector, so "written" alone would be 100% everywhere |
| **output observed** | it committed a value other than 0 or -1 in the full-corpus before-recording (5-of-5, 79 steps) |

## Corpus totals (1,582 machines)

| | Reserved | Used | % | Signal / observed % |
|---|---:|---:|---:|---:|
| Input (ISRE) | 10,602 | 9,252 | **87.3** | signal **65.1** |
| Output (OSRE) | 6,374 | 5,495 | **86.2** | observed **70.1** |

- **Fully used:** 1,041 machines use every reserved cell on both sides.
- **Median:** 100% on both sides.
- **Reserved but never signal:** 4,584 of 16,976 reserved cells, 27%.

## By domain

| Domain | Machines | Input % | Signal % | Output % | Observed % |
|---|---:|---:|---:|---:|---:|
| agriculture | 71 | 100 | 72.9 | 94.9 | 72.6 |
| ai-governance-regime | 18 | 100 | 100 | 52.3 | 52.3 |
| ai-services | 10 | 100 | 79.7 | 96.7 | 90.0 |
| built-space | 165 | 100 | 70.0 | 100 | 74.8 |
| community-services | 113 | 100 | 70.5 | 96.9 | 63.3 |
| data-center | 65 | 100 | 71.3 | 97.6 | 75.8 |
| digital-logic | 69 | 100 | 81.7 | 64.5 | 49.3 |
| energy | 187 | 100 | 72.5 | 100 | 97.9 |
| health-personal | 43 | 100 | 97.3 | 86.7 | 56.9 |
| health-services | 220 | 100 | 70.0 | 77.3 | 51.4 |
| **ifrs-accounting** | 225 | **25.0** | 25.0 | **50.0** | 50.0 |
| legal-services | 110 | 100 | 70.0 | 100 | 94.5 |
| life-balance | 110 | 100 | 70.0 | 100 | 57.7 |
| threat-dynamics | 11 | 100 | 100 | 62.7 | 62.7 |
| transportation | 165 | 100 | 70.0 | 100 | 91.8 |
| energy-infrastructure (factory) | 188 | 100 | 73.2 | 98.3 | not recorded together |

## Where the unused cells are: three shapes

| Shape (in, out) | Machines | Input signal % | Output % | Unused cells | What it is |
|---|---:|---:|---:|---:|---|
| **(30, 4)** | 105 | 30 | 100 | 2,205 | Domain interconnects: 10 composed source slots × 3 cells. Only 9 cells ever need a 1. **The other 21 must be exactly 0 in every event** ("no other source active"), so they are constrained but carry no signal |
| **(8, 4)** | 241, 225 of them IFRS | 30 | 52 | 1,810 | The IFRS template. 6 of 8 inputs are don't-care in every event, and 2 of 4 outputs are always 0. The reservation is headroom the template never uses |
| (4, 4) | 1,077 | 100 | 95 | 220 | The standard machine. Almost fully used |
| (4, 2) | 54, 50 of them digital-logic | 100 | 54 | 50 | Logic cells whose second output is only ever 0 |

Together, the interconnects and IFRS hold **4,015 of the 4,584 unused cells (88%)**.

## What this means

1. **The re-index doesn't recover this space, and shouldn't try to.**
   - It moves regions whole and never changes a machine's region length, so the 20% band headroom sits on top of these reservations.
   - Shrinking a region changes the machine's alphabet, and so its CESs. That's a corpus redesign, not a relocation.
   - Reclaiming the roughly 1.8k IFRS cells, or packing the interconnect slots, is a separate owner decision, and a candidate for V0.0.5 next to the allocator.
2. **The -1 seed (RealityEngine_CI#1289) hits the interconnects directly.**
   - **125 machines** have input cells that must be exactly 0 in every event, **2,355 cells** in all. Most are the (30, 4) interconnects: health-services 20, energy 16, built-space 15, transportation 15, and others.
   - **323 machines** have at least one input cell that some event requires to be 0.
   - *(Superseded by the owner's 2027-01-02 correction: a presented -1 matches every element.)* A silent slot therefore presents -1, which would match the `1` an event requires on it, so without an assertion every event of an interconnect matches while its sources are silent.
   - **Owner ruling, 2027-01-02:** the seed is -1, with an overriding assertion from the machine itself. The interconnects assert 0 for every cell they compose (declared in `inputComposition`), so a silent slot presents 0, not the wildcard -1, and their CESs stay as they are. It is this assertion that keeps them discriminating. Detail and the open spec points are on RealityEngine_CI#1289.
   - This is the first item for the seed impact analysis. **The engines can't fix it.** The fix is either:
     - the PE composition asserts 0 for every slot it composes; or
     - those elements become don't-care, which is a corpus change.
3. **The observed output (70.1%) is below the static output (86.2%).** That is expected. One 79-step drive doesn't exercise every output event, and the 135 co-load changes affect what some machines commit.
