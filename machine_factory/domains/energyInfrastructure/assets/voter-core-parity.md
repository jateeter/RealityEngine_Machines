# Three-voter candidate core parity

The explicit [voter core verifier](../tools/run_voter_core_parity.py) builds and
runs the observation classifier in the current C++, Lisp and Scala source cores.
It compares all 97 authored candidate fixtures plus five explicit seeded-output
cases: clean zero input, zero input with prior eligible output, HOLD replacing
eligible, UNKNOWN replacing HOLD, and eligible replacing UNKNOWN.

The harness validates the declared candidate ID and supplies the same explicit
TEST_ONLY runtime ID through each loader; runtime-minted IDs are not mistaken
for declared corpus identity. No source machine ID is changed.

All three named voters must supply the complete ordered case set. No two-voter
majority, reference engine, duplicate identity or follower substitution is
accepted. Output cells must be exactly binary numbers, not truthy booleans or
rounded approximations. Each voter must match the expected vectors as well as
the other voters: three identical wrong answers fail. The canonical comparison
projects only case IDs and the 16-cell output region, normalizing exact numeric
0/1 to integer JSON cells. It does not assert byte equality of whole runtime
payloads, clocks, source envelopes or transport responses.

The verifier compiles current C++ source into a private binary, loads/recompiles
the current Lisp system with private ASDF output translations, and compiles all
current Scala main sources plus its probe into a private class directory.
Scala uses explicitly supplied cached compiler/library/reflect jars and an
existing assembly only as a dependency classpath; the runner checks that the
actual runtime and loader classes came from the freshly compiled directory.
No existing engine executable is treated as current-source evidence. Explicit Scala compiler/dependency and harness input hashes, engine commits/source manifests, and
compiled artifact hashes are recorded. Source changes during execution fail.

All work and logs go to an explicit new private directory outside source. Failed
build/run logs remain there for inspection. There are no package downloads,
service starts, external requests or accepted-domain source changes. Existing
services and runtime instances are not used or stopped. This is private-file
fixture exchange between isolated local core programs, not a production ingress
adapter or qualification of a secure network channel.

Run with `--test-only` and explicit `--cpp-root`, `--lsp-root`, `--scala-root`,
`--scala-compiler`, `--scala-library`, `--scala-reflect`, `--scala-dependencies`,
`--quicklisp` and a new `--work-dir`. Use cached dependencies matching the Scala
build. The checked baseline used Scala 2.13.18. No installation is performed.
The generated `report.json` and raw outputs remain private runtime evidence;
only this workflow and its tests are source assets.

The bounded core comparison passed 102 cases with matching expected outputs and
one common canonical SHA-256 digest. Importantly, all three cores retain prior
ELIGIBLE output when seeded with zero input and the prior output. That agreement
does not qualify freshness or operating authority. The validity lease and
explicit authenticated ingress remain necessary; core classification alone
cannot authorize execution.

This advances three-voter classifier-core agreement under the
[CI quorum contract](https://github.com/jateeter/RealityEngine_CI/blob/main/docs/QUORUM_CONTRACT.md).
It is not deployed quorum qualification. Lisp/Scala authenticated ingress and
lease/delivery recovery adapters, deployed transport/identity, full output
contracts, quorum failure/rejoin, Go/Rust conformance followers and release-gate
integration remain required. TypeScript PE deviations still need their specified
owner disposition. No follower parity was run. All 43 integrated acceptance
cases remain NOT_RUN, control DENY and no admission/deployment is performed.
