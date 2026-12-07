# Independent organizational certification handoff

Owner-selected completion requirement, 7 December 2026: implemented capability
and **independent organizational certification**. This first stage does not
require accredited external certification. Certification covers the exact tested
principal, native representation, execution context, capabilities and supported
integration routes. It is neither a blanket standards claim nor domain admission.

## Accountable roles and key custody

The owner appointed `john.teeter@urban.systems` as organizational certifier on
7 December 2026. The owner-provided public-key fingerprint has been verified and bound. The owner approves the certifier’s
scheme, public verification key, reviewer identities and status/revocation service.
A developer, runtime specialist or model cannot approve its own work. The issuer
retains the private signing key outside the repository and specialist runtime.
The shipped policy pins his public verification key for the local
`energy-specialist-organizational-v1` scheme and accepts no synthetic test
credentials for release. This is an owner-approved key binding, not an assertion
that an independent private-key possession challenge was performed. Each
certificate and status must still carry a verifiable issuer signature. A certificate supplied by a specialist cannot introduce
its own trusted key or change the trust policy.

Issuer policy entries require `enabled`, `publicKeyFile`,
`publicKeyFileSHA256` and approved `schemes`. Key paths are operator-managed;
only public keys go to the verifier. Approving an issuer and verifying its
signature means trusting that issuer's scoped assessment; cryptography alone does
not establish the truth of its test results. The signed-envelope format is a
local organizational profile, not a W3C VC proof-suite implementation.

## Evidence the certifier must inspect

| Family | Minimum actual evidence | Current disposition |
| --- | --- | --- |
| Representation | Reviewed Agent Description and OWL-S profile/process/grounding, pinned serialization and mapping versions, full semantic validation | Native templates and structural tests only; incomplete |
| Identity | Actual named principals, authenticated endpoints, capability and WSDL/XSD context pins; revocation and cross-principal refusal | Discovery candidates and binding-gate unit checks only; incomplete |
| Live capability | Real specialist WSDL inspection/XML validation, selected schema closure, supported/unsupported operation inventory and independent output oracle | Not executed |
| Wire interoperability | Both A2A and OpenClaw routes, correlation, exact context, timeout/cancel/error behavior and required RE-A2A/ACS host extensions | Scripted adapter tests only; incomplete |
| Authorization boundary | Server-enforced scope/tool isolation, no self-approval or secret exposure, independent operator grant and native safety boundary | Existing bounded BACnet and new unit evidence; live specialist join incomplete |
| Recovery/readback | Lost replies, restarts, expired/revoked identity, stale/changed context, no repeated actuation and fresh native readback | Existing BACnet component evidence; live specialist join incomplete |

The issuer must not turn a NOT_RUN or fixture result into PASS. Template identities,
self-descriptions and source presence are not authenticated deployed identities.
Certificate scope must explicitly exclude unsupported capabilities and retain
residual findings. Complete the operational capability before requesting issuance.

## Verifier inputs and decision

The unsigned target file is supplied by the trusted host, not the model. It has
exact current values for `subject`, `scopeSHA256`, `capabilitySHA256` and
`representationSHA256`. The certificate payload also contains its ID, issuer,
scheme, assurance class `INDEPENDENT_ORGANIZATIONAL`, issued/expiry times,
independent assessment and scoped evidence file hashes. See the verifier's
`required` set for the exact format. Signing input is the exact UTF-8 bytes from
`specialist_behaviors.canonical(payload)`; sign them using SHA-384 and the
approved issuer key. The envelope contains `payload` and base64 `signature`.
The issuer's signed status binds the certificate payload hash and ID, status,
issued time and expiry. It must be GOOD and current under policy.

The issuer should use its own approved signing procedure. This package deliberately
provides verification, not a command that issues a real certificate on the
certifier's behalf. Unit tests use disposable fixture keys; none is a release issuer.

```bash
python3 tools/specialist_certification.py \
  --policy /private/approved-issuer-policy.json \
  --expected /private/current-target.json \
  --certificate /private/issued-certificate.json \
  --status /private/current-signed-status.json \
  --evidence-root /private/reviewed-evidence \
  --openssl /existing/openssl
```

Exit 0 passes only this certification gate; exit 2 means no certification has
been issued; exit 1 means invalid/unverified input. There is no bypass flag.
Missing evidence, changed bytes, expired/revoked status, unapproved issuers,
wrong scope or absent qualification checks block success. The existing completion
diagnostic reports independent certification as unverified until a separately
verified certificate is supplied through the release/admission process. Final
admission and each consequential operation still need their existing approval.


Public key enrolled on 7 December 2026: `acceptance/issuer-public-keys/john-teeter-public.pem`.
SHA-256 of the exact PEM file:
`bec061475c271fade930b4a7228f5c2d1c3a6d23acab76a23a27cb89e6c5803c`.
The verifier resolves relative key paths from the policy directory. Moving or
reformatting the PEM requires deliberate trust-policy review; no automatic key
replacement occurs. The encrypted private key remains solely with the certifier.
No capability certificate has been issued.
