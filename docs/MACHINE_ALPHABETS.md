# Machine alphabets: every CES is a regular expression over them

*In force since the first work on this codebase (May 2026); written down
2026-12-10 (owner). The normative statement is RealityEngine_CI `SURFACE_SPEC.md`,
"Machine ingestion" → "A machine's alphabets: every CES is a regular expression
over them" (1.5.0), resting on `RealityEngine_CI/MACHINE_CONCEPT.md` §1. This
document says what the rule asks of the corpus. Where
the two differ, the spec governs.*

## The rule

**All Critical Event Sequences within a machine MUST be expressible as a regular
expression over the same input alphabet and the same output alphabet.** The
ISRE is the composition of the input alphabets of all the corpus's machines,
which may or may not overlap.

**Every machine instance MUST follow it without deviation**: corpus
definitions, factory candidates, clones and every other instance. It is what
makes the machines' behaviour deterministic, and what keeps it deterministic.
A machine that breaks it is a defect to fix, not an exception to record.

## What it asks of a machine in this corpus

- **Critical events.** A Reality Event that is a member of a CES is a critical
  event. Its `isInitial` and final attributes are its own. Two critical events
  of one CES may have the same letter and still be distinct: `c*(a+b)*c` has
  four critical events, an initial `c`, `a`, `b`, and a final `c`.
- **One input alphabet.** Every element of every event of every CES in the
  machine is a value of the machine's input alphabet. A CES is a regular
  expression over that alphabet, so each event is fully specified: no element
  stands for "any value".
- **One output alphabet.** Every `outputEvents` vector of the machine's CESs
  holds values of its output alphabet.
- **Declared with the machine, as every machine already does.**
  - `perceptualMapping.input` names the input region. The `elements` of the
    machine's critical events, one value per cell of that region, are the
    letters of its input alphabet.
  - `perceptualMapping.output` names the output region. The `outputEvents`
    vectors, one value per cell of that region, are the letters of its output
    alphabet.

  `bitsPerElement` is not the alphabet. It names a packing optimization that
  is not in use: the ISRE is today one homogeneous array of values.
- **Machines may differ.** Different machines may have different alphabets, and
  their input regions may overlap. At each step every CES of a machine is
  presented with the value of the machine's input region, to match against its
  Active critical events. A CES is presented with that value; it does not
  read the region.

## Where the corpus stands (2026-12-10)

- **Every machine declares its alphabets** through its regions and its
  critical events (above). All 1,552 machines have `perceptualMapping`.
- **`ifrs-accounting`** (225 machines) does not satisfy the rule. Each CES
  writes `{"value": 0.0, "comparatorType": "gte"}` in every cell it does not
  assert, to mean "any value". It needs to be regenerated with fully specified
  events (RealityEngine_CI#1026, RealityEngine_Machines#503).
- **`life-balance` and `community-services`** are fully specified: their 0
  cells are complete binary patterns ("off"), not stand-ins.
- **Factory candidates** `threat-dynamics` and `ai-governance-regime` use a
  full-range stand-in (`{value 0.5, threshold 0.5, threshold}`) and must be
  fully specified before admission.

## Enforcement

The declaration exists, so `scripts/validate-corpus.sh` can check the rule. Not yet
wired; it will:
- refuse an element that stands for "any value" (a stand-in), and a letter or
  output vector whose width differs from its region's `length`;
- check that, wherever one machine's output region overlaps another's input
  region, the writer's output alphabet relates to the alphabet of the machine
  presented with that region.

Until it is wired, authors and generators follow the rule by construction: decompose
a machine's behaviour into CESs by situation, with every cell of every event
specified (RealityEngine_CI#1026).
