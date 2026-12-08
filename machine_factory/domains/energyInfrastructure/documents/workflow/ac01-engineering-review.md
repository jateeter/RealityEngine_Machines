# AC01 engineering review package

Prepared 7 December 2026. **R01 has conditional owner acceptance; no complete-case
pass, signed certification, operating authorization or admission is granted.** All required hardware is
simulated and generic/template assets are permitted. No physical equipment or
field commissioning is required for this review.

Start with [the eight decision records](../../acceptance/ac01-engineering-review.json).
Their exact input hashes and a [sanitized evidence summary](../../acceptance/ac01-engineering-evidence-summary.json)
are included. R01 now records the owner’s conditional nominal-scope acceptance with C01–C05.
Reviewer details for the remaining decisions are intentionally unset. `john.teeter@urban.systems` is the owner-appointed organizational certifier;
that appointment does not by itself establish engineering reviewer competence.

## What is implemented and what is being reviewed

The retained coupled execution at source commit
`f37e9d1e971de1b8e50b3c3065c5d05e0899f110` joins actual native dispatch,
signed synthetic utility requests, continuous storage ramp evolution, a reduced
electrical network, independent metering/protection and native operating-candidate
Source/action lifecycle. C++/Lisp/Scala make the native decisions, with required
non-voting Rust/Go agreement. The Source lifecycle is additionally inspected in
an isolated C++ PE. This is not an accepted-domain deployment.

The package preparer checked the historical report against its retained local
SHA inventory and compared **16 source artifacts** with that execution commit;
all are byte-identical in this preparation checkout. This establishes byte
consistency only. It does not independently authenticate who ran the test,
prove completeness of retained history, or substitute for review of raw evidence.
No fresh native execution was performed to prepare this package.

Historical report SHA-256:
`f82cf04816dfbba7d41153dcdb5b946b247b7566b49b5b5b13546e214b5edc53`.
Raw evidence remains private under
`RealityEngine_Machines/reports/ei-ac01-coupled-f37e9d1e/`.
The repository summary intentionally excludes private keys, grants, databases and
full request/command payloads. Review raw evidence in its controlled location;
do not publish the runtime folder or its credentials.

## Numerical and operational assumptions needing a decision

| Topic | Current declared profile | Reviewer decision |
| --- | --- | --- |
| Dispatch | Five storage targets: −4, −1, +2, +3, 0 kW; capacity 10 kWh; reserve 3 kWh; max magnitude 4 kW | Accept bounded connected scenario/envelope or prescribe revisions and additional cases. |
| Ramp | Delay 500 ms; slew 1,000 W/s; sample 250 ms; settle within 50 W by 4,000 ms; 5,000 ms transient window | Approve response/settling assumptions and observation coverage. |
| Ramp numerical oracle | Power tolerance 0.000001 W; energy tolerance 0.000000001 kWh | Establish these as numerical cross-check tolerances only; separately assess engineering uncertainty. |
| Electrical model | Balanced three-phase RMS RC envelope; 240 V phase, 60 Hz; R=0.24 Ω/phase, C=0.25 F; PLL time constant 0.05 s | Determine fitness for bounded AC01. It does not model unbalance, switching, arcs or general inverter stability. |
| Electrical numerics | JavaScript voltage integration at 1 ms versus independent Python energy integration at 2 ms; voltage difference ≤0.00002 V, energy difference ≤0.05 J | Approve solver/time-step/convergence and sensitivity evidence, or specify missing tests. Agreement is not proof of physical fidelity. |
| Metering | Facility-side PCC; separate directional integrals; cumulative floor to 0.01 Wh with retained residue; feeder loss separate | Approve boundary, signs, quantization and error treatment. Exact storage fractions and numerical network energy are different quantities. |
| Protection | Declared 61 Hz/100 ms disturbance; independent series contact opens in 5 ms; mechanical PCC opens in 100 ms; 200 V undervoltage cutoff | Review the separate-working-contact assumption, stuck-pole coverage and measured loss of service. |
| Source/action timing | Native Source TTL 1,000 ms; command lease ≤1,000 ms; utility intake freshness 120 s; simulation interval 900 s | Approve separate clocks and stale/replay behavior; simulation duration does not extend authority. |
| Recovery | Plant, intent and service journals are separate transactions; pending outcomes are not automatically retried | Define any additional crash/reconciliation proof needed for the selected AC01 scope. |

