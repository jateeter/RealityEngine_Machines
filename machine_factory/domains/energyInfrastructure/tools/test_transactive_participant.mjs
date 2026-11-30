import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {projectParticipant} from './project_transactive_participant.mjs';
const fixture=JSON.parse(readFileSync(new URL('../examples/transactive-participant.json',import.meta.url)));
const now=Date.parse('2026-01-01T00:30:00Z');
const run=(f=structuredClone(fixture),clock=now)=>projectParticipant(f.driver,f.policy,clock);
test('private policy caps capability without authority or mutation',()=>{
 const f=structuredClone(fixture),before=structuredClone(f),r=run(f);
 assert.deepEqual(f,before);assert.deepEqual(r.capability,{unit:'Wh',minImportWh:1000,maxImportWh:5000,maxExportWh:0});
 assert.equal(r.controlAction,'DENY');assert.equal(r.commitmentCreated,false);assert.equal(r.nativeSourceWritten,false);
 assert.deepEqual(Object.keys(r).sort(),['schemaVersion','kind','partyId','marketId','interval','state','capability','reasons','commitmentCreated','controlAction','nativeSourceWritten'].sort());
 for(const secret of ['fixture.ev','fixture.house.meter','fixture.transformer','policy.fixture.ev','driver.fixture.ev']) assert.equal(JSON.stringify(r).includes(JSON.stringify(secret)),false);
});
for(const [name,change,reason] of [
 ['owner veto',f=>f.policy.allowTrade=false,'OWNER_VETO'],
 ['infeasible owner limit',f=>f.policy.maxImportWh=999,'OWNER_LIMIT_CANNOT_MEET_DRIVER_MINIMUM']
])test(name,()=>{const f=structuredClone(fixture);change(f);const r=run(f);assert.equal(r.state,'HOLD');assert.equal(r.capability,null);assert.ok(r.reasons.includes(reason));});
test('interval is start inclusive and end exclusive',()=>{
 assert.equal(run(undefined,Date.parse(fixture.driver.interval.start)).state,'SIMULATION_CAPABILITY');
 for(const clock of [Date.parse(fixture.driver.interval.start)-1,Date.parse(fixture.driver.interval.end)])assert.equal(run(undefined,clock).state,'HOLD');
});
for(const [name,change] of [
 ['wrong resource',f=>f.policy.resourceId='other'],['stale revision',f=>f.policy.driverRevision=1],['wrong driver',f=>f.policy.driverId='other'],
 ['mismatched intervals',f=>f.policy.interval.end='2026-01-01T02:00:00Z'],['empty interval',f=>f.driver.interval.end=f.driver.interval.start],
 ['negative energy',f=>f.driver.maxExportWh=-1],['fractional energy',f=>f.driver.maxImportWh=1.5],['unsafe integer',f=>f.driver.maxImportWh=Number.MAX_SAFE_INTEGER+1],
 ['infeasible driver',f=>f.driver.minImportWh=8000],['bad time',f=>f.driver.interval.start='2026-02-30T00:00:00Z'],
 ['missing timezone',f=>f.driver.interval.start='2026-01-01T00:00:00'],['credential injection',f=>f.policy.credentials='private'],
 ['authority injection',f=>f.driver.controlAction='ALLOW'],['unexpected unit',f=>f.driver.unit='kWh'],['unknown kind',f=>f.driver.kind='CTS_TRANSACTION']
])test('rejects '+name,()=>{const f=structuredClone(fixture);change(f);assert.throws(()=>run(f));});
for(const clock of [NaN,Infinity,null,undefined,'2026-01-01'])test('requires explicit finite clock '+clock,()=>assert.throws(()=>projectParticipant(fixture.driver,fixture.policy,clock)));
