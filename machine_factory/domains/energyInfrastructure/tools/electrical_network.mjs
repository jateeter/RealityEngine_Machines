/** Balanced RMS-envelope RC network; declared generic fidelity, not physical proof. */
const require=(ok,msg)=>{if(!ok)throw Error(msg);};
export const equilibrium=(demand,p)=>{
 const r=p.lineResistancePerPhaseOhm/3,disc=p.gridPhaseVoltageV**2-4*r*demand;
 require(disc>0,'No stable high-voltage electrical equilibrium');
 return (p.gridPhaseVoltageV+Math.sqrt(disc))/2;
};
const powerAt=(samples,t)=>{
 for(let i=1;i<samples.length;i++)if(t<=samples[i].elapsedMs){const a=samples[i-1],b=samples[i];return a.storagePowerW+(b.storagePowerW-a.storagePowerW)*(t-a.elapsedMs)/(b.elapsedMs-a.elapsedMs);}
 return samples.at(-1).storagePowerW;
};
const gridPower=(v,p)=>3*v*(p.gridPhaseVoltageV-v)/p.lineResistancePerPhaseOhm;
const cap=(v,p)=>p.equivalentBusCapacitanceF*v*v/2;
function rk4(v,t,h,samples,p){
 const f=(x,at)=>(gridPower(x,p)+p.pvPowerW+powerAt(samples,at)-p.criticalDemandW-p.otherDemandW)/(p.equivalentBusCapacitanceF*x);
 const k1=f(v,t),k2=f(v+k1*h/2,t+h*500),k3=f(v+k2*h/2,t+h*500),k4=f(v+k3*h,t+h*1000);
 return v+h*(k1+2*k2+2*k3+k4)/6;
}
function area(a,b,dt){
 if(a>=0&&b>=0)return [(a+b)*dt/2,0];
 if(a<=0&&b<=0)return [0,-(a+b)*dt/2];
 const split=dt*Math.abs(a)/(Math.abs(a)+Math.abs(b));
 return a>0?[a*split/2,-b*(dt-split)/2]:[b*(dt-split)/2,-a*split/2];
}
export function simulateNetwork(intervals,p){
 require(p.kind==='TEST_ONLY_BALANCED_RMS_RC_PCC_NETWORK'&&p.engineeringReview==='PENDING'&&p.integrationStepMs===1&&p.transientWindowMs===5000,'Explicit unreviewed electrical profile required');
 let v=equilibrium(6000,p),imports=0,exports=0,lineLoss=0;const rows=[];
 for(const interval of intervals){
  const samples=interval.samples,readings=[];let previousGrid=gridPower(v,p),t=0;
  const reading=at=>({elapsedMs:at,storagePowerW:powerAt(samples,at),phaseVoltageV:v,lineVoltageV:Math.sqrt(3)*v,frequencyHz:p.gridFrequencyHz,
    pccPowerW:gridPower(v,p),lineCurrentA:Math.abs(p.gridPhaseVoltageV-v)/p.lineResistancePerPhaseOhm,
    importedKWh:imports/3600000,exportedKWh:exports/3600000,lineLossJ:lineLoss,
    capacitorEnergyJ:cap(v,p),pccPosition:'CLOSED',seriesPosition:'CLOSED',effectiveIsolation:'CLOSED'});
  readings.push(reading(0));
  for(t=1;t<=5000;t++){
   const next=rk4(v,t-1,0.001,samples,p),pg=gridPower(next,p),[imp,exp]=area(previousGrid,pg,0.001);
   imports+=imp;exports+=exp;
   lineLoss+=((p.gridPhaseVoltageV-v)**2+(p.gridPhaseVoltageV-next)**2)/(2*(p.lineResistancePerPhaseOhm/3))*0.001;
   v=next;previousGrid=pg;
   if(t%250===0)readings.push(reading(t));
  }
  const demand=2000-interval.targetPowerW,settled=equilibrium(demand,p);
  require(Math.abs(v-settled)<=p.settledVoltageToleranceV,'Electrical network did not settle before compressed hold');
  v=settled;const hold=895;
  imports+=Math.max(demand,0)*hold;exports+=Math.max(-demand,0)*hold;
  lineLoss+=(p.gridPhaseVoltageV-v)**2/(p.lineResistancePerPhaseOhm/3)*hold;
  readings.push(reading(900000));rows.push({step:interval.step,samples:readings});
 }
 return {kind:'TEST_ONLY_BALANCED_RMS_RC_TRACE',rows,totals:{importedKWh:imports/3600000,exportedKWh:exports/3600000,lineLossJ:lineLoss},final:rows.at(-1).samples.at(-1)};
}

export function frequencyFault(state,p,durationMs=100,gridHz=61){
 require(durationMs===100&&gridHz===61,'Only declared frequency-step fixture supported');
 return {...state,elapsedMs:state.elapsedMs+durationMs,frequencyHz:gridHz+(state.frequencyHz-gridHz)*Math.exp(-durationMs/1000/p.pllTimeConstantSeconds),
  importedKWh:state.importedKWh+Math.max(state.pccPowerW,0)*durationMs/3600000000,
  exportedKWh:state.exportedKWh+Math.max(-state.pccPowerW,0)*durationMs/3600000000,
  gridFrequencyHz:gridHz,faultKind:'DECLARED_GRID_FREQUENCY_STEP'};
}

export function protectionTrip(state,p,stuck=false){
 let v=state.phaseVoltageV,imp=state.importedKWh,exp=state.exportedKWh,unserved=0;const readings=[];
 for(let t=0;t<=p.postTripObservationMs;t++){
  const pole=t>=p.openLatencyMs&&!stuck?'OPEN':'CLOSED';
  const series=t>=p.seriesProtectionOpenLatencyMs?'OPEN':'CLOSED';
  const connected=pole==='CLOSED'&&series==='CLOSED';
  const pg=connected?gridPower(v,p):0;
  const served=v>p.underVoltageLoadCutoffV?p.criticalDemandW+p.otherDemandW:0;
  if(t%10===0||t===p.seriesProtectionOpenLatencyMs)readings.push({elapsedMs:t,phaseVoltageV:v,pccPowerW:pg,pccPosition:pole,seriesPosition:series,
   effectiveIsolation:connected?'CLOSED':'OPEN',frequencyHz:connected?state.frequencyHz:null,storagePowerW:0,criticalServedW:served? p.criticalDemandW:0,
   importedKWh:imp,exportedKWh:exp,unservedEnergyWh:unserved});
  if(t===p.postTripObservationMs)break;
  if(connected){imp+=Math.max(pg,0)/3600000000;exp+=Math.max(-pg,0)/3600000000;}
  else {
   // Constant-power discharge until undervoltage load release; residual voltage
   // thereafter decays through a declared 1 kohm passive bleeder.
   const e=cap(v,p),cut=cap(p.underVoltageLoadCutoffV,p);
   v=served?Math.sqrt(2*Math.max(cut,e-served*0.001)/p.equivalentBusCapacitanceF):v*Math.exp(-0.001/(p.bleederResistanceOhm*p.equivalentBusCapacitanceF));
  }
  unserved+=(p.criticalDemandW+p.otherDemandW-served)/3600000;
 }
 return {kind:'TEST_ONLY_ELECTRICALLY_COUPLED_TRIP',readings,final:readings.at(-1),mechanicalFault:stuck?'STUCK_CLOSED':null,
  independentSeriesIsolation:true,physicalOperationPerformed:false,serviceContinuityInferred:false};
}
