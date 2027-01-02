#!/usr/bin/env python3
"""Build a CTS technical-name crosswalk from hash-pinned public HTML companions.

Source documents stay outside the package. No prose, images, credentials or
runtime execution are copied into the crosswalk. PDF/UML review remains a gate.
"""
import argparse
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    'cs01': 'ecabdc4e3af7ad40e5ccbcfe6f031be9b04cc95c7a5f45d16e33388b3410a6df',
    'csd06': '1ddf8f972390885ff46e91ccefc026d799ed752f0ccc87113cb5631e0df32fa6',
    'csd03': '4decb20e4c499435581056f322647c36ba79ea63b60d5725048ac70f7436f593',
}
# Each pair of table numbers describes request/response attributes. An empty
# response list means inherited subscription fields, not an empty response.
OPERATIONS = [
    ('EiCreateTender', 'tender.create', [11], [12], 'SELECTED'),
    ('EiCancelTender', 'tender.cancel', [13], [14], 'SELECTED'),
    ('EiCreateTransaction', 'transaction.create', [18], [19], 'SELECTED'),
    ('EiRequestPosition', 'position.request', [21], [22], 'SELECTED'),
    ('EiRequestDelivery', 'delivery.request', [24], [25], 'SELECTED'),
    ('EiCreateRfq', 'rfq.create', [30], [31], 'DEFERRED_REJECT'),
    ('EiCancelRfq', 'rfq.cancel', [32], [33], 'DEFERRED_REJECT'),
    ('EiCreateQuote', 'quote.create', [34], [35], 'SELECTED'),
    ('EiAcceptQuote', 'quote.accept', [38, 18], [39, 19], 'SELECTED'),
    ('EiCancelQuote', 'quote.cancel', [36], [37], 'SELECTED'),
    ('EiRejectQuote', 'quote.reject', [40], [40], 'SELECTED'),
    ('EiManageSubscription', None, [42], [43], 'ABSTRACT_BASE_NOT_EXPOSED'),
    ('EiManageTickerSubscriptionPayload', 'ticker.manage', [47, 42], [47, 43], 'SELECTED'),
    ('EiManageInstrumentData', 'instrument-data.manage', [49, 42], [43], 'SELECTED'),
    ('EiManageMarketReferenceData', 'market-data.manage', [42], [43], 'SELECTED'),
    ('EiManageSegmentReferenceDataPayload', 'segment-data.manage', [42], [43], 'SELECTED'),
    ('EiManageSessionDataPayload', 'session-data.manage', [42], [43], 'SELECTED'),
]
TYPE_TABLES = {
    1: 'EiResponseType', 3: 'ResourceType', 4: 'ProductType',
    5: 'InstrumentType', 6: 'CtsStreamType', 8: 'EiTenderType',
    9: 'TenderBase', 11: 'EiCreateTenderPayload', 12: 'EiCreatedTenderPayload',
    13: 'EiCancelTenderPayload', 14: 'EiCanceledTenderPayload',
    15: 'EiCanceledResponseType', 17: 'EiTransactionType',
    18: 'EiCreateTransactionPayload', 19: 'EiCreatedTransactionPayload',
    21: 'EiRequestPositionPayload', 22: 'EiReplyPositionPayload',
    24: 'EiRequestDeliveryPayload', 25: 'EiReplyDeliveryPayload',
    28: 'EiRfqType', 29: 'EiQuoteType', 30: 'EiCreateRfqPayload',
    31: 'EiCreatedRfqPayload', 32: 'EiCancelRfqPayload',
    33: 'EiCanceledRfqPayload', 34: 'EiCreateQuotePayload',
    35: 'EiCreatedQuotePayload', 36: 'EiCancelQuotePayload',
    37: 'EiCanceledQuotePayload', 38: 'EiAcceptQuotePayload',
    39: 'EiAcceptedQuotePayload', 40: 'EiRejectAndRejectedQuoteAttributes',
    42: 'EiSubscriptionRequestType', 43: 'EiSubscriptionResponseType',
    46: 'TickerPayloadBaseAndVariants', 47: 'TickerSubscriptionAttributes',
    49: 'InstrumentDataSubscriptionAttributes', 50: 'InstrumentSessionReportType',
    51: 'InstrumentSessionSummaryType', 52: 'InstrumentBookSummaryType',
    53: 'BookEntryType', 56: 'MarketReferenceDataType',
    58: 'SegmentReferenceDataType', 60: 'SessionDataType',
}
INHERITS = {
    'ProductType': ['ResourceType'], 'InstrumentType': ['ProductType'],
    'EiTenderType': ['TenderBase'],
    'EiRfqType': ['TenderBase'], 'EiQuoteType': ['TenderBase'],
    'EiAcceptQuotePayload': ['EiCreateTransactionPayload'],
    'EiAcceptedQuotePayload': ['EiCreatedTransactionPayload'],
    'InstrumentBookSummaryType': ['InstrumentSummaryType'],
    'InstrumentSessionSummaryType': ['InstrumentSummaryType'],
}


