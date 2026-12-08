# AC01 open-condition reviewer decision process

This packet initiates condition-by-condition memorialization. It records the owner's explicit appointment of john.teeter@urban.systems as reviewer and preserves the existing R01 nominal-scope acceptance. Appointment is not an approval of the outstanding conditions. No parent review, complete-case result, certificate or admission is promoted.

## Reviewer relationship and decision class

The reviewer states: “I conceived and authored this work. I have complete ownership of this work and have determined the licenses associated with it.” The statement is recorded verbatim in `acceptance/ac01-reviewer-appointment.json`. The reviewer is therefore recorded as author/owner, not independent of this work. This is relevant authorship/ownership experience, not an invented professional credential or independently verified competence attestation. Licensing authority is recorded as the owner's statement about this work, without assuming rights to third-party standards.

Owner review can memorialize scoped assumptions, project constraints and actual local test findings. It does not satisfy R08's independent engineering-review requirement or issue the separately scoped organizational capability certificate. Those distinctions remain explicit even if an owner condition decision is accepted and published.

## Packet and evidence integrity

The register contains 39 exact condition texts with source-brief and assessment-report hashes, the source review-record hash and the appointed-reviewer record hash. It distinguishes 21 ongoing scope constraints, five technical-assumption decisions, one reviewer-attestation condition and twelve execution/dependency conditions. Every row starts OPEN with no reviewer disposition or closure. R02–R08 proposed conditions remain recommendations attached to pending reviews; this inventory does not pretend those reviews have already been accepted.

R01-C01/C03/C04 already have conditional owner scope acceptance through the exact earlier response “Accept nominal scope with C01–C05”. This packet does not ask the owner to repeat it or treat it as closure of separate engineering/evidence obligations. R01's original decision remains unchanged.

The dependency-recovery evidence index binds retained local test logs and the installation/verification records by digest. It supplies the local-regression closure candidate for R03-C05: all four durable electrical tests passed in both dependency-restored review worktrees. R04-C05 has those results plus all 50 meter tests, but still includes other reviews and a fresh complete-case run; it cannot be closed merely because AJV is installed. These are local regressions, not fresh complete native acceptance.

## Decision procedure

1. Present one concrete condition and exact evidence/scope to the appointed reviewer. The first proposed disposition is R03-C05, restricted to its local regression requirement.
2. Obtain an explicit reviewer response: scoped acceptance, revise/retest, reject or insufficient evidence, with rationale. Appointment or silence is not a decision.
3. Record the exact response, established identity/date, declared author/owner relationship, frozen register digest, evidence references and intended condition status. Do not invent a signature or claim independent review.
4. Validate the proposed record before writing it. An ongoing constraint may be ACKNOWLEDGED_ONGOING; an execution/dependency condition remains OPEN until actual work is demonstrated. In this frozen packet, only R03-C05 has a prepared whole-condition local-regression closure candidate.
5. Publish the decision receipt and its evidence bindings through a validated source PR. Update only the addressed condition after the explicit response; preserve previous decisions and remaining obligations. Parent review acceptance requires its own explicit decision.
6. Keep the original prepared packet immutable as the decision's evidence target. Later revised conditions or qualification evidence need a new packet revision and new reviewer decisions. Do not mutate a packet underneath an existing decision hash.

`acceptance/ac01-condition-decision-submission-template.json` is an unsigned, empty decision template. `tools/review_ac01_conditions.py` verifies the packet; `--submission <file>` validates a supplied decision structure without authenticating authorship, writing closure or issuing a certificate. Structural validation is not itself proof that the reviewer supplied a response. The actual conversation authorization must be preserved in the published decision receipt.

## Condition inventory and proposed handling

The frozen register below starts with all conditions OPEN. The separately recorded decision receipt now supersedes R03-C05 to SATISFIED for local regression; the other 38 remain OPEN. “Ongoing scope constraint” describes a continuing obligation, not a missing test to be waived. “Execution/dependency” cannot be satisfied through approval alone.

