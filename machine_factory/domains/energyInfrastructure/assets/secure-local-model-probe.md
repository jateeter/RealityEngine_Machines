# Test-only real local-model completion and clone review

`tools/probe_local_model.py` connects the installed local model to the strict
proposal reviewer without giving either component operating authority. It
creates its own public synthetic review fixture; there is no caller-supplied
journal, site data, retrieval packet, prompt file or production tool interface.
The prompt asks the model to reproduce a state-bound JSON proposal. This proves
a bounded transport/completion/parser composition, not planning quality,
retrieval grounding, carbon optimization or prompt-injection resilience.

The client imports the authoritative `localAIStack/services/api/core/lane_tls.py`.
It accepts only an explicit `https://127.0.0.1:PORT`, checks the server certificate
and hostname, presents its client certificate, and requires the TLS 1.3 profile
suites. The existing Ollama front enforces client certificates. The front's
loopback upstream retains the owner-accepted `ollama-front-to-ollama` deficiency
in RealityEngine_CI's transport inventory; this is not end-to-end native TLS in
Ollama. This test client is recorded on the inventory's `to-ollama` link.

## Running the probe

Use Python with `SSLContext.set_ciphersuites` and `set_groups`, plus Node.
Do not point it at a raw Ollama port or change an existing listener. For an
isolated test, use RealityEngine_CI's `scripts/lib/re_pki.py` with a unique
`RE_PKI_DIR` outside the checkout. Run `init`, issue a server leaf with
`--kind server --ip 127.0.0.1`, and issue a separate `--kind client` leaf. The
helper's `paths NAME` returns the certificate/key/CA paths. Nothing needs to be
installed into an OS trust store.

Start `localAIStack/scripts/ollama_tls_front.py` on a free loopback port, with
`RE_TLS_CERT`, `RE_TLS_KEY`, `RE_TLS_CA`, and `RE_TLS_CRL` set to the isolated
server material. Give the probe the corresponding client material using those
same environment variable names. Record and stop only the front PID this test
started; preserve the existing Ollama process. Then run from Machines:

```bash
python3 machine_factory/domains/energyInfrastructure/tools/probe_local_model.py \
  --endpoint https://127.0.0.1:PORT \
  --model nemotron-3-nano:4b-mlx \
  --localai-root /absolute/path/to/localAIStack --test-only
```

An exact installed tag and provider-reported SHA256 digest are required before
one generation request. There is no model pull, alternate model/provider,
redirect, retry, structured-output fallback or heuristic JSON extraction.
Generation is non-streaming, with a 256-token prediction budget. The HTTP
envelope is bounded to 64 KiB, duplicate envelope keys are rejected, and response
text is bounded to 4 KiB. Incomplete, wrong-model, reasoning, tool and error
envelopes abstain. Other returned text reaches the strict reviewer unchanged;
invalid text can produce `ABSTAIN_INVALID_MODEL_DATA`, not an approved action.

The report separates `modelCalled: true` in the probe from the nested offline
reviewer's `modelCalled: false`: the reviewer itself never makes a model call.
A completed review, including a hold or abstention, can exit zero; inspect
`review.reviewDisposition`. Probe/transport failures exit nonzero and report
`ABSTAIN_PROBE_FAILED`; model-call completion is conservatively unknown on error.
Do not interpret process exit success as execution authorization.

## Evidence and limits

On 2026-11-29 a task-owned front with an isolated test CA completed a real
`nemotron-3-nano:4b-mlx` request. The provider reported model digest
`87e6cab38edd1665000af85d316affa6571e5f756aeea21a897f2af8b06b31db`.
The client measured TLS 1.3 and `TLS_AES_256_GCM_SHA384`. Separate negative
probes refused TLS 1.2, a missing client certificate and an untrusted server CA;
these probes made no generation request. Negotiated group was not measured. The returned proposal
produced `SIMULATION_CANDIDATE_ONLY`; input immutability was checked. No original
journal, RE/PE, device, vector store or site data was written. The test-owned
front was stopped. A preliminary port-discovery attempt failed before any model
call and also stopped its front.

The certificate proves only the test-front identity under the isolated test CA.
The model digest is a provider assertion, not attested model execution; the
underlying model/provider and source history remain unauthenticated for
operational acceptance. No RAG material was sent. Generic/template assets and
SIMULATED_REQUIRED_HARDWARE remain the acceptance context. All 43 integrated
cases remain NOT_RUN; EI12/EI16/EI17, model/agent acceptance, qualified carbon
intensity and corpus admission remain open. Runtime captures and test keys stay
outside the source package and must never be committed.