def clean(text):
    return re.sub('[\u200e\u200f]', '', ' '.join(text.split()))


def compact(text):
    # This is only a lookup key. The source spelling is retained separately.
    return re.sub(r'[\s.]', '', text)


class Tables(HTMLParser):
    def __init__(self):
        super().__init__()
        self.heading = self.caption = ''
        self.tag = self.cell = self.rows = None
        self.bits = []
        self.tables = []

    def handle_starttag(self, tag, attrs):
        if tag in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'p'):
            self.tag, self.bits = tag, []
        if tag == 'table':
            self.rows = []
        if tag == 'tr':
            self.row = []
        if tag in ('td', 'th') and self.rows is not None:
            self.cell = []

    def handle_data(self, data):
        if self.tag:
            self.bits.append(data)
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag == self.tag:
            value = clean(''.join(self.bits))
            if tag.startswith('h'):
                self.heading = value
            if value.startswith(('Table ', 'Figure ')):
                self.caption = value
            self.tag = None
        if tag in ('td', 'th') and self.cell is not None:
            self.row.append(clean(''.join(self.cell)))
            self.cell = None
        if tag == 'tr' and self.rows is not None and self.row:
            self.rows.append(self.row)
        if tag == 'table' and self.rows is not None:
            self.tables.append({'section': self.heading.split()[0],
                                'caption': self.caption, 'rows': self.rows})
            self.rows = None


def load_source(folder, edition):
    raw = (folder / ('cts-' + edition + '.html')).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCES[edition]:
        raise ValueError('Source hash mismatch: ' + edition)
    parser = Tables()
    parser.feed(raw.decode('cp1252'))
    return parser.tables


def pairs(tables):
    result = []
    for table in tables:
        head = table['rows'][0]
        req = next((i for i, v in enumerate(head)
                    if v in ('CTS Initial Message', 'Request Payload')), None)
        res = next((i for i, v in enumerate(head)
                    if v in ('CTS Response Message', 'Response Payload')), None)
        if req is None or res is None:
            continue
        for row in table['rows'][1:]:
            if len(row) > max(req, res):
                result.append({'request': row[req], 'response': row[res],
                               'section': table['section'], 'table': table['caption']})
    return result


def representation(source_type):
    key = re.sub(r'\s+', '', source_type).lower()
    if key in ('integer', 'long'):
        return 'DECIMAL_INTEGER_STRING_EXACT_NO_FLOAT'
    if key == 'boolean':
        return 'JSON_BOOLEAN'
    if key == 'string':
        return 'BOUNDED_STRING'
    if 'instant' in key:
        return 'ISO8601_INSTANT_EXPLICIT_OFFSET_CANONICAL_UTC'
    if key in ('duration', 'durationtype'):
        return 'ISO8601_FIXED_SECONDS_DURATION_NO_CALENDAR_MONTHS'
    if key == 'intervaltype':
        return 'PROJECT_START_DURATION_OBJECT_EXACT_INTERVAL'
    if 'id' in key and ('type' in key or key.endswith('id')):
        return 'OPAQUE_TYPED_ID_STRING_NO_IDENTITY_AUTHORITY'
    return 'TYPED_OBJECT_OR_ENUM_SEE_SOURCE_AND_TYPE_RULES'


