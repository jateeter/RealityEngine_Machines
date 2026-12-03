/** Optional replay-bound synthetic snapshot; never approval for physical initialization. */
import {readFileSync,lstatSync} from 'node:fs';
import {resolve} from 'node:path';
import {createHash} from 'node:crypto';
import {isDeepStrictEqual} from 'node:util';
import {evaluateStorageCarbon} from './evaluate_storage_carbon.mjs';
import {decodeMeterEnergy} from './evaluate_meter_interval.mjs';
const require=(x,m)=>{if(!x)throw Error(m);};
const hash=x=>createHash('sha256').update(x).digest('hex');
const keys=(x,list)=>x&&typeof x==='object'&&!Array.isArray(x)&&isDeepStrictEqual(Object.keys(x).sort(),list.split(' ').sort());
function bytes(path){const s=lstatSync(path);require(s.isFile()&&!s.isSymbolicLink()&&s.size<=65536,'Bounded regular opening source required');return readFileSync(path);}
function decimal(s){require(typeof s==='string'&&/^(0|[1-9]\d{0,5})(\.\d{1,6})?$/.test(s),'Bounded opening decimal required');const [a,b='']=s.split('.');return [BigInt(a+b),10n**BigInt(b.length)];}
function equal(s,r){const [n,d]=decimal(s);return n*BigInt(r.denominator)===BigInt(r.numerator)*d;}
export function resolveStorageOpening(root,selector){
 const evidence=selector&&Object.hasOwn(selector,'handoffEvidenceSHA256');
 require(!evidence||typeof selector.handoffEvidenceSHA256==='string'&&/^[0-9a-f]{64}$/.test(selector.handoffEvidenceSHA256),'Invalid handoff evidence byte commitment');
 require(keys(selector,'kind profilePath profileSHA256'+(evidence?' handoffEvidenceSHA256':''))&&selector.kind==='TEST_ONLY_REPLAY_BOUND_INITIALIZATION'&&selector.profilePath==='assets/storage-device-opening-profile.json','Explicit allowlisted initialization selector required');
 const raw=bytes(resolve(root,selector.profilePath));require(hash(raw)===selector.profileSHA256,'Opening profile byte commitment differs');const p=JSON.parse(raw);
 require(keys(p,'schemaVersion kind historyPath historySHA256 storedEnergyKWh carriedGCO2e previousStorageKw intervalHours observedAt evaluationAt meterEndpoint sourceHandoff engineeringReview controlAction operationallyAuthorized'),'Unsupported opening profile fields');
 require(p.schemaVersion==='1.0.0'&&p.kind==='TEST_ONLY_REPLAY_BOUND_DEVICE_OPENING'&&p.historyPath==='assets/storage-device-opening-history.json'&&p.sourceHandoff==='DECLARED_SYNTHETIC_SNAPSHOT_NOT_AUTHENTICATED_SENSOR_HANDOFF'&&p.engineeringReview==='PENDING'&&p.controlAction==='DENY'&&p.operationallyAuthorized===false&&p.intervalHours==='0.25'&&p.previousStorageKw==='-4','Unsupported opening fixture assumptions/authority');
 const historyBytes=bytes(resolve(root,p.historyPath));require(hash(historyBytes)===p.historySHA256,'Opening history byte commitment differs');const h=JSON.parse(historyBytes);
 require(h.sourceLedger==='assets/storage-device-opening-source-ledger.json'&&h.schemaVersion==='1.1.0','Dedicated known-empty opening allocation required');
 const replay=evaluateStorageCarbon(h,root);
 require(equal(p.storedEnergyKWh,replay.remainingStoredKWh)&&equal(p.carriedGCO2e,replay.remainingCarriedGCO2e),'Opening state differs from replayed carbon/energy history');
 const ledger=JSON.parse(bytes(resolve(root,h.sourceLedger))),last=ledger.rows.at(-1);
 const device=JSON.parse(bytes(resolve(root,'assets/storage-proposal-screen.json')));
 require(h.storageAssetId===device.storageAssetId&&ledger.sourceInterval==='assets/storage-device-opening-meter-interval.json'&&ledger.rows.every(r=>r.meterInterval.sourceProjection===device.sourceProjection&&r.meterInterval.sourceProjectionSHA256===device.sourceProjectionSHA256&&r.meterInterval.meterAssetId==='fixture.meter'&&r.meterInterval.boundaryId==='FACILITY_PCC'),'Opening asset/projection does not match the selected device boundary');
 require(isDeepStrictEqual(last.meterInterval.end,p.meterEndpoint)&&last.factor.intervalEnd===p.observedAt&&h.evaluationAt===p.evaluationAt&&Date.parse(p.evaluationAt)-Date.parse(p.observedAt)===1000,'Opening meter/clock handoff differs from history');
 require(ledger.rows.length===4&&h.events.length===4&&h.events.at(-1).at===p.observedAt&&h.events.every((e,i)=>e.type==='CHARGE_ALLOCATION'&&e.sourceRowId===ledger.rows[i]?.id&&e.inputAcKWh==='1'&&e.storedKWh==='0.9'),'Fixed four-interval generic opening history required');
 const energy=decodeMeterEnergy(p.meterEndpoint.blockHex,root);require(energy.scaleExponent===-2&&!energy.reasons.length,'Opening counter readback rejected');
 const [n,d]=decimal(p.storedEnergyKWh);require(n*1000000n%d===0n,'Unsupported opening energy precision');const micro=Number(n*1000000n/d);require(Number.isSafeInteger(micro),'Opening energy exceeds implementation range');
 return {energyMicroKWh:micro,previousStorageKw:p.previousStorageKw,time:Date.parse(p.observedAt),imported:energy.rawImported,exported:energy.rawExported,blockHex:p.meterEndpoint.blockHex,
  receipt:{kind:'TEST_ONLY_REPLAY_BOUND_DEVICE_OPENING_RECEIPT',...(evidence?{handoffEvidenceSHA256:selector.handoffEvidenceSHA256}:{}),profileSHA256:hash(raw),historySHA256:hash(historyBytes),sourceLedgerSHA256:h.sourceLedgerSHA256,storageAssetId:h.storageAssetId,storedEnergyKWh:p.storedEnergyKWh,carriedGCO2e:p.carriedGCO2e,observedAt:p.observedAt,evaluationAt:p.evaluationAt,sourceHandoff:p.sourceHandoff,historyReplayed:true,engineeringReview:'PENDING',physicalCertification:false,operationallyAuthorized:false,controlAction:'DENY'}};
}
