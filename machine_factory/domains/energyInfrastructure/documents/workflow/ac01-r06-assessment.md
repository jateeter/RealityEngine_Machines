# AC01 R06 Source/action/utility lifecycle and recovery review

Status: technical recommendation only; independent disposition pending. R01's nominal-scope owner acceptance and open C01–C05 remain unchanged; R02–R05 retain their own dispositions. No runtime behavior, authority or complete-case result changes here.

## Nominal joins and clocks

The isolated operating-service contract binds logical Source energy-infrastructure.REF01.pcc, a revision-scoped native Source, the ObservationQualification candidate, the input region, and the governed storage dispatch implementation. Provisioning checks an actual inactive C++ PE Source. Begin requires that Source active, its writer enrollment durably active, an unexpired monotonic lease and a real prepared action whose consumed utility request matches its state and command. This is scoped simulation capability, never accepted-domain activation or LLM signing authority.

Four time bases must remain distinct: utility request freshness allows up to 120000 ms; native Source TTL is 1000 ms; maximum native command lifetime is 1000 ms; each logical simulation interval is 900000 ms. Utility validity does not extend the native command lease. Logical plant time does not require a 15-minute host lease. Wall-clock utility intake checks, native PE expiry and monotonic writer validity have different purposes; they are not interchangeable clocks or a proof of timing robustness.

The nominal order is PROVISIONED → ACTION_PENDING → ACKNOWLEDGED → RETIRED. Completion joins owner scope and plant binding, the exact command-intent ACK, the applied plant journal head and committed readback. Completion records an already committed result; it is not a new grant or a second actuation. Expiry is inspected through actual PE state, another simulation attempt must refuse, and Source removal is read back before RETIRED. An unfinished scope blocks new provisioning. A 1.5-second polling budget in retirement is a test bound; it is not a certified service SLA.

The utility channel uses signed, pinned synthetic requests and bounded project framing. Signature/scope, state/journal binding, ordering, clock checks and durable replay refusal are distinct from transport authentication. The fresh framing tests use a wire double and patched TLS checks; they do not execute a live TLS handshake. Historical native evidence includes the real synthetic utility transport. R07 must review protocol applicability; this is not an OASIS SOAP/WSDL wire-conformance result, nor does it require native SOAP tooling rather than specialist integrations.

## Retained evidence audit

The new read-only auditor verifies all 16 review source pins, additional lifecycle-source hashes and the retained report SHA256 f82cf04816dfbba7d41153dcdb5b946b247b7566b49b5b5b13546e214b5edc53. It checks five distinct revision-scoped Sources and all four ordered lifecycle events per scope: inactive provisioning, active begin, acknowledged intent, expiry refusal and actual removal. All five end RETIRED. The auditor checks report facts; it does not recreate native voting, regenerate every signature or claim a fresh complete run.

The historical report remains a partial native execution with completeCaseExecuted=false. A service log's success alone cannot establish complete acceptance. Scope identifiers in the summarized audit are public test evidence; no private request, key, database or grant is copied.

## Recovery and atomicity limits

Utility intake, command intent, plant commit, service transitions and Source lifecycle have separate transaction boundaries. No distributed atomic transaction is asserted or required by this review; the intended policy is durable single-use intent plus conservative reconciliation. PENDING is neither success nor proof of non-execution. A consumed request cannot be replayed automatically when the host is uncertain. A fresh process cannot restore a lease, native capability or signing authority merely by reopening files.

Existing fresh-process reconciliation tests inspect a specific old revoked pending intent and new acknowledged enrollment/plant event. They establish inspection and no permission restoration for that scenario. They are not an operating-service recovery controller. In particular, constructing a new OperatingServiceSession refuses an unfinished service scope; there is no qualified general recovery API that reconstructs and completes interrupted sessions. Source removal before the RETIRED log update is also a distinct crash window. Manual inspection with continued blocking is the conservative disposition, not evidence of automatic resumption.

The service inspection helper checks recorded contract hashes but is not a standalone integrity oracle for lifecycle/event ordering or cross-store consistency. This review's auditor adds ordering/readback checks to pinned retained evidence; it does not harden production storage against local tampering or rollback. Private-host rollback remains outside the guarantee.

The accompanying recovery workplan enumerates ten windows R06-F01–F10, including consumed utility intake without provisioning, pending action without intent, commit before ACK, ACK before service acknowledgement, removal before retirement, expiry/revocation and restart. It distinguishes passing generic component evidence from pending complete operating-service fault qualification. None may be labeled resolved solely from the five nominal RETIRED rows.

## Fresh verification

All 22 R01–R06 worksheet/auditor tests pass. Fresh R06-worktree intent, signed-utility and framing suites pass 20 tests total. Service-boundary and fresh-process reconciliation suites each pass three tests, executed in the existing dependency-restored R04 worktree; seven relevant execution/test files were verified byte-identical to R06. Total fresh tests: 48. The new auditor tests deliberately use structural fixtures and mutations, not fabricated native success paths. There is no new native engine build, accepted-universe activation or live TLS handshake in these tests.

Reproduce the audit with `python3 tools/review_ac01_r06.py --evidence <retained-ac01-partial-result.json>` from the domain directory. The evidence file must match the pinned hash. Run review tests through unittest discovery with pattern `test_review_ac01_r0*.py`; component modules are test_command_intent_store, test_ac01_utility_source, test_utility_tls_peer, test_operating_service and test_process_reconciliation. The last two require the existing repository Node dependencies.

## Recommendation and acceptance conditions

Recommend accepting R06 only for the demonstrated five-step nominal lifecycle, with conservative blocking on interruption, subject to independent approval:

- R06-C01: retain exact Source/action/owner/utility/plant joins, single-use intent, ACK plus readback and actual expiry/removal evidence. Service or model flags alone cannot authorize or certify completion.
- R06-C02: keep all four time bases distinct; require actual native expiry/revocation evidence for timing-boundary claims, with no lease extension inferred from utility validity or simulation duration.
- R06-C03: retain no automatic retry or permission restoration across separate transactions. An unfinished scope remains blocked pending accountable reconciliation; no automatic restart guarantee is qualified.
- R06-C04: execute the ten-window recovery qualification workplan before claiming complete operating-service recovery. Define and test an explicit reconciliation procedure/API for interrupted service and Source removal, without re-executing committed commands.
- R06-C05: require R07 protocol review, R08 evidence/oracle review and a fresh complete-case run before AC01 acceptance. Independent organizational certification and corpus admission remain separate.

No independent R06 disposition or certificate is issued. The next review is R07 protocol and standards applicability under the MCP/A2A specialist-integration architecture.
