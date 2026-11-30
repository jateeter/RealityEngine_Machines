#!/usr/bin/env node
/** Synthetic BEDES factor composition; never provider qualification or operating authority. */
import {readFileSync} from 'node:fs';
import {resolve,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {isDeepStrictEqual} from 'node:util';
import Ajv2020 from 'ajv/dist/2020.js';
import addFormats from 'ajv-formats';
import {evaluateCarbonLedger} from './evaluate_carbon_ledger.mjs';
import {projectBedesEnergy} from './project_bedes_energy.mjs';
const ROOT=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const hash=b=>createHash('sha256').update(b).digest('hex');
const require=(ok,msg)=>{if(!ok)throw Error(msg);};
const IDS={factorTerm:'23408f8b-3d5c-45f6-9cbd-e58a12fc05a5',gasTerm:'bc5f9900-f196-4abe-bed5-4f9da54fd7f5',gasOption:'06e2a7ff-3b4e-4b15-bd10-34ae01fd347d',denominatorUnitTerm:'10645e3b-270a-4251-8153-36017540d539',denominatorUnitOption:'382b3184-95b7-4e5e-a657-41a32c18ca75'};
const BASIS={gasBasis:'CO2e',gwpBasis:'SYNTHETIC_GWP_BASIS',emissionsScope:'DIRECT',energyBoundary:'IMPORTED_ELECTRICITY_AT_PCC',signalType:'ATTRIBUTIONAL_AVERAGE',reportingBasis:'LOCATION_BASED',geography:'SYNTHETIC_ZONE',factorUnit:'gCO2e/kWh',dataRole:'SYNTHETIC_OBSERVATION'};
function binding(root){
 const bytes=readFileSync(resolve(root,'assets/bedes-carbon-binding.json')),p=JSON.parse(bytes);
 const paths=['assets/bedes-attribute-map.json','assets/bedes-energy-binding.json','assets/bedes-energy-interval.schema.json','assets/bedes-carbon-ledger.schema.json'];
 const expected={schemaVersion:'1.0.0',kind:'DRAFT_BEDES_CARBON_FACTOR_BINDING',bedesVersion:'2.5',buildingSyncVersion:'2.7.0',ids:IDS,basis:BASIS,sourceUnit:'gCO2e/kWh',targetUnit:'kgCO2e/kWh',conversionDivisor:1000,
  pins:Object.fromEntries(paths.map(path=>[path,hash(readFileSync(resolve(root,path)))])),providerQualified:false,controlAction:'DENY',behavioralCasesRun:0};
 require(isDeepStrictEqual(p,expected),'BEDES carbon profile or source/schema pin mismatch');
 const a=JSON.parse(readFileSync(resolve(root,paths[0])));
 require(a.sources.bedesVersion==='2.5'&&a.sources.buildingSyncVersion==='2.7.0'&&a.normativeIeeeIecEquivalenceVerified===false&&a.upstreamMappingIsIndependentSemanticApproval===false&&a.controlAction==='DENY','BEDES carbon audit scope mismatch');
 for(const [name,key] of [['Emissions Factor','factorTerm'],['Emission Gas Type','gasTerm'],['Unit Of Measure','denominatorUnitTerm']]){
  const terms=a.selectedTerms.filter(t=>t.name===name&&t.uuid===IDS[key]);require(terms.length===1&&(name!=='Emissions Factor'||terms[0].sourceUnit==='kg/unit'),'BEDES carbon term/unit mismatch');
 }
 for(const [term,value,key] of [['Emission Gas Type','CO2e','gasOption'],['Unit Of Measure','kWh','denominatorUnitOption']])require(a.selectedListOptions.filter(o=>o.term===term&&o.value===value&&o.uuid===IDS[key]).length===1,'BEDES carbon option mismatch');
 return {sha:hash(bytes),schema:JSON.parse(readFileSync(resolve(root,paths[3])))};
}
// Exact decimal shift g -> kg, preserving up to the evaluator's 12 fractional digits.
function kilograms(value){
 const [whole,fraction='']=value.split('.'),digits=(whole+fraction).padStart(fraction.length+4,'0'),cut=digits.length-fraction.length-3;
 const left=digits.slice(0,cut).replace(/^0+(?=\d)/,''),right=digits.slice(cut).replace(/0+$/,'');return left+(right?'.'+right:'');
}
export function projectBedesCarbon(input,root=ROOT){
 require(input&&typeof input==='object'&&!Array.isArray(input)&&Buffer.byteLength(JSON.stringify(input))<=1048576,'BEDES carbon input bound exceeded');
 const {sha,schema}=binding(root),evaluated=evaluateCarbonLedger(input,root);
 const rows=input.rows.map((row,i)=>{
  require(row.id.length<=256&&row.factor.revision.length<=256,'BEDES carbon identity bound exceeded');
  const f=row.factor,r=evaluated.rows[i];
  return {id:row.id,energy:projectBedesEnergy(row.meterInterval,root),factor:{bedesIdentifiers:{...IDS},gas:'CO2e',unit:'kgCO2e/kWh',value:r.eligible?kilograms(f.intensity):null,
   sourceValueGCO2ePerKWh:f.intensity,providerId:f.providerId,revision:f.revision,rights:f.rights,issuedAt:f.issuedAt,validUntil:f.validUntil,intervalStart:f.intervalStart,intervalEnd:f.intervalEnd,sourceQuality:f.quality,
   sourceFactorSHA256:hash(JSON.stringify(f)),providerQualified:false,sourceAuthenticated:false},dataEligible:r.eligible,reasons:[...r.reasons]};
 });
 const result={schemaVersion:'1.0.0',kind:'SYNTHETIC_BEDES_IMPORT_CARBON_LEDGER',bindingProfileSHA256:sha,inputSHA256:hash(JSON.stringify(input)),evaluationAt:input.evaluationAt,basis:structuredClone(input.basis),rows,dataEligible:evaluated.eligible,
  importedKWh:evaluated.importedKWh,exportedKWhSeparate:evaluated.exportedKWhSeparate,allocatedEmissionsGCO2e:evaluated.allocatedEmissionsGCO2e,intensityGCO2ePerKWh:evaluated.intensityGCO2ePerKWh,intensityStatus:evaluated.intensityStatus,
  accountingUse:'RETROSPECTIVE_ONLY',metricSemantics:'PROJECT_IMPORTED_ELECTRICITY_RATIO_NOT_BEDES_PREMISES_INTENSITY',exportCreditApplied:false,providerQualified:false,nativeSourceWritten:false,normativePropertyEquivalence:false,simulationOnly:true,controlAction:'DENY',behavioralCasesRun:0};
 const ajv=new Ajv2020({strict:true,allErrors:true});addFormats(ajv);require(ajv.compile(schema)(result),'Generated BEDES carbon ledger violates output contract');return result;
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 try{require(process.argv.length===3,'Usage: node tools/project_bedes_carbon.mjs <ledger.json>');const bytes=readFileSync(resolve(process.argv[2]));require(bytes.length<=1048576,'Ledger file bound exceeded');console.log(JSON.stringify(projectBedesCarbon(JSON.parse(bytes)),null,2));}
 catch(e){console.error(e.message);process.exitCode=1;}
}