| Condition | Category | Proposed handling |
| --- | --- | --- |
| R01-C01 | Ongoing scope constraint | acknowledge as binding scope constraint |
| R01-C02 | Execution/dependency | remain open pending execution |
| R01-C03 | Technical assumption | review exact nominal assumption |
| R01-C04 | Technical assumption | review exact nominal assumption |
| R01-C05 | Execution/dependency | remain open pending execution |
| R02-C01 | Technical assumption | review exact nominal assumption |
| R02-C02 | Ongoing scope constraint | acknowledge as binding scope constraint |
| R02-C03 | Ongoing scope constraint | acknowledge as binding scope constraint |
| R02-C04 | Execution/dependency | remain open pending execution |
| R03-C01 | Technical assumption | review exact nominal assumption |
| R03-C02 | Ongoing scope constraint | acknowledge as binding scope constraint |
| R03-C03 | Ongoing scope constraint | acknowledge as binding scope constraint |
| R03-C04 | Execution/dependency | remain open pending execution |
| R03-C05 | Ongoing scope constraint | review local regression evidence for satisfaction |
| R04-C01 | Ongoing scope constraint | acknowledge as binding scope constraint |
| R04-C02 | Ongoing scope constraint | acknowledge as binding scope constraint |
| R04-C03 | Ongoing scope constraint | acknowledge as binding scope constraint |
| R04-C04 | Ongoing scope constraint | acknowledge as binding scope constraint |
| R04-C05 | Execution/dependency | remain open pending execution |
| R05-C01 | Ongoing scope constraint | acknowledge as binding scope constraint |
| R05-C02 | Ongoing scope constraint | acknowledge as binding scope constraint |
| R05-C03 | Technical assumption | review exact nominal assumption |
| R05-C04 | Ongoing scope constraint | acknowledge as binding scope constraint |
| R05-C05 | Execution/dependency | remain open pending execution |
| R06-C01 | Ongoing scope constraint | acknowledge as binding scope constraint |
| R06-C02 | Ongoing scope constraint | acknowledge as binding scope constraint |
| R06-C03 | Ongoing scope constraint | acknowledge as binding scope constraint |
| R06-C04 | Execution/dependency | remain open pending execution |
| R06-C05 | Execution/dependency | remain open pending execution |
| R07-C01 | Ongoing scope constraint | acknowledge as binding scope constraint |
| R07-C02 | Ongoing scope constraint | acknowledge as binding scope constraint |
| R07-C03 | Ongoing scope constraint | acknowledge as binding scope constraint |
| R07-C04 | Ongoing scope constraint | acknowledge as binding scope constraint |
| R07-C05 | Execution/dependency | remain open pending execution |
| R08-C01 | Reviewer relationship/attestation | supply reviewer statements |
| R08-C02 | Ongoing scope constraint | acknowledge as binding scope constraint |
| R08-C03 | Execution/dependency | remain open pending execution |
| R08-C04 | Execution/dependency | remain open pending execution |
| R08-C05 | Execution/dependency | remain open pending execution |

The register retains the complete condition text and evidence references for each row. This summary does not replace those requirements.

## Reproduction and limits

From the domain directory run `python3 tools/review_ac01_conditions.py` and `python3 -m unittest discover -s tools -p 'test_review_ac01*.py'`. Tests cover refusal of unsupported closure, changed reviewer/packet claims, missing statements, empty decisions, duplicate conditions and conflation of author review with independence. They use explicitly labeled fixtures, not fabricated owner decisions.

The existing review source pins and R01–R08 technical reports remain unchanged. This packet adds a decision process and the actual reviewer appointment, without converting analytical passes into reviewer decisions, changing NOT_RUN or enabling operation. The first reviewer disposition is now memorialized in `acceptance/ac01-condition-decisions.json`: the exact response “Mark R03-C05 satisfied for local regression” closes that local-regression condition only. The evidence index, frozen packet and reviewer appointment are hash-bound. The other 38 conditions, R03 parent review, independent review and complete-case acceptance remain outstanding. The prepared register is retained unchanged; apply the decision receipt as an explicit overlay rather than rewriting the reviewed packet.

## Second explicit disposition

The reviewer response “Accept R02-C01 for the nominal simulation” is recorded in the decision receipt as ACCEPT_FOR_DECLARED_SCOPE / ACKNOWLEDGED_ONGOING. The accepted model is limited to the pinned nominal 500 ms delay, 1000 W/s slew and 50 W band by 4000 ms. Changed assumptions require reassessment and execution evidence. This is a continuing scope restriction, not approval of R02 overall or physical equipment performance. There are now two recorded condition decisions: one locally satisfied condition and one acknowledged ongoing constraint. Thirty-seven conditions still await a condition disposition; 38 are not closed.

## R02 timing and tolerance scope constraints

