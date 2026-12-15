# C05-P02 — current applicability and pending parent reviews

15 December 2026. The [packet index](../../acceptance/ac01-current-parent-review-packet.json)
binds seven pending parent-review requests, 34 carried condition rows, source
hashes, and an eleven-row [current applicability supplement](../../acceptance/ac01-current-applicability.json).
All seven decisions remain PENDING. These prepared requests confer no execution
permission, independent review, acceptance, certification or domain admission.

| Parent | Decision to review | Packet |
| --- | --- | --- |
| R02 | Nominal response and settling basis | [Review brief](../../acceptance/ac01-current-parent-reviews/r02.md) |
| R03 | Balanced electrical model and independent numerical oracle | [Review brief](../../acceptance/ac01-current-parent-reviews/r03.md) |
| R04 | PCC metering boundary, quantization and energy accounting | [Review brief](../../acceptance/ac01-current-parent-reviews/r04.md) |
| R05 | Protection assumptions, finite service loss and continuity limits | [Review brief](../../acceptance/ac01-current-parent-reviews/r05.md) |
| R06 | Utility/Source/action/ACK/readback lifecycle and exact recovery scope | [Review brief](../../acceptance/ac01-current-parent-reviews/r06.md) |
| R07 | Applicable project protocol and separate domain integration targets | [Review brief](../../acceptance/ac01-current-parent-reviews/r07.md) |
| R08 | Complete-runner/oracle evidence and remaining acceptance gates | [Review brief](../../acceptance/ac01-current-parent-reviews/r08.md) |

## What changed since the historical reviews

The [complete nominal runner](ac01-complete-runner.md) now exists. Its five-command,
five-voter fixture rehearsal supplied actual utility/native/ACK/readback/retirement
observations, 1,435 electrical checks and 886 ramp checks. PRE03 remains
`FIXTURE_REVIEW_ONLY_NOT_APPROVED`. Current implementation evidence supplements
historical partial assessments; their source bytes, dispositions and case baseline
remain unchanged. It does not supply the missing reviewer decisions or genuine
reviewed execution.

R07 now distinguishes the project-specific AC01UTILITY1 bilateral TLS/signed JSON
and native simulated workflow used by this runner from the broader domain's
integration targets. No OASIS operation is selected or qualified. The delivery
architecture remains MCP/A2A specialist integration; SOAP/WSDL/XML is conditional
on a selected peer. The current runner uses signed scripted simulation requests,
not live model proposals. Historical live A2A advisory results are pinned and
acknowledged; no endpoint is re-probed or assumed healthy, and no assurance-agent
response becomes an independent numerical oracle or authorization.

BACnet remains the behind-meter domain target and owner-selected working surrogate
for FSGIM, preserving OPC UA DI facets and explicit BEDES/BuildingSync mappings.
The local nominal runner's SunSpec-style synthetic readback cannot qualify BACnet
or MQTT wire behavior. MQTT TLS/owned services/simulator, LoRa.x.MQTT and wrapper
evaluation remain V0.0.4 work in Machines #547 / CI #1066. No formal FSGIM text or
legacy UCEF/HLA execution prerequisite is introduced. Country/currency context
and physical/carbon/market claims retain their existing limits.

## How the reviewer responds

Start with R02 and proceed one parent at a time. The new question is whether the
parent technical basis supports exact nominal software execution. Accepted child
constraints and scoped satisfactions are carried forward without duplicate
acceptance. Every remaining execution/dependency condition stays open until its
own evidence and disposition are supplied; parent technical acceptance does not
close it automatically. R06-C04's accepted first-window scope is preserved.

John Teeter is the appointed author/owner reviewer. The existing relationship
statement records authorship and ownership, not independently verified engineering
competence or independence. Each response must supply rationale, relevant
competence and its limits, current conflicts, the chosen disposition and exact
packet/source hashes. A response is recorded as a separate additive receipt tied
to this request; do not edit the generated request into an approval or overwrite
historical review records. The available dispositions are accept the exact nominal
scope with continuing conditions, revise, defer, or reject. No option is assumed.

After authentic responses, C05-P03/P05 must prepare and review a **new** execution
contract binding the final package, runtime/tool/dependency inputs, a unique fresh
work scope and operator-enrolled trust policy. Even an accepted parent technical
response does not sign that contract or authorize an execution. The historical
fixture review is unusable as genuine authorization; its original runtime input
commit is preserved as evidence only. Independent certification and case/corpus
acceptance remain separate.

## Reproduce and verify

Run `python3 tools/build_ac01_parent_packets.py` inside the domain to check the
published packets without writing. `--write` explicitly regenerates pending
requests after source review; genuine responses belong in separate receipts.
The package integrity gate checks all generated source/output commitments, and
`test_ac01_parent_packets.py` refuses stale evidence, missing rows, fixture
promotion, concealed responses and advisory authority. No worker, endpoint,
model or control adapter is called by packet preparation or verification.
