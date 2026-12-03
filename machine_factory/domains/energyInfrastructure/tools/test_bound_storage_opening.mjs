import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync,mkdtempSync,cpSync,mkdirSync,copyFileSync,rmSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {join,resolve} from 'node:path';
import {tmpdir} from 'node:os';
import {fileURLToPath} from 'node:url';
import {StorageComponentSimulator} from './simulate_storage_component.mjs';
import {createSyntheticFactorRequest} from './evaluate_carbon_ledger.mjs';
import {StorageExecutionJournal} from './storage_execution_journal.mjs';
import {runBoundStorageOpening} from './run_bound_storage_opening.mjs';
import {evaluateInitializedJournalStorage} from './evaluate_initialized_journal_storage.mjs';
const ROOT=fileURLToPath(new URL('..',import.meta.url));
const sha=x=>createHash('sha256').update(x).digest('hex');
const selector=(root=ROOT)=>({kind:'TEST_ONLY_REPLAY_BOUND_INITIALIZATION',profilePath:'assets/storage-device-opening-profile.json',profileSHA256:sha(readFileSync(join(root,'assets/storage-device-opening-profile.json')))});
const f=(n,d='1')=>({numerator:n,denominator:d});
function fixture(t){const root=mkdtempSync(join(tmpdir(),'ei-device-opening-'));t.after(()=>rmSync(root,{recursive:true,force:true}));for(const name of ['assets','examples'])cpSync(join(ROOT,name),join(root,name),{recursive:true});for(const [dir,file] of [['acceptance','cases.json'],['intake/public-models/sunspec','model_203.json']]){mkdirSync(join(root,dir),{recursive:true});copyFileSync(join(ROOT,dir,file),join(root,dir,file));}return root;}
function profile(root,edit){const path=join(root,'assets/storage-device-opening-profile.json'),p=JSON.parse(readFileSync(path));edit(p);writeFileSync(path,JSON.stringify(p));}
test('one replayed checkpoint supplies device energy, carbon context and exact wire snapshot',()=>{
 const s=new StorageComponentSimulator(undefined,'bound.model',selector()),r=s.observe(),p=JSON.parse(readFileSync(join(ROOT,'assets/storage-device-opening-profile.json')));
 assert.equal(r.storedEnergyKWh,'3.600000');assert.equal(r.openingInitialization.carriedGCO2e,'400');assert.equal(r.blockHex,p.meterEndpoint.blockHex);assert.equal(r.energy.rawImported,1600000);assert.equal(r.power.rawValue,6000);
 assert.equal(r.carriedCarbonGCO2e,null);assert.equal(r.openingInitialization.operationallyAuthorized,false);
});
test('actual charge/discharge/idle receipts reconcile initialized energy and carried mass',()=>{
 const x=runBoundStorageOpening(),r=x.allocation;
 assert.deepEqual(r.openingStoredKWh,f('18','5'));assert.deepEqual(r.openingCarriedGCO2e,f('400'));
 assert.deepEqual(r.lastAppliedStoredKWh,f('317','80'));assert.deepEqual(r.chargedInputAcKWh,f('3','4'));
 assert.deepEqual(r.deliveredAcKWh,f('1','4'));assert.deepEqual(r.chargeConversionLossKWh,f('3','40'));assert.deepEqual(r.dischargeConversionLossKWh,f('1','16'));
 assert.deepEqual(r.newChargeAllocatedGCO2e,f('75'));assert.deepEqual(r.deliveredAllocatedGCO2e,f('625','18'));assert.deepEqual(r.remainingCarriedGCO2e,f('7925','18'));
 assert.deepEqual(r.deliveredIntensityGCO2ePerKWh,f('1250','9'));assert.equal(r.sourceImportAccounting.factorRequestBound,true);assert.equal(r.simulatedDeviceOpeningBound,true);assert.equal(r.additionalInventoryEmissions,false);assert.equal(r.domainAdmission,false);
});
test('initialized journal restore replays the same checkpoint and immutable event receipts',()=>{
 const x=runBoundStorageOpening(),j=StorageExecutionJournal.restore(x.input.carbonLedger.journal);
 assert.equal(j.export().schemaVersion,'1.1.0');assert.equal(j.observe().storedEnergyKWh,'3.962500');
 const before=j.observe(),r=j.step(x.input.carbonLedger.journal.events[0].payload);assert.equal(r.replayed,true);assert.deepEqual(j.observe(),before);
});
test('ordinary reserve/step limits still apply to initialized storage',()=>{
 const s=new StorageComponentSimulator(undefined,'bound.reserve',selector());assert.equal(s.step({id:'ramp',storagePowerKw:'-1'}).applied,true);assert.equal(s.step({id:'idle',storagePowerKw:'0'}).applied,true);
 const before=s.observe(),r=s.step({id:'reserve',storagePowerKw:'3'});assert.equal(r.applied,false);assert.ok(r.screen.reasons.includes('RESERVE_VIOLATION'));assert.deepEqual(s.observe(),before);
});
test('legacy unknown opening cannot be relabeled as initialized with a null selector',()=>{
 const x=new StorageExecutionJournal('header.alias').export();x.schemaVersion='1.1.0';x.initialization=null;assert.throws(()=>StorageExecutionJournal.restore(x),/explicit opening selector/);
});
for(const [name,edit,pattern] of [
 ['fabricated stored energy',p=>p.storedEnergyKWh='5',/differs from replayed/],
 ['free opening carbon',p=>p.carriedGCO2e='0',/differs from replayed/],
 ['counter handoff substitution',p=>p.meterEndpoint.blockHex='00',/meter\/clock/],
 ['source approval claim',p=>p.operationallyAuthorized=true,/assumptions\/authority/],
 ['different opening clock',p=>p.observedAt='2026-11-26T00:00:00.000Z',/meter\/clock/]
])test('rejects '+name+' even with a matching profile byte commitment',t=>{const root=fixture(t);profile(root,edit);assert.throws(()=>new StorageComponentSimulator(root,'bad.bound',selector(root)),pattern);});
test('rehashed nonempty origin cannot establish initialized device state',t=>{
 const root=fixture(t),path=join(root,'assets/storage-device-opening-history.json'),h=JSON.parse(readFileSync(path));h.initialInventory.storedKWh='1';writeFileSync(path,JSON.stringify(h));profile(root,p=>p.historySHA256=sha(readFileSync(path)));assert.throws(()=>new StorageComponentSimulator(root,'bad.origin',selector(root)),/known-empty/);
});
for(const [name,edit] of [
 ['unapproved factor revision',x=>x.carbonLedger.factors[0].factor.revision='changed'],
 ['unapproved factor value',x=>x.carbonLedger.factors[0].factor.intensity='0'],
 ['different request head',x=>x.factorRequest.journalHeadSHA256='0'.repeat(64)],
 ['different opening profile binding',x=>x.carbonLedger.journal.initialization.profileSHA256='0'.repeat(64)],
 ['control claim',x=>x.controlAction='ALLOW']
])test('initialized allocation refuses '+name,()=>{const x=runBoundStorageOpening().input;edit(x);assert.throws(()=>evaluateInitializedJournalStorage(x));});

test('telemetry loss stays unknown while historical allocation remains explicitly dated',()=>{
 const x=runBoundStorageOpening().input,j=StorageExecutionJournal.restore(x.carbonLedger.journal);
 j.injectFault('TELEMETRY_UNKNOWN');x.carbonLedger.journal=j.export();x.factorRequest=createSyntheticFactorRequest(x.carbonLedger);
 const r=evaluateInitializedJournalStorage(x);assert.equal(r.currentObservedStoredKWh,null);assert.equal(r.currentObservationQuality,'UNKNOWN');assert.equal(r.carriedInventoryStatus,'HISTORICAL_ALLOCATION_NOT_LIVE_SENSING');assert.deepEqual(r.remainingCarriedGCO2e,f('7925','18'));assert.equal(r.operationallyAuthorized,false);
});