The exact reviewer response “Accept R02-C02 and R02-C03 as ongoing constraints” is recorded for both conditions. Simulated time remains distinct from wall-clock latency and physical performance. Settling means entry into the declared 50 W band, not exact target arrival; numerical comparison tolerances are not meter accuracy. R03/R04 retain electrical-fidelity and metrology review responsibility. Both conditions are ACKNOWLEDGED_ONGOING, not closed. Four condition decisions are now recorded: one satisfied local-regression condition and three acknowledged ongoing constraints. Thirty-five conditions await disposition; 38 remain not closed. R02 overall remains PENDING.

## R03 nominal electrical-model scope

The exact reviewer response “Accept R03-C01 for nominal software verification” is recorded as ACCEPT_FOR_DECLARED_SCOPE / ACKNOWLEDGED_ONGOING. The balanced three-phase RMS/RC model remains limited to the pinned nominal software workflow; equipment performance, inverter controls, unbalance, switching behavior and standards conformance remain unqualified. R03 overall stays PENDING. Five condition decisions are recorded: one satisfied local-regression condition and four acknowledged ongoing constraints. Thirty-four conditions await disposition; 38 remain not closed.

## R03 initial-state and accounting constraints

The exact response “Accept R03-C02 and R03-C03 as ongoing constraints” is recorded for both conditions as ACCEPT_FOR_DECLARED_SCOPE / ACKNOWLEDGED_ONGOING. Initial stable connection, balanced operation, fixed load/PV and R01's nominal bounds are retained; changed parameters or topology require renewed review. Facility/upstream accounting and numerical/metrology tolerances remain separate, with R04 responsible for metering and carbon attribution. R03 overall remains PENDING. Seven condition decisions are now recorded: one satisfied local-regression condition and six acknowledged ongoing constraints. Thirty-two conditions await disposition; 38 remain not closed.

## R04 PCC accounting and counter constraints

The exact response “Accept R04-C01 and R04-C02 as ongoing constraints” is recorded for both as ACCEPT_FOR_DECLARED_SCOPE / ACKNOWLEDGED_ONGOING. Facility-side directional PCC energy remains distinct from feeder loss, capacitor balance and storage state. Cumulative residue and same-epoch endpoint differences, explicit discontinuity/overflow refusal and quantization/near-zero limitations remain binding. R04 overall stays PENDING. Nine condition decisions are recorded: one satisfied local-regression condition and eight acknowledged ongoing constraints. Thirty conditions await disposition; 38 remain not closed.

## R04 physical uncertainty and carbon constraints

The exact response “Accept R04-C03 and R04-C04 as ongoing constraints” is recorded for both as ACCEPT_FOR_DECLARED_SCOPE / ACKNOWLEDGED_ONGOING. Numerical/quantization precision does not establish a physical uncertainty budget; physical measurement claims need instrument/timing evidence. Electricity carbon intensity remains uncomputed until factors and boundary/time/location/accounting policies are qualified; unsupported carbon-reduction claims remain prohibited. R04 overall remains PENDING. Eleven condition decisions are recorded: one satisfied local-regression condition and ten acknowledged ongoing constraints. Twenty-eight conditions await disposition; 38 remain not closed.

## R05 explicit simulated service-loss acceptance

The exact response “Accept R05-C03 for the nominal simulation” is recorded as ACCEPT_FOR_DECLARED_SCOPE / ACKNOWLEDGED_ONGOING. The reviewer accepts loss of critical and other load after capacitor support ends at 725 ms, 0.229166667 Wh total unserved energy over the one-second observation window with a calculated 0.152777778 Wh critical-load share, and the 1 ms/up-to-3 J service approximation. Uninterrupted-service, stable-island and grid-forming claims remain prohibited. R05 overall remains PENDING. Twelve condition decisions are recorded: one satisfied local-regression condition and eleven acknowledged ongoing constraints. Twenty-seven conditions await disposition; 38 remain not closed.

## R05 contact, timing and durable protection limits

The exact response “Accept R05-C01, C02 and C04 as ongoing constraints” is recorded for all three as ACCEPT_FOR_DECLARED_SCOPE / ACKNOWLEDGED_ONGOING. Physical contact independence and wall-clock trip performance are not established; durable latching, fail-closed/HOLD behavior and UNKNOWN island frequency remain binding. Connected fixture initialization does not authorize energization or reclosure. R05 overall remains PENDING. Fifteen condition decisions are recorded: one satisfied local-regression condition and fourteen acknowledged ongoing constraints. Twenty-four conditions await disposition; 38 remain not closed.

