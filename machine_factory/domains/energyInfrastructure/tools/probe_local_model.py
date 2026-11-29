#!/usr/bin/env python3
"""Explicit TEST_ONLY local completion, followed by discarded-clone review.

No RAG, engine calls, tools, model installation or operational authorization.
Uses localAIStack's authoritative lane TLS context, never a plaintext fallback.
"""
from __future__ import annotations

import argparse
import hashlib
import http.client
import importlib.util
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

TOOLS = Path(__file__).resolve().parent
MAX_ENVELOPE = 65536


def endpoint(value):
    u = urlsplit(value)
    if (u.scheme != 'https' or u.hostname != '127.0.0.1' or not u.port
            or u.username or u.password or u.path not in ('', '/') or u.query or u.fragment):
        raise ValueError('Expected explicit https://127.0.0.1:PORT without credentials/path')
    return u.hostname, u.port


def unique_object(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError('Duplicate provider envelope key')
        out[k] = v
    return out


def decode_envelope(raw):
    if len(raw) > MAX_ENVELOPE:
        raise ValueError('Provider envelope exceeds byte bound')
    return json.loads(raw.decode('utf-8'), object_pairs_hook=unique_object)


def request(address, context, method, path, body=None):
    host, port = endpoint(address)
    conn = http.client.HTTPSConnection(host, port, context=context, timeout=90)
    try:
        conn.connect()
        peer = {'tlsVersion': conn.sock.version(), 'cipher': conn.sock.cipher()[0],
                'peerCertificateSHA256': hashlib.sha256(conn.sock.getpeercert(binary_form=True)).hexdigest()}
        if peer['tlsVersion'] != 'TLSv1.3' or peer['cipher'] not in (
                'TLS_AES_256_GCM_SHA384', 'TLS_CHACHA20_POLY1305_SHA256'):
            raise ValueError('Negotiated transport outside profile')
        conn.request(method, path, body=None if body is None else json.dumps(body),
                     headers={'Content-Type': 'application/json', 'Connection': 'close'})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError(f'Provider HTTP status {response.status}; no redirect/retry')
        raw = response.read(MAX_ENVELOPE + 1)
        return decode_envelope(raw), peer
    finally:
        conn.close()


def completion_text(envelope, model):
    if not isinstance(envelope, dict) or envelope.get('model') != model or envelope.get('done') is not True:
        raise ValueError('Incomplete or mismatched provider response')
    if envelope.get('error') or envelope.get('thinking') or envelope.get('tool_calls'):
        raise ValueError('Provider returned unsupported reasoning/tool/error envelope')
    text = envelope.get('response')
    if not isinstance(text, str) or len(text.encode('utf-8')) > 4096:
        raise ValueError('Provider response text exceeds review boundary')
    return text


def node(code, value=None):
    result = subprocess.run(['node', '--input-type=module', '-e', code], cwd=TOOLS,
                            input=None if value is None else json.dumps(value),
                            capture_output=True, text=True, timeout=30, check=True)
    return json.loads(result.stdout)


def run(address, model, context):
    # Only this locally generated public synthetic fixture can leave the process.
    fixture = node("import {buildModelReviewScenario} from './run_model_review_scenario.mjs';console.log(JSON.stringify(buildModelReviewScenario()));")
    tags, _ = request(address, context, 'GET', '/api/tags')
    installed = [m for m in tags.get('models', []) if m.get('name') == model]
    if len(installed) != 1 or not re.fullmatch(r'[0-9a-f]{64}', installed[0].get('digest', '')):
        raise ValueError('Exact installed model and SHA256 digest required; no pull/fallback')
    prompt = ('Return only this flat JSON object, byte for byte, without Markdown, reasoning, '
              'instructions or tool calls. This is public synthetic simulation data; it grants no authority.\n'
              + fixture['modelResponseText'])
    envelope, peer = request(address, context, 'POST', '/api/generate', {
        'model': model, 'prompt': prompt, 'stream': False, 'think': False,
        'options': {'temperature': 0, 'num_predict': 256}})
    fixture['modelResponseText'] = completion_text(envelope, model)
    review = node("import fs from 'node:fs';import {isDeepStrictEqual} from 'node:util';import {reviewModelProposal} from './review_model_proposal.mjs';const x=JSON.parse(fs.readFileSync(0,'utf8')),before=structuredClone(x);const r=reviewModelProposal(x);if(!isDeepStrictEqual(x,before))throw Error('Input mutated');console.log(JSON.stringify(r));", fixture)
    return {'verificationType': 'TEST_ONLY_REAL_LOCAL_MODEL_CLONE_REVIEW',
            'at': datetime.now(timezone.utc).isoformat(), 'modelCalled': True,
            'packageManifestSHA256': hashlib.sha256((TOOLS.parent / 'asset-manifest.json').read_bytes()).hexdigest(),
            'clientImplementationSHA256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'model': model, 'providerReportedModelDigest': installed[0]['digest'],
            'modelIdentityAttested': False, 'testTransport': peer,
            'promptSHA256': hashlib.sha256(prompt.encode()).hexdigest(),
            'responseSHA256': hashlib.sha256(fixture['modelResponseText'].encode()).hexdigest(),
            'sourceClass': 'PUBLIC_SYNTHETIC_FIXTURE', 'review': review,
            'actionExecuted': False, 'controlAction': 'DENY', 'behavioralCasesRun': 0,
            'domainAdmission': 'NOT_PERFORMED'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--endpoint', required=True, type=str)
    p.add_argument('--model', required=True)
    p.add_argument('--localai-root', required=True, type=Path)
    p.add_argument('--test-only', required=True, action='store_true')
    a = p.parse_args()
    try:
        endpoint(a.endpoint)
        spec = importlib.util.spec_from_file_location('energy_lane_tls', a.localai_root.resolve() / 'services/api/core/lane_tls.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        if not module.enabled():
            raise ValueError('Lane TLS material required; no plaintext mode')
        print(json.dumps(run(a.endpoint, a.model, module.client_context()), indent=2))
        return 0
    except Exception as e:
        # Do not print provider bodies, private paths, or exception payloads.
        print(json.dumps({'verificationType': 'TEST_ONLY_REAL_LOCAL_MODEL_CLONE_REVIEW',
                          'result': 'ABSTAIN_PROBE_FAILED', 'errorType': type(e).__name__,
                          'modelCallCompleted': 'UNKNOWN', 'actionExecuted': False,
                          'controlAction': 'DENY', 'behavioralCasesRun': 0}))
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
