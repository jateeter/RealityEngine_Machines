#!/usr/bin/env node
/** Draft retrospective withdrawal continuation; hashes do not grant source approval. */
import {readFileSync,lstatSync} from 'node:fs';
import {resolve,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {isDeepStrictEqual} from 'node:util';
import {evaluateStorageCarbon} from './evaluate_storage_carbon.mjs';
const ROOT=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const require=(ok,message)=>{if(!ok)throw Error(message);};
const keys=(x,list)=>x&&typeof x==='object'&&!Array.isArray(x)&&isDeepStrictEqual(Object.keys(x).sort(),list.split(' ').sort());
const hash=x=>createHash('sha256').update(x).digest('hex');
const canonical=x=>Array.isArray(x)?'['+x.map(canonical).join(',')+']':x&&typeof x==='object'?'{'+Object.keys(x).sort().map(k=>JSON.stringify(k)+':'+canonical(x[k])).join(',')+'}':JSON.stringify(x);
const rat=(n,d=1n)=>{require(n>=0n&&d>0n,'Invalid continuation rational');let a=n,b=d;while(b){const r=a%b;a=b;b=r;}return {numerator:(n/(a||1n)).toString(),denominator:(d/(a||1n)).toString()};};
const decode=x=>[BigInt(x.numerator),BigInt(x.denominator)];
const plus=(a,b)=>{const [an,ad]=decode(a),[bn,bd]=decode(b);return rat(an*bd+bn*ad,ad*bd);};
const sum=values=>values.reduce(plus,rat(0n));
const delta=(a,b)=>{const [an,ad]=decode(a),[bn,bd]=decode(b);return rat(an*bd-bn*ad,ad*bd);};
function decimal(value){require(typeof value==='string'&&value.length<=64&&/^(0|[1-9]\d*)(\.\d{1,13})?$/.test(value),'Invalid opening decimal');const [a,b='']=value.split('.');return rat(BigInt(a+b),10n**BigInt(b.length));}
function readBounded(path){const stat=lstatSync(path);require(stat.isFile()&&!stat.isSymbolicLink()&&stat.size<=65536,'Regular bounded allocation file required');return readFileSync(path);}

export function evaluateStorageContinuation(input,root=ROOT){
 require(keys(input,'schemaVersion kind sourceLedger sourceLedgerSHA256 storageAssetId evaluationAt accountingUse accountingPolicy openingCheckpoint events engineeringReview controlAction behavioralCasesRun'),'Unsupported continuation fields');
 require(input.schemaVersion==='1.0.0'&&input.kind==='SYNTHETIC_STORAGE_CARBON_CONTINUATION'&&input.sourceLedger==='assets/import-carbon-ledger.json'&&input.accountingUse==='RETROSPECTIVE_ONLY'&&input.accountingPolicy==='DRAFT_WELL_MIXED_POOL_EXPLICIT_IDLE_AUXILIARY_LOSSES'&&input.engineeringReview==='PENDING'&&input.controlAction==='DENY'&&input.behavioralCasesRun===0,'Unsupported continuation scope/authority');
 const opening=input.openingCheckpoint;
 require(keys(opening,'at historyPath historySHA256 storedKWh carriedGCO2e')&&opening.historyPath==='assets/storage-carbon-opening-history.json','Explicit allowlisted opening history required');
 const bytes=readBounded(resolve(root,opening.historyPath));require(hash(bytes)===opening.historySHA256,'Opening history byte commitment differs');
 const history=JSON.parse(bytes);
 require(history.schemaVersion==='1.1.0'&&history.kind==='SYNTHETIC_STORAGE_CARBON_ALLOCATION','Only a known-empty allocation history may establish opening inventory');
 for(const name of ['sourceLedger','sourceLedgerSHA256','storageAssetId','accountingUse','accountingPolicy','engineeringReview','controlAction','behavioralCasesRun'])require(history[name]===input[name],'Opening/current source, asset, policy or authority differs');
 require(history.evaluationAt===opening.at,'Opening checkpoint must equal history evaluation');
 const replay=evaluateStorageCarbon(history,root);
 require(isDeepStrictEqual(decimal(opening.storedKWh),replay.remainingStoredKWh)&&isDeepStrictEqual(decimal(opening.carriedGCO2e),replay.remainingCarriedGCO2e),'Declared opening inventory does not match replayed lineage');
 require(Array.isArray(input.events)&&input.events.length>0&&history.events.length+input.events.length<=100,'Bounded nonempty continuation events required');
 require(input.events.every(e=>e&&['DISCHARGE_ALLOCATION','IDLE_LOSS_ALLOCATION'].includes(e.type)),'This continuation supports stored-energy withdrawal/idle loss only; new imports require a separate source-period contract');
 require(Number.isFinite(Date.parse(opening.at))&&Number.isFinite(Date.parse(input.events[0].at))&&Date.parse(input.events[0].at)>Date.parse(opening.at),'Continuation must begin strictly after checkpoint');
 const full=evaluateStorageCarbon({...history,evaluationAt:input.evaluationAt,events:[...history.events,...input.events]},root);
 const period={};
 for(const name of ['deliveredAcKWh','deliveredAllocatedGCO2e','dischargeConversionLossKWh','idleLossKWh','idleAllocatedGCO2e'])period[name]=delta(full[name],replay[name]);
 const periodEnergyConserved=isDeepStrictEqual(sum([period.deliveredAcKWh,period.dischargeConversionLossKWh,period.idleLossKWh,full.remainingStoredKWh]),replay.remainingStoredKWh);
 const periodEmissionsConserved=isDeepStrictEqual(sum([period.deliveredAllocatedGCO2e,period.idleAllocatedGCO2e,full.remainingCarriedGCO2e]),replay.remainingCarriedGCO2e);
 require(periodEnergyConserved&&periodEmissionsConserved,'Opening/closing period conservation failed');
 const [massN,massD]=decode(period.deliveredAllocatedGCO2e),[energyN,energyD]=decode(period.deliveredAcKWh);
 period.deliveredIntensityGCO2ePerKWh=energyN?rat(massN*energyD,massD*energyN):null;
 return {verificationType:'DRAFT_REPLAY_BOUND_STORAGE_CONTINUATION_ONLY',sourceLedgerSHA256:input.sourceLedgerSHA256,
  storageAssetId:input.storageAssetId,accountingPolicy:input.accountingPolicy,openingAt:opening.at,evaluationAt:input.evaluationAt,
  openingHistorySHA256:hash(bytes),openingReplaySHA256:hash(canonical(replay)),
  openingInventory:{storedKWh:replay.remainingStoredKWh,carriedGCO2e:replay.remainingCarriedGCO2e},
  period,steps:full.steps.slice(history.events.length),
  closingInventory:{storedKWh:full.remainingStoredKWh,carriedGCO2e:full.remainingCarriedGCO2e},
  periodEnergyConserved,periodEmissionsConserved,energyAllocationConserved:full.energyAllocationConserved,emissionsAllocationConserved:full.emissionsAllocationConserved,
  initialHistoryKnownEmpty:true,historyReplayExecuted:true,historyHashIsApproval:false,physicalOpeningStateVerified:false,
  realProviderOrDeviceJoin:false,additionalInventoryEmissions:false,engineeringReview:'PENDING',controlAction:'DENY',behavioralCasesRun:0,domainAdmission:false};
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 try{require(process.argv.length===3,'Usage: node tools/evaluate_storage_continuation.mjs <continuation.json>');console.log(JSON.stringify({result:'PASS',...evaluateStorageContinuation(JSON.parse(readBounded(resolve(process.argv[2]))))},null,2));}
 catch(error){console.error(error.message);process.exitCode=1;}
}
