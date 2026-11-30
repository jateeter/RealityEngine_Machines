import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,mkdtempSync,cpSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {resolve,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import Ajv2020 from 'ajv/dist/2020.js';
import addFormats from 'ajv-formats';
import {projectBedesPower,projectBedesSunSpecReplay} from './project_bedes_power.mjs';
const ROOT=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const read=path=>JSON.parse(readFileSync(resolve(ROOT,path),'utf8'));
const fixture=()=>read('assets/power-snapshots/ref01_connected.json');
const replay=()=>read('assets/sunspec-power-replay.json');
for(const name of ['generic','ref01_connected','ref02_island_restore','ref03_flex_ev'])test(`typed BEDES power across ${name} accounting views`,()=>{
 const x=read(`assets/power-snapshots/${name}.json`),before=structuredClone(x),r=projectBedesPower(x);
 assert.deepEqual(x,before);assert.equal(r.allDataEligible,true);assert.deepEqual(r.errors,[]);
 assert.equal(r.observations.find(o=>o.boundaryId==='FACILITY_PCC').quantity.value,'1250');
 assert.equal(r.observations.find(o=>o.boundaryId==='PV_AC').quantity.value,'-2500');
 for(const o of r.observations){assert.equal(o.quantity.metric,'Power');assert.equal(o.quantity.unit,'W');assert.equal(o.quantity.unitOption,'cb6ed949-6415-454d-ae9a-4a2d5defb23b');assert.equal(o.opcuaDIFacet.runtimeNodeInstantiation,false);assert.equal(o.sourceEvidence.kind,'PROJECT_SNAPSHOT');}
 assert.equal(r.nativeSourceWritten,false);assert.equal(r.sourceAuthenticated,false);assert.equal(r.resourceViewsAddedToFacilityNet,false);assert.equal(r.controlAction,'DENY');assert.equal(r.behavioralCasesRun,0);
});
test('exact scaled watts and independent source-quality exclusions',()=>{
 const x=fixture();x.samples[0].rawValue=12345;x.samples[0].scaleExponent=-4;
 assert.equal(projectBedesPower(x).observations[0].quantity.value,'1234.5');
 x.samples[0].quality='UNKNOWN';const r=projectBedesPower(x);assert.equal(r.allDataEligible,false);assert.equal(r.observations[0].quantity.value,null);assert.equal(r.observations[0].sourceQuality,'UNKNOWN');assert.equal(r.observations[1].dataEligible,true);
});
test('freshness threshold remains inclusive with no zero fallback',()=>{
 const x=fixture();x.evaluationAt='2026-01-01T00:00:02.000Z';assert.equal(projectBedesPower(x).allDataEligible,true);
 x.evaluationAt='2026-01-01T00:00:02.001Z';const r=projectBedesPower(x);assert.equal(r.allDataEligible,false);assert.ok(r.observations.every(o=>o.quantity.value===null&&o.reasons.includes('STALE')));
});
for(const [name,fn] of [
 ['wrong unit',x=>x.samples[0].unit='V'],['wrong asset',x=>x.samples[0].assetId='fixture.solar-inverter'],
 ['wrong function',x=>x.samples[0].functionProjectionId='projection.fixture.solar-inverter.Generator'],
 ['wrong boundary',x=>x.samples[0].boundaryId='PV_AC'],['missing boundary',x=>x.samples.pop()],
 ['reused source point',x=>x.samples[1].sourceIdentity=structuredClone(x.samples[0].sourceIdentity)],
 ['future observation',x=>x.samples[0].observedAt='2026-01-01T00:00:03.000Z'],
 ['reordered time',x=>x.samples[0].receivedAt='2025-12-31T23:59:59.000Z'],
 ['timezone ambiguity',x=>x.samples[0].observedAt='2026-01-01T00:00:00'],
 ['projection drift',x=>x.sourceProjectionSHA256='0'.repeat(64)],
 ['path traversal',x=>x.sourceProjection='/etc/passwd'],
 ['extra BEDES label',x=>x.samples[0].metric='Voltage'],
 ['lighting property substitution',x=>x.samples[0].propertyId='bedes:InputVoltage'],
 ['control claim',x=>x.controlAction='ALLOW'],['completion claim',x=>x.executed=true]
])test('reject '+name+' without changing the input',()=>{const x=fixture();fn(x);const before=structuredClone(x);assert.throws(()=>projectBedesPower(x));assert.deepEqual(x,before);});
test('bounded batch rejects excessive samples/text before projection',()=>{const x=fixture();x.samples=Array(33).fill(x.samples[0]);assert.throws(()=>projectBedesPower(x));const y=fixture();y.samples[0].id='x'.repeat(65536);assert.throws(()=>projectBedesPower(y));});
test('actual SunSpec byte decoder feeds BEDES with exact byte/model provenance',()=>{
 const x=replay(),before=structuredClone(x),r=projectBedesSunSpecReplay(x);
 assert.deepEqual(x,before);assert.equal(r.allDataEligible,true);
 for(const [boundary,model,value] of [['FACILITY_PCC',203,'1250'],['PV_AC',103,'-2500']]){
  const o=r.observations.find(o=>o.boundaryId===boundary);assert.equal(o.quantity.value,value);assert.equal(o.sourceEvidence.kind,'OFFLINE_SUNSPEC_REGISTER_SUBSET');assert.equal(o.sourceEvidence.modelId,model);assert.match(o.sourceEvidence.registerBlockSHA256,/^[0-9a-f]{64}$/);assert.equal(o.sourceIdentity.identifier,`${boundary}/model/${model}/W`);
 }
});
test('unimplemented SunSpec power propagates null while retaining byte provenance',()=>{
 const x=replay(),b=Buffer.from(x.blocks[0].blockHex,'hex');b.writeUInt16BE(0x8000,28);x.blocks[0].blockHex=b.toString('hex');
 const o=projectBedesSunSpecReplay(x).observations.find(o=>o.boundaryId==='PV_AC');assert.equal(o.quantity.value,null);assert.equal(o.dataEligible,false);assert.equal(o.sourceEvidence.kind,'OFFLINE_SUNSPEC_REGISTER_SUBSET');
});
test('wrong SunSpec boundary-model association is rejected',()=>{const x=replay();x.blocks[0].modelId=203;assert.throws(()=>projectBedesSunSpecReplay(x));});
for(const [name,change] of [['wrong metric',p=>p.metric='Voltage'],['extra authority',p=>p.permissions=['operate']],['audit drift',p=>p.sourceAuditSHA256='0'.repeat(64)],['schema drift',p=>p.outputSchemaSHA256='0'.repeat(64)]])test('reject binding profile '+name,t=>{
 const root=mkdtempSync(resolve(tmpdir(),'bedes-binding-'));t.after(()=>rmSync(root,{recursive:true,force:true}));cpSync(resolve(ROOT,'assets'),resolve(root,'assets'),{recursive:true});const p=resolve(root,'assets/bedes-power-binding.json'),d=JSON.parse(readFileSync(p));change(d);writeFileSync(p,JSON.stringify(d));assert.throws(()=>projectBedesPower(fixture(),root));
});

test('output schema rejects contradictory quality, eligibility and numeric values',()=>{
 const ajv=new Ajv2020({strict:true,allErrors:true});addFormats(ajv);const validate=ajv.compile(read('assets/bedes-power-observations.schema.json'));
 const base=projectBedesPower(fixture());assert.equal(validate(base),true);
 for(const mutate of [r=>r.observations[0].dataEligible=false,r=>r.observations[0].sourceQuality='UNKNOWN',r=>r.observations[0].quantity.value=null,r=>r.allDataEligible=false,r=>r.observations=[]]){
  const r=structuredClone(base);mutate(r);assert.equal(validate(r),false);
 }
});
test('oversized serialized readback is rejected before decoding',()=>{const x=replay();x.blocks[0].blockHex='f'.repeat(65536);assert.throws(()=>projectBedesSunSpecReplay(x));});
