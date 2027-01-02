/** Offline CTS project binding validation. No transport, grant, dispatch or ACK. */
import {createHash} from 'node:crypto';
import {readFileSync, realpathSync, lstatSync, openSync, fstatSync, readSync, closeSync} from 'node:fs';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {parseArgs} from 'node:util';
const require = createRequire(import.meta.url);
const Ajv2020 = require('ajv/dist/2020.js').default;
const addFormats = require('ajv-formats');
const ROOT = fileURLToPath(new URL('../', import.meta.url));
const sha = raw => createHash('sha256').update(raw).digest('hex');
const fail = message => {throw new Error(message);};
const isSuccess = code => Number(code) >= 200 && Number(code) < 300;

/** Small bounded JSON reader, preserving duplicate-key detection before decoding. */
export function parseCtsJson(raw) {
  if (typeof raw !== 'string' || Buffer.byteLength(raw, 'utf8') > 65536) fail('Bounded JSON text required');
  let offset = 0, nodes = 0;
  const whitespace = () => {while (/[ \t\r\n]/.test(raw[offset] ?? '') && offset < raw.length) offset++;};
  const string = () => {
    const start = offset++;
    while (offset < raw.length) {
      const char = raw[offset++];
      if (char === '\\') {offset++; continue;}
      if (char === '"') return JSON.parse(raw.slice(start, offset));
    }
    fail('Unterminated JSON string');
  };
  const value = depth => {
    if (++nodes > 16384 || depth > 32) fail('JSON resource limit');
    whitespace();
    if (raw[offset] === '"') return string();
    if (raw[offset] === '{') {
      offset++; whitespace(); const result = Object.create(null), keys = new Set();
      if (raw[offset] === '}') {offset++; return result;}
      while (true) {
        whitespace(); if (raw[offset] !== '"') fail('JSON object key required');
        const key = string();
        if (keys.has(key) || ['__proto__', 'prototype', 'constructor'].includes(key)) fail('Duplicate or unsafe JSON member');
        keys.add(key); whitespace(); if (raw[offset++] !== ':') fail('JSON colon required');
        result[key] = value(depth + 1); whitespace();
        const end = raw[offset++]; if (end === '}') return result;
        if (end !== ',') fail('JSON comma required');
      }
    }
    if (raw[offset] === '[') {
      offset++; whitespace(); const result = [];
      if (raw[offset] === ']') {offset++; return result;}
      while (true) {
        result.push(value(depth + 1)); whitespace();
        const end = raw[offset++]; if (end === ']') return result;
        if (end !== ',') fail('JSON comma required');
      }
    }
    for (const [literal, decoded] of [['true', true], ['false', false], ['null', null]]) {
      if (raw.startsWith(literal, offset)) {offset += literal.length; return decoded;}
    }
    const number = /^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?/.exec(raw.slice(offset));
    if (number) {
      offset += number[0].length; const decoded = Number(number[0]);
      if (!Number.isFinite(decoded)) fail('Nonfinite JSON number');
      return decoded;
    }
    fail('Invalid JSON value');
  };
  const decoded = value(0); whitespace();
  if (offset !== raw.length) fail('Trailing JSON data');
  return decoded;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    const {values} = parseArgs({options: {input: {type: 'string'}, 'now-ms': {type: 'string'},
      'trusted-request': {type: 'string'}, 'pins-sha256': {type: 'string'}}});
    if (!values.input || !/^[0-9]+$/.test(values['now-ms'] ?? '')) fail('--input and explicit --now-ms required');
    const boundedFile = path => {
      const fd = openSync(path, 'r');
      try {
        const stat = fstatSync(fd);
        if (!stat.isFile() || stat.size > 65536) fail('Bounded JSON file required');
        const buffer = Buffer.alloc(65537), count = readSync(fd, buffer, 0, buffer.length, null);
        if (count > 65536) fail('Bounded JSON file required');
        return new TextDecoder('utf-8', {fatal: true, ignoreBOM: true}).decode(buffer.subarray(0, count));
      } finally {closeSync(fd);}
    };
    const validator = createCtsValidator(ROOT, {expectedPinsSHA256: values['pins-sha256'] ?? null});
    const result = validator.validateMessage(boundedFile(values.input), {
      nowMs: Number(values['now-ms']), trustedRequest: values['trusted-request'] ? boundedFile(values['trusted-request']) : null});
    console.log(JSON.stringify(result.receipt));
  } catch (error) {
    console.error(JSON.stringify({result: 'FAIL', reason: error.message, authorizationGranted: false}));
    process.exitCode = 1;
  }
}

