#!/usr/bin/env python3
"""Generate the project CTS specialist JSON binding; never asserts OASIS conformance."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_ID = 'urn:realityengine:energy-infrastructure:cts-payload:v004:1'


def bounded_positive(maximum):
    """Regex for positive canonical integers up to an exact decimal bound."""
    digits = str(maximum)
    choices = [r'[1-9][0-9]{0,' + str(len(digits) - 2) + '}']
    for i, char in enumerate(digits):
        low, high = (1 if i == 0 else 0), int(char) - 1
        if high < low:
            continue
        digit = str(low) if low == high else '[' + str(low) + '-' + str(high) + ']'
        rest = len(digits) - i - 1
        choices.append(digits[:i] + digit + (r'[0-9]{' + str(rest) + '}' if rest else ''))
    choices.append(digits)
    return '(?:' + '|'.join(choices) + ')'


def ref(name):
    return {'$ref': '#/$defs/' + name}


def array(name, minimum=1):
    return {'type': 'array', 'items': ref(name), 'minItems': minimum, 'maxItems': 64}


def obj(properties, optional=()):
    return {'type': 'object', 'properties': properties,
            'required': [k for k in properties if k not in optional], 'additionalProperties': False}


def build(root=ROOT):
    contract = json.loads((root / 'assets/cts-specialist-contract-v004.1.json').read_text())
    review = json.loads((root / 'acceptance/tn2387-v004/cts-uml-type-review.json').read_text())
    currencies = json.loads((root / 'assets/iso4217-currency-catalog.json').read_text())
    countries = json.loads((root / 'assets/iso3166-country-catalog.json').read_text())
    d = {}
    d['UidType'] = {'type': 'string', 'minLength': 1, 'maxLength': 128,
                    'pattern': r'^[A-Za-z0-9][A-Za-z0-9_.:-]*$'}
    for name in review['additionalTypeDefinitions']['UidType']['subclasses']:
        d[name] = ref('UidType')
    d['Text'] = {'type': 'string', 'minLength': 1, 'maxLength': 1024}
    d['Int64'] = {'type': 'string', 'maxLength': 20, 'pattern':
                  '^(?:0|' + bounded_positive(2**63 - 1) + '|-' + bounded_positive(2**63) + ')$'}
    d['NonnegativeInt64'] = {'type': 'string', 'maxLength': 19,
                             'pattern': '^(?:0|' + bounded_positive(2**63 - 1) + ')$'}
    d['PositiveInt64'] = {'type': 'string', 'maxLength': 19,
                          'pattern': '^' + bounded_positive(2**63 - 1) + '$'}
    d['InstantType'] = {'type': 'string', 'format': 'date-time', 'maxLength': 24,
                        'pattern': r'^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-5][0-9]\.[0-9]{3}Z$'}
    d['DurationType'] = {'type': 'string', 'maxLength': 18,
                         'pattern': r'^-?PT(?:0|[1-9][0-9]{0,8})(?:\.[0-9]{1,3})?S$'}
    d['IntervalType'] = obj({'start': ref('InstantType'), 'duration': ref('DurationType')})
    d['CurrencyCode'] = {'type': 'string', 'enum': sorted({r['alphabeticCode'] for r in currencies['records']
                          if r['listContext'] == 'CURRENT_LIST' and r['alphabeticCode']})}
    d['CountryCode'] = {'type': 'string', 'enum': sorted({r['alpha2'] for r in countries['records']})}
    d['ResourceDesignatorType'] = {'enum': ['POWER', 'ENERGY']}
    d['SideType'] = {'enum': ['BUY', 'SELL']}
    d['ResponseDetailType'] = {'enum': ['RESP_Duplicate', 'RESP_ForceMajeure', 'RESP_InvalidArtifact',
        'RESP_InvalidInstrument', 'RESP_InvalidMarket', 'RESP_InvalidReference', 'RESP_InvalidSegment',
        'RESP_NotAuthorized', 'RESP_PartyRestricted', 'RESP_RulesViolation', 'RESP_Success',
        'RESP_TradingClosed', 'RESP_Unspecified']}
    for name, values in review['enumLiteralObservations'].items():
        if name != 'ResourceDesignatorType':
            d[name] = {'enum': values}
    d['TickerType'] = {'enum': ['QUOTES', 'TENDERS', 'TRANSACTIONS']}
    d['MarketMechanismType'] = {'enum': ['MMT_AUCTION', 'MMT_QUOTE_DRIVEN', 'MMT_OFF_BOOK']}
    d['ExecutionInstructions'] = {'enum': ['Q', 'KQ']}
    d['NoWarrants'] = {'type': 'array', 'maxItems': 0}
    d['EiResponseType'] = obj({'createdDateTime': ref('InstantType'), 'inResponseTo': ref('RefIdType'),
        'responseCode': {'type': 'string', 'pattern': '^[1-5][0-9]{2}$'},
        'responseDescription': ref('Text'), 'responseDetail': ref('ResponseDetailType')})
    d['ResourceType'] = obj({'resourceAttributes': array('Text', 0), 'resourceDescription': ref('Text'),
        'resourceDesignator': ref('ResourceDesignatorType'), 'resourceUnit': {'enum': ['W', 'Wh']}}, ['resourceAttributes'])

    def extend(parent, extra, optional=()):
        props = deepcopy(d[parent]['properties']); props.update(extra)
        old_optional = set(d[parent]['properties']) - set(d[parent]['required'])
        return obj(props, old_optional | set(optional))

    d['ProductType'] = extend('ResourceType', {'duration': ref('DurationType'),
        'quantityScale': ref('PositiveInt64'), 'warrants': ref('NoWarrants')}, ['warrants'])
    d['InstrumentType'] = extend('ProductType', {'instrumentStart': ref('InstantType')})
    d['CtsStreamIntervalType'] = obj({'streamIntervalPrice': ref('Int64'),
        'streamIntervalQuantity': ref('Int64'), 'streamUid': ref('NonnegativeInt64')},
        ['streamIntervalPrice', 'streamIntervalQuantity'])
    d['CtsStreamIntervalType']['anyOf'] = [
        {'properties': {'streamIntervalPrice': ref('Int64')}, 'required': ['streamIntervalPrice']},
        {'properties': {'streamIntervalQuantity': ref('Int64')}, 'required': ['streamIntervalQuantity']}]
    d['CtsStreamType'] = obj({'streamIntervalDuration': ref('DurationType'),
        'streamStart': ref('InstantType'), 'streamIntervals': array('CtsStreamIntervalType')})
    d['TenderIntervalDetail'] = obj({'interval': ref('IntervalType'), 'price': ref('Int64'),
                                    'quantity': ref('NonnegativeInt64')})
    d['TenderStreamDetail'] = False
    base = {'allOrNone': {'type': 'boolean'}, 'atMostOne': {'type': 'boolean'},
        'executionInstructions': ref('ExecutionInstructions'), 'expirationTime': ref('InstantType'),
        'marketId': ref('MarketIdType'), 'priceScale': ref('PositiveInt64'),
        'quantityScale': ref('PositiveInt64'), 'resourceDesignator': ref('ResourceDesignatorType'),
        'segmentId': ref('NonnegativeInt64'), 'side': ref('SideType'),
        'tenderDetail': ref('TenderIntervalDetail'), 'warrants': ref('NoWarrants')}
    d['TenderBase'] = obj(base, ['warrants'])
    d['TenderSubmissionType'] = extend('TenderBase', {'tenderId': ref('TenderIdType'),
        'referencedQuoteId': ref('MarketOrderIdType')}, ['referencedQuoteId'])
    d['EiTenderType'] = extend('TenderSubmissionType', {'marketOrderId': ref('MarketOrderIdType')})
    d['QuoteSubmissionType'] = extend('TenderBase', {'privateQuote': {'type': 'boolean'},
        'quoteId': ref('TenderIdType'), 'tradeable': {'type': 'boolean'}})
    d['EiQuoteType'] = extend('QuoteSubmissionType', {'marketQuoteId': ref('MarketOrderIdType')})
    d['IndicativeQuoteType'] = deepcopy(d['EiQuoteType'])
    d['IndicativeQuoteType']['properties']['tradeable'] = {'const': False}
    d['EiTransactionType'] = obj({'marketTransactionId': ref('MarketTransactionIdType'), 'tender': ref('EiTenderType')})
    addresses = {'counterPartyId': ref('ActorIdType'), 'partyId': ref('ActorIdType')}
    publication = {'requestPrivate': {'type': 'boolean'}, 'requestPublication': {'type': 'boolean'}}
    create_fields = {**addresses, **publication, 'atMostOne': {'type': 'boolean'},
        'executionInstructions': ref('ExecutionInstructions'), 'marketId': ref('MarketIdType'),
        'multiLeg': {'const': False}, 'requestId': ref('RefIdType'), 'segmentId': ref('NonnegativeInt64')}
    d['EiCreateTenderPayload'] = obj({**create_fields, 'tender': array('TenderSubmissionType')})
    d['EiCreatedTenderPayload'] = obj({'counterPartyId': ref('ActorIdType'), 'inResponseTo': ref('RefIdType'),
        'marketOrderId': array('MarketOrderIdType', 0), 'partyId': array('ActorIdType'),
        'response': array('EiResponseType'), 'tenderId': array('TenderIdType')}, ['marketOrderId'])
    d['EiCancelTenderPayload'] = obj({**addresses, 'marketOrderIds': array('MarketOrderIdType'), 'requestId': ref('RefIdType')})
    d['EiCanceledResponseType'] = obj({'cancelReason': ref('CancelReasonType'),
        'marketOrderId': ref('MarketOrderIdType'), 'remainingQuantity': ref('NonnegativeInt64'), 'success': {'type': 'boolean'}})
    d['EiCanceledTenderPayload'] = obj({**addresses, 'eiCanceledResponse': array('EiCanceledResponseType'),
        'inResponseTo': ref('RefIdType'), 'response': array('EiResponseType')})
    d['EiCreateTransactionPayload'] = obj({**addresses, **publication,
        'marketTransactionId': ref('MarketTransactionIdType'), 'requestId': ref('RefIdType'), 'transaction': ref('EiTransactionType')})
    d['EiCreatedTransactionPayload'] = obj({**addresses, 'marketTransactionId': ref('MarketTransactionIdType'),
        'recipientTransactionId': ref('RefIdType'), 'response': ref('EiResponseType')})
    position = {'boundingInterval': ref('IntervalType'), 'marketId': ref('MarketIdType'),
        'positionParty': ref('ActorIdType'), 'requestor': ref('ActorIdType'), 'resourceDesignator': ref('ResourceDesignatorType')}
    d['EiRequestPositionPayload'] = obj({**position, 'requestId': ref('RefIdType')})
    d['EiReplyPositionPayload'] = obj({**position, 'positions': array('CtsStreamType', 0), 'response': ref('EiResponseType')}, ['positions'])
    delivery = {'boundingInterval': ref('IntervalType'), 'measurementPoint': ref('MeasurementPointIdType'),
        'requestor': ref('ActorIdType'), 'resourceDesignator': ref('ResourceDesignatorType')}
    d['EiRequestDeliveryPayload'] = obj({**delivery, 'requestedDeliveryGranularity': ref('DurationType'), 'requestId': ref('RefIdType')})
    d['EiReplyDeliveryPayload'] = obj({**delivery, 'delivered': ref('CtsStreamType'), 'response': ref('EiResponseType')}, ['delivered'])
    d['EiCreateQuotePayload'] = obj({**create_fields, 'quote': array('QuoteSubmissionType'), 'resourceDesignator': ref('ResourceDesignatorType')})
    d['EiCreateQuotePayload']['properties']['quote']['maxItems'] = 1
    d['EiCreatedQuotePayload'] = obj({'counterPartyId': ref('ActorIdType'), 'inResponseTo': ref('RefIdType'),
        'marketQuoteId': ref('MarketOrderIdType'), 'partyId': array('ActorIdType'),
        'quoteId': array('TenderIdType', 0), 'response': array('EiResponseType')}, ['quoteId', 'marketQuoteId'])
    for name in ('partyId', 'quoteId', 'response'):
        d['EiCreatedQuotePayload']['properties'][name]['maxItems'] = 1
    d['EiCancelQuotePayload'] = obj({**addresses, 'marketQuoteIds': array('MarketOrderIdType'), 'requestId': ref('RefIdType')})
    d['EiCanceledQuotePayload'] = obj({**addresses, 'eiCanceledResponse': array('EiCanceledResponseType', 0),
        'inResponseTo': ref('RefIdType'), 'response': array('EiResponseType')}, ['eiCanceledResponse'])
    d['EiAcceptQuotePayload'] = extend('EiCreateTransactionPayload', {'referencedQuoteId': ref('MarketOrderIdType')})
    d['EiAcceptedQuotePayload'] = extend('EiCreatedTransactionPayload', {'inResponseTo': ref('RefIdType')})
    d['EiRejectQuotePayload'] = obj({'referencedQuoteId': ref('MarketOrderIdType'), 'requestId': ref('RefIdType')})
    d['EiRejectedQuotePayload'] = obj({'inResponseTo': ref('RefIdType'), 'response': ref('EiResponseType')})
    d['EiSubscriptionRequestType'] = obj({'marketId': ref('MarketIdType'), 'segmentId': ref('NonnegativeInt64'),
        'subscriptionActionRequested': ref('SubscriptionActionType'), 'subscriptionRequestId': ref('RefIdType')})
    d['EiSubscriptionResponseType'] = obj({'multicastListenReference': {'const': ''}, 'response': ref('EiResponseType'),
        'subscriptionActionTaken': ref('SubscriptionActionType'), 'subscriptionRequestId': ref('RefIdType')})
    for name in ('TickerSubscription', 'InstrumentData', 'MarketReferenceData', 'SegmentReferenceData', 'SessionData'):
        d['EiManage' + name + 'Payload'] = extend('EiSubscriptionRequestType', {})
        d['EiManaged' + name + 'Payload'] = extend('EiSubscriptionResponseType', {})
    for prefix in ('EiManage', 'EiManaged'):
        d[prefix + 'TickerSubscriptionPayload']['properties']['tickerType'] = ref('TickerType')
        d[prefix + 'TickerSubscriptionPayload']['required'].append('tickerType')
    d['EiManageInstrumentDataPayload'] = extend('EiSubscriptionRequestType', {
        'boundingInterval': ref('IntervalType'), 'instrumentSummaryRequested': ref('InstrumentSummaryEnum'),
        'marketDepth': ref('NonnegativeInt64'), 'updateType': ref('UpdateType')})
    ticker = {'counterParty': ref('ActorIdType'), 'createdTime': ref('InstantType'),
        'party': ref('ActorIdType'), 'side': ref('SideType'), 'subscriptionId': ref('RefIdType'), 'tickerType': ref('TickerType')}
    for name, field, kind, typ in [('Quote', 'quote', 'QUOTES', 'IndicativeQuoteType'),
                                  ('Tender', 'tender', 'TENDERS', 'EiTenderType'),
                                  ('Transaction', 'transaction', 'TRANSACTIONS', 'EiTransactionType')]:
        d[name + 'TickerType'] = obj({**ticker, 'tickerType': {'const': kind}, field: array(typ)}, ['counterParty', 'subscriptionId'])
    for name in ('EiCreateRfqPayload', 'EiCreatedRfqPayload', 'EiCancelRfqPayload', 'EiCanceledRfqPayload', 'RfqTickerType'):
        d[name] = False
    summary = {'instrumentStart': ref('InstantType'), 'instrumentSummary': ref('InstrumentSummaryEnum')}
    d['InstrumentSessionSummaryType'] = obj({**summary, 'instrumentSummary': {'const': 'SESSION'},
        **{n: ref('Int64') for n in ('firstPrice', 'highPrice', 'lastPrice', 'lowPrice')}, 'volume': ref('NonnegativeInt64')})
    d['BookEntryType'] = obj({'counterParty': ref('ActorIdType'), 'party': ref('ActorIdType'),
        'price': ref('Int64'), 'quantity': ref('NonnegativeInt64'), 'side': ref('SideType')})
    d['InstrumentBookSummaryType'] = obj({**summary, 'instrumentSummary': {'const': 'BOOK'}, 'bookEntries': array('BookEntryType', 0)})
    d['InstrumentSummaryType'] = {'oneOf': [ref('InstrumentSessionSummaryType'), ref('InstrumentBookSummaryType')]}
    d['InstrumentSessionReportType'] = obj({'instrumentSummary': array('InstrumentSummaryType', 0),
        'marketId': ref('MarketIdType'), 'priceScale': ref('PositiveInt64'), 'quantityScale': ref('PositiveInt64'),
        'resourceDesignator': ref('ResourceDesignatorType'), 'segmentId': ref('NonnegativeInt64'), 'segmentStatus': ref('SegmentStatusType')})
    segment = {**{n: {'type': 'boolean'} for n in ('auctionAtClose', 'auctionAtOpen', 'marketInstrumentSummaryAvailable',
        'negotiationsPermitted', 'privateNegotiationViaMarket', 'tickerQuotes', 'tickerTenders', 'tickerTransactions')},
        'tickerRfqs': {'const': False}, 'executionInstructionsAccepted': ref('ExecutionInstructions'),
        **{n: ref('NonnegativeInt64') for n in ('marketDepth', 'maxSummaryInstruments', 'maxTenderQuantity', 'minTenderQuantity', 'segmentId')},
        **{n: ref('PositiveInt64') for n in ('priceScale', 'quantityScale', 'roundLot')},
        'marketId': ref('MarketIdType'), 'marketMechanism': ref('MarketMechanismType'), 'modifiedTime': ref('InstantType'),
        'negotiationsType': ref('NegotiationType'), 'product': ref('ProductType'),
        **{n: ref('InstantType') for n in ('scheduledSessionCloseTime', 'scheduledSessionOpenTime', 'scheduledSessionStartTime')},
        'segmentDesc': ref('Text'), 'segmentStatus': ref('SegmentStatusType'),
        'streamTradingOk': {'const': 'ST_PROHIBITED'}, 'subscriptionEndpoint': ref('SecureEndpoint'),
        'tradeableInstrumentRange': ref('IntervalType'), 'tradeEndpoint': ref('SecureEndpoint'), 'warrants': ref('NoWarrants')}
    d['SecureEndpoint'] = {'type': 'string', 'minLength': 9, 'maxLength': 1024, 'pattern': r'^https://[^\s]+$'}
    d['SegmentReferenceDataType'] = obj(segment, ['scheduledSessionCloseTime', 'scheduledSessionOpenTime', 'scheduledSessionStartTime', 'warrants'])
    d['MarketReferenceDataType'] = obj({'currency': ref('CurrencyCode'), 'currencyCodeSource': {'const': 'ISO_4217'},
        'deliveryReconciliation': {'type': 'boolean'}, 'marketId': ref('MarketIdType'), 'marketName': ref('Text'),
        'marketPartyId': ref('ActorIdType'), 'maximumResourceAmount': ref('NonnegativeInt64'),
        'maximumResourceDuration': ref('DurationType'), 'maximumResourceUnit': ref('PositiveInt64'),
        'maximumTrade': ref('NonnegativeInt64'), 'modifiedTime': ref('InstantType'),
        'priceScale': ref('PositiveInt64'), 'resourceDesignator': ref('ResourceDesignatorType'),
        'segments': array('SegmentReferenceDataType'), 'tickSize': ref('PositiveInt64'),
        'timeOffset': ref('DurationType'), 'warrants': ref('NoWarrants')}, ['warrants'])
    d['SessionDataType'] = obj({'currentTradingMode': ref('TradingModeType'), 'marketId': ref('MarketIdType'),
        'modifiedTime': ref('InstantType'), 'segmentId': ref('NonnegativeInt64'),
        **{n: ref('InstantType') for n in ('sessionClose', 'sessionOpen', 'sessionPreClose', 'sessionStart')},
        'sessionStatus': ref('SessionStatusType'), 'tradeableInstrumentRange': ref('IntervalType')})
    variants = []
    for operation in contract['operationBindings']:
        for direction, name in [('REQUEST', operation['requestType']), ('RESPONSE', operation['responseType'])]:
            if name not in d:
                raise ValueError('Missing payload schema: ' + name)
            variants.append((operation['method'], direction, name))
    for notification in contract['notificationBindings']:
        variants.append((notification['method'], 'NOTIFICATION', notification['payloadType']))
    envelope = []
    for method, direction, typ in variants:
        fields = {'contractId': {'const': contract['contractId']}, 'profileId': {'const': contract['profileId']},
            'sourceEdition': {'const': 'CS01'}, 'messageId': ref('RefIdType'),
            'issuedAt': ref('InstantType'), 'expiresAt': ref('InstantType'),
            'operation': {'const': method}, 'direction': {'const': direction}, 'payloadType': {'const': typ},
            'context': obj({'marketId': ref('MarketIdType'), 'countryCode': ref('CountryCode')}, ['countryCode']),
            'payload': ref(typ)}
        if direction == 'RESPONSE': fields['inReplyTo'] = ref('RefIdType')
        envelope.append(obj(fields))
    d['Envelope'] = {'oneOf': envelope}
    def absolute_end(value):
        # ECMAScript $ also matches before a final newline. Canonical IDs and
        # decimal strings must end at the actual end of the JSON string.
        if isinstance(value, dict):
            if isinstance(value.get('pattern'), str) and value['pattern'].endswith('$'):
                value['pattern'] = value['pattern'][:-1] + r'(?![\s\S])'
            for child in value.values(): absolute_end(child)
        elif isinstance(value, list):
            for child in value: absolute_end(child)
    absolute_end(d)
    return {'$schema': 'https://json-schema.org/draft/2020-12/schema', '$id': SCHEMA_ID, 'type': 'object',
            'title': 'Versioned project CTS specialist payload binding; not a standardized OASIS binding',
            '$ref': '#/$defs/Envelope', '$defs': d}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    value = build(args.root)
    target = args.root / 'schemas/cts-v004.1-payloads.schema.json'
    if args.write:
        if target.exists(): parser.error('Refusing to overwrite an existing schema release')
        target.write_text(json.dumps(value, indent=2) + '\n')
    elif json.loads(target.read_text()) != value:
        raise SystemExit('CTS schema differs from its generator and pinned inputs')
    print(json.dumps({'result': 'PASS', 'definitions': len(value['$defs']),
                      'envelopeVariants': len(value['$defs']['Envelope']['oneOf']), 'conformanceClaimed': False}))