## R06 joins, clocks and conservative recovery constraints

The exact response “Accept R06-C01, C02 and C03 as ongoing constraints” is recorded for all three as ACCEPT_FOR_DECLARED_SCOPE / ACKNOWLEDGED_ONGOING. Exact Source/action/owner/utility/plant joins, ACK plus readback, distinct clocks, and no automatic retry or permission restoration remain binding. Interrupted scopes remain blocked pending accountable reconciliation. R06-C04's ten-window recovery qualification and R06 overall approval remain outstanding. Eighteen condition decisions are recorded: one satisfied local-regression condition and seventeen acknowledged ongoing constraints. Twenty-one conditions await disposition; 38 remain not closed.

## R07 project framing and specialist delivery constraints

The exact response “Accept R07-C01 and R07-C02 as ongoing constraints” is recorded for both as ACCEPT_FOR_DECLARED_SCOPE / ACKNOWLEDGED_ONGOING. Project framing is not a qualified EI operation or standard wire. MCP/A2A specialist integration, conditional peer-required SOAP/WSDL/XML qualification, trusted endpoint identity and independently checked results remain binding; no native general-purpose toolchain requirement is introduced. R07 overall remains PENDING. Twenty condition decisions are recorded: one satisfied local-regression condition and nineteen acknowledged ongoing constraints. Nineteen conditions await disposition; 38 remain not closed.

## R07 mapping and identifier-provenance constraints

The exact response “Accept R07-C03 and R07-C04 as ongoing constraints” is recorded for both as ACCEPT_FOR_DECLARED_SCOPE / ACKNOWLEDGED_ONGOING. Provisional FSGIM/OPC UA DI and explicit BEDES/BuildingSync mappings retain metrology limits and separate BACnet/MQTT/CTS qualification. ISO currency/country provenance, edition compatibility and uncovered classes remain explicit. Blanket equivalence, silent code/namespace substitutions and unsupported financial/carbon claims remain prohibited. R07 overall remains PENDING. Twenty-two condition decisions are recorded: one satisfied local-regression condition and twenty-one acknowledged ongoing constraints. Seventeen conditions await disposition; 38 remain not closed.

## R08 reviewer and evidence requirements

The exact response “Accept R08-C01 and R08-C02 as ongoing requirements” is recorded for both as ACCEPT_FOR_DECLARED_SCOPE / ACKNOWLEDGED_ONGOING. Reviewer identity, relevant competence, conflicts, rationale and exact hashes remain required; current owner-author review is not independent review. Shared-model, simulation-only and provenance limits remain explicit, with independently checked expected results and observations required. R08 overall remains PENDING. Twenty-four condition decisions are recorded: one satisfied local-regression condition and twenty-three acknowledged ongoing constraints. Fifteen conditions await disposition; 38 remain not closed.

## Existing R01 owner decision linked without duplicate approval

R01-C01/C03/C04 now explicitly reference the existing R01 review-record response “Accept nominal scope with C01–C05”. The original question disclosed zero import headroom at initial 6 kW charging and 164.25 Wh minimum reserve margin. This is a link to prior conditional owner scope acceptance, not a newly supplied decision or independent engineering attestation. The three conditions are ACKNOWLEDGED_ONGOING; their independent-review and wider-evidence obligations remain open. Twenty-seven condition dispositions are recorded, including these three prior-decision links: one satisfied local-regression condition and twenty-six acknowledged ongoing constraints. Twelve execution/dependency conditions still await disposition; 38 remain not closed.

## Final execution/dependency dispositions

The exact response “Record all 12 OPEN—work and evidence required” is recorded for R01-C02/C05, R02-C04, R03-C04, R04-C05, R05-C05, R06-C04/C05, R07-C05 and R08-C03/C04/C05. Their explicit condition status is OPEN; the disposition is INSUFFICIENT_EVIDENCE for satisfaction. This records the required work without waiver or claimed completion.

All 39 conditions now have recorded dispositions: one local-regression condition SATISFIED, 26 ACKNOWLEDGED_ONGOING scope/evidence constraints and 12 OPEN execution/dependency requirements. Zero conditions await an initial disposition; 38 remain not closed. Parent R02–R08 review decisions, independent engineering review, fresh complete-case execution, certification and corpus admission remain outstanding. The decision receipt remains unsigned author/owner review. The immediate engineering follow-up is complete-path boundary/refusal evidence and the R06 recovery workplan, followed by the reviewed complete-case runner and fresh execution under the declared scope.