function durationMs(value) {
  const match = /^(-?)PT([0-9]+)(?:\.([0-9]{1,3}))?S$/.exec(value);
  if (!match) fail('Fixed seconds duration required');
  const amount = BigInt(match[2]) * 1000n + BigInt((match[3] ?? '').padEnd(3, '0'));
  if (match[1] && amount === 0n) fail('Negative zero duration');
  return match[1] ? -amount : amount;
}

function checkSemantics(envelope, nowMs) {
  const instant = s => {
    const value = Date.parse(s);
    if (!Number.isSafeInteger(value) || new Date(value).toISOString() !== s) fail('Canonical valid instant required');
    return value;
  };
  if (!Number.isSafeInteger(nowMs)) fail('Explicit trusted validation clock required');
  const issued = instant(envelope.issuedAt), expires = instant(envelope.expiresAt);
  if (!(issued <= nowMs && nowMs < expires) || expires - issued > 120000) fail('Message outside bounded validation lifetime');
  const resources = new Set();
  function walk(node) {
    if (!node || typeof node !== 'object') return;
    if (Array.isArray(node)) {for (const item of node) walk(item); return;}
    if ('marketId' in node && node.marketId !== envelope.context.marketId) fail('Market context differs');
    if ('resourceDesignator' in node) resources.add(node.resourceDesignator);
    if ('resourceUnit' in node && node.resourceUnit !== (node.resourceDesignator === 'POWER' ? 'W' : 'Wh')) fail('Resource/unit mismatch');
    if (node.requestPrivate === true && node.requestPublication === true) fail('Private and publication flags conflict');
    if ('duration' in node && durationMs(node.duration) <= 0n) fail('Positive interval/product duration required');
    for (const key of ['maximumResourceDuration', 'requestedDeliveryGranularity', 'streamIntervalDuration']) {
      if (key in node && durationMs(node[key]) <= 0n) fail('Positive duration required');
    }
    if ('responseCode' in node) {
      const success = isSuccess(node.responseCode);
      if (success !== (node.responseDetail === 'RESP_Success')) fail('Response detail/code mismatch');
    }
    if ('streamIntervals' in node) {
      let previous = -1n;
      for (const interval of node.streamIntervals) {
        const uid = BigInt(interval.streamUid);
        if (uid <= previous) fail('Stream UID duplicate or out of order');
        previous = uid;
      }
    }
    if (node.boundingInterval) {
      const start = BigInt(instant(node.boundingInterval.start));
      const end = start + durationMs(node.boundingInterval.duration);
      const streams = node.positions ?? (node.delivered ? [node.delivered] : []);
      for (const stream of streams) {
        const streamStart = BigInt(instant(stream.streamStart));
        const streamEnd = streamStart + durationMs(stream.streamIntervalDuration) * BigInt(stream.streamIntervals.length);
        if (streamStart < start || streamEnd > end) fail('Stream outside bounding interval');
        if (stream.streamIntervals.some(item => !('streamIntervalQuantity' in item))) fail('Position/Delivery quantity required for each returned interval');
      }
      if (node.response && !isSuccess(node.response.responseCode) && streams.length) fail('Non-success response cannot carry delivery/position evidence');
    }
    for (const name of ['marketOrderIds', 'marketQuoteIds', 'marketOrderId', 'quoteId', 'tenderId']) {
      if (Array.isArray(node[name]) && new Set(node[name]).size !== node[name].length) fail('Duplicate identifier in acknowledgement or request');
    }
    if ('bookEntries' in node) {
      const last = {};
      for (const entry of node.bookEntries) {
        const price = BigInt(entry.price);
        if (entry.side in last && (entry.side === 'BUY' ? price > last[entry.side] : price < last[entry.side])) fail('Book side order differs');
        last[entry.side] = price;
      }
    }
    if ('tradeEndpoint' in node) {
      if (BigInt(node.minTenderQuantity) > BigInt(node.maxTenderQuantity)) fail('Infeasible tender quantity bounds');
      for (const name of ['tradeEndpoint', 'subscriptionEndpoint']) {
        const url = new URL(node[name]);
        if (url.protocol !== 'https:' || !url.hostname || url.username || url.password ||
            /[?#]/.test(node[name]) || /^https:\/\/[^/]*@/.test(node[name])) fail('Explicit credential-free HTTPS endpoint required');
      }
    }
    for (const child of Object.values(node)) walk(child);
  }
  walk(envelope.payload);
  if (resources.size > 1) fail('One resource per Market required');
  const p = envelope.payload;
  if (p.eiCanceledResponse) {
    const details = p.eiCanceledResponse;
    if (details.length && (details.length !== p.response.length ||
        new Set(details.map(item => item.marketOrderId)).size !== details.length)) fail('Cancellation acknowledgement joins differ');
    for (let i = 0; i < details.length; i++) {
      const successful = isSuccess(p.response[i].responseCode);
      if (details[i].success !== successful) fail('Cancellation success/status differs');
    }
  }
  if (p.transaction && p.marketTransactionId !== p.transaction.marketTransactionId) fail('Transaction ID join differs');
  if (envelope.operation === 'energy.cts.quote.accept' && envelope.direction === 'REQUEST' &&
      p.transaction.tender.referencedQuoteId !== p.referencedQuoteId) fail('Accepted Quote reference differs');
  if (['energy.cts.tender.create', 'energy.cts.quote.create'].includes(envelope.operation)) {
    if (envelope.direction === 'REQUEST') {
      const items = p.tender ?? p.quote;
      const ids = items.map(item => item.tenderId ?? item.quoteId);
      if (new Set(ids).size !== ids.length) fail('Duplicate submission identifier');
      for (const item of items) {
        if (instant(item.expirationTime) <= nowMs || item.marketId !== p.marketId || item.segmentId !== p.segmentId ||
            item.executionInstructions !== p.executionInstructions) fail('Offer expiry/context/instruction join differs');
      }
    } else {
      const ids = p.tenderId ?? p.quoteId ?? [];
      const successful = p.response.map(r => isSuccess(r.responseCode));
      if (successful.some(Boolean) && !successful.every(Boolean)) fail('Mixed create acknowledgement unsupported');
      const n = p.response.length;
      if (p.partyId.length !== n || (p.tenderId ? ids.length !== n :
          successful.every(Boolean) ? ids.length !== n : ![0, n].includes(ids.length))) fail('Positional create acknowledgement lengths differ');
      if (p.tenderId && (p.marketOrderId ?? []).length !== (successful.every(Boolean) ? ids.length : 0)) fail('Assigned order ID count differs');
      if (!p.tenderId && successful.every(Boolean) !== ('marketQuoteId' in p)) fail('Assigned Quote ID presence differs');
    }
  }
}

export function createCtsValidator(root = ROOT, {expectedPinsSHA256 = null} = {}) {
  root = realpathSync(root);
  const pinPath = resolve(root, 'assets/cts-payload-schema-pins-v004.1.json');
  if (lstatSync(resolve(root, 'assets')).isSymbolicLink() || lstatSync(pinPath).isSymbolicLink()) fail('Linked CTS schema pin manifest');
  const pinBytes = readFileSync(pinPath);
  if (expectedPinsSHA256 !== null && sha(pinBytes) !== expectedPinsSHA256) fail('Trusted CTS schema pin manifest differs');
  const pins = JSON.parse(pinBytes);
  const requiredPins = ['schemas/cts-v004.1-payloads.schema.json', 'assets/cts-specialist-contract-v004.1.json',
    'acceptance/tn2387-v004/cts-source-resolutions-v004.1.json', 'acceptance/tn2387-v004/cts-uml-type-review.json',
    'assets/iso4217-currency-catalog.json', 'assets/iso3166-country-catalog.json',
    'assets/iso4217-currency-context.json', 'assets/iso3166-country-context.json'];
  if (!Array.isArray(pins.inputs) || pins.inputs.length !== requiredPins.length ||
      new Set(pins.inputs.map(e => e.path)).size !== requiredPins.length ||
      pins.inputs.some(e => !requiredPins.includes(e.path))) fail('Exact CTS schema input pin set required');
  const bytes = new Map();
  for (const entry of pins.inputs) {
    const parts = entry.path.split('/');
    if (parts.some((_, i) => lstatSync(resolve(root, ...parts.slice(0, i + 1))).isSymbolicLink())) fail('Linked CTS schema input');
    const raw = readFileSync(resolve(root, entry.path));
    if (sha(raw) !== entry.sha256) fail('CTS contract/schema input hash differs');
    bytes.set(entry.path, raw);
  }
  const schema = JSON.parse(bytes.get('schemas/cts-v004.1-payloads.schema.json').toString());
  const contract = JSON.parse(bytes.get('assets/cts-specialist-contract-v004.1.json').toString());
  const ajv = new Ajv2020({strict: true, allErrors: false, coerceTypes: false, inlineRefs: false,
                          useDefaults: false, removeAdditional: false, ownProperties: true});
  addFormats(ajv, {mode: 'full'});
  const validate = ajv.compile(schema);
  const contractSHA256 = sha(bytes.get('assets/cts-specialist-contract-v004.1.json'));
  const schemaSHA256 = sha(bytes.get('schemas/cts-v004.1-payloads.schema.json'));
  return Object.freeze({
    contractSHA256, schemaSHA256,
    validateTypeSchemaOnly(typeId, raw) {
      if (!Object.hasOwn(schema.$defs, typeId) || typeId === 'Envelope') fail('Known concrete schema definition required');
      const value = parseCtsJson(raw);
      const check = ajv.getSchema(schema.$id + '#/$defs/' + typeId);
      if (!check || !check(value)) fail('CTS type schema rejected value');
      return {schemaValid: true, semanticValidationComplete: false, authorizationGranted: false};
    },
    validateMessage(raw, {nowMs, trustedRequest = null} = {}) {
      const envelope = parseCtsJson(raw);
      if (!validate(envelope)) fail('CTS payload schema rejected message');
      checkSemantics(envelope, nowMs);
      let correlationVerified = false;
      if (trustedRequest !== null) {
        // Trusted host supplies the exact prior request, not model-provided authority.
        const request = parseCtsJson(trustedRequest);
        if (!validate(request) || request.direction !== 'REQUEST' || envelope.direction !== 'RESPONSE' ||
            envelope.contractId !== request.contractId || envelope.profileId !== request.profileId ||
            envelope.operation !== request.operation || envelope.context.marketId !== request.context.marketId ||
            envelope.context.countryCode !== request.context.countryCode ||
            envelope.inReplyTo !== request.messageId || nowMs >= Date.parse(request.expiresAt) ||
            nowMs < Date.parse(request.issuedAt) || envelope.messageId === request.messageId ||
            Date.parse(envelope.issuedAt) < Date.parse(request.issuedAt)) fail('Response/request correlation differs');
        checkSemantics(request, nowMs);
        const expected = request.payload.requestId ?? request.payload.subscriptionRequestId;
        const before = request.payload, after = envelope.payload;
        for (const key of ['marketId', 'marketTransactionId', 'counterPartyId', 'positionParty',
                           'requestor', 'measurementPoint', 'resourceDesignator', 'segmentId', 'tickerType']) {
          if (key in before && key in after && before[key] !== after[key]) fail('Response scope/identity join differs');
        }
        if ('partyId' in before && 'partyId' in after) {
          const parties = Array.isArray(after.partyId) ? after.partyId : [after.partyId];
          if (parties.some(id => id !== before.partyId)) fail('Response Party join differs');
        }
        if (before.boundingInterval && after.boundingInterval &&
            (before.boundingInterval.start !== after.boundingInterval.start ||
             before.boundingInterval.duration !== after.boundingInterval.duration)) fail('Response interval join differs');
        if (before.requestedDeliveryGranularity && after.delivered &&
            before.requestedDeliveryGranularity !== after.delivered.streamIntervalDuration) fail('Requested Delivery granularity differs');
        for (const [submitted, returned, key] of [['tender', 'tenderId', 'tenderId'], ['quote', 'quoteId', 'quoteId']]) {
          if (before[submitted] && (after.response.length !== before[submitted].length ||
              after.partyId.length !== before[submitted].length)) fail('Create acknowledgement count differs from submitted count');
          if (before[submitted] && after[returned]?.length &&
              (before[submitted].length !== after[returned].length ||
               before[submitted].some((item, i) => item[key] !== after[returned][i]))) fail('Submitted artifact identity join differs');
        }
        if (before.marketOrderIds || before.marketQuoteIds) {
          const ids = before.marketOrderIds ?? before.marketQuoteIds;
          const returned = (after.eiCanceledResponse ?? []).map(item => item.marketOrderId);
          if (returned.length !== ids.length || new Set(returned).size !== returned.length ||
              returned.some(id => !ids.includes(id))) fail('Every requested cancellation requires one explicit outcome');
        }
        if (before.subscriptionActionRequested && after.response && isSuccess(after.response.responseCode) &&
            before.subscriptionActionRequested !== after.subscriptionActionTaken) fail('Subscription action join differs');
        const replies = [];
        const collect = node => {
          if (!node || typeof node !== 'object') return;
          if (Array.isArray(node)) {for (const child of node) collect(child); return;}
          if ('inResponseTo' in node) replies.push(node.inResponseTo);
          if ('subscriptionRequestId' in node) replies.push(node.subscriptionRequestId);
          for (const child of Object.values(node)) collect(child);
        };
        collect(envelope.payload);
        if (!replies.length || replies.some(id => id !== expected)) fail('Payload request ID join differs');
        correlationVerified = true;
      }
      return {envelope, receipt: {kind: 'CTS_PAYLOAD_VALIDATION_RECEIPT_NOT_AUTHORIZATION',
        contractId: contract.contractId, contractSHA256, schemaSHA256, inputSHA256: sha(raw),
        pinManifestSHA256: sha(pinBytes), expectedPinManifestMatched: expectedPinsSHA256 !== null,
        operation: envelope.operation, payloadType: envelope.payloadType, correlationVerified,
        peerIdentityVerified: false, operationExecuted: false, authorizationGranted: false,
        interoperabilityQualified: false, domainAdmission: false}};
    }
  });
}
