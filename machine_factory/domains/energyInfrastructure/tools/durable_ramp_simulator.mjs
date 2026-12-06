/** TEST_ONLY exact dynamic plant, reconstructed by the normal durable journal. */
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {createHash} from 'node:crypto';
import {isDeepStrictEqual} from 'node:util';
import {StorageComponentSimulator} from './simulate_storage_component.mjs';
import {simulate} from './simulate_ac01_ramp.mjs';
import {decodeSunSpecPower} from './decode_sunspec_power.mjs';
import {decodeMeterEnergy,evaluateMeterInterval} from './evaluate_meter_interval.mjs';
const require=(ok,msg)=>{if(!ok)throw Error(msg);};
const hash=x=>createHash('sha256').update(x).digest('hex');
const canonical=x=>Array.isArray(x)?'['+x.map(canonical).join(',')+']':x!==null&&typeof x==='object'?'{'+Object.keys(x).sort().map(k=>JSON.stringify(k)+':'+canonical(x[k])).join(',')+'}':JSON.stringify(x);
const D=7200000000n; // exact energy ticks per kWh for this fixed 250 ms profile
const fraction=n=>({numerator:n.toString(),denominator:D.toString()});
const decimal=n=>{const micro=n*1000000n/D;return `${micro/1000000n}.${String(micro%1000000n).padStart(6,'0')}`;};
const fields=(o,list)=>o&&isDeepStrictEqual(Object.keys(o).sort(),list.split(' ').sort());
const SCOPE={simulationOnly:true,controlAction:'DENY',behavioralCasesRun:0,carriedCarbonGCO2e:null};

