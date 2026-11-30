#!/usr/bin/env node
/** BEDES electricity intervals from offline SunSpec counters; no native Source writes. */
import {readFileSync} from 'node:fs';
import {resolve,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {isDeepStrictEqual} from 'node:util';
import Ajv2020 from 'ajv/dist/2020.js';
import addFormats from 'ajv-formats';
import {evaluateMeterInterval} from './evaluate_meter_interval.mjs';
const ROOT=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const hash=b=>createHash('sha256').update(b).digest('hex');
const require=(ok,msg)=>{if(!ok)throw Error(msg);};
const read=p=>JSON.parse(readFileSync(p));
const IDS={resourceTerm:'ecaea4e4-495f-40c0-985a-de04a668c3bd',resourceOption:'4ff6a8b1-b171-4711-b104-70019401d11d',valueTerm:'8abec35e-27f4-4141-9106-90c31f9b661e',unitTerm:'10645e3b-270a-4251-8153-36017540d539',unitOption:'f3c85e4a-6464-455d-85b9-cbe2ea72c536',startTerm:'df59ad05-ee78-42af-857b-b3361737d582',endTerm:'5a6b21fb-a7ed-4d12-bfbb-db62e93b41f8'};
function binding(root){
 const bytes=readFileSync(resolve(root,'assets/bedes-energy-binding.json')),p=JSON.parse(bytes);
 const names=['assets/bedes-attribute-map.json','assets/meter-energy-profile.json','assets/bedes-energy-interval.schema.json'];
 require(isDeepStrictEqual(Object.keys(p).sort(),'schemaVersion kind bedesVersion buildingSyncVersion ids pins resource unit directionConvention sourceAuthenticated controlAction behavioralCasesRun'.split(' ').sort()),'Unsupported BEDES energy profile fields');
 require(p.schemaVersion==='1.0.0'&&p.kind==='DRAFT_BEDES_ELECTRICITY_INTERVAL_BINDING'&&p.bedesVersion==='2.5'&&p.buildingSyncVersion==='2.7.0'&&isDeepStrictEqual(p.ids,IDS)&&p.resource==='Electricity'&&p.unit==='Wh'&&p.directionConvention==='PROJECT_PCC_IMPORT_EXPORT_NOT_BEDES_FORWARD_REVERSE'&&p.sourceAuthenticated===false&&p.controlAction==='DENY'&&p.behavioralCasesRun===0,'Unsupported BEDES energy profile');
 require(p.pins&&isDeepStrictEqual(Object.keys(p.pins).sort(),names.slice().sort()),'Unsupported BEDES energy pin paths');
 for(const name of names)require(hash(readFileSync(resolve(root,name)))===p.pins[name],'BEDES energy source/schema pin mismatch');
 const a=read(resolve(root,names[0]));
 require(a.sources.bedesVersion==='2.5'&&a.sources.buildingSyncVersion==='2.7.0'&&a.normativeIeeeIecEquivalenceVerified===false&&a.upstreamMappingIsIndependentSemanticApproval===false&&a.controlAction==='DENY','BEDES audit scope mismatch');
 for(const [name,key] of [['Resource','resourceTerm'],['Resource Value','valueTerm'],['Unit Of Measure','unitTerm'],['Interval Start DateTime','startTerm'],['Interval End Date Time','endTerm']])require(a.selectedTerms.filter(t=>t.name===name&&t.uuid===IDS[key]).length===1,'BEDES energy term mismatch');
 for(const [term,value,key] of [['Resource','Electricity','resourceOption'],['Unit Of Measure','Wh','unitOption']])require(a.selectedListOptions.filter(o=>o.term===term&&o.value===value&&o.uuid===IDS[key]).length===1,'BEDES energy option mismatch');
 return {p,sha:hash(bytes),schema:read(resolve(root,names[2]))};
}
export function projectBedesEnergy(input,root=ROOT){
 require(input&&typeof input==='object'&&!Array.isArray(input)&&Buffer.byteLength(JSON.stringify(input))<=65536,'BEDES energy input bound exceeded');
 const {p,sha,schema}=binding(root),r=evaluateMeterInterval(input,root);
 // The evaluator allowlists and verifies this path before it is read here.
 const projection=read(resolve(root,input.sourceProjection)),b=projection.bindings.find(b=>b.assetId===input.meterAssetId);
 const functions=b.functions.filter(f=>f.concept==='Meter'),di=b.opcuaDITypeFacet;
 require(functions.length===1&&di?.sourceIsAbstract===true&&di.runtimeNodeInstantiation===false,'Unsupported Meter function or DI facet');
 require([input.meterAssetId,input.start.counterEpochId,functions[0].projectionId,...Object.values(input.start.sourceIdentity)].every(v=>typeof v==='string'&&v.length>0&&v.length<=256),'BEDES energy identity bound exceeded');
 const model=read(resolve(root,'assets/meter-energy-profile.json'));
 const result={schemaVersion:'1.0.0',kind:'SYNTHETIC_BEDES_ELECTRICITY_INTERVAL',sourceProjection:input.sourceProjection,sourceProjectionSHA256:input.sourceProjectionSHA256,
  bedesAuditSHA256:p.pins['assets/bedes-attribute-map.json'],bindingProfileSHA256:sha,meterAssetId:input.meterAssetId,functionProjectionId:functions[0].projectionId,boundaryId:input.boundaryId,
  sourceIdentity:structuredClone(input.start.sourceIdentity),counterEpochId:input.start.counterEpochId,intervalStart:input.start.observedAt,intervalEnd:input.end.observedAt,evaluationAt:input.evaluationAt,durationMs:r.durationMs,
  bedesIdentifiers:{...IDS},resource:'Electricity',unit:'Wh',directionConvention:p.directionConvention,importedWh:r.importedWh,exportedWh:r.exportedWh,dataEligible:r.eligible,reasons:[...r.reasons],
  opcuaDIFacet:{sourceClassId:di.sourceClassId,sourceIsAbstract:true,runtimeNodeInstantiation:false},
  sourceEvidence:{kind:'OFFLINE_SUNSPEC_COUNTER_DIFFERENCE',modelId:203,modelSourceSHA256:model.sourceSHA256,startBlockSHA256:hash(Buffer.from(input.start.blockHex,'hex')),endBlockSHA256:hash(Buffer.from(input.end.blockHex,'hex'))},
  carbonIntensity:null,carbonStatus:r.carbonStatus,sourceAuthenticated:false,nativeSourceWritten:false,normativePropertyEquivalence:false,simulationOnly:true,controlAction:'DENY',behavioralCasesRun:0};
 const ajv=new Ajv2020({strict:true,allErrors:true});addFormats(ajv);require(ajv.compile(schema)(result),'Generated BEDES interval violates output contract');return result;
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 try{require(process.argv.length===3,'Usage: node tools/project_bedes_energy.mjs <interval.json>');const bytes=readFileSync(resolve(process.argv[2]));require(bytes.length<=65536,'Interval file bound exceeded');console.log(JSON.stringify(projectBedesEnergy(JSON.parse(bytes)),null,2));}
 catch(e){console.error(e.message);process.exitCode=1;}
}