def build(folder):
    editions = {name: load_source(folder, name) for name in SOURCES}
    tables = editions['cs01']
    current = pairs(tables)
    by_request = {compact(p['request']): p for p in current}
    expected = {row[0] for row in OPERATIONS}
    if set(by_request) != expected:
        raise ValueError('Operation table coverage changed; manual review required')
    types = []
    for index, name in TYPE_TABLES.items():
        table = tables[index]
        fields = []
        for row in table['rows'][1:]:
            if len(row) < 2 or row[0].startswith(('Other attributes', 'The following',
                                                   'Attributes for', 'All other',
                                                   'The remaining')):
                continue
            fields.append({'sourceName': row[0], 'sourceType': row[1],
                           'projectRepresentation': representation(row[1]),
                           'optionalLabelInTable': '(Optional)' in row[0],
                           'multiplicityAuthority': 'SOURCE_UML_AND_PROFILE_REQUIRED_NOT_INFERRED_FROM_TABLE_ORDER'})
        types.append({'id': name, 'section': table['section'], 'table': table['caption'],
                      'inherits': INHERITS.get(name, []), 'fields': fields,
                      'implementedAsCtsPayload': False})
    operations = []
    for req, method, req_tables, res_tables, selection in OPERATIONS:
        source = by_request[req]
        operations.append({
            'id': req, 'sourceRequest': source['request'], 'sourceResponse': source['response'],
            'sourceSection': source['section'], 'sourceTable': source['table'],
            'selection': selection, 'projectMethod': 'energy.cts.' + method if method else None,
            'bindingStatus': 'PROPOSED_SPECIALIST_CONTRACT_NOT_IMPLEMENTED',
            'requestTypes': [TYPE_TABLES[i] for i in req_tables],
            'responseTypes': [TYPE_TABLES[i] for i in res_tables],
            'sharedTypes': ['EiResponseType', 'UidType', 'InstantType'],
            'testObligations': ['valid typed request and correlated response',
                                'missing/duplicate/unknown/oversized fields and wrong cardinality',
                                'wrong identity/scope/edition or stale request refused',
                                'duplicate/reordered/restarted exchange does not repeat side effects'],
            'executionEvidence': [], 'qualified': False,
        })
    changes = []
    for edition in ('csd03', 'csd06'):
        older = {compact(p['request']): p for p in pairs(editions[edition])}
        differences = []
        old_tables = {t['caption'].split(':')[0]: t for t in editions[edition]}
        # Compare factual field/type rows within aligned captions, not prose or
        # all-document hashes (equal operation names do not prove equivalence).
        for index in TYPE_TABLES:
            table = tables[index]
            head = table['rows'][0]
            if not head or head[0] != 'Attribute':
                continue
            prefix = table['caption'].split(':')[0]
            prior = old_tables.get(prefix)
            if prior and [r[:2] for r in prior['rows']] != [r[:2] for r in table['rows']]:
                differences.append({'table': table['caption'], 'status': 'FIELD_TYPE_ROWS_DIFFER',
                                    'alignment': 'TABLE_LOCATOR_COMPARISON_NOT_TYPE_EQUIVALENCE',
                                    'reviewRequired': True})
        changes.append({'from': edition, 'to': 'cs01',
                        'newRequestLookupKeys': sorted(expected - set(older)),
                        'removedRequestLookupKeys': sorted(set(older) - expected),
                        'responseSpellingChanges': [
                            {'requestKey': key, 'old': older[key]['response'],
                             'new': by_request[key]['response']}
                            for key in sorted(expected & set(older))
                            if older[key]['response'] != by_request[key]['response']],
                        'fieldTypeReview': differences,
                        'equivalenceClaimed': False,
                        'referenceCodeQualification': 'OPEN_EXACT_IMPLEMENTATION_AND_VERSION_BINDING'})
    return {
        'schemaVersion': 1, 'targetRelease': 'V0.0.4',
        'status': 'OPERATION_TYPE_INVENTORY_COMPLETE_UML_AND_PEER_QUALIFICATION_OPEN',
        'sources': [{'edition': e, 'htmlSHA256': h,
                     'url': f'https://docs.oasis-open.org/energyinterop/ei-cts/v1.0/{e}/ei-cts-v1.0-{e}.html'}
                    for e, h in SOURCES.items()],
        'historicalOwnerCs01PdfSHA256': 'd7fb82507c3dd55a2168bc2d12d779be5a0578a6e6fe41c7b97bb65911ccfe00',
        'operations': operations, 'types': types,
        'registration': {'sourceSection': '4', 'selection': 'INTEGRATED_EI_OR_PEER_DEFINED',
                         'namedInteractions': ['EiCreateParty', 'EiRegisterParty', 'Cancel Party Registration'],
                         'responseTypes': 'NOT_SPECIFIED_BY_CTS_USE_SELECTED_EI_PEER_CONTRACT',
                         'authorityRule': 'Party ID assignment does not authenticate or authorize a Party'},
        'notifications': [
            {'id': name, 'section': section, 'selection': selection,
             'delivery': 'PROJECT_DEFINED_MCP_A2A_EVENT_NOT_STANDARDIZED_CTS_WIRE',
             'qualified': False}
            for name, section, selection in [
                ('QuoteTickerType', '11.4', 'SELECTED_INDICATIVE_ONLY'),
                ('TenderTickerType', '11.4', 'SELECTED_AUDIENCE_SCOPED'),
                ('TransactionTickerType', '11.4', 'SELECTED_AUDIENCE_SCOPED'),
                ('RfqTickerType', '11.4', 'DEFERRED_REJECT'),
                ('InstrumentSessionReportType', '12.4', 'SELECTED'),
                ('MarketReferenceDataType', '13.4', 'SELECTED'),
                ('SegmentReferenceDataType', '13.5', 'SELECTED'),
                ('SessionDataType', '13.6', 'SELECTED')]],
        'editionCrosswalk': changes,
        'qualificationLimits': [
            'All table-listed CS01 operation pairs covered, including deferred and abstract entries.',
            'Lookup keys remove spaces/dots only; source spelling retained and no wire alias silently accepted.',
            'Attribute-table factual names/types mapped; UML image-only classes, multiplicities and enum literals need separate review.',
            'Project representations are binding proposals, not completed schemas or OASIS-standard bindings.',
            'Existing participant projection is a local capability contract, not a CTS operation implementation.',
            'Crosswalk completion is not implementation conformance, independent review, domain admission or NIST certification.',
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    value = build(args.sources)
    if args.out.exists():
        raise SystemExit('Refusing to replace an existing crosswalk')
    args.out.write_text(json.dumps(value, indent=2) + '\n')
    print(json.dumps({'operations': len(value['operations']), 'typeTables': len(value['types']),
                      'qualifiedOperations': 0}))


if __name__ == '__main__':
    main()
