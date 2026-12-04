# Role-separated native observation comparison

`tools/role_separated_native.py` composes the exact C++/Lisp/Scala native voter
fanout with separate Rust/Go conformance followers. The voter result must be
three-of-three before either follower is evaluated. A follower cannot repair a
voter disagreement, change the voter result or act as a fourth/fifth vote.
Both followers must independently match the validated native result. A missing,
malformed or differing follower blocks use and durably revokes the writer scope
through the trusted failure hook, then revokes every native member. Revocation
is latched; there is no retry or cached permission fallback.

The command-facing result has only the strict nonoperating native fields;
separate copied audit records preserve the three-voter envelope and both follower
results, explicit role membership, order and failures. Source-package bytes are
fenced before and after comparison. Existing per-owner writer and native follower
source checks remain active. Qualification callbacks are not plant effects.

This first increment defines and unit-tests the composition contract. Live
all-five authenticated observation and shared simulated-plant qualification are
separate work. It does not establish deployed quorum, full follower surface
parity, complete acceptance, standards conformance or domain admission. Frozen
voter transport/fanout implementations and their historical source pins remain
unchanged. No operating API, physical device or live runtime service is changed.

## Joint authenticated observation probe

`tools/run_authenticated_joint.py --test-only` builds the three voter workers
and both follower workers from current source, using one fresh 30-case native
voter prerequisite. Signed mTLS meter acquisition, durable inbox/owner state and
the role-separated composition compare all five on cold start, fresh/held/fresh,
actual lease expiry, fresh recovery and durable revocation. Each operation keeps
the three-voter envelope and separate Rust/Go results; followers never vote.
All four remote worker identities also receive the existing eleven negative
probes each (44 total), independently of the healthy all-five comparison.

This adds live observation/authority comparison, not shared plant command or
deployed quorum qualification. Package bytes and original source heads remain
fenced; old single-follower and voter profiles retain their explicit defaults.

## Shared simulated-plant command comparison

`tools/run_joint_plant_control.py --test-only` joins all five native members to
the existing signed shared-plant/protection/accounting path. Six scenarios use
fresh native workers and isolated durable inbox/enrollment scopes: healthy,
signed late fault, tampered protection signature, replayed protection sample,
actual Rust follower process loss, and a deliberately held Go follower state.
The latter is an explicitly unsigned post-qualification test fault applied over
the native pinned channel; it is not a replacement signed observation or a
substituted native answer. The subsequent native attempt must expose the
disagreement while preserving the three-voter decision.

Follower failure must revoke the durable scope and all gates, deny regrant and
capability replay, preserve PENDING intent and the exact plant journal, and make
zero adapter/protection-source calls. Positive command uses retain the one-second
command/native deadlines, protection recheck, durable intent/state fences and
independent meter/accounting oracle. No failed command is retried. Per-case
role proofs and actual member traces are retained separately.

This is a bounded TEST_ONLY shared simulated command join, not deployed quorum,
physical truth, full follower surface coverage, complete AC30 or domain admission.

### Retained expiry refusal and byte-fence refinement

The first shared-plant run correctly refused when sequential qualification and
repeated full path-resolution checks produced staggered native lease expiry.
The original failed run is retained; its command is never retried. Source fencing
now pins directory descriptors and directory identities, reopens regular asset
files without following symlinks, and rehashes every asset on every check.
It rejects root/parent replacement, manifest changes and asset drift, including
same-size changes with restored timestamps, and invalidates after failure.
No file-content hash is accepted from a metadata cache. This removes repeated
canonical-path traversal without extending command or native lease deadlines.

The shared-plant profile checks the explicit native control inputs at every
follower owner RPC: voter grant pins, follower worker/gate/access programs,
local authority, role, transport, command, protection and source-fence code, and
the protection profile. Test/build/report programs are checked at the surrounding
full-package boundaries rather than again inside each owner callback. Full-package byte verification
(including the 27 MB standards-intake collection and unused cloned machines)
still occurs before/after every role comparison and twice inside the protected
plant transaction. The standalone authenticated observation profiles retain full
per-owner checks. Source selections are explicit and cannot claim unchecked
assets. This removes redundant cold-document reads from the lease-critical RPC
path without bypassing the full-package command/commit fences.

