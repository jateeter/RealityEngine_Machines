# R06-C05: current readiness and complete nominal AC01 workplan

15 December 2026. This is an additive audit and implementation plan, not approval,
a complete execution result, an independent review or a certificate. The
[machine-readable plan](../../acceptance/ac01-r06-c05-readiness-plan.json) pins its
inputs. It supplements the historical R07/R08 assessments and R08-A01–A08 plan;
their bytes and original findings remain intact.

## Current findings

R06-C05 remains OPEN: it requires R07 protocol review, R08 evidence/oracle review
and a fresh complete case. AC01 in `acceptance/cases.json` remains NOT_RUN, with
no result receipt. The partial runner requires `--run-partial`, emits
`completeCaseExecuted:false` and deliberately returns 2. It now executes dynamic
ramp, electrical coupling and operating-service modes, but only changes their
diagnostic detail; it does not qualify all ten complete-case criteria.

Fresh preflight returned 2 / BLOCKED_NOT_EXECUTED, with zero adapters/workers and
four blocked criteria: PRE03, AC01_RAMP, AC01_ELECTRICAL and AC01_SERVICE. All 31
existing R01–R08 review tests pass. Those checks establish correct refusal and
audit integrity, not complete-case readiness.

The older R08 statement that no dynamic/electrical/service implementation exists
is historical, not the current implementation inventory. Later native lifecycle,
dynamic/coupled, R06 recovery and BACnet/advisory evidence must be joined explicitly
to a new review snapshot; it must not silently rewrite those old reports or
promote separate component results into a fresh complete AC01 result.

## Decisions and conditions that remain

| Record | Current disposition | Required handling |
| --- | --- | --- |
| R07-C01–C04 | Accepted ongoing scope constraints | Carry forward project framing, integration-first delivery, provisional mappings and ISO provenance; do not request duplicate acceptance. |
| R08-C01–C02 | Accepted ongoing evidence requirements | Preserve exact hashes, identity, competence/conflicts, shared-model and provenance limits. |
| R07-C05 | OPEN | Review applicable operations/mappings/integration and adverse/native joins for the selected nominal profile before wider claims. |
| R08-C03 | OPEN | Implement a separate reviewed complete runner/validator; retain partial lane and NOT_RUN baseline until actual success. |
| R08-C04 | OPEN | Join preceding conditions and accepted restrictions, including scoped C04 closure; do not reopen it as a new global cleanup gate. |
| R08-C05 | OPEN | Verify fresh results and obtain accountable acceptance before proposing a baseline receipt; certification/admission remain separate. |
| R02–R08 parent reviews | PENDING in the original review record | Prepare exact current packets and missing parent dispositions. Accepted child constraints do not automatically approve parents. |

The original twelve execution/dependency rows now have three distinct treatments:
one is satisfied for its accepted scope (R06-C04); R01-C02 has an accepted nominal
restriction with no broader closure issued; ten remain execution/dependency work.
The JSON plan itemizes all twelve and binds the additive decision receipts.
Do not report twelve still open, eleven all satisfied, or broad recovery qualified.

John Teeter's author/owner relationship remains explicit. Do not infer engineering
credentials or independence from ownership/certifier appointment. Prepare any
missing competence/parent-review evidence as part of the concrete packet; never
manufacture a decision, runtime signing authorization or independent certificate.

## Ordered work

