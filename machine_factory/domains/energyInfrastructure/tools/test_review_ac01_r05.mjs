import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {equilibrium,frequencyFault,protectionTrip} from './electrical_network.mjs';
const p=JSON.parse(readFileSync(new URL('../assets/ac01-electrical-profile.json',import.meta.url)));
const state={elapsedMs:900000,phaseVoltageV:equilibrium(2000,p),frequencyHz:60,pccPowerW:2000,importedKWh:0,exportedKWh:0};
const fault=frequencyFault(state,p);
test('first-order frequency stimulus crosses declared threshold',()=>{
 assert.ok(fault.frequencyHz>60.5);assert.ok(Math.abs(fault.frequencyHz-(61-Math.exp(-2)))<1e-12);
});
test('series contact isolates before mechanical PCC contact opens',()=>{
 const trip=protectionTrip(fault,p);const at5=trip.readings.find(x=>x.elapsedMs===5);
 assert.equal(trip.readings[0].effectiveIsolation,'CLOSED');assert.equal(at5.pccPosition,'CLOSED');assert.equal(at5.seriesPosition,'OPEN');assert.equal(at5.pccPowerW,0);assert.equal(at5.frequencyHz,null);
 assert.equal(trip.readings.find(x=>x.elapsedMs===100).pccPosition,'OPEN');
});
test('stuck PCC still depends on healthy assumed series contact',()=>{
 const trip=protectionTrip(fault,p,true);
 assert.equal(trip.final.pccPosition,'CLOSED');assert.equal(trip.final.seriesPosition,'OPEN');assert.equal(trip.final.effectiveIsolation,'OPEN');assert.equal(trip.final.pccPowerW,0);
});
test('capacitor discharge loses service and records total-load unserved energy',()=>{
 const trip=protectionTrip(fault,p);
 assert.equal(trip.final.storagePowerW,0);assert.equal(trip.final.criticalServedW,0);assert.equal(trip.final.frequencyHz,null);
 assert.ok(Math.abs(trip.final.unservedEnergyWh-0.22916666666666666)<1e-12);
 assert.equal(trip.serviceContinuityInferred,false);assert.equal(trip.physicalOperationPerformed,false);
});
test('counterfactual unavailable series contact plus stuck PCC does not isolate',()=>{
 // Sensitivity only: delay series opening beyond the observation window.
 const trip=protectionTrip(fault,{...p,seriesProtectionOpenLatencyMs:1001},true);
 assert.equal(trip.final.effectiveIsolation,'CLOSED');assert.notEqual(trip.final.pccPowerW,0);
});
