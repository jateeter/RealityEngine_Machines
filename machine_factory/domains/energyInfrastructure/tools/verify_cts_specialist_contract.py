#!/usr/bin/env python3
"""Check local CTS resolution/schema lineage and non-claims, not peer agreement."""
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET
from build_cts_payload_schemas import build
from verify_cts_payload_evidence import check as check_payload_evidence

ROOT = Path(__file__).resolve().parents[1]


def check(root=ROOT):
    root = Path(root)
    errors = []
    def require(ok, message):
        if not ok: errors.append(message)
    def read(path): return json.loads((root / path).read_text())
    def digest(path): return hashlib.sha256((root / path).read_bytes()).hexdigest()
    try:
        contract = read('assets/cts-specialist-contract-v004.1.json')
        resolution_path = 'acceptance/tn2387-v004/cts-source-resolutions-v004.1.json'
        resolutions = read(resolution_path)
        source = read(resolutions['sourceReviewPath'])
        require(digest(resolutions['sourceReviewPath']) == resolutions['sourceReviewSHA256'], 'Original source findings changed')
        require(contract['sourceResolutions'] == {'path': resolution_path, 'sha256': digest(resolution_path)}, 'Contract resolution binding differs')
        ids = [row['id'] for row in resolutions['resolutions']]
        require(len(ids) == 9 and len(set(ids)) == 9 and set(ids) == {r['id'] for r in source['sourceConflicts']}, 'Nine exact source resolutions required')
        require(all(row['status'] == 'RESOLVED_FOR_THIS_PROJECT_CONTRACT_ONLY' and
                    row['originalFindingUnchanged'] is True and row['externalPeerAgreement'] == 'PENDING'
                    and row['oasisErratumClaimed'] is False for row in resolutions['resolutions']),
                'Local interpretation cannot claim an erratum or peer approval')
        require(contract['contractId'] == resolutions['contractId'], 'Resolution contract ID differs')
        require(not resolutions['normativeErrataIssued'] and not resolutions['peerAgreementVerified']
                and not resolutions['independentReviewComplete'], 'Resolution record promotes assurance')
        require(contract['interfaces'] == ['MCP', 'A2A'] and contract['sourceEdition'] == 'OASIS_CTS_1_0_CS01', 'Selected integration/edition differs')
        require(contract['targetRelease'] == resolutions['targetRelease'] == 'V0.0.4', 'Release boundary differs')
        require(contract['releaseBoundary'] == {'v003': 'CLOSED_UNCHANGED', 'ci1267': 'ON_HOLD', 'mosquitto': 'REMAINING_WORK_OPEN'}, 'Release holds changed')
        require(all(v is False for v in contract['claims'].values()), 'Payload contract promotes authority/conformance')
        require(all(contract['liveBinding'][k] is None for k in ('endpoint', 'principal', 'identitySHA256', 'agentCardSHA256', 'peerContractAgreementSHA256')), 'Unqualified CTS peer identity invented')
        crosswalk = read('acceptance/tn2387-v004/cts-operation-type-crosswalk.json')
        selected = {(o['id'], o['projectMethod']) for o in crosswalk['operations'] if o['selection'] == 'SELECTED'}
        actual = {(o['sourceOperation'], o['method']) for o in contract['operationBindings']}
        require(len(contract['operationBindings']) == 14 and actual == selected, 'Selected operation subset drift')
        schema = read(contract['schema'])
        require(schema == build(root), 'Schema no longer reproduces from contract and pinned code lists')
        variants = schema['$defs']['Envelope']['oneOf']
        actual_variants = {(v['properties']['operation']['const'], v['properties']['direction']['const'],
                            v['properties']['payloadType']['const']) for v in variants}
        expected = {(op['method'], direction, op[key]) for op in contract['operationBindings']
                    for direction, key in [('REQUEST', 'requestType'), ('RESPONSE', 'responseType')]}
        expected |= {(n['method'], 'NOTIFICATION', n['payloadType']) for n in contract['notificationBindings']}
        require(len(variants) == 35 and actual_variants == expected, 'Exact 35 envelope variants required')
        pins = read('assets/cts-payload-schema-pins-v004.1.json')['inputs']
        require(len(pins) == 8 and len({p['path'] for p in pins}) == 8, 'Schema pin set missing or duplicated')
        require(all(digest(p['path']) == p['sha256'] for p in pins), 'Schema input pin drift')
        xml = (root / contract['nativeRepresentationArtifact']).read_bytes()
        require(len(xml) <= 65536 and b'<!DOCTYPE' not in xml and b'<!ENTITY' not in xml, 'Bounded OWL-S without declarations required')
        tree = ET.fromstring(xml)
        require(any(n.tag.endswith('}contractId') and n.text == contract['contractId'] for n in tree.iter()), 'OWL-S contract link missing')
        require(any(n.tag.endswith('}parameterType') and n.text == schema['$id'] for n in tree.iter()), 'OWL-S schema input link missing')
        require(any(n.tag.endswith('}bindingState') and n.text == 'PROJECT_CONTRACT_IMPLEMENTED_NO_LIVE_CTS_PEER_AGREEMENT' for n in tree.iter()), 'OWL-S grounding promotes live qualification')
        successor = read('assets/cts-integration-profile-v004.1.json')
        require(successor['profileId'] == contract['profileId'] and successor['binding']['standardizedByOasis'] is False, 'Project binding cannot become a standard binding')
        require(successor['typeCrosswalk']['projectContractResolutions'] == 9 and
                successor['claims']['peerAgreementVerified'] is False and
                successor['claims']['standardsConformanceEstablished'] is False, 'Successor claims exceed local tests')
        require(all(r['verification'] == 'PENDING' for r in successor['conformanceDeclarations']), 'Local tests cannot close CTS declarations')
    except (OSError, ValueError, KeyError, TypeError, ET.ParseError) as error:
        errors.append(str(error))
    errors.extend(check_payload_evidence(root))
    return errors


if __name__ == '__main__':
    errors = check()
    print(json.dumps({'result': 'FAIL' if errors else 'PASS', 'errors': errors,
                      'scope': 'LOCAL_CONTRACT_SCHEMA_LINEAGE_NOT_INTEROPERABILITY_OR_CERTIFICATION'}, indent=2))
    raise SystemExit(bool(errors))