| Step | Deliverable and completion evidence |
| --- | --- |
| C05-P01 — immediate | Read-only current review/admission overlay and criterion applicability matrix. Join immutable condition/review records, additive owner dispositions and later evidence by exact hashes and scope. Preserve pending parents and accepted ongoing constraints; reject missing/conflicting inputs. It must not mutate decisions/baseline or issue permission. |
| C05-P02 | Refresh R07 applicability, selected integration boundaries and missing parent-review packets. AC01UTILITY1 remains project-specific with zero qualified EI operations. Later live advisory/BACnet evidence is supplemental; assurance-agent content is not an independent numerical oracle. Qualify a selected specialist/peer only where the reviewed case actually requires it. |
| C05-P03 | Freeze a complete-runner/oracle contract covering all ten criteria, accepted tolerances and the execution-role profile. Current runtime comparisons must use all five voters from CI's shared voting-set contract. Qualify any required worker/gate adapters; preserve the older three-voter/two-follower lane as historical reference. Do not silently reclassify its evidence or call it current quorum proof. |
| C05-P04 | Implement a separate complete runner and adverse validator suite. Use actual five-command native/utility/ACK/readback observations. Refuse stale/replayed/missing evidence, wrong scope/clocks/identities, absent voters, expired authority and status-only promotion of a partial report. Preserve the existing partial runner. |
| C05-P05 | Review exact changed source/evidence pins and freeze isolated runtime/toolchain/dependency/model/policy inputs. Verify authentic required decisions; keep author/owner versus independence distinctions. Inventory instance/integration registries and foreign workloads; use RE_FREE_PORTS=true, fresh private state and retained failure logs. |
| C05-P06 | Run the admitted complete nominal case against the frozen inputs. Observe all ten criteria, preserve uncertain outcomes without retry/regrant, and retain actual Source retirement/protection/service-loss evidence. No full-run command is prescribed before the reviewed entry point exists. |
| C05-P07 | Verify independent expected/observed joins, record accountable acceptance, and only then propose a separate baseline receipt update. Independent certification and corpus admission remain their own workflows. |

The current quorum contract is `RealityEngine_CI/docs/QUORUM_CONTRACT.md` v2.0,
with C++, LSP, Scala, Rust and Go as voters. Import the shared voting set instead
of copying a new voting list into a harness. The historical R08-A06 follower
wording is not the current execution authority. A named reference run cannot be
presented as five-voter release qualification.

## Ten-criterion validator contract to prepare

| Criterion | Required actual join |
| --- | --- |
| PRE01 | Exact software/binary/model/policy/dependency provenance and no source drift; a checkout hash alone does not reproduce a binary. |
| PRE02 | Predeclared nominal schedule, independent dynamic/electrical/meter oracles, tolerances and separate simulation/utility/Source/lease clocks. |
| PRE03 | Current exact-hash scope/decision overlay and required parent dispositions, with truthful review class. |
| AC01_SCHEDULE | Each signed utility request → native authorization → command → durable ACK and committed simulated plant readback. |
| AC01_PCC | Facility-side directional import/export, reserve and stored energy, separately disclosed losses and metrology limits. |
| AC01_RAMP | Actual dynamic journal and independent 500 ms delay / 1,000 W/s slew / 50 W settling-band checks within the reviewed timing interpretation. |
| AC01_PROTECTION | Separate relay after command workers stop; durable trip/HOLD, no unauthorized reclosure. |
| AC01_ELECTRICAL | Reviewed balanced RMS/RC coupling, conservation/refinement and breaker isolation; no physical, unbalanced, switching or stable-island claim. |
| AC01_SERVICE | Five distinct Source/action/service/utility/plant scopes, expiry/removal and retirement. Retain the accepted nominal loss after 725 ms, energy-unserved bounds and UNKNOWN island frequency rather than claim uninterrupted service. |
| EVIDENCE_ORACLE | Independent expected/observed traces, counters, IDs, clock domains, journal heads and reviewed uncertainty; carbon intensity remains uncomputed. |

## Scope boundaries

The accepted nominal R06-C04 disposition stays satisfied. Its first-window local
reconciliation evidence does not qualify arbitrary later-step/deployed recovery,
and a new full nominal run must not imply that broader claim.

MQTT TLS, simulator/services, LoRa.x.MQTT and the possible localBACnetStack MQTT
wrapper are V0.0.4 work in Machines #547 and CI #1066. The immediate endpoint
request is superseded. These are not added prerequisites for the accepted local
nominal C04 profile. R07 must explicitly review the selected complete-case scope;
deferral does not waive a protocol actually claimed by that scope.

FSGIM remains the umbrella where applicable, with BACnet the owner-selected working
surrogate. No formal FSGIM text or UCEF/HLA execution prerequisite is introduced.
SOAP/WSDL/XML are conditional specialist integrations, not a new native general
toolchain delivery requirement. A plan or fixture approval cannot confer authority,
independence, standards conformance or domain admission.