These values are generic project assumptions. They are not attributed to an IEEE,
IEC or manufacturer requirement. Existing FSGIM/OPC UA DI and applicable standards
mappings remain subject to their own review; this package claims no normative
equivalence or blanket standards compliance.

## Observed results and honest limits

- Five actual commands completed their scoped ACK/readback path; all **45**
  endpoint/command checks and **1,435** independent electrical checks passed.
- Dynamic coupled import/export totals were approximately **2.75196673685 /
  0.24999994445 kWh**, before the separate post-sequence fault. Do not substitute
  the older held-power or uncoupled-ramp totals for this model.
- All five operating-candidate Source/service records reached RETIRED following
  actual inactive provisioning, authenticated activation, command ACK/readback,
  observed TTL expiry, post-expiry refusal and removal.
- Independent protection remained available after command workers stopped.
  The modeled frequency response supplied the signed fault measurement; it was
  not a fabricated sensor override in coupled mode. No command followed trip.
- Final PCC power was **0 W**, both contacts were OPEN, frequency was **UNKNOWN**,
  and critical served load was **0 W**. The model recorded **0.2291666666666659 Wh
  unserved energy**. This is not a service-continuity claim.
- The run excludes full switching/unbalanced/arc physics, general grid-stability
  certification, production utility authority, complete OASIS wire qualification,
  dynamic risk/carbon extensions and the separate earlier recovery matrix.

Source references: [electrical/service implementation](../../assets/ac01-electrical-service.md),
[durable ramp](../../assets/ac01-durable-ramp.md),
[ramp profile](../../assets/ac01-ramp-profile.json),
[electrical profile](../../assets/ac01-electrical-profile.json),
[service contract](../../assets/ac01-operating-service.json).

## Review actions and criterion closure

| Decision | Criterion | Required disposition |
| --- | --- | --- |
| R01 | PRE03 | Scenario, constraints, parameter provenance and required sensitivity cases. |
| R02 | AC01_RAMP | Response/settling and numerical tolerances. |
| R03 | AC01_ELECTRICAL | Electrical model applicability, assumptions, solver fidelity and limitations. |
| R04 | AC01_PCC | Directional meter/energy boundary and uncertainty. |
| R05 | AC01_PROTECTION | Independent protection, contact delays/faults and explicit service loss. |
| R06 | AC01_SERVICE | Final Source/action/utility integration scope, timing and recovery requirements. |
| R07 | AC01_SERVICE | Supported protocol/semantic profile and applicable standards requirements. |
| R08 | EVIDENCE_ORACLE | Independent reviewer disposition and requirements for a fresh complete-case run. |

For each record choose **ACCEPT_FOR_DECLARED_SCOPE**, **REVISE_AND_RETEST**,
**REJECT**, or **INSUFFICIENT_EVIDENCE**, supply rationale and conditions, and
identify the accountable reviewer and reviewed hashes. No decision is preselected.
A conditional acceptance must identify which conditions block execution/acceptance;
it cannot silently broaden the model or dismiss missing evidence.

The owner-selected standards delivery path remains MCP/A2A specialist integration.
Qualify WSDL/XML/SOAP when required by the selected peer. Do not convert this
review into a requirement to build a general-purpose SOAP toolchain. Applicable
specialist certification remains separate and exact-scope.

PRE03, AC01_RAMP, AC01_ELECTRICAL and AC01_SERVICE remain blocked in the
historical report; the later conditional R01 owner decision does not relabel it. Its other six criterion observations are partial-profile
passes, not complete acceptance. After the review conditions are resolved,
implement the review-aware complete-case path and rerun pinned sources against
all AC01 criteria. Retain actual traces and independent oracle comparisons, then
obtain the required authentic independent acceptance. Do not edit `cases.json`,
reuse partial evidence as a complete pass, or enable control from this packet.


R01 now has a [completed technical arithmetic assessment](ac01-r01-assessment.md).
It recommends tightly scoped nominal acceptance with explicit conditions; the
owner has conditionally accepted R01 with C01–C05; all other decisions remain
PENDING and no certificate is issued.
