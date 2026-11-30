#!/usr/bin/env node
/** Offline SunSpec electrical observations; never protection or operating authority. */
import {readFileSync} from 'node:fs';
import {resolve,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {isDeepStrictEqual} from 'node:util';
import Ajv2020 from 'ajv/dist/2020.js';
import addFormats from 'ajv-formats';
import {validateFunctionBindings} from './validate_function_bindings.mjs';
const ROOT=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const hash=b=>createHash('sha256').update(b).digest('hex');
const read=p=>JSON.parse(readFileSync(p));
const require=(ok,msg)=>{if(!ok)throw Error(msg);};
const SELECT=[['A','A_SF','Current','A','TOTAL_AC_CURRENT','c7daa4fc-1cc8-4693-914a-029df95326e4','01a1dd66-ce54-4fad-abf0-c49909cc898f'],['PhV','V_SF','Voltage','V','AVERAGE_ACTIVE_PHASE_LINE_NEUTRAL','2adf1c31-a13e-4339-8436-ceb3f3878585','c86be34c-084a-4972-8b0a-977bf3175db8'],['PPV','V_SF','Voltage','V','AVERAGE_ACTIVE_PHASE_LINE_LINE','2adf1c31-a13e-4339-8436-ceb3f3878585','c86be34c-084a-4972-8b0a-977bf3175db8'],['Hz','Hz_SF','Frequency','Hz','AC_FREQUENCY','d420f5eb-54f8-4a4f-8d5e-63890090109e','587f4d71-c6ed-4436-a492-91ce0be79267']];
function binding(root){
 const bytes=readFileSync(resolve(root,'assets/bedes-electrical-binding.json')),p=JSON.parse(bytes),path='intake/public-models/sunspec/model_203.json',sourceBytes=readFileSync(resolve(root,path)),source=JSON.parse(sourceBytes),receipt=read(resolve(root,'assets/source-receipt.json'));
 const inputBytes=readFileSync(resolve(root,'assets/electrical-meter-reading.schema.json')),outputBytes=readFileSync(resolve(root,'assets/bedes-electrical-observations.schema.json')),auditBytes=readFileSync(resolve(root,'assets/bedes-attribute-map.json')),audit=JSON.parse(auditBytes);
 let count=0;const points=new Map();for(const [i,definition] of source.group.points.entries()){points.set(definition.name,{offset:count,pointer:`/group/points/${i}`,definition});count+=definition.size;}
 const selections=SELECT.map(([name,sf,metric,unit,aspect,metricOption,unitOption])=>{
  const point=points.get(name),scale=points.get(sf);
  require(point?.definition.type==='int16'&&point.definition.size===1&&point.definition.units===unit&&point.definition.sf===sf&&scale?.definition.type==='sunssf'&&scale.definition.size===1,'Unsupported electrical point definition');
  const ids={metricTerm:'a822fb91-96bd-42b5-bc5d-e8f1548dab22',metricOption,valueTerm:'5d82db1b-f138-4a97-9387-e507a1d5f557',unitTerm:'10645e3b-270a-4251-8153-36017540d539',unitOption};
  for(const [name,key] of [['Power Metric','metricTerm'],['Power Metric Value','valueTerm'],['Unit Of Measure','unitTerm']])require(audit.selectedTerms.filter(t=>t.name===name&&t.uuid===ids[key]).length===1,'Electrical BEDES term mismatch');
  for(const [term,value,id] of [['Power Metric',metric,metricOption],['Unit Of Measure',unit,unitOption]])require(audit.selectedListOptions.filter(o=>o.term===term&&o.value===value&&o.uuid===id).length===1,'Electrical BEDES option mismatch');
  return {point,scale,metric,unit,aspect,ids};
 });
 const expected={schemaVersion:'1.0.0',kind:'DRAFT_BEDES_ELECTRICAL_POINT_BINDING',modelId:203,sourcePath:path,sourceSHA256:hash(sourceBytes),modelCommit:receipt.commit,registerCount:count,byteOrder:'BIG_ENDIAN',missingInt16:32768,missingScaleFactor:32768,scaleRange:[-10,10],bedesAuditSHA256:hash(auditBytes),inputSchemaSHA256:hash(inputBytes),outputSchemaSHA256:hash(outputBytes),points:selections,sourceAuthenticated:false,normativePropertyEquivalence:false,controlAction:'DENY',behavioralCasesRun:0};
 require(isDeepStrictEqual(p,expected)&&receipt.files.find(f=>f.path===path)?.sha256===hash(sourceBytes),'Electrical binding/source/schema drift');
 require(audit.sources.bedesVersion==='2.5'&&audit.sources.buildingSyncVersion==='2.7.0'&&audit.controlAction==='DENY'&&audit.normativeIeeeIecEquivalenceVerified===false&&audit.upstreamMappingIsIndependentSemanticApproval===false,'Electrical BEDES audit scope mismatch');
 return {p,sha:hash(bytes),input:JSON.parse(inputBytes),output:JSON.parse(outputBytes)};
}
function decimal(raw,sf){const negative=raw<0,n=BigInt(Math.abs(raw));if(sf>=0)return (BigInt(raw)*10n**BigInt(sf)).toString();const s=n.toString().padStart(1-sf,'0'),v=(s.slice(0,sf)+'.'+s.slice(sf)).replace(/0+$/,'').replace(/\.$/,'');return negative?'-'+v:v;}
export function projectBedesElectrical(input,root=ROOT){
 require(input&&typeof input==='object'&&!Array.isArray(input)&&Buffer.byteLength(JSON.stringify(input))<=65536,'Electrical input bound exceeded');
 const ajv=new Ajv2020({strict:true,allErrors:true});addFormats(ajv);
 const {p,sha,input:inputSchema,output}=binding(root);require(ajv.compile(inputSchema)(input),'Invalid electrical reading contract');
 const times=[input.observedAt,input.receivedAt,input.evaluationAt].map(Date.parse);require(times.every(Number.isFinite)&&times[0]<=times[1]&&times[1]<=times[2],'Electrical timestamps out of order');
 require(Object.values(input.sourceIdentity).every(v=>v.length<=256),'Electrical identity bound exceeded');
 // Schema allowlists the projection path before any caller-supplied path is read.
 const bytes=readFileSync(resolve(root,input.sourceProjection));require(hash(bytes)===input.sourceProjectionSHA256,'Electrical projection pin mismatch');
 const projection=JSON.parse(bytes);require(validateFunctionBindings(projection,root).length===0,'Invalid electrical source projection');
 require(input.meterAssetId===projection.accounting.facilityNetMeterAssetId,'Electrical asset is not PCC Meter');
 const b=projection.bindings.find(b=>b.assetId===input.meterAssetId),functions=b?.functions.filter(f=>f.concept==='Meter'),di=b?.opcuaDITypeFacet;
 require(functions?.length===1&&di?.sourceIsAbstract===true&&di.runtimeNodeInstantiation===false,'Unsupported electrical Meter/DI binding');
 const block=Buffer.from(input.blockHex,'hex');require(block.readUInt16BE(0)===203&&block.readUInt16BE(2)===p.registerCount-2,'Electrical model ID/length mismatch');
 const observations=p.points.map(s=>{
  const rawWord=block.readUInt16BE(s.point.offset*2),scaleWord=block.readUInt16BE(s.scale.offset*2),raw=rawWord===32768?null:block.readInt16BE(s.point.offset*2),sf=scaleWord===32768?null:block.readInt16BE(s.scale.offset*2),reasons=[];
  require(sf===null||(sf>=-10&&sf<=10),'Electrical scale outside supported range');
  if(raw===null)reasons.push('POINT_NOT_IMPLEMENTED');if(sf===null)reasons.push('SCALE_NOT_IMPLEMENTED');
  if(input.quality!=='GOOD')reasons.push('SOURCE_QUALITY_NOT_GOOD');if(times[2]-times[0]>input.maxAgeMs)reasons.push('STALE_READING');
  if(raw!==null&&raw<0&&s.metric!=='Current')reasons.push('NEGATIVE_MAGNITUDE');
  return {pointName:s.point.definition.name,aspect:s.aspect,metric:s.metric,unit:s.unit,bedesIdentifiers:{...s.ids},rawValue:raw,scaleExponent:sf,value:reasons.length?null:decimal(raw,sf),dataEligible:!reasons.length,reasons};
 });
 const result={...structuredClone(input),kind:'SYNTHETIC_BEDES_ELECTRICAL_OBSERVATIONS',bindingProfileSHA256:sha,modelSourceSHA256:p.sourceSHA256,registerBlockSHA256:hash(block),functionProjectionId:functions[0].projectionId,sourceQuality:input.quality,opcuaDIFacet:{sourceClassId:di.sourceClassId,sourceIsAbstract:true,runtimeNodeInstantiation:false},observations,allDataEligible:observations.every(o=>o.dataEligible),sourceAuthenticated:false,nativeSourceWritten:false,normativePropertyEquivalence:false};delete result.blockHex;delete result.quality;
 require(ajv.compile(output)(result),'Generated electrical observations violate contract');return result;
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 try{require(process.argv.length===3,'Usage: node tools/project_bedes_electrical.mjs <reading.json>');const bytes=readFileSync(resolve(process.argv[2]));require(bytes.length<=65536,'Electrical file bound exceeded');console.log(JSON.stringify(projectBedesElectrical(JSON.parse(bytes)),null,2));}
 catch(e){console.error(e.message);process.exitCode=1;}
}
