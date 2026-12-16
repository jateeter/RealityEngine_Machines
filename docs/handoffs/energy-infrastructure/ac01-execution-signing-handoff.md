# AC01 exact execution: operator signing handoff

The [prepared contract](ac01-current-execution-review-contract.json) is unchanged.
This handoff supplies an [unsigned decision](ac01-execution-decision.UNSIGNED.json)
and a [disabled operator policy](ac01-execution-policy.DISABLED.json). Neither file
can authorize execution. Keep completed copies, signatures and keys outside Git.
The factory package, default empty reviewer allowlist and case baseline are unchanged.

## Reviewer action

John Teeter is the proposed principal, with author/owner review explicitly retained.
The conflict statement quotes his existing disclosure. The reviewer must supply a
truthful competence statement (including limits) and rationale for this exact run;
ownership and earlier workflow-proof acceptance do not establish competence.
Review the ten criteria, continuing conditions, reference-core runtime classification,
source/tool/dependency bindings and original private work scope in the linked packet.

If authorizing that exact nominal software simulation, complete a private copy:

1. Set `decision` to `AUTHORIZE_EXACT_NOMINAL_SIMULATION_EXECUTION`.
2. Replace every parent value R02–R08 with
   `ACCEPT_FOR_EXACT_EXECUTION_SCOPE_WITH_CONTINUING_CONDITIONS` only if accepted
   for execution. Preserve the three exact contract/overlay/condition hashes.
3. Supply a new canonical UUID `decisionId`, explicit competence and rationale,
   integer UTC epoch-millisecond issue/expiry times with at most one hour lifetime.
   Choose the window immediately before execution; an expired review cannot run.
4. Retain author/owner class and `qualificationFixture=false` for genuine nominal
   execution. This still does not qualify physical equipment or independent review.
5. The accountable operator must confirm the public PEM's location and SHA256,
   then explicitly enable that principal and nominal-simulation authority in the
   private policy. Do not enable fixture authority or change global trust stores.

The local public PEM was found and checked on 16 December 2026 at
`machine_factory/domains/energyInfrastructure/acceptance/issuer-public-keys/john-teeter-public.pem`.
OpenSSL parses it as P-384. Its freshly measured public-file SHA256 is
`bec061475c271fade930b4a7228f5c2d1c3a6d23acab76a23a27cb89e6c5803c`.
This exactly matches the owner-supplied fingerprint and the existing specialist-
certification policy. The disabled execution-policy template now binds these bytes
using a repository-root-relative path; it remains disabled and grants no nominal
execution authority. The earlier certification appointment does not establish
independent engineering review or private-key possession. Never send a private key
through chat or commit it. Existing files are not overwritten by this handoff.

## Signature and execution

Sign the completed payload's exact canonical JSON bytes using the existing
SHA384 envelope convention: Python `json.dumps(payload, sort_keys=True,
separators=(',', ':'), allow_nan=False).encode()` with no trailing newline.
Use `openssl dgst -sha384 -sign <owner-private-key> <canonical-payload-file>`;
base64-encode the signature into the envelope's `signature` field. Signing is an
operator action, not performed by this handoff. Verify with the corresponding
public key before execution. Do not sign the whole envelope or pretty-printed JSON.

Use the original retained private command and work scope described in the
[preparation brief](ac01-execution-review-preparation.md), replacing preparation mode
with `--review-decision <signed-private-envelope>` and
`--review-policy <enabled-private-policy>`. Run with `RE_FREE_PORTS=true`.
The runner rechecks sources, time, signature and exact policy before dispatch;
changed inputs require a newly prepared contract and signed review. Do not use
`qualify_ac01_complete.py`, fixture approval or automatic retries as substitutes.

A successful fresh run is evidence for later accountable case acceptance.
Certification and corpus admission remain separate. Until the reviewer supplies
these inputs and the operator enrolls trust, the correct state is blocked, not run.

The owner reiterated the exact-run rationale in chat: “The purpose remains proof of
the entire domain acceptance workflow within the accepted nominal scope.” The
unsigned payload preserves that statement verbatim. The competence field remains
empty because no experience/limits statement has been supplied. No credentials
are inferred from ownership or this purpose.

## Local operator helper

`scripts/ac01-owner-execution-review.py --prepared-command <private-command.json>`
checks the published packet and recomputes actual runtime/source/tool/dependency
bindings without dispatch or private-key access. Matching inputs return 2 with
`INPUTS_MATCH_NOT_AUTHORIZED`. Use the same pinned Python and executable search
path as preparation. Changed inputs refuse and need a fresh contract/review.

To sign, the operator explicitly adds all of:

```bash
--sign \
--enroll-author-owner-for-exact-nominal-execution \
--private-key /owner-private/path/to/signing-key.pem \
--competence-statement 'Your truthful review capacity, experience and limits' \
--output-dir /owner-private/fresh-review-directory
```

The competence statement can describe limited author/owner workflow-review
capacity; no independent engineering credential is required for this bounded
workflow proof. The operator supplies and attests it. The helper preserves the
recorded conflict and rationale, authorizes only the seven exact nominal parent
execution scopes with continuing conditions, and creates a unique one-hour
SHA384-signed decision and explicitly scoped private policy. It verifies the
signature and checks inputs again before publishing any authorization files.
It never changes default trust, executes commands, accepts the case or issues
certification/admission. Do not paste or upload the private key.

A fresh output directory contains owner-private `review-decision.json`,
`review-policy.json` and `execution-command.json`. Inspect these before launching
the separate runner using that argument array and the original pinned environment.
The signature window must cover the run; expiry or input drift refuses without
retry. Merely obtaining a signature does not establish observed execution success.

## 16 December 2026 — scoped execution-key rotation

The owner approved rotation after forgetting the previous private-key passphrase.
The [rotation record](ac01-nominal-key-rotation-20261216.json) retains old/new PEM
fingerprints, the explicit owner direction and the public challenge/signature.
The new P-384 key was independently checked with SHA384 signature verification.
Only the disabled nominal execution-policy template selects the new key; the
old PEM, existing organizational-certification policy, historical review evidence
and default empty execution allowlist remain unchanged. No compromise or broader
certification authority is inferred. The new key and sealed source package require
a newly prepared contract and decision. The owner must still sign locally.

The signer now leaves OpenSSL passphrase prompts visible on the terminal and
passes canonical payload bytes through an owner-private temporary file rather
than stdin. Enter the new passphrase only at that local OpenSSL prompt.
