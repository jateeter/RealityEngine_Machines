import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {evaluateBoundaryFlows} from './evaluate_boundary_flows.mjs';
const fresh=()=>JSON.parse(readFileSync(new URL('../assets/two-zone-boundary-scenario.json',import.meta.url)));
const n=x=>Number(x.numerator)/Number(x.denominator);
test('import-heavy zone retains distinct production and consumption and flow origin',()=>{
 const x=fresh(),before=structuredClone(x),r=evaluateBoundaryFlows(x),b=r.zones[1];
 assert.equal(n(b.production.intensityGCO2ePerKWh),500);assert.equal(n(b.consumption.intensityGCO2ePerKWh),200);assert.equal(b.flow.sourceZoneId,'SYNTHETIC_A');assert.equal(n(b.flow.carriedEmissionsGCO2e),600);assert.deepEqual(r.totalProductionEmissionsGCO2e,r.totalConsumptionEmissionsGCO2e);assert.deepEqual(x,before);
});
for(const [label,mutate] of [['imbalance',x=>x.transferKw='7'],['unknown',x=>x.quality='UNKNOWN'],['incompatible basis',x=>x.basis='MARGINAL'],['unlicensed',x=>x.rights='UNAPPROVED'],['stale',x=>x.evaluationAt='2026-11-25T01:01:00.000Z'],['duplicate zone',x=>x.sinkZone.id=x.sourceZone.id],['storage',x=>x.storagePresent=true],['losses',x=>x.lossesPresent=true],['negative flow',x=>x.transferKw='-6'],['nan',x=>x.sourceZone.generationKw='NaN'],['unsupported topology',x=>x.otherFlowKw='1']])test(`reject ${label}`,()=>{const x=fresh();mutate(x);assert.throws(()=>evaluateBoundaryFlows(x));});
test('zero local production remains undefined while imports retain consumption intensity',()=>{const x=fresh();x.sinkZone.generationKw='0';x.sinkZone.consumptionKw='6';const b=evaluateBoundaryFlows(x).zones[1];assert.equal(b.production.intensityGCO2ePerKWh,null);assert.equal(n(b.consumption.intensityGCO2ePerKWh),100);});
test('zero local consumption does not become zero intensity',()=>{const x=fresh();x.sourceZone.consumptionKw='0';x.sourceZone.generationKw='6';assert.equal(evaluateBoundaryFlows(x).zones[0].consumption.intensityGCO2ePerKWh,null);});