The Rust worker uses an offline source-built release profile for the bounded
control path. The same optimized native gate is independently compared on all
30 cases against the fresh three-voter oracle before the worker is used. This
changes compilation, not lease duration or decision logic. Role failure during
a held authority execution fence revokes its own enrollment on that existing
same-thread transaction; the fence commits the revocation when plant work
rolls back. Other-thread SQLITE_BUSY still surfaces and is never queued or
acknowledged. This remains local fencing, not distributed atomic transactions.

Pinned sensor certificate/key parsing is prepared before command issue. Each
sample still independently verifies current certificate validity, its detached
signature, replay sequence, clock and source/profile scope; no verification
verdict is reused. Expiry refusals during development remain separate failed
captures. Fresh runs use new private plant, writer and command scopes.

### Expired native lease in the combined command path

The combined shared-plant profile additionally waits beyond the actual native
lease after fresh qualification, then constructs a fresh one-use command.
All three voters and both non-voting followers must independently deny use
without a new simulation callback. The durable owner remains active and the
fanout remains usable; expiry is not represented as revocation. The consumed
command cannot be replayed, its intent remains PENDING and the exact plant
journal is unchanged, with zero adapter/protection-source calls. Traces and
role audits must retain all five terminal native decisions. Deadlines remain
one second; this adds bounded fault evidence, not complete AC30 or admission.

Full-package fences use four bounded byte-read/hash workers and wait for every
result before the final directory/manifest check. No content verdict is cached;
all assets are still rehashed. Native callbacks and authority operations remain
on their owning thread. Pool shutdown completes before pinned descriptors close.
This reduces sequential hashing overhead without changing any lease or command
limit. Timing-related refusals remain separate failed test captures.

### Durable owner loss during a native voter check

The combined profile additionally revokes the actual writer enrollment at the
second Lisp owner RPC after its first live check. The trace must retain the
partial boundary: C++ already invoked one local simulation callback, Lisp and
Scala deny current owner validity, and neither follower receives a command
attempt. A partial voter callback is not a command authorization or plant effect.
The role audit refuses without manufacturing a common voter decision. Durable
scope revocation, refused regrant/capability replay, PENDING intent, zero adapter
and protection reads, and the unchanged journal are required. Deadlines and
existing voter-only profiles are unchanged.

### Cross-writer one-use capability replay

After a healthy command acknowledges once, the private fixture retains its
capability only in trusted memory. A different freshly qualified writer receives
that prior capability. It must fail before intent reservation, command-native
evaluation, sensor reads or plant entry, consume the target command instance,
and deny both foreign-capability replay and its own originally valid capability.
The target writer remains active; its intent is absent (NOT_RESERVED), rather
than PENDING. Source/target writer revisions and capability SHA256 commitments
bind the fault provenance without exposing tokens. Native traces must contain
only cold/qualification/expiry/fresh-qualification operations for all five
members, with no command attempt. This is a trusted local capability boundary,
not external-principal authentication or operational command authority.

### Held authority loss before speculative plant update

The combined profile revokes the real writer on Lisp owner check four: after the
command's initial five-member agreement, inside the first protected authority
and plant transaction. One fresh signed protection read remains healthy. C++
has a local callback, Lisp/Scala deny owner validity, and followers receive no
protected attempt. The plant transaction begins and rolls back without UPDATE.
The existing authority transaction commits revocation independently; a reopened
authority must refuse the scope, regrant and command replay. Intent remains
PENDING and the exact plant journal unchanged. Transaction audit records completed
SQLite stages without adding an authorizer, retry or deadline extension. This is
local fencing and simulated evidence, not cross-database atomicity or admission.

### Held owner loss after speculative plant update

A second held case revokes the real writer at Lisp owner RPC six, in the final
protected native check. Both signed protection samples remain healthy. The plant
transaction has completed an UPDATE and its payload/digest readback must match
the prepared candidate and differ from the opening journal. C++ has a local
callback, Lisp/Scala refuse and followers receive no final attempt. The pending
UPDATE rolls back; reopened plant and authority prove unchanged journal and
persistent revocation. Regrant and consumed-command replay remain refused, with
PENDING intent. Transaction audit is evidence, never an authorization or resume API.

