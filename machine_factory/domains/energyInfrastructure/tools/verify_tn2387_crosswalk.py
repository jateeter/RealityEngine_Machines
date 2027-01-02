#!/usr/bin/env python3
"""Validate crosswalk coverage and claim boundaries, not CTS implementation conformance."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check(crosswalk, review):
    errors = []
    operations = crosswalk.get('operations', [])
    ids = [o.get('id') for o in operations]
    if len(ids) != 17 or len(set(ids)) != 17:
        errors.append('Operation pair inventory incomplete or duplicated')
    types = {t['id'] for t in crosswalk.get('types', [])}
    if len(types) != 44:
        errors.append('Attribute table inventory incomplete')
    for operation in operations:
        for key in ('requestTypes', 'responseTypes'):
            if not operation.get(key) or not set(operation[key]) <= types:
                errors.append('Unresolved attribute table reference: ' + str(operation.get('id')))
        if operation.get('qualified') is not False or operation.get('executionEvidence'):
            errors.append('Inventory cannot assert operation qualification')
        if operation.get('id') in ('EiCreateRfq', 'EiCancelRfq') and operation.get('selection') != 'DEFERRED_REJECT':
            errors.append('Deferred RFQ scope changed')
        if operation.get('id') == 'EiManageSubscription':
            if operation.get('projectMethod') is not None or operation.get('selection') != 'ABSTRACT_BASE_NOT_EXPOSED':
                errors.append('Abstract Subscription base exposed as concrete operation')
    if review.get('transactionStructure', {}).get('inheritsTender') is not False:
        errors.append('Transaction composes a Tender; it does not inherit Tender fields')
    if review.get('qualified') is not False:
        errors.append('UML observations cannot qualify a peer')
    conflicts = review.get('sourceConflicts', [])
    if len({c['id'] for c in conflicts}) != len(conflicts) or not conflicts:
        errors.append('Source conflict inventory missing or duplicated')
    if any(c.get('silentNormalizationAllowed') is not False for c in conflicts):
        errors.append('Source conflicts cannot be silently normalized')
    if any(c.get('equivalenceClaimed') is not False for c in crosswalk.get('editionCrosswalk', [])):
        errors.append('Cross-edition equivalence is unqualified')
    for document in (crosswalk, review):
        if document.get('targetRelease') != 'V0.0.4':
            errors.append('Release boundary changed')
    return errors


if __name__ == '__main__':
    folder = ROOT / 'acceptance/tn2387-v004'
    errors = check(json.loads((folder / 'cts-operation-type-crosswalk.json').read_text()),
                   json.loads((folder / 'cts-uml-type-review.json').read_text()))
    print(json.dumps({'result': 'FAIL' if errors else 'PASS',
                      'scope': 'CROSSWALK_COVERAGE_AND_CLAIM_INTEGRITY_ONLY', 'errors': errors}, indent=2))
    raise SystemExit(bool(errors))
