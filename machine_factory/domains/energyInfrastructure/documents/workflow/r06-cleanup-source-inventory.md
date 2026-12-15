# Required Source inventory and external-cleanup assertion profile

2026-12-14. TEST_ONLY reconciliation support. This defines discovery and evidence
requirements; it neither approves an inventory nor authorizes cleanup/retirement.
See the [same-owner witness](r06-revocation-removal-witness.md) and
[accountable reconciliation proposal](r06-accountable-reconciliation.md).

## Frozen native subset and unresolved external boundary

The pinned AC01 reference-owner setup creates the following five instances.
This list describes that setup, not current deployment membership or voting roles.
Each instance must be bound by the trusted owner at creation to the exact writer
revision, epoch/session bootstrap, runtime instance, executable and authenticated
connector identity. Use a digest of original creation/session evidence; PID alone,
a model-supplied identifier, an API URL or a reconstructed replacement is not an
original-instance identity. Creation evidence may contain secrets and stays private.

| Member | Source identity | Creation code |
| --- | --- | --- |
| cpp | operating prefix + first 12 characters of writer revision | tools/native_observation_core.cpp |
| lsp | energy.source within original worker instance | tools/voter_bridge/worker.lisp |
| scala | energy.source within original worker instance | tools/voter_bridge/Worker.scala |
| rust | energy.source within original worker instance | tools/follower_worker/worker.rs |
| go | energy.source within original worker instance | tools/follower_worker/worker.go |

`assets/r06-cleanup-inventory-profile.json` pins the required subset and creation
sites. `build_inventory` requires all five original runtime bindings, disallows
shared instance identities and freezes their code hashes. `validate_inventory`
rejects removed/reordered members, substituted code/Source identities and changed
scope or completeness flags. Four workers legitimately share the string
energy.source: runtime namespace and writer revision prevent cross-instance proof.

External discovery remains PENDING_ACCOUNTABLE_SCOPE_INVENTORY for every report.
Discover scope-specific BACnet/MQTT provider-to-native bindings and subscriptions,
utility/projection/collector/specialist ingress bindings and other producers.
Classify each resource as owned/transient, shared, persistent evidence or physical
asset. Retain service, intent, utility, plant, inbox and review records. Closing an
interrupted scope never implies deleting evidence, stopping a shared provider,
unprovisioning unrelated Sources or de-energizing physical equipment. The BACnet
behind-meter model inventory is equipment coverage, not proof of cleanup scope.

## Trusted integration and signed assertions

MCP/A2A specialists are the integration path. A protocol-specific specialist can
read SOAP/WSDL, BACnet, MQTT or another peer interface; this package does not add
a general protocol server. Bind connector identity, endpoint identity, allowed
members and public-key-file SHA256 through an accountable operator policy, separate
from model output and receipt-supplied keys. The shipped
`acceptance/r06-cleanup-connector-policy.json` has an empty connector allowlist.
No existing organizational-certifier key is repurposed as an automated connector.

The owner issues a random inventory-bound challenge with an explicit local time.
A receipt must use the exact TEST_ONLY_SCOPED_SOURCE_ABSENCE_RECEIPT schema,
original member/Source/runtime/writer bindings, inventory/challenge hashes,
observation/expiry times within 30 seconds, sourceAbsent=true,
ownedSubscriptionClosed=true and actuationAuthorized=false. It must reference
hashed actual readback evidence. Verification reuses the existing SHA384 signed-
envelope verifier and checks the owner-pinned public key. Unknown/duplicate members,
unapproved endpoints/keys, altered signatures, substitutions and stale/future
observations refuse. Challenged readback must be collected by the connector;
a caller's signed boolean is insufficient behavioral qualification.

A verified signature authenticates an assertion, not actual absence, independent
certification, original-instance discovery or a live connector. The verifier
reports SIGNATURE_VERIFIED_NOT_CONNECTOR_QUALIFICATION, keeps DENY and blocks
disposition even if every native member has a valid test assertion. Challenge
verification is not a durable one-use consume operation and does not confer later
permission. The same-owner C++ witness cannot be replaced by a generic receipt.

## API and remaining work

Use `build_inventory(original_writer_revision, trusted_owner_bindings)` and retain
that exact immutable inventory before requesting observations. Then use
`challenge(inventory, trusted_now_ms)` and
`assess_receipts(inventory, challenge, envelopes, operator_policy,
now_ms=trusted_now_ms, openssl=trusted_verifier_path)`. Bindings contain only
runtimeInstanceSHA256, connectorId and endpointIdentity. Original creation records,
keys and runtime credentials are not model input and stay owner-controlled.

Qualification tests generate ephemeral keys and synthetic signed assertions and
use the real OpenSSL verifier. They are not live remote readback, actual native
removal, operational identity enrollment or independent organizational certification.

Next steps:

1. Add original-owner creation/session inventory capture and reconcile it against
   current endpoints, including a truthful dead-owner/UNKNOWN disposition. Obtain
   accountable review of required external resources, shared ownership and scope.
2. Bind existing trusted cleanup/readback specialists to explicit endpoints and
   scoped keys through the operator trust policy. Qualify revoked/expired identities
   and certificate status using the existing specialist certification boundary;
   connector assertion signatures alone do not satisfy that gate.
3. Implement connector adapters for actual scoped native/BACnet/MQTT subscription
   readback, with independent observations, failures, stale/replay tests and complete
   inventory coverage. Inspect the owning CI/provider/runtime contracts before
   changing their implementations. Keep BACnet operations under agentic authorization.
4. Join original authority, Source witnesses, service/intent/plant/readback and
   accountable reviewer decisions. Add stale-evidence-resistant disposition commit
   and recovery/fault tests without clearing intents or replaying commands.
5. Complete later-window utility joins and the reviewed fresh complete AC01 run,
   then separate acceptance, independent review, certification and admission.

R06-C04 remains OPEN. inventoryComplete=false, allSourcesRemoved=false and
sharedProviderShutdownAuthorized=false are intentional until discovery, trusted
connector behavior and accountable decision requirements are implemented and reviewed.