### Held owner loss at the final non-voting follower check

The third held case revokes the real writer at Go owner RPC six, after all three
voters and Rust agree during the final protected native check. Go must return
OWNER_INVALID_AT_USE without its next callback. The original voter decision and
Rust result remain separately auditable; a failing follower cannot be promoted
into the vote or ignored. Two healthy protection reads and an actual speculative
UPDATE/readback precede rollback. Reopened authority remains revoked, plant stays
unchanged, intent PENDING and regrant/replay refused. This remains local fencing,
not an atomic distributed commit or physical equipment assurance.

### Known-rollback recovery under a fresh scope

After the final held follower loss, a recovery case reopens the same plant only
if its exact journal is unchanged, old writer durably revoked and old intent
still PENDING. Fresh native workers and enrollment must start cold, expire a
warmup qualification, then freshly qualify. A distinct scoped-recovery-charge
command and new intent may acknowledge once on that same plant; the old pending
command is never submitted or cleared. A second independently bound accounting
projection verifies the actual recovery journal and its new command identity.
This trusted TEST_ONLY known-rollback fixture cannot resume an ambiguous PENDING
outcome, restore a capability or claim production admission.

After recovery acknowledges, the private fixture reopens the original PENDING
ledger. Re-reserving its original command, replacing it with a different command,
and opening that ledger under the new writer scope must each be refused at the
durable ledger boundary. Exact old/new intent records and the recovered plant
journal remain unchanged. These are negative SQLite reservation probes with no
gateway, native-command, adapter or STEP call; no PENDING command is executed.

Held rollback snapshots are captured before recovery. The final shared plant
database intentionally contains the later new recovery event; its predecessor
binds to that unchanged rollback snapshot. The failed command never becomes an
event, and its separate old intent stays PENDING.

The final recovery probe reopens the acknowledged recovery ledger and plant.
Only the already acknowledged NEW command is presented to the storage component
as an explicit duplicate: it must report replay without a second journal event.
A conflicting payload with that identity and a receipt rewrite must be refused.
Exact journal bytes, ACK and old PENDING records remain unchanged. This private
component idempotency probe performs no native authorization or gateway dispatch
and never presents the failed PENDING command. Independent recovery accounting
must still bind the unchanged committed journal head.

### Fresh-process durable reconciliation

After the thirteen native scenarios, a separately spawned Python process imports
the checked implementation and reopens the actual bootstrap, authority, old
PENDING ledger, new ACK ledger and recovered plant. It derives both stable writer
revisions from the stored scopes and source-pin order, verifies old revocation
and the new enrollment, and compares the exact intents and committed journal to
the native run. No WriterGrant, monotonic lease, capability or native handle is
restored. Authority clock observations may persist; no plant/intent write or
command dispatch occurs. This closes a fresh-process data-inspection gap, not
full restarted-owner or deployed-quorum certification.

### Abrupt process exit before plant commit

A separate task-owned component fixture runs the actual prepared adapter, durable
protection and held authority/plant transactions with a real local enrollment.
At its second authorization check, after actual speculative UPDATE/readback and
two healthy local protection reads, the child fsyncs its checkpoint and exits
abruptly without running cleanup. SQLite must roll back the plant. Process death
does not itself revoke enrollment: the parent explicitly quarantines that dead
owner, then a second fresh child verifies unchanged journal, PENDING intent and
revocation without STEP, ACK, capability or lease restoration. This unsigned
local component crash fixture adds no native-quorum or TLS-conformance claim;
the thirteen native/signed-channel scenarios remain separately required.

### Abrupt exit after commit before acknowledgement

The second owned component writer exits only after the actual protected adapter
returns and its audit records COMMITTED, while its separate intent remains
PENDING. A fresh inspector must find exactly one matching committed event and
the exact candidate digest. It classifies COMMITTED_UNACKNOWLEDGED_QUARANTINED,
not rollback: no STEP is resubmitted, no ACK manufactured, no lease or capability
restored. The parent explicitly revokes the dead enrollment before inspection.
Both crash windows preserve PENDING and fail closed, while their plant outcomes
remain distinct. This does not claim cross-database atomicity or full restarted
native-owner certification.
