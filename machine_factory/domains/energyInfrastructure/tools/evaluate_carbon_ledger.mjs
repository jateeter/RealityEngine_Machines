#!/usr/bin/env node
/** Exact synthetic retrospective accounting, never a dispatch or compliance approval. */
import {readFileSync} from 'node:fs';
import {resolve,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {isDeepStrictEqual} from 'node:util';
import Ajv2020 from 'ajv/dist/2020.js';
import addFormats from 'ajv-formats';
import {StorageExecutionJournal} from './storage_execution_journal.mjs';
import {evaluateMeterInterval} from './evaluate_meter_interval.mjs';
const ROOT=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const read=p=>JSON.parse(readFileSync(p,'utf8'));
const require=(ok,msg)=>{if(!ok)throw Error(msg);};
const keys=(o,s)=>o&&typeof o==='object'&&!Array.isArray(o)&&isDeepStrictEqual(Object.keys(o).sort(),s.split(' ').sort());
const ajv=new Ajv2020({strict:false});addFormats(ajv);
const date=ajv.compile({type:'string',format:'date-time',pattern:'^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}(\\.\\d{3})?Z$'});
const time=s=>{require(date(s)&&Number.isFinite(Date.parse(s)),'Invalid carbon timestamp');return Date.parse(s);};
function rational(n,d=1n){if(n===0n)return [0n,1n];let a=n,b=d;while(b){const t=a%b;a=b;b=t;}return [n/a,d/a];}
function parse(s,precision=12){require(typeof s==='string'&&s.length<=64&&/^(0|[1-9]\d*)(\.\d+)?$/.test(s),'Expected nonnegative bounded decimal string');const [a,b='']=s.split('.');require(b.length<=precision,'Unsupported decimal precision');return rational(BigInt(a+b),10n**BigInt(b.length));}
const add=(a,b)=>rational(a[0]*b[1]+b[0]*a[1],a[1]*b[1]);
const mul=(a,b)=>rational(a[0]*b[0],a[1]*b[1]);
const encode=a=>({numerator:a[0].toString(),denominator:a[1].toString()});
const BASIS={gasBasis:'CO2e',gwpBasis:'SYNTHETIC_GWP_BASIS',emissionsScope:'DIRECT',energyBoundary:'IMPORTED_ELECTRICITY_AT_PCC',signalType:'ATTRIBUTIONAL_AVERAGE',reportingBasis:'LOCATION_BASED',geography:'SYNTHETIC_ZONE',factorUnit:'gCO2e/kWh',dataRole:'SYNTHETIC_OBSERVATION'};

export function evaluateCarbonLedger(input,root=ROOT) {
 require(keys(input,'schemaVersion kind sourceInterval sourceIntervalSHA256 evaluationAt basis rows accountingUse engineeringReview controlAction behavioralCasesRun'),'Unsupported ledger fields');
 require(input.schemaVersion==='1.0.0'&&input.kind==='SYNTHETIC_IMPORT_CARBON_LEDGER'&&['assets/meter-energy-interval.json','assets/storage-device-opening-meter-interval.json'].includes(input.sourceInterval)&&input.accountingUse==='RETROSPECTIVE_ONLY'&&input.engineeringReview==='PENDING'&&input.controlAction==='DENY'&&input.behavioralCasesRun===0,'Unsupported ledger scope/claims');
 require(isDeepStrictEqual(input.basis,BASIS),'Unsupported or incompatible accounting basis');
 const bytes=readFileSync(resolve(root,input.sourceInterval));require(createHash('sha256').update(bytes).digest('hex')===input.sourceIntervalSHA256,'Ledger source interval hash mismatch');
 const base=JSON.parse(bytes);evaluateMeterInterval(base,root);
 return evaluateRows(input,base,root,false);
}
function evaluateRows(input,base,root,preserveAcquisitionEvaluation) {
 require(isDeepStrictEqual(input.basis,BASIS),'Unsupported or incompatible accounting basis');
 require(Array.isArray(input.rows)&&input.rows.length>0&&input.rows.length<=100,'Invalid ledger row count');
 const evaluation=time(input.evaluationAt),ids=new Set(),reasons=[],receipts=[];let previous=null;
 let imported=[0n,1n],exported=[0n,1n],mass=[0n,1n];
 for(const row of input.rows) {
  require(keys(row,'id meterInterval factor')&&typeof row.id==='string'&&row.id.length>0&&!ids.has(row.id),'Invalid/duplicate ledger row');ids.add(row.id);
  const interval=row.meterInterval,f=row.factor;
  const energy=evaluateMeterInterval(interval,root);
  require(preserveAcquisitionEvaluation?time(interval.evaluationAt)<=evaluation:interval.evaluationAt===input.evaluationAt,'Interval/ledger evaluation times differ');
  require(interval.meterAssetId===base.meterAssetId&&interval.sourceProjection===base.sourceProjection&&interval.sourceProjectionSHA256===base.sourceProjectionSHA256&&isDeepStrictEqual(interval.start.sourceIdentity,base.start.sourceIdentity),'Meter/projection differs from ledger source');
  if(previous)require(isDeepStrictEqual(previous,interval.start),'Intervals overlap, have a gap or lack continuous endpoint evidence');
  previous=interval.end;
  require(keys(f,'providerId revision basis intervalStart intervalEnd issuedAt validUntil quality rights intensity'),'Unsupported factor fields');
  require(f.providerId==='SYNTHETIC_PROVIDER'&&typeof f.revision==='string'&&f.revision.length>0&&f.rights==='SYNTHETIC_FIXTURE_ONLY','Unsupported provider/revision/rights');
  require(isDeepStrictEqual(f.basis,input.basis),'Factor accounting basis mismatch');
  require(time(f.intervalStart)===time(interval.start.observedAt)&&time(f.intervalEnd)===time(interval.end.observedAt),'Factor interval mismatch');
  require(time(f.issuedAt)>=time(f.intervalEnd)&&time(f.issuedAt)<=evaluation&&time(f.validUntil)>=time(f.issuedAt),'Invalid retrospective factor publication window');
  require(['GOOD','BAD','UNKNOWN'].includes(f.quality),'Unsupported factor quality');
  const factor=f.intensity===null?null:parse(f.intensity),rowReasons=[...energy.reasons];
  if(f.quality!=='GOOD')rowReasons.push('FACTOR_QUALITY_'+f.quality);
  if(factor===null)rowReasons.push('FACTOR_VALUE_MISSING');
  if(evaluation>time(f.validUntil))rowReasons.push('FACTOR_EXPIRED');
  receipts.push({id:row.id,providerId:f.providerId,revision:f.revision,eligible:!rowReasons.length,reasons:rowReasons});
  if(rowReasons.length){reasons.push(...rowReasons.map(r=>row.id+':'+r));continue;}
  const e=parse(energy.importedKWh,13);imported=add(imported,e);exported=add(exported,parse(energy.exportedKWh,13));mass=add(mass,mul(e,factor));
 }
 const eligible=!reasons.length,zero=imported[0]===0n;
 return {verificationType:'SYNTHETIC_IMPORTED_ELECTRICITY_ACCOUNTING_ONLY',eligible,reasons,rows:receipts,
  importedKWh:eligible?encode(imported):null,exportedKWhSeparate:eligible?encode(exported):null,
  allocatedEmissionsGCO2e:eligible?encode(mass):null,
  intensityGCO2ePerKWh:eligible&&!zero?encode(rational(mass[0]*imported[1],mass[1]*imported[0])):null,
  intensityStatus:!eligible?'UNKNOWN_INPUT':zero?'UNDEFINED_ZERO_IMPORTED_ENERGY':'EXACT_SYNTHETIC_RATIO',
  exportCreditApplied:false,factorRequestBound:false,controlAction:'DENY',behavioralCasesRun:0};
}
const requestDigest=value=>{
 const canonical=x=>Array.isArray(x)?'['+x.map(canonical).join(',')+']':x!==null&&typeof x==='object'?'{'+Object.keys(x).sort().map(k=>JSON.stringify(k)+':'+canonical(x[k])).join(',')+'}':JSON.stringify(x);
 return createHash('sha256').update(canonical(value)).digest('hex');
};
/** Trusted scenario caller captures this BEFORE fetching provider-controlled data.
 * TEST_ONLY request binding is not a signed authorization or provider-rights approval.
 */
export function createSyntheticFactorRequest(input){
 require(input?.kind==='SYNTHETIC_JOURNAL_IMPORT_CARBON_LEDGER'&&Array.isArray(input.factors)&&input.factors.length>0&&input.factors.length<=100,'Unsupported factor request source');
 return {kind:'TEST_ONLY_PREDECLARED_FACTOR_REQUEST',journalHeadSHA256:input.journal.headSHA256,evaluationAt:input.evaluationAt,basis:structuredClone(input.basis),factors:input.factors.map(f=>({eventSHA256:f.eventSHA256,providerId:f.factor.providerId,revision:f.factor.revision,factorSHA256:requestDigest(f.factor)}))};
}
export function evaluateRequestedJournalCarbonLedger(input,request,root=ROOT){
 require(keys(request,'kind journalHeadSHA256 evaluationAt basis factors')&&request.kind==='TEST_ONLY_PREDECLARED_FACTOR_REQUEST','Predeclared factor request required');
 require(Buffer.byteLength(JSON.stringify(request))<=32768,'Oversized factor request');
 require(request.journalHeadSHA256===input.journal?.headSHA256&&request.evaluationAt===input.evaluationAt,'Factor request journal/evaluation binding mismatch');
 require(isDeepStrictEqual(request.basis,input.basis),'Factor request accounting basis mismatch');
 require(Array.isArray(request.factors)&&request.factors.length>0&&request.factors.length<=100&&Array.isArray(input.factors)&&request.factors.length===input.factors.length,'Factor request coverage mismatch');
 const seen=new Set();
 for(const [i,expected] of request.factors.entries()){
  require(keys(expected,'eventSHA256 providerId revision factorSHA256')&&typeof expected.eventSHA256==='string'&&/^[0-9a-f]{64}$/.test(expected.eventSHA256)&&!seen.has(expected.eventSHA256),'Invalid/duplicate requested event');seen.add(expected.eventSHA256);
  require(expected.providerId==='SYNTHETIC_PROVIDER'&&typeof expected.revision==='string'&&expected.revision.length>0&&expected.revision.length<=128&&typeof expected.factorSHA256==='string'&&/^[0-9a-f]{64}$/.test(expected.factorSHA256),'Invalid requested provider/revision/content');
  const received=input.factors[i];
  require(received?.eventSHA256===expected.eventSHA256,'Factor request event/order mismatch');
  require(isDeepStrictEqual(received.factor?.basis,input.basis),'Factor accounting basis mismatch');
  require(received.factor.providerId===expected.providerId&&received.factor.revision===expected.revision,'Factor requested provider/revision mismatch');
  require(requestDigest(received.factor)===expected.factorSHA256,'Factor requested content mismatch');
 }
 // Refuse mismatches before invoking the accounting aggregation.
 return {...evaluateJournalCarbonLedger(input,root),factorRequestBound:true,factorRequestSHA256:requestDigest(request),factorRequestAuthenticated:false};
}
export function evaluateJournalCarbonLedger(input,root=ROOT) {
 require(keys(input,'schemaVersion kind journal evaluationAt basis factors accountingUse engineeringReview controlAction behavioralCasesRun'),'Unsupported journal carbon fields');
 require(input.schemaVersion==='1.0.0'&&input.kind==='SYNTHETIC_JOURNAL_IMPORT_CARBON_LEDGER'&&input.accountingUse==='RETROSPECTIVE_ONLY'&&input.engineeringReview==='PENDING'&&input.controlAction==='DENY'&&input.behavioralCasesRun===0,'Unsupported journal carbon scope/claims');
 const restored=StorageExecutionJournal.restore(input.journal,root),journal=restored.export();
 // Select actual applied events once; replays, holds and posture changes are not energy intervals.
 const events=journal.events.filter(e=>e.operation==='STEP'&&e.receipt.applied===true&&e.receipt.replayed===false);
 require(events.length>0&&events.length<=100,'Journal has no supported applied intervals');
 require(Array.isArray(input.factors)&&input.factors.length===events.length,'Factor coverage must exactly match applied non-replay events');
 const rows=events.map((e,i)=>{
  const f=input.factors[i];require(keys(f,'eventSHA256 factor')&&f.eventSHA256===e.eventSHA256,'Factor event binding/order mismatch');
  require(e.receipt.meterInterval?.result.eligible===true,'Applied journal event lacks eligible meter interval');
  return {id:e.eventSHA256,meterInterval:e.receipt.meterInterval.input,factor:f.factor};
 });
 const result=evaluateRows({...input,rows},rows[0].meterInterval,root,true);
 return {...result,verificationType:'SOURCE_BOUND_SYNTHETIC_JOURNAL_IMPORT_ACCOUNTING_ONLY',
  journalHeadSHA256:journal.headSHA256,accountedEventSHA256:events.map(e=>e.eventSHA256),
  acquisitionTimeFreshnessPreserved:true,simulationOnly:true,providerQualified:false,
  storageCarbonInventoryKnown:false,facilityConsumptionIntensityQualified:false,operationallyAuthorized:false};
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)) {
 try {
  if(process.argv.length!==3)throw Error('Usage: node tools/evaluate_carbon_ledger.mjs <ledger.json>');
  const d=read(resolve(process.argv[2]));
  console.log(JSON.stringify({result:'PASS',...(d.kind==='SYNTHETIC_JOURNAL_IMPORT_CARBON_LEDGER'?evaluateJournalCarbonLedger(d):evaluateCarbonLedger(d))},null,2));
 }catch(e){console.error(e.message);process.exitCode=1;}
}
