# R06-F08: Source removed before RETIRED persistence

The real owner completes the command, intent ACK and service ACK. It then enters
the original retirement method, observes Source inactivity, verifies native
denial and performs the actual C++ Source removal. Instrumentation stops at entry
to the ACKNOWLEDGED-to-RETIRED transition, before its body writes durable state.
The owner exits abruptly with code 89. This is actual owner C++ PE Source absence
before death, not absence inferred from process termination or a removed test
Source. No five-runtime or external/universe cleanup is claimed.

The checkpoint requires the removal event's registered inactive Source and
expired denial, actual removal result with registered=false/source=null, matching
Source identity, and two post-removal denied attempts without callback growth.
Exactly one retirement method body has been entered and zero RETIRED transition
bodies have run. Service and intent remain ACKNOWLEDGED, with the exact committed
plant event, receipt and readback. Validation retains the F07 pre-removal Source
observation separately rather than substituting inactivity for absence.

Distinct authenticated inspection against the frozen package preserves the
plant and both ACKs, uses the existing read-only reconciler, and refuses ACK or
reservation rewrites, utility replay, old regrant, cold invocation and service
scope reuse. It verifies the before-death removal checkpoint; it cannot query an
in-process Source in a dead owner or establish external absence. Only its own
separate negative-test Source/enrollment is cleaned up. The unfinished service
stays ACKNOWLEDGED and blocked; inspection never writes RETIRED or restores
permission. Removal alone cannot authorize a replacement service or command.

Run `tools/run_r06_source_removed.py` with the coupled runner's installed
reference arguments, `--test-only --run-partial --dynamic-ramp
--electrical-coupling --operating-service` and a fresh private external work
folder. Bounded success deliberately exits 2 and writes
`r06-source-removed-result.json`. Retain private logs/state/credentials outside
source and publish sanitized joins, pins and hashes. Dedicated expiry/authority
faults, accountable reconciliation, full R06/AC01 acceptance, current-main quorum,
independent review, certification and admission remain separate and unqualified.
