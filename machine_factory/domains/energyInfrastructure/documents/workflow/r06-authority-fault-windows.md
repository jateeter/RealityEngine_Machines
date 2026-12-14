# R06-F09: expiry and owner revocation around begin/commit

Four real-owner negative cases use actual Source/authority state and unchanged
production guards. Each faults only the first nominal coupled operating step.

| Case | Injection | Required durable outcome |
| --- | --- | --- |
| expire-before-begin | Wait for registered Source inactivity while the durable owner grant remains active, then invoke real begin | PROVISIONED, empty intent, consumed utility, zero plant events |
| revoke-before-begin | Commit real owner revocation while Source is active, then invoke real begin | PROVISIONED, empty intent, consumed utility, zero plant events |
| expire-before-commit | At the second protected authorization, after speculative UPDATE/readback, wait for inactivity and actual command deadline expiry, then invoke the actual authorizer | ACTION_PENDING, PENDING intent, candidate ROLLED_BACK, zero plant events |
| revoke-before-commit-fence | Commit real owner revocation immediately before entering the authority execution fence | ACTION_PENDING, PENDING intent, fence refusal before plant transaction, zero events |

Actual owner C++ core attempts must deny without callback growth. Expiry keeps
the durable grant active; revocation must produce OWNER_INVALID_AT_USE on its
first probe. Source TTL, native validity lease and command deadlines are coupled;
this does not isolate TTL-only or lease-only causation or qualify all five
runtimes' expiry. The one-shot command gateway must refuse reuse after commit
refusal. Begin refusals must leave the existing empty intent untouched.

Revocation and commit are serialized by the real authority execution fence.
Mid-fence revocation cannot be claimed successful: SQLite contention surfaces as
an error. A real SQLite test checks this property. The revocation commit case is
therefore explicitly before fence acquisition; it does not simulate a revocation
winning inside a held fence or claim a distributed atomic transaction.

Each fault owner exits abruptly with code 89 only after the actual refusal and
validated durable readback. Owned worker termination and explicit supervisor
revocation precede fresh authenticated inspection. Utility replay and old
regrant refuse; a fresh negative-test core denies cold invocation and service
scope reuse. PENDING reservations refuse rewrites. Empty slots are not reserved
merely to create a negative probe. No command, ACK, retirement or authority is
restored. Only the separate negative-test Source/enrollment is cleaned up.

The batch compiles reference workers once and records a complete file/digest/mode
inventory. Before every reuse and after every case, every build file must remain
unchanged, as must selected build arguments. Each execution still uses fresh
stores, PKI, enrollments, owners, reference worker processes and inspection.
Copied build provenance is explicitly labeled reuse, not a fresh rebuild. The
adjacent F08 regression executes last against the same verified build. No
runtime or dependency installation, global configuration or trust change occurs.

Run `tools/run_r06_authority_faults.py` with the existing coupled-runner reference
arguments, `--test-only --run-partial --dynamic-ramp --electrical-coupling
--operating-service` and a new private external batch work directory. The four
case subdirectories and adjacent-f08 retain private results and logs. Bounded
success intentionally exits 2 and writes r06-authority-faults-batch-result.json.
Current-main quorum, full R06/AC01 acceptance, automatic reconciliation, external
cleanup, independent review, certification and admission remain unqualified.
