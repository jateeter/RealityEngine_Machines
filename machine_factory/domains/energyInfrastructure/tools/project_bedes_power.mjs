#!/usr/bin/env node
/** Offline active-power projection into a draft BEDES composite; never a native Source write. */
import {readFileSync} from 'node:fs';
import {resolve,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {isDeepStrictEqual} from 'node:util';
import Ajv2020 from 'ajv/dist/2020.js';
import addFormats from 'ajv-formats';
import {evaluateSunSpecReplay} from './decode_sunspec_power.mjs';
import {evaluatePowerSnapshot} from './validate_power_snapshot.mjs';
const ROOT=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const hash=b=>createHash('sha256').update(b).digest('hex');
const require=(ok,message)=>{if(!ok)throw Error(message);};
const IDS={metricTerm:'a822fb91-96bd-42b5-bc5d-e8f1548dab22',metricOption:'9ee77602-520f-4069-9170-6b01cd495bb9',valueTerm:'5d82db1b-f138-4a97-9387-e507a1d5f557',unitTerm:'10645e3b-270a-4251-8153-36017540d539',unitOption:'cb6ed949-6415-454d-ae9a-4a2d5defb23b'};
function profile(root){
 const bytes=readFileSync(resolve(root,'assets/bedes-power-binding.json')),p=JSON.parse(bytes);
 require(isDeepStrictEqual(Object.keys(p).sort(),'schemaVersion kind sourceAudit sourceAuditSHA256 outputSchema outputSchemaSHA256 sourceSnapshotSchema sourceSnapshotSchemaSHA256 bedesVersion buildingSyncVersion sourcePropertyId ids metric unit positiveDirection voltageCurrentFrequencySupported controlAction behavioralCasesRun'.split(' ').sort()),'Unsupported BEDES profile fields');
 require(p.schemaVersion==='1.0.0'&&p.kind==='DRAFT_BEDES_ACTIVE_POWER_BINDING'&&p.sourceAudit==='assets/bedes-attribute-map.json'&&p.outputSchema==='assets/bedes-power-observations.schema.json'&&p.sourceSnapshotSchema==='assets/active-power-snapshot.schema.json','Unsupported BEDES binding profile');
 require(p.bedesVersion==='2.5'&&p.buildingSyncVersion==='2.7.0'&&p.sourcePropertyId==='project:activePower'&&p.metric==='Power'&&p.unit==='W'&&p.positiveDirection==='IMPORT'&&p.voltageCurrentFrequencySupported===false&&p.controlAction==='DENY'&&p.behavioralCasesRun===0&&isDeepStrictEqual(p.ids,IDS),'BEDES active-power binding drift');
 const auditBytes=readFileSync(resolve(root,p.sourceAudit)),schemaBytes=readFileSync(resolve(root,p.outputSchema)),a=JSON.parse(auditBytes);
 require(hash(auditBytes)===p.sourceAuditSHA256&&hash(schemaBytes)===p.outputSchemaSHA256&&hash(readFileSync(resolve(root,p.sourceSnapshotSchema)))===p.sourceSnapshotSchemaSHA256,'BEDES audit/schema pin mismatch');
 require(a.sources.bedesVersion==='2.5'&&a.sources.buildingSyncVersion==='2.7.0','BEDES audit cohort mismatch');
 require(a.normativeIeeeIecEquivalenceVerified===false&&a.upstreamMappingIsIndependentSemanticApproval===false&&a.controlAction==='DENY','Unsupported BEDES authority claim');
 for(const [name,id] of [['Power Metric',IDS.metricTerm],['Power Metric Value',IDS.valueTerm],['Unit Of Measure',IDS.unitTerm]])require(a.selectedTerms.filter(t=>t.name===name&&t.uuid===id).length===1,'BEDES term mismatch');
 for(const [term,value,id] of [['Power Metric','Power',IDS.metricOption],['Unit Of Measure','W',IDS.unitOption]])require(a.selectedListOptions.filter(o=>o.term===term&&o.value===value&&o.uuid===id).length===1,'BEDES option mismatch');
 return {p,sha:hash(bytes),schema:JSON.parse(schemaBytes)};
}
function project(snapshot,root,evidence){
 require(snapshot&&typeof snapshot==='object'&&!Array.isArray(snapshot)&&Buffer.byteLength(JSON.stringify(snapshot))<=65536&&Array.isArray(snapshot.samples)&&snapshot.samples.length<=32,'BEDES projection input bound exceeded');
 const {p,sha,schema}=profile(root),validated=evaluatePowerSnapshot(snapshot,root);
 require(validated.errors.length===0,'Invalid source snapshot at BEDES binding boundary');
 const result={schemaVersion:'1.0.0',kind:'SYNTHETIC_BEDES_ACTIVE_POWER_OBSERVATIONS',
  sourceProjection:snapshot.sourceProjection,sourceProjectionSHA256:snapshot.sourceProjectionSHA256,
  bedesAuditSHA256:p.sourceAuditSHA256,bindingProfileSHA256:sha,evaluationAt:snapshot.evaluationAt,
  errors:validated.errors.slice(0,32),observations:[],allDataEligible:false,sourceAuthenticated:false,nativeSourceWritten:false,
  normativePropertyEquivalence:false,resourceViewsAddedToFacilityNet:false,simulationOnly:true,controlAction:'DENY',behavioralCasesRun:0};
 // No caller-supplied path is read until the existing allowlisted snapshot schema passes.
 const projection=JSON.parse(readFileSync(resolve(root,snapshot.sourceProjection)));
 const bindings=new Map(projection.bindings.map(b=>[b.assetId,b]));
 const bySample=new Map(snapshot.samples.map(s=>[s.id,s]));
 for(const o of validated.observations){
  const s=bySample.get(o.id),b=bindings.get(s.assetId),f=b.functions.find(f=>f.projectionId===s.functionProjectionId),di=b.opcuaDITypeFacet;
  require(di&&di.runtimeNodeInstantiation===false&&di.sourceIsAbstract===true,'Unsupported native DI facet/instantiation claim');
  require([s.id,s.assetId,s.functionProjectionId,s.boundaryId,...Object.values(s.sourceIdentity)].every(v=>typeof v==='string'&&v.length<=256),'Observation identity bound exceeded');
  result.observations.push({sampleId:s.id,assetId:s.assetId,functionProjectionId:s.functionProjectionId,functionConcept:f.concept,
   boundaryId:s.boundaryId,sourceIdentity:structuredClone(s.sourceIdentity),observedAt:s.observedAt,receivedAt:s.receivedAt,
   sourceQuality:s.quality,dataEligible:o.eligible,reasons:[...o.reasons],
   quantity:{...IDS,metric:'Power',unit:'W',value:o.wattsNetImportPositive,positiveDirection:'IMPORT'},
   opcuaDIFacet:{sourceClassId:di.sourceClassId,sourceIsAbstract:di.sourceIsAbstract,runtimeNodeInstantiation:false},
   sourceEvidence:evidence.get(s.boundaryId)??{kind:'PROJECT_SNAPSHOT',modelId:null,modelSourceSHA256:null,registerBlockSHA256:null}});
 }
 result.allDataEligible=result.observations.length>0&&result.observations.every(o=>o.dataEligible);
 const ajv=new Ajv2020({allErrors:true,strict:true});addFormats(ajv);const validate=ajv.compile(schema);
 require(validate(result),'Generated BEDES observations violate output contract');
 return result;
}
export function projectBedesPower(snapshot,root=ROOT){return project(snapshot,root,new Map());}
export function projectBedesSunSpecReplay(replay,root=ROOT){
 require(replay&&typeof replay==='object'&&Buffer.byteLength(JSON.stringify(replay))<=65536,'BEDES replay input bound exceeded');
 const decoded=evaluateSunSpecReplay(replay,root);require(decoded.errors.length===0,'Invalid SunSpec source replay');
 const snapshot=JSON.parse(readFileSync(resolve(root,replay.sourceSnapshot))),evidence=new Map();
 for(const d of decoded.decoded){
  const sample=snapshot.samples.find(s=>s.boundaryId===d.boundaryId);
  sample.rawValue=d.rawValue;sample.scaleExponent=d.scaleExponent??0;sample.unit=d.unit;sample.quality=d.quality;
  sample.sourceIdentity={sourceSystemId:'synthetic.sunspec-block-replay',namespaceUri:'urn:energy:synthetic:sunspec',identifier:`${d.boundaryId}/model/${d.modelId}/W`};
  const block=replay.blocks.find(b=>b.boundaryId===d.boundaryId);
  evidence.set(d.boundaryId,{kind:'OFFLINE_SUNSPEC_REGISTER_SUBSET',modelId:d.modelId,modelSourceSHA256:d.sourceSHA256,registerBlockSHA256:hash(Buffer.from(block.blockHex,'hex'))});
 }
 return project(snapshot,root,evidence);
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 try{require(process.argv.length===3,'Usage: node tools/project_bedes_power.mjs <snapshot.json>');const bytes=readFileSync(resolve(process.argv[2]));require(bytes.length<=65536,'Snapshot file bound exceeded');const r=projectBedesPower(JSON.parse(bytes));console.log(JSON.stringify(r,null,2));if(r.errors.length)process.exitCode=1;}
 catch(e){console.error(e.message);process.exitCode=1;}
}
