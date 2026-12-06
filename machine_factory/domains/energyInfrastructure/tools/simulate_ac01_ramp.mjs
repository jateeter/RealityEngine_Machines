#!/usr/bin/env node
/** Offline time-domain actuator surrogate; no command gateway or electrical model. */
import {readFileSync} from 'node:fs';
import {dirname,resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
const root=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const require=(ok,message)=>{if(!ok)throw Error(message);};
const profile=JSON.parse(readFileSync(resolve(root,'assets/ac01-ramp-profile.json')));
const scenario=JSON.parse(readFileSync(resolve(root,'assets/ac01-dispatch-scenario.json')));

// Split a linear segment at zero before integrating each directional quantity.
// This implementation uses sampled trapezoids; Python checks analytical segments.
function signedAreas(a,b,seconds){
 if(a>=0&&b>=0)return [(a+b)*seconds/2,0];
 if(a<=0&&b<=0)return [0,-(a+b)*seconds/2];
 const crossing=seconds*Math.abs(a)/(Math.abs(a)+Math.abs(b));
 const first=Math.abs(a)*crossing/2,second=Math.abs(b)*(seconds-crossing)/2;
 return a>0?[first,second]:[second,first];
}

export function simulate(targets){
 require(Array.isArray(targets)&&targets.length===5&&targets.every((p,i)=>Number.isSafeInteger(p)&&p===Number(scenario.schedule[i].storagePowerKw)*1000),'Exact five pinned command targets required');
 require(profile.kind==='TEST_ONLY_GENERIC_AC01_SLEW_RESPONSE_PROFILE'&&profile.engineeringReview==='PENDING'&&profile.controlAction==='DENY','Explicit unreviewed TEST_ONLY response profile required');
 const step=profile.samplePeriodMs,window=profile.observationWindowMs,duration=profile.intervalDurationMs;
 require(step===250&&window===5000&&duration===900000&&profile.responseDelayMs===500&&profile.slewRateWPerSecond===1000,'Unsupported unreviewed response parameters');
 let power=Number(scenario.parameters.previousStorageKw)*1000,energy=Number(scenario.parameters.openingStoredKWh);
 let imported=0,exported=0,charged=0,discharged=0,loss=0;
 const base=(Number(scenario.parameters.criticalDemandKw)+Number(scenario.parameters.otherDemandKw)-Number(scenario.parameters.pvGenerationKw))*1000;
 const etaCharge=Number(scenario.parameters.chargeEfficiency),etaDischarge=Number(scenario.parameters.dischargeEfficiency);
 const intervals=[];
 for(let ordinal=0;ordinal<targets.length;ordinal++){
  const target=targets[ordinal],openingPower=power,openingEnergy=energy;
  const samples=[{elapsedMs:0,storagePowerW:power,pccPowerW:base-power,storedEnergyKWh:energy,importedKWh:imported,exportedKWh:exported,chargedInputKWh:charged,dischargedOutputKWh:discharged,conversionLossKWh:loss}];
  let previousTime=0;
  for(const t of [...Array.from({length:window/step},(_,i)=>(i+1)*step),duration]){
   const dt=(t-previousTime)/1000;
   const active=Math.max(0,t-profile.responseDelayMs)-Math.max(0,previousTime-profile.responseDelayMs);
   const change=Math.min(Math.abs(target-power),profile.slewRateWPerSecond*active/1000);
   const next=power+Math.sign(target-power)*change;
   // The compressed tail is permitted only after reaching the exact setpoint.
   require(t<=window||power===target,'Response did not settle before compressed hold');
   const [outWSeconds,inWSeconds]=signedAreas(power,next,dt);
   const [importWSeconds,exportWSeconds]=signedAreas(base-power,base-next,dt);
   const charge=inWSeconds/3600000,discharge=outWSeconds/3600000;
   charged+=charge;discharged+=discharge;imported+=importWSeconds/3600000;exported+=exportWSeconds/3600000;
   energy+=charge*etaCharge-discharge/etaDischarge;
   loss+=charge*(1-etaCharge)+discharge*(1/etaDischarge-1);
   power=next;previousTime=t;
   samples.push({elapsedMs:t,storagePowerW:power,pccPowerW:base-power,storedEnergyKWh:energy,importedKWh:imported,exportedKWh:exported,chargedInputKWh:charged,dischargedOutputKWh:discharged,conversionLossKWh:loss});
  }
  intervals.push({step:ordinal,targetPowerW:target,openingPowerW:openingPower,openingStoredEnergyKWh:openingEnergy,samples});
 }
 return {kind:'TEST_ONLY_AC01_TIME_DOMAIN_RAMP_TRACE',simulationOnly:true,operationallyAuthorized:false,controlAction:'DENY',completeCaseExecuted:false,domainAdmission:false,intervals,
  totals:{importedKWh:imported,exportedKWh:exported,chargedInputKWh:charged,dischargedOutputKWh:discharged,conversionLossKWh:loss,closingStoredKWh:energy}};
}

if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 const raw=readFileSync(0,'utf8');require(Buffer.byteLength(raw)<=4096,'Ramp input exceeds bound');
 const input=JSON.parse(raw);require(Object.keys(input).join(',')==='targetsW','Only fixed target replay accepted');
 console.log(JSON.stringify(simulate(input.targetsW)));
}
