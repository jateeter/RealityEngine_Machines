import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,mkdtempSync,mkdirSync,copyFileSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join,dirname} from 'node:path';
import Ajv2020 from 'ajv/dist/2020.js';
import addFormats from 'ajv-formats';
import {projectBedesEnergy} from './project_bedes_energy.mjs';
const fixture=JSON.parse(readFileSync(new URL('../assets/meter-energy-interval.json',import.meta.url)));
const fresh=()=>structuredClone(fixture);
const register=(hex,offset,value,width=2)=>{const b=Buffer.from(hex,'hex');if(width===4)b.writeUInt32BE(value,offset*2);else b.writeUInt16BE(value,offset*2);return b.toString('hex');};
test('BEDES composite retains actual decoded deltas, Meter/DI context, byte evidence and input immutability',()=>{
 const d=fresh(),before=structuredClone(d),r=projectBedesEnergy(d);assert.deepEqual(d,before);
 assert.equal(r.importedWh,'1250');assert.equal(r.exportedWh,'250');assert.equal(r.durationMs,900000);assert.equal(r.resource,'Electricity');assert.equal(r.unit,'Wh');assert.equal(r.dataEligible,true);
 assert.equal(r.meterAssetId,d.meterAssetId);assert.equal(r.boundaryId,'FACILITY_PCC');assert.equal(r.intervalStart,d.start.observedAt);assert.equal(r.intervalEnd,d.end.observedAt);
 assert.equal(r.bedesIdentifiers.resourceOption,'4ff6a8b1-b171-4711-b104-70019401d11d');assert.equal(r.bedesIdentifiers.unitOption,'f3c85e4a-6464-455d-85b9-cbe2ea72c536');
 assert.equal(r.opcuaDIFacet.runtimeNodeInstantiation,false);assert.equal(r.sourceEvidence.modelId,203);assert.notEqual(r.sourceEvidence.startBlockSHA256,r.sourceEvidence.endBlockSHA256);
 assert.equal(r.sourceAuthenticated,false);assert.equal(r.nativeSourceWritten,false);assert.equal(r.normativePropertyEquivalence,false);assert.equal(r.controlAction,'DENY');assert.equal(r.behavioralCasesRun,0);assert.equal(r.carbonIntensity,null);
});
test('valid zero remains zero rather than missing',()=>{const d=fresh();d.end.blockHex=d.start.blockHex;const r=projectBedesEnergy(d);assert.equal(r.importedWh,'0');assert.equal(r.exportedWh,'0');assert.equal(r.dataEligible,true);});
test('decimal counter scales retain exact Wh',()=>{const d=fresh();for(const n of ['start','end'])d[n].blockHex=register(d[n].blockHex,54,0xfffc);assert.equal(projectBedesEnergy(d).importedWh,'1.25');});
for(const [name,mutate,reason] of [
 ['bad quality',d=>d.start.quality='BAD','SOURCE_QUALITY_NOT_GOOD'],
 ['unknown quality',d=>d.end.quality='UNKNOWN','SOURCE_QUALITY_NOT_GOOD'],
 ['stale end',d=>d.maxAgeMs=999,'STALE_INTERVAL_END'],
 ['counter reset',d=>d.end.blockHex=register(d.end.blockHex,46,1,4),'COUNTER_DISCONTINUITY_RESET_OR_ROLLOVER'],
 ['missing counter',d=>d.start.blockHex=register(d.start.blockHex,38,0,4),'EXPORT_NOT_ACCUMULATED'],
 ['missing scale',d=>d.end.blockHex=register(d.end.blockHex,54,0x8000),'ENERGY_SCALE_NOT_IMPLEMENTED']
])test('holds '+name+' as null without fabricated carbon',()=>{const d=fresh();mutate(d);const r=projectBedesEnergy(d);assert.equal(r.dataEligible,false);assert.ok(r.reasons.includes(reason));assert.equal(r.importedWh,null);assert.equal(r.exportedWh,null);assert.equal(r.carbonIntensity,null);});
for(const [name,mutate] of [
 ['wrong asset',d=>d.meterAssetId='other'],['wrong boundary',d=>d.boundaryId='PV_AC'],['path traversal',d=>d.sourceProjection='../secrets'],['source pin',d=>d.sourceProjectionSHA256='0'.repeat(64)],
 ['epoch change',d=>d.end.counterEpochId='other'],['identity change',d=>d.end.sourceIdentity.identifier='other'],['reversed time',d=>d.end.observedAt=d.start.observedAt],
 ['malformed bytes',d=>d.end.blockHex='bad'],['wrong model',d=>d.end.blockHex=register(d.end.blockHex,0,103)],['control claim',d=>d.controlAction='ALLOW'],
 ['factor injection',d=>d.emissionsFactor=0],['BEDES direction injection',d=>d.direction='Forward'],['oversize',d=>d.start.sourceIdentity.identifier='x'.repeat(65536)],
 ['identity bound',d=>{d.start.sourceIdentity.identifier='x'.repeat(257);d.end.sourceIdentity.identifier=d.start.sourceIdentity.identifier;}]
])test('rejects '+name,()=>{const d=fresh();mutate(d);assert.throws(()=>projectBedesEnergy(d));});
for(const [name,mutate] of [
 ['wrong unit',p=>p.unit='kWh'],['forged direction',p=>p.directionConvention='Forward'],['forged authority',p=>p.sourceAuthenticated=true],['extra authority',p=>p.approved=true],['UUID substitution',p=>p.ids.valueTerm=p.ids.resourceTerm],['pin path traversal',p=>p.pins['../secret']='0'.repeat(64)]
])test('rejects profile '+name,t=>{
 const root=mkdtempSync(join(tmpdir(),'bedes-energy-'));t.after(()=>rmSync(root,{recursive:true,force:true}));mkdirSync(join(root,'assets'));
 const p=JSON.parse(readFileSync(new URL('../assets/bedes-energy-binding.json',import.meta.url)));mutate(p);writeFileSync(join(root,'assets/bedes-energy-binding.json'),JSON.stringify(p));assert.throws(()=>projectBedesEnergy(fresh(),root));
});
test('rejects audit and schema drift before reading input paths',t=>{
 const root=mkdtempSync(join(tmpdir(),'bedes-energy-pins-'));t.after(()=>rmSync(root,{recursive:true,force:true}));
 const names=['assets/bedes-energy-binding.json','assets/bedes-attribute-map.json','assets/meter-energy-profile.json','assets/bedes-energy-interval.schema.json'];
 for(const name of names){mkdirSync(dirname(join(root,name)),{recursive:true});copyFileSync(new URL('../'+name,import.meta.url),join(root,name));}
 for(const name of names.slice(1)){const path=join(root,name),bytes=readFileSync(path);writeFileSync(path,'{}');assert.throws(()=>projectBedesEnergy(fresh(),root),/pin mismatch/);writeFileSync(path,bytes);}
});
const ajv=new Ajv2020({strict:true});addFormats(ajv);const valid=ajv.compile(JSON.parse(readFileSync(new URL('../assets/bedes-energy-interval.schema.json',import.meta.url))));
for(const [name,mutate] of [
 ['ineligible numeric',r=>{r.dataEligible=false;r.reasons=['STALE'];}],['eligible null',r=>r.importedWh=null],['eligible with reason',r=>r.reasons=['BAD']],['negative delta',r=>r.exportedWh='-1'],['numeric instead of exact text',r=>r.importedWh=1250],['carbon claim',r=>r.carbonIntensity=0],['control claim',r=>r.controlAction='ALLOW']
])test('schema rejects '+name,()=>{const r=projectBedesEnergy(fresh());assert.equal(valid(r),true);mutate(r);assert.equal(valid(r),false);});
