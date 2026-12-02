# Required-member native fanout

[RequiredNativeFanout](../tools/native_observation_fanout.py) supplies an explicit
all-required fanout for the isolated C++ observation candidate. The owner names
the complete ordered member set (2–16 distinct handles), and supplies exactly
those members with identical epoch, grant revision and lease policy. Missing,
extra, duplicate or differently scoped members are refused. Membership cannot
be reduced by a delivery failure. The existing authenticated ingress binds one
owner validator to the group and uses the durable delivery-intent journal.

Each native member must return a bounded typed result with control DENY, no
accepted-domain activation and zero integrated behavioral cases. Success needs
an acknowledgement from every member and exact agreement of the returned
candidate dispositions/callback counts. A missing member, refused delivery,
malformed or inconsistent response revokes the whole group. Revocation attempts
every member even if one raises, and the shared owner validator then denies use.
Partial failure preserves the ingress intent as PENDING, revokes enrollment and
requires explicit fresh scope/enrollment and acquisition before recovery.

Fanout is sequential and is not atomic multicast. An early member may already
have invoked its simulation callback when a later member fails. Those callbacks
cannot be undone. The wrapper refuses a successful aggregate result and fences
future use; it does not roll back completed callbacks or deliver actuator
commands. It is appropriate only to this bounded TEST_ONLY simulation path.

The explicit probe fresh-builds the current C++ source into a private library
and instantiates three distinct C++ RE/PE candidate cores. Signed observations
arrive through actual mTLS SunSpec and projection peers. All three cores process
GOOD/HOLD/GOOD and agree on callback counts. Closing the second core produces a
real unavailable-member failure after the first can already have run. The
probe checks preserved uncertainty, durable revocation, denial of remaining
native leases, refused regrant and fresh-scope recovery with zero restored
callbacks followed by one fresh callback per member.

```bash
python3 tools/run_native_fanout_probe.py --test-only \
  --cpp-root /path/to/RealityEngine_CPP --ci-root /path/to/RealityEngine_CI \
  --localai-root /path/to/localAIStack
```

This is local C++ fanout, not the authoritative voting quorum. The
[CI quorum contract](https://github.com/jateeter/RealityEngine_CI/blob/main/docs/QUORUM_CONTRACT.md)
requires C++, LSP and Scala voters and separate conformance-follower evidence.
Three C++ contexts do not replace those voters or qualify follower parity.
Cross-engine candidate adapters, deployed transport and identity, canonical
output parity, quorum/follower failure recovery and release-gate integration
remain required. Unit spies separately exercise disagreement/forged responses;
they are not evidence of real cross-engine disagreement detection.

Deployed quorum, integrated AC43 and all 43 integrated acceptance cases remain
NOT_RUN. No accepted-domain source activation or operating control is granted.
