# Native authority faults at the shared simulated command boundary

`tools/run_shared_voter_control.py --test-only --authority-negatives` extends the
existing five scenarios with two explicit faults after actual signed observation
qualification and before any simulated plant effect. Default five-case behavior
is preserved. Each scenario uses fresh native cores and retains its signed
warmup, actual expiry, fresh qualification, decision trace, durable intent and
plant journal.

1. **Native lease expiry before a fresh command.** Wait beyond the native
   one-second lease before constructing a new command capability. The command
   deadline and durable owner must remain live. All three native members must
   deny use; no adapter or protection-source call may occur. Agreement on denial
   must not be misreported as fanout revocation.
2. **Durable owner revocation during Lisp owner RPC.** The first real owner check
   must succeed. The second check durably revokes the existing enrollment before
   returning the actual owner validator's result. A prior C++ member may already
   have invoked its qualification-only callback; that is not a plant effect.
   The missing all-required agreement must revoke the fanout and prevent plant
   adapter entry. Fresh grants for the revoked scope must also be refused.

Both faults must leave the durable intent PENDING and plant/journal unchanged;
replaying the consumed capability must fail without a plant call. The hook
changes actual elapsed time or the real task-owned authority database, and never
substitutes a native decision or reports a simulated callback as plant execution.
No command retry is performed.

The same explicit source roots and cached toolchain arguments as the existing
shared-voter runner are required. Isolated OS-assigned loopback ports, pinned
TLS 1.3 channels, private clocks/K-lines and task-owned certificates are used;
existing runtime services and installed dependencies are untouched.

This is TEST_ONLY three-runtime local agreement, not deployed quorum or a
production operating grant. Rust/Go authenticated control/lease workers, complete
acceptance, independent admission and physical/electrical qualification remain
open. These supporting scenarios add zero complete acceptance-case passes.
