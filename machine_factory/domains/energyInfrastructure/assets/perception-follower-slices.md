# Bounded native perception and classification comparisons

These TEST_ONLY probes use the actual perception implementations in C++, Lisp,
Scala, Rust and Go. C++/Lisp/Scala remain the three voters; Rust/Go must agree as
non-voting followers. All three voters must agree with the independent expected
result before followers are compared. A common wrong result fails.

`tools/run_follower_perception.py --test-only` covers eight source lifecycle cases:
never fed, fresh eligible, fresh held, fresh unknown, paused, removed, TTL expired,
and refreshed after expiry. The probe registers a generic sensor source in a
private 98,032-cell PE, feeds its 32-cell input at offset 97,984, and observes
source presence, reported activity, exact composed contribution and zero
contribution. Expiry uses the native TTL and an actual elapsed wait. Semantic
classification bits cannot substitute for source activity. Each case has a fresh
PE instance; no live service is used.

`tools/run_shared_frame_perception.py --test-only` reconstructs the ten consumed
warmup/fresh frames from the retained signed shared-plant evidence. It requires
explicit external SHA256 commitments for the source report and read-only inbox,
then checks the existing signatures, receipts, member delivery coverage and
source dependencies through `shared_frame_replay.py`. Each reconstructed vector
enters native sensor ingress, native PE composition, then native RE classification.
The comparison includes the four PE facts and the three classifier status bits;
all thirteen reserved native classifier output cells must stay zero. Historical
frame identities cannot select pause/removal/expiry behavior.

Both commands accept the explicit source/toolchain/work arguments of
`run_follower_classifier.py`, plus a cached `--scala-pe-uuid` dependency. The
historical command additionally requires `--source-report`, `--source-inbox`,
`--source-report-sha256` and `--source-inbox-sha256`. Build copies, logs, raw outputs,
input/source hashes and reports remain in a new private work directory. Cached
build dependencies are used offline; no installation is changed. Clean committed
source copies can be supplied when shared checkouts contain unrelated work.
Expected outputs are withheld from runtime probes.

The output is a deliberately bounded projection. It does not establish full PE
folding/ISRE/OSRE equivalence, authenticated ingress, control leases, permission
restoration, deployed quorum, follower promotion, complete acceptance cases or
domain admission. Historical signatures are historical test-source evidence,
not current peer authentication or physical truth. No plant command is issued.