export class DurableRampSimulator {
 #root;#base;#trace;#profile;#schedule;#run;#time;#step=0;#offset=0;#faults=new Set();#receipts=new Map();
 #energy;#imports;#exports;#charged=0n;#discharged=0n;#loss=0n;#previous=-4000;
 constructor(root,runId,selector){
  require(fields(selector,'kind opening responseProfileSHA256')&&selector.kind==='TEST_ONLY_DURABLE_AC01_RAMP_INITIALIZATION','Explicit dynamic initialization required');
  const raw=readFileSync(resolve(root,'assets/ac01-ramp-profile.json'));this.#profile=JSON.parse(raw);
  require(hash(raw)===selector.responseProfileSHA256&&this.#profile.engineeringReview==='PENDING','Dynamic response profile differs');
  for(const [name,sha] of Object.entries(this.#profile.sourcePins))require(hash(readFileSync(resolve(root,name)))===sha,'Dynamic profile input changed');
  this.#root=root;this.#run=runId;
  this.#base=new StorageComponentSimulator(root,runId,selector.opening).observe();
  this.#schedule=JSON.parse(readFileSync(resolve(root,'assets/ac01-dispatch-scenario.json'))).schedule;
  this.#trace=simulate(this.#schedule.map(r=>Number(r.storagePowerKw)*1000));
  this.#time=Date.parse(this.#base.observedAt);this.#energy=36n*D/10n;
  this.#imports=BigInt(this.#base.energy.rawImported)*72000n;this.#exports=BigInt(this.#base.energy.rawExported)*72000n;
  require(this.observe().blockHex===this.#base.blockHex,'Dynamic opening meter differs');
 }
 #fresh(){return this.#offset+1000<=2000;}
 #state(){return {storedEnergyKWh:fraction(this.#energy),importedKWh:fraction(this.#imports),exportedKWh:fraction(this.#exports),
  chargedInputKWh:fraction(this.#charged),dischargedOutputKWh:fraction(this.#discharged),conversionLossKWh:fraction(this.#loss)};}
 #wire(power,imports,exports,unknown=false){
  const block=Buffer.from(this.#base.blockHex,'hex');
  const p=JSON.parse(readFileSync(resolve(this.#root,'assets/sunspec-power-profile.json'))).models.find(x=>x.modelId===203);
  const e=JSON.parse(readFileSync(resolve(this.#root,'assets/meter-energy-profile.json')));
  block.writeInt16BE(unknown?-32768:power,p.powerOffset*2);block.writeInt16BE(unknown?-32768:0,p.scaleOffset*2);
  for(const [key,value] of [['TotWhImp',imports],['TotWhExp',exports]]){
   const raw=value/72000n;require(raw>0n&&raw<=0xffffffffn,'Dynamic meter overflow; no rollover guess');
   block.writeUInt32BE(unknown?0:Number(raw),e.points[key].offset*2);
  }
  block.writeInt16BE(unknown?-32768:-2,e.points.TotWh_SF.offset*2);
  const blockHex=block.toString('hex');return {blockHex,power:decodeSunSpecPower(203,blockHex,this.#root),energy:decodeMeterEnergy(blockHex,this.#root)};
 }
 observe(){
  const unknown=this.#faults.has('TELEMETRY_UNKNOWN')||!this.#fresh();
  return {...structuredClone(this.#base),...SCOPE,...this.#wire(2000-this.#previous,this.#imports,this.#exports,unknown),
   provenance:{...this.#base.provenance,version:'energy-durable-ramp/1.0.0',responseImplementationSHA256:hash(readFileSync(resolve(this.#root,'tools/durable_ramp_simulator.mjs'))),responseProfileSHA256:hash(readFileSync(resolve(this.#root,'assets/ac01-ramp-profile.json')))},
   responseModel:'TEST_ONLY_CONTINUOUS_SLEW',meterQuantization:'FLOOR_CUMULATIVE_0.01_WH',energyDisplayQuantization:'FLOOR_0.000001_KWH',
   exactDynamicState:this.#state(),storedEnergyKWh:unknown?null:decimal(this.#energy),stateRevision:`sim.${this.#step}`,
   observedAt:new Date(this.#time).toISOString(),receivedAt:new Date(this.#time+100).toISOString(),evaluationAt:new Date(this.#time+this.#offset+1000).toISOString(),
   stateAgeMs:this.#offset+1000,stateFresh:this.#fresh(),faults:[...this.#faults].sort(),
   dataExclusionReasons:[...(!this.#fresh()?['STALE_STATE']:[]),...(this.#faults.has('TELEMETRY_UNKNOWN')?['TELEMETRY_UNKNOWN']:[])],
   riskDisposition:this.#faults.has('RISK_UNKNOWN')?'UNKNOWN':'CLEAR'};
 }
 stateToken(){const observation=this.observe(),sourceManifestSHA256=hash(readFileSync(resolve(this.#root,'asset-manifest.json')));
  return {simulationRunId:this.#run,stateRevision:observation.stateRevision,sourceManifestSHA256,expectedStateSHA256:hash(canonical({observation,sourceManifestSHA256})),simulationOnly:true,controlAction:'DENY'};}
 step(command){
  require(fields(command,'id storagePowerKw expectedStateSHA256'),'Explicit state-bound dynamic command required');
  const intent=canonical(command);
  if(this.#receipts.has(command.id)){const old=this.#receipts.get(command.id);require(old.intent===intent,'Conflicting dynamic replay');return {...structuredClone(old.receipt),replayed:true};}
  const row=this.#schedule[this.#step];require(row&&command.id===row.id&&command.storagePowerKw===row.storagePowerKw,'Exact dynamic command ordinal/target required');
  const before=this.observe(),actual=this.stateToken().expectedStateSHA256;
  const reasons=[];if(command.expectedStateSHA256!==actual)reasons.push('EXPECTED_STATE_CHANGED');
  if(!this.#fresh()||this.#faults.size)reasons.push('DYNAMIC_STATE_NOT_USABLE');
  const trace=structuredClone(this.#trace.intervals[this.#step]);let meterInterval=null;const dynamicSamples=[];
  let energy=this.#energy,imports=this.#imports,exports=this.#exports,charged=this.#charged,discharged=this.#discharged,loss=this.#loss;
  const sample=(r)=>({elapsedMs:r.elapsedMs,storagePowerW:r.storagePowerW,pccPowerW:r.pccPowerW,
   exactStoredEnergyKWh:fraction(energy),exactImportedKWh:fraction(imports),exactExportedKWh:fraction(exports),
   protectionStoredEnergyKWh:decimal(energy),...this.#wire(r.pccPowerW,imports,exports)});
  if(!reasons.length){
   dynamicSamples.push(sample(trace.samples[0]));
   for(let i=1;i<trace.samples.length;i++){
    const a=trace.samples[i-1],b=trace.samples[i],dt=BigInt(b.elapsedMs-a.elapsedMs);
    require(Number.isSafeInteger(a.storagePowerW)&&Number.isSafeInteger(b.storagePowerW),'Exact dynamic watts required');
    require(a.storagePowerW*b.storagePowerW>=0&&a.pccPowerW*b.pccPowerW>=0,'Unsplit dynamic zero crossing');
    const storageArea=(BigInt(a.storagePowerW)+BigInt(b.storagePowerW))*dt/2n;
    const gridArea=(BigInt(a.pccPowerW)+BigInt(b.pccPowerW))*dt/2n;
    if(storageArea<0n){require((-storageArea*9n)%5n===0n,'Unsupported exact charge resolution');const stored=-storageArea*9n/5n;charged-=storageArea*2n;energy+=stored;loss+=-storageArea*2n-stored;}
    else {require((storageArea*5n)%2n===0n,'Unsupported exact discharge resolution');const depleted=storageArea*5n/2n;discharged+=storageArea*2n;energy-=depleted;loss+=depleted-storageArea*2n;}
    if(gridArea>=0n)imports+=gridArea*2n;else exports-=gridArea*2n;
    require(energy>=3n*D&&energy<=10n*D&&Math.abs(b.storagePowerW)<=4000&&b.pccPowerW>=-2000&&b.pccPowerW<=6000,'Dynamic trajectory exceeds exact envelope');
    dynamicSamples.push(sample(b));
   }
   const endpoint=(blockHex,t)=>({observedAt:new Date(t).toISOString(),receivedAt:new Date(t+100).toISOString(),counterEpochId:this.#run,sourceIdentity:{sourceSystemId:'synthetic.storage.component',namespaceUri:'urn:energy:synthetic:sunspec',identifier:'REF01.pcc.203'},quality:'GOOD',blockHex});
   const template=JSON.parse(readFileSync(resolve(this.#root,'assets/storage-proposal-screen.json')));
   const input={schemaVersion:'1.0.0',kind:'SYNTHETIC_METER_ENERGY_INTERVAL',sourceProjection:template.sourceProjection,sourceProjectionSHA256:template.sourceProjectionSHA256,meterAssetId:'fixture.meter',boundaryId:'FACILITY_PCC',modelId:203,
    start:endpoint(before.blockHex,this.#time),end:endpoint(dynamicSamples.at(-1).blockHex,this.#time+900000),evaluationAt:new Date(this.#time+901000).toISOString(),maxAgeMs:2000,maxIntervalMs:900000,synthetic:true,engineeringReview:'PENDING',controlAction:'DENY',behavioralCasesRun:0};
   meterInterval={input,result:evaluateMeterInterval(input,this.#root)};require(meterInterval.result.eligible,'Dynamic meter interval refused');
   this.#energy=energy;this.#imports=imports;this.#exports=exports;this.#charged=charged;this.#discharged=discharged;this.#loss=loss;
   this.#previous=Number(row.storagePowerKw)*1000;this.#step++;this.#time+=900000;
  }
  const receipt={...SCOPE,id:command.id,applied:!reasons.length,replayed:false,stateBinding:{mode:'EXPECTED_STATE_SNAPSHOT',expectedSHA256:command.expectedStateSHA256,evaluatedSHA256:actual,matched:command.expectedStateSHA256===actual},
   screen:{kind:'TEST_ONLY_EXACT_DYNAMIC_ENVELOPE',eligibleForFurtherSimulation:!reasons.length,reasons},meterInterval,rampTrace:trace,dynamicSamples,observation:this.observe()};
  this.#receipts.set(command.id,{intent,receipt:structuredClone(receipt)});return receipt;
 }
 injectFault(fault){require(['TELEMETRY_UNKNOWN','PROTECTION_BLOCKED','RISK_UNKNOWN'].includes(fault),'Unsupported dynamic fault');this.#faults.add(fault);return this.observe();}
 advanceEvaluationClock(delta){require(Number.isSafeInteger(delta)&&delta>0&&this.#offset+delta<=3600000,'Invalid dynamic evaluation clock');this.#offset+=delta;return {...SCOPE,observation:this.observe()};}
 applyRiskAssessment(){throw Error('Dynamic risk assessment requires a separate qualified integration');}
}
