/** TEST_ONLY exact two-zone held-power simulation and distinct boundary accounting. */
import {isDeepStrictEqual} from 'node:util';
const need=(ok,message)=>{if(!ok)throw Error(message);};
const keys=(o,s)=>o&&typeof o==='object'&&!Array.isArray(o)&&isDeepStrictEqual(Object.keys(o).sort(),s.split(' ').sort());
const q=(n,d=1n)=>{let a=n<0n?-n:n,b=d;while(b){const t=a%b;a=b;b=t;}return [n/(a||1n),d/(a||1n)];};
const decimal=s=>{need(typeof s==='string'&&/^(0|[1-9]\d{0,5})(\.\d{1,6})?$/.test(s),'Bounded nonnegative boundary decimal required');const [a,b='']=s.split('.');return q(BigInt(a+b),10n**BigInt(b.length));};
const add=(a,b)=>q(a[0]*b[1]+b[0]*a[1],a[1]*b[1]);
const mul=(a,b)=>q(a[0]*b[0],a[1]*b[1]);
const divide=(a,b)=>{need(b[0]>0n,'Zero boundary denominator');return q(a[0]*b[1],a[1]*b[0]);};
const equal=(a,b)=>a[0]*b[1]===b[0]*a[1];
const encode=a=>({numerator:a[0].toString(),denominator:a[1].toString()});
export function evaluateBoundaryFlows(input){
 need(keys(input,'kind modelVersion intervalStart intervalEnd evaluationAt basis rights quality sourceZone sinkZone transferKw storagePresent lossesPresent genericAssumptions parameterReview controlAction'),'Unsupported boundary scenario fields');
 need(input.kind==='TEST_ONLY_TWO_ZONE_HELD_POWER_SCENARIO'&&input.modelVersion==='boundary.flow.v1'&&input.basis==='SYNTHETIC_CO2E_DIRECT_ATTRIBUTIONAL_AVERAGE_LOCATION'&&input.rights==='SYNTHETIC_FIXTURE_ONLY'&&input.quality==='GOOD'&&input.parameterReview==='PENDING'&&input.controlAction==='DENY','Unqualified boundary source/basis/rights');
 need(input.storagePresent===false&&input.lossesPresent===false,'Unsupported storage/loss boundary model');
 for(const field of ['intervalStart','intervalEnd','evaluationAt'])need(typeof input[field]==='string'&&/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$/.test(input[field])&&new Date(input[field]).toISOString()===input[field],'Invalid boundary clock');
 const start=Date.parse(input.intervalStart),end=Date.parse(input.intervalEnd),at=Date.parse(input.evaluationAt);
 need(end-start===3600000&&at>=end&&at-end<=2000,'Unsupported boundary step/freshness');
 const zones=[input.sourceZone,input.sinkZone];
 for(const zone of zones)need(keys(zone,'id generationKw consumptionKw productionFactorGCO2ePerKWh')&&typeof zone.id==='string'&&/^SYNTHETIC_[AB]$/.test(zone.id),'Invalid boundary zone');
 need(zones[0].id==='SYNTHETIC_A'&&zones[1].id==='SYNTHETIC_B','Wrong/duplicate topology identity');
 const dt=q(BigInt(end-start),3600000n),transfer=mul(decimal(input.transferKw),dt);
 const readings=zones.map(z=>({id:z.id,generation:mul(decimal(z.generationKw),dt),consumption:mul(decimal(z.consumptionKw),dt),factor:decimal(z.productionFactorGCO2ePerKWh)}));
 const [a,b]=readings;
 need(equal(a.generation,add(a.consumption,transfer))&&equal(add(b.generation,transfer),b.consumption),'Simulated boundary power/energy imbalance');
 const emittedA=mul(a.generation,a.factor),emittedB=mul(b.generation,b.factor),transferred=mul(transfer,a.factor);
 const consumedA=mul(a.consumption,a.factor),consumedB=add(emittedB,transferred);
 need(equal(add(emittedA,emittedB),add(consumedA,consumedB)),'Boundary carbon allocation imbalance');
 const result=readings.map((z,i)=>({zoneId:z.id,production:{energyKWh:encode(z.generation),emissionsGCO2e:encode(i===0?emittedA:emittedB),intensityGCO2ePerKWh:z.generation[0]===0n?null:encode(z.factor),intensityStatus:z.generation[0]===0n?'UNDEFINED_ZERO_GENERATION':'EXACT_SYNTHETIC_RATIO'},consumption:{energyKWh:encode(z.consumption),emissionsGCO2e:encode(i===0?consumedA:consumedB),intensityGCO2ePerKWh:z.consumption[0]===0n?null:encode(divide(i===0?consumedA:consumedB,z.consumption)),intensityStatus:z.consumption[0]===0n?'UNDEFINED_ZERO_CONSUMPTION':'EXACT_SYNTHETIC_RATIO'},flow:{direction:i===0?'EXPORT':'IMPORT',energyKWh:encode(transfer),sourceZoneId:a.id,sourceProductionFactor:encode(a.factor),carriedEmissionsGCO2e:encode(transferred)}}));
 return {kind:'TEST_ONLY_DISTINCT_BOUNDARY_ACCOUNTING',modelVersion:input.modelVersion,intervalStart:input.intervalStart,intervalEnd:input.intervalEnd,zones:result,totalProductionEmissionsGCO2e:encode(add(emittedA,emittedB)),totalConsumptionEmissionsGCO2e:encode(add(consumedA,consumedB)),energyAndCarbonConserved:true,sourceAssetRoles:['FSGIM Generator project projection','FSGIM Meter project projection','FSGIM Load project projection'],simulationOnly:true,providerQualified:false,independentReview:'PENDING',controlAction:'DENY',fullAcceptanceCasesRun:0};
}
