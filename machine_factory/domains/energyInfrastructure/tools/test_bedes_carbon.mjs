import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,mkdtempSync,mkdirSync,copyFileSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import Ajv2020 from 'ajv/dist/2020.js';
import addFormats from 'ajv-formats';
import {projectBedesCarbon} from './project_bedes_carbon.mjs';
const fixture=JSON.parse(readFileSync(new URL('../assets/import-carbon-ledger.json',import.meta.url)));
const fresh=()=>structuredClone(fixture),hash=b=>createHash('sha256').update(b).digest('hex');
const ratio=(n,d='1')=>({numerator:n,denominator:d});
test('independent unequal-weight oracle retains BEDES factors, meter context and original input',()=>{
 const d=fresh(),before=structuredClone(d),r=projectBedesCarbon(d);assert.deepEqual(d,before);assert.equal(r.dataEligible,true);
 assert.deepEqual(r.importedKWh,ratio('5'));assert.deepEqual(r.exportedKWhSeparate,ratio('3','4'));assert.deepEqual(r.allocatedEmissionsGCO2e,ratio('1625'));assert.deepEqual(r.intensityGCO2ePerKWh,ratio('325'));
 assert.deepEqual(r.rows.map(x=>x.factor.value),['0.1','0.4']);assert.equal(r.rows[0].factor.unit,'kgCO2e/kWh');assert.equal(r.rows[0].factor.bedesIdentifiers.factorTerm,'23408f8b-3d5c-45f6-9cbd-e58a12fc05a5');
 assert.equal(r.rows[0].factor.sourceFactorSHA256,hash(JSON.stringify(d.rows[0].factor)));assert.equal(r.inputSHA256,hash(JSON.stringify(d)));
 assert.equal(r.rows[0].energy.importedWh,'1250');assert.equal(r.rows[0].energy.boundaryId,'FACILITY_PCC');assert.equal(r.rows[0].energy.opcuaDIFacet.runtimeNodeInstantiation,false);
 assert.equal(r.providerQualified,false);assert.equal(r.nativeSourceWritten,false);assert.equal(r.exportCreditApplied,false);assert.equal(r.controlAction,'DENY');assert.equal(r.behavioralCasesRun,0);
});
for(const [value,expected] of [['0','0'],['1','0.001'],['0.000000000001','0.000000000000001'],['1234.56789','1.23456789'],['1000000000000000000000000000000','1000000000000000000000000000']])test('exact g-to-kg conversion '+value,()=>{const d=fresh();d.rows[0].factor.intensity=value;assert.equal(projectBedesCarbon(d).rows[0].factor.value,expected);});
for(const [name,mutate,reason] of [
 ['missing factor',d=>d.rows[0].factor.intensity=null,'FACTOR_VALUE_MISSING'],['bad quality',d=>d.rows[0].factor.quality='BAD','FACTOR_QUALITY_BAD'],['unknown quality',d=>d.rows[0].factor.quality='UNKNOWN','FACTOR_QUALITY_UNKNOWN'],
 ['expired factor',d=>d.rows[0].factor.validUntil=d.rows[0].factor.issuedAt,'FACTOR_EXPIRED'],['bad meter',d=>d.rows[0].meterInterval.start.quality='BAD','SOURCE_QUALITY_NOT_GOOD']
])test('held '+name+' cannot produce partial aggregates',()=>{const d=fresh();mutate(d);const r=projectBedesCarbon(d);assert.equal(r.dataEligible,false);assert.equal(r.intensityStatus,'UNKNOWN_INPUT');assert.equal(r.rows[0].factor.value,null);assert.ok(r.rows[0].reasons.includes(reason));assert.equal(r.rows[1].dataEligible,true);for(const k of ['importedKWh','exportedKWhSeparate','allocatedEmissionsGCO2e','intensityGCO2ePerKWh'])assert.equal(r[k],null);});
test('known zero factor remains eligible and differs from missing',()=>{const d=fresh();for(const row of d.rows)row.factor.intensity='0';const r=projectBedesCarbon(d);assert.equal(r.dataEligible,true);assert.deepEqual(r.intensityGCO2ePerKWh,ratio('0'));});
test('zero import has defined emissions but undefined intensity',()=>{const d=fresh();for(const row of d.rows){const b=Buffer.from(row.meterInterval.end.blockHex,'hex');b.writeUInt32BE(100000,46*2);row.meterInterval.end.blockHex=b.toString('hex');}d.rows[1].meterInterval.start=structuredClone(d.rows[0].meterInterval.end);const r=projectBedesCarbon(d);assert.equal(r.dataEligible,true);assert.deepEqual(r.importedKWh,ratio('0'));assert.deepEqual(r.allocatedEmissionsGCO2e,ratio('0'));assert.equal(r.intensityGCO2ePerKWh,null);assert.equal(r.intensityStatus,'UNDEFINED_ZERO_IMPORTED_ENERGY');});
for(const [key,value] of [['gasBasis','CO2'],['gwpBasis','unknown'],['emissionsScope','LIFECYCLE'],['energyBoundary','FACILITY_CONSUMPTION'],['signalType','MARGINAL'],['reportingBasis','MARKET_BASED'],['geography','OTHER'],['factorUnit','kgCO2e/kWh'],['dataRole','FORECAST']])test('rejects incompatible '+key,()=>{const d=fresh();d.basis[key]=value;for(const row of d.rows)row.factor.basis[key]=value;assert.throws(()=>projectBedesCarbon(d));});
for(const [name,mutate] of [
 ['factor basis mismatch',d=>d.rows[0].factor.basis.geography='OTHER'],['wrong window',d=>d.rows[0].factor.intervalEnd=d.rows[1].factor.intervalEnd],['future publication',d=>d.rows[0].factor.issuedAt='2027-01-01T00:00:00Z'],['negative factor',d=>d.rows[0].factor.intensity='-1'],['numeric factor',d=>d.rows[0].factor.intensity=0],['unqualified provider',d=>d.rows[0].factor.providerId='real-provider'],['rights claim',d=>d.rows[0].factor.rights='PUBLIC'],['source pin',d=>d.sourceIntervalSHA256='0'.repeat(64)],['source path',d=>d.sourceInterval='../secrets'],['reordered rows',d=>d.rows.reverse()],['control claim',d=>d.controlAction='ALLOW'],['oversize identity',d=>d.rows[0].factor.revision='x'.repeat(257)],['oversize request',d=>d.extra='x'.repeat(1048576)],['premises intensity injection',d=>d.rows[0].factor.emissionsIntensity=100]
])test('rejects '+name,()=>{const d=fresh();mutate(d);assert.throws(()=>projectBedesCarbon(d));});
for(const [name,mutate] of [['conversion divisor',p=>p.conversionDivisor=1],['BEDES UUID',p=>p.ids.factorTerm=p.ids.gasTerm],['authority',p=>p.providerQualified=true],['extra field',p=>p.approved=true]])test('rejects profile '+name,t=>{
 const root=mkdtempSync(join(tmpdir(),'bedes-carbon-'));t.after(()=>rmSync(root,{recursive:true,force:true}));mkdirSync(join(root,'assets'));
 const paths=['bedes-carbon-binding.json','bedes-attribute-map.json','bedes-energy-binding.json','bedes-energy-interval.schema.json','bedes-carbon-ledger.schema.json'];
 for(const n of paths)copyFileSync(new URL('../assets/'+n,import.meta.url),join(root,'assets',n));const path=join(root,'assets/bedes-carbon-binding.json'),p=JSON.parse(readFileSync(path));mutate(p);writeFileSync(path,JSON.stringify(p));assert.throws(()=>projectBedesCarbon(fresh(),root),/pin mismatch/);
});
const ajv=new Ajv2020({strict:true});addFormats(ajv);const valid=ajv.compile(JSON.parse(readFileSync(new URL('../assets/bedes-carbon-ledger.schema.json',import.meta.url))));
for(const [name,mutate] of [['held aggregate',r=>r.dataEligible=false],['held row numeric',r=>{r.rows[0].dataEligible=false;r.rows[0].reasons=['BAD'];}],['eligible null factor',r=>r.rows[0].factor.value=null],['bad factor quality',r=>r.rows[0].factor.sourceQuality='BAD'],['wrong factor unit',r=>r.rows[0].factor.unit='gCO2e/kWh'],['empty rows',r=>r.rows=[]],['missing intensity',r=>r.intensityGCO2ePerKWh=null],['undefined numeric intensity',r=>r.intensityStatus='UNDEFINED_ZERO_IMPORTED_ENERGY'],['export credit',r=>r.exportCreditApplied=true],['provider qualification',r=>r.providerQualified=true]])test('schema rejects '+name,()=>{const r=projectBedesCarbon(fresh());assert.equal(valid(r),true);mutate(r);assert.equal(valid(r),false);});
