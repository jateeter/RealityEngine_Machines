import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync,mkdtempSync,cpSync,mkdirSync,copyFileSync,rmSync} from 'node:fs';
import {join} from 'node:path';
import {tmpdir} from 'node:os';
import {createHash} from 'node:crypto';
import {evaluateStorageContinuation} from './evaluate_storage_continuation.mjs';
const base=JSON.parse(readFileSync(new URL('../assets/storage-carbon-continuation.json',import.meta.url),'utf8'));
const fresh=()=>structuredClone(base),f=(n,d='1')=>({numerator:n,denominator:d});
function clone(t){
 const root=mkdtempSync(join(tmpdir(),'ei-carbon-lineage-'));t.after(()=>rmSync(root,{recursive:true,force:true}));
 for(const name of ['assets','examples'])cpSync(new URL('../'+name,import.meta.url),join(root,name),{recursive:true});
 for(const [folder,name] of [['acceptance','cases.json'],['intake/public-models/sunspec','model_203.json']]){mkdirSync(join(root,folder),{recursive:true});copyFileSync(new URL('../'+folder+'/'+name,import.meta.url),join(root,folder,name));}
 return root;
}
function revise(root,input,mutate){
 const path=join(root,input.openingCheckpoint.historyPath),history=JSON.parse(readFileSync(path,'utf8'));mutate(history);writeFileSync(path,JSON.stringify(history));input.openingCheckpoint.historySHA256=createHash('sha256').update(readFileSync(path)).digest('hex');
}
test('independent opening/idle/discharge oracle conserves nonempty carried inventory',()=>{
 const r=evaluateStorageContinuation(fresh());
 assert.deepEqual(r.openingInventory,{storedKWh:f('17','10'),carriedGCO2e:f('500')});
 assert.deepEqual(r.period.deliveredAcKWh,f('153','250'));assert.deepEqual(r.period.deliveredAllocatedGCO2e,f('225'));
 assert.deepEqual(r.period.idleLossKWh,f('17','100'));assert.deepEqual(r.period.idleAllocatedGCO2e,f('50'));
 assert.deepEqual(r.period.dischargeConversionLossKWh,f('153','1000'));assert.deepEqual(r.period.deliveredIntensityGCO2ePerKWh,f('6250','17'));
 assert.deepEqual(r.closingInventory,{storedKWh:f('153','200'),carriedGCO2e:f('225')});
 assert.equal(r.periodEnergyConserved,true);assert.equal(r.periodEmissionsConserved,true);assert.equal(r.steps.length,2);
 assert.equal(r.historyHashIsApproval,false);assert.equal(r.physicalOpeningStateVerified,false);assert.equal(r.domainAdmission,false);assert.equal(r.controlAction,'DENY');
});
test('idle-only full depletion never leaves stranded or delivered emissions',()=>{
 const x=fresh();x.events=x.events.slice(0,1);x.events[0].removedStoredKWh='1.7';const r=evaluateStorageContinuation(x);
 assert.deepEqual(r.period.idleAllocatedGCO2e,f('500'));assert.deepEqual(r.closingInventory.carriedGCO2e,f('0'));assert.equal(r.period.deliveredIntensityGCO2ePerKWh,null);
});
test('period totals exclude historical withdrawals',t=>{
 const root=clone(t),x=fresh();revise(root,x,h=>h.events.push({id:'historical.discharge',type:'DISCHARGE_ALLOCATION',at:'2026-01-01T00:33:00.000Z',removedStoredKWh:'0.85',deliveredAcKWh:'0.68'}));
 Object.assign(x.openingCheckpoint,{storedKWh:'0.85',carriedGCO2e:'250'});x.events[0].removedStoredKWh='0.085';Object.assign(x.events[1],{removedStoredKWh:'0.3825',deliveredAcKWh:'0.306'});
 const r=evaluateStorageContinuation(x,root);assert.deepEqual(r.period.deliveredAllocatedGCO2e,f('225','2'));assert.deepEqual(r.period.idleAllocatedGCO2e,f('25'));
});
for(const [name,mutate] of [
 ['untraced extra opening energy',x=>x.openingCheckpoint.storedKWh='5'],
 ['free opening carbon',x=>x.openingCheckpoint.carriedGCO2e='0'],
 ['history byte mismatch',x=>x.openingCheckpoint.historySHA256='0'.repeat(64)],
 ['arbitrary history path',x=>x.openingCheckpoint.historyPath='/etc/passwd'],
 ['source revision mismatch',x=>x.sourceLedgerSHA256='1'.repeat(64)],
 ['different storage asset',x=>x.storageAssetId='other.storage'],
 ['checkpoint time drift',x=>x.openingCheckpoint.at='2026-01-01T00:35:00.001Z'],
 ['backdated current event',x=>x.events[0].at=x.openingCheckpoint.at],
 ['history/current event identity replay',x=>x.events[0].id='charge.1'],
 ['current overdraw',x=>x.events[1].removedStoredKWh='1.54'],
 ['reused historical import',x=>x.events[0]={id:'reused',type:'CHARGE_ALLOCATION',at:'2026-01-01T00:40:00.000Z',sourceRowId:'interval.1',inputAcKWh:'0.1',storedKWh:'0.1'}],
 ['new auxiliary import without source-period contract',x=>x.events[0].type='AUXILIARY_IMPORT_ALLOCATION'],
 ['owner approval claim',x=>x.engineeringReview='APPROVED'],
 ['control authority claim',x=>x.controlAction='ALLOW'],
 ['full execution claim',x=>x.behavioralCasesRun=1]
])test('rejects '+name,()=>{const x=fresh();mutate(x);assert.throws(()=>evaluateStorageContinuation(x));});
for(const [name,mutate,pattern] of [
 ['rehashed nonempty origin',h=>h.initialInventory.storedKWh='1',/known-empty/],
 ['rehashed unbudgeted historical charge',h=>{h.events[0].inputAcKWh='2';h.events[0].storedKWh='1.8';},/exceeds source/],
 ['recursive continuation as prior history',h=>h.kind='SYNTHETIC_STORAGE_CARBON_CONTINUATION',/known-empty allocation history/]
])test('rejects '+name+' after a valid replacement byte hash',t=>{const root=clone(t),x=fresh();revise(root,x,mutate);assert.throws(()=>evaluateStorageContinuation(x,root),pattern);});
