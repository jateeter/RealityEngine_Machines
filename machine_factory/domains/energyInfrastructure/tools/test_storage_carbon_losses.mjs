import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {evaluateStorageCarbon} from './evaluate_storage_carbon.mjs';
const base=JSON.parse(readFileSync(new URL('../assets/storage-carbon-loss-allocation.json',import.meta.url),'utf8'));
const fresh=()=>structuredClone(base),f=(n,d='1')=>({numerator:n,denominator:d});

test('independent split-import idle/discharge oracle accounts every source gram once',()=>{
 const r=evaluateStorageCarbon(fresh());
 assert.deepEqual(r.chargedInputKWh,f('19','10'));assert.deepEqual(r.chargedEmissionsGCO2e,f('490'));
 assert.deepEqual(r.auxiliaryImportedKWh,f('1','10'));assert.deepEqual(r.auxiliaryAllocatedGCO2e,f('10'));
 assert.deepEqual(r.idleLossKWh,f('161','200'));assert.deepEqual(r.idleAllocatedGCO2e,f('245'));
 assert.deepEqual(r.deliveredAcKWh,f('161','250'));assert.deepEqual(r.deliveredAllocatedGCO2e,f('245'));
 assert.deepEqual(r.deliveredIntensityGCO2ePerKWh,f('8750','23'));
 assert.deepEqual(r.chargeConversionLossKWh,f('29','100'));assert.deepEqual(r.dischargeConversionLossKWh,f('161','1000'));
 assert.deepEqual(r.totalSourceAllocatedKWh,f('2'));assert.deepEqual(r.totalSourceAllocatedGCO2e,f('500'));
 assert.deepEqual(r.remainingStoredKWh,f('0'));assert.deepEqual(r.remainingCarriedGCO2e,f('0'));
 assert.deepEqual(r.steps.map(s=>s.allocationDestination),['INVENTORY','AUXILIARY_USE','INVENTORY','IDLE_LOSS','DELIVERY']);
 assert.equal(r.additionalInventoryEmissions,false);assert.equal(r.controlAction,'DENY');assert.equal(r.behavioralCasesRun,0);
});
test('same-interval charge and auxiliary split is order independent',()=>{
 const x=fresh(),y=fresh();[y.events[0],y.events[1]]=[y.events[1],y.events[0]];
 const a=evaluateStorageCarbon(x),b=evaluateStorageCarbon(y);
 for(const k of ['deliveredAllocatedGCO2e','idleAllocatedGCO2e','auxiliaryAllocatedGCO2e','totalSourceAllocatedGCO2e','remainingStoredKWh'])assert.deepEqual(a[k],b[k]);
});
test('idle full depletion retires all carried carbon into explicit loss bucket',()=>{
 const x=fresh();x.events=x.events.slice(0,4);x.events[3].removedStoredKWh='1.61';const r=evaluateStorageCarbon(x);
 assert.deepEqual(r.idleAllocatedGCO2e,f('490'));assert.deepEqual(r.remainingCarriedGCO2e,f('0'));
 assert.deepEqual(r.deliveredAllocatedGCO2e,f('0'));assert.equal(r.deliveredIntensityGCO2ePerKWh,null);
});
test('auxiliary-only demand never charges the battery pool',()=>{
 const x=fresh();x.events=[x.events[1]];const r=evaluateStorageCarbon(x);
 assert.deepEqual(r.auxiliaryAllocatedGCO2e,f('10'));assert.deepEqual(r.chargedEmissionsGCO2e,f('0'));assert.deepEqual(r.remainingCarriedGCO2e,f('0'));
});
for(const [name,mutate] of [
 ['charge plus auxiliary overdraws shared source',x=>x.events[1].inputAcKWh='0.4'],
 ['auxiliary before charge cannot evade shared source budget',x=>{x.events[1].inputAcKWh='0.4';[x.events[0],x.events[1]]=[x.events[1],x.events[0]];}],
 ['idle overdraw',x=>x.events[3].removedStoredKWh='1.62'],
 ['zero idle loss',x=>x.events[3].removedStoredKWh='0'],
 ['unbudgeted source override',x=>x.events[1].intensity='0'],
 ['auxiliary time mismatch',x=>x.events[1].at='2026-01-01T00:15:00.001Z'],
 ['idle/discharge timestamp tie',x=>x.events[4].at=x.events[3].at],
 ['untraced nonempty opening inventory',x=>x.initialInventory.storedKWh='5'],
 ['legacy policy silently opts into losses',x=>{x.schemaVersion='1.0.0';x.accountingPolicy='DRAFT_WELL_MIXED_POOL_ALL_CONVERSION_LOSS_EMISSIONS_TO_DELIVERY';}],
 ['version and policy mismatch',x=>x.schemaVersion='1.0.0'],
 ['negative auxiliary',x=>x.events[1].inputAcKWh='-0.1'],
 ['pure loss disguised as delivery',x=>x.events[4].deliveredAcKWh='0']
])test('rejects '+name,()=>{const x=fresh();mutate(x);assert.throws(()=>evaluateStorageCarbon(x));});
