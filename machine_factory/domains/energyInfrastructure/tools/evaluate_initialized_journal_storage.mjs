/** Source-bound initialized device/accounting composition; no operational authority. */
import {isDeepStrictEqual} from 'node:util';
import {StorageExecutionJournal} from './storage_execution_journal.mjs';
import {StorageComponentSimulator} from './simulate_storage_component.mjs';
import {evaluateRequestedJournalCarbonLedger} from './evaluate_carbon_ledger.mjs';
import {evaluateJournalStorage,POLICY as ENERGY_POLICY} from './evaluate_journal_storage.mjs';
const require=(x,m)=>{if(!x)throw Error(m);};
const rat=(n,d=1n)=>{require(n>=0n&&d>0n,'Invalid initialized allocation rational');let a=n,b=d;while(b){const x=a%b;a=b;b=x;}return [n/(a||1n),d/(a||1n)];};
const parse=s=>{require(typeof s==='string'&&/^(0|[1-9]\d{0,6})(\.\d{1,6})?$/.test(s),'Bounded initialized allocation decimal required');const [a,b='']=s.split('.');return rat(BigInt(a+b),10n**BigInt(b.length));};
const decode=x=>rat(BigInt(x.numerator),BigInt(x.denominator));
const encode=x=>({numerator:x[0].toString(),denominator:x[1].toString()});
const add=(a,b)=>rat(a[0]*b[1]+b[0]*a[1],a[1]*b[1]);
const sub=(a,b)=>rat(a[0]*b[1]-b[0]*a[1],a[1]*b[1]);
const mul=(a,b)=>rat(a[0]*b[0],a[1]*b[1]);
const div=(a,b)=>rat(a[0]*b[1],a[1]*b[0]);
export function evaluateInitializedJournalStorage(input,root){
 require(input&&isDeepStrictEqual(Object.keys(input).sort(),'kind carbonLedger factorRequest controlAction engineeringReview'.split(' ').sort())&&input.kind==='TEST_ONLY_INITIALIZED_JOURNAL_STORAGE_ALLOCATION'&&input.controlAction==='DENY'&&input.engineeringReview==='PENDING','Unsupported initialized allocation scope/claims');
 const carbon=evaluateRequestedJournalCarbonLedger(input.carbonLedger,input.factorRequest,root);require(carbon.eligible,'Eligible request-bound synthetic factors required; no zero substitution');
 const journal=StorageExecutionJournal.restore(input.carbonLedger.journal,root).export();
 require(journal.schemaVersion==='1.1.0'&&journal.initialization,'Replay-bound device initialization required');
 const opening=new StorageComponentSimulator(root,journal.runId,journal.initialization).observe();
 const proof=opening.openingInitialization;require(proof?.historyReplayed===true&&isDeepStrictEqual(parse(proof.storedEnergyKWh),parse(opening.storedEnergyKWh)),'Device/accounting opening mismatch');
 const energy=evaluateJournalStorage({schemaVersion:'1.0.0',kind:'SYNTHETIC_JOURNAL_STORAGE_RECONCILIATION',carbonLedger:input.carbonLedger,accountingPolicy:ENERGY_POLICY,accountingUse:'RETROSPECTIVE_ONLY',engineeringReview:'PENDING',controlAction:'DENY',behavioralCasesRun:0},root);
 const initial=parse(proof.carriedGCO2e);let carried=initial,charged=rat(0n),delivered=rat(0n);const steps=[];
 for(const s of energy.steps){
  const gain=decode(s.chargeInputAcKWh),out=decode(s.deliveredAcKWh);let newMass=rat(0n),allocated=rat(0n);
  if(gain[0]){newMass=decode(s.newChargeAllocatedGCO2e);carried=add(carried,newMass);charged=add(charged,newMass);}
  else if(out[0]){const before=decode(s.storedBeforeKWh),removed=sub(before,decode(s.storedAfterKWh));allocated=mul(carried,div(removed,before));carried=sub(carried,allocated);delivered=add(delivered,allocated);}
  steps.push({...s,newChargeAllocatedGCO2e:encode(newMass),deliveredAllocatedGCO2e:encode(allocated),remainingCarriedGCO2e:encode(carried)});
 }
 require(isDeepStrictEqual(add(initial,charged),add(delivered,carried)),'Initialized carried carbon conservation failed');
 return {verificationType:'TEST_ONLY_REPLAY_BOUND_DEVICE_AND_CARBON_COMPOSITION',journalHeadSHA256:journal.headSHA256,
  openingInitialization:proof,openingStoredKWh:energy.openingStoredKWh,openingCarriedGCO2e:encode(initial),steps,
  lastAppliedStoredKWh:energy.lastAppliedStoredKWh,deliveredAcKWh:energy.deliveredAcKWh,chargedInputAcKWh:energy.chargedInputAcKWh,
  chargeConversionLossKWh:energy.chargeConversionLossKWh,dischargeConversionLossKWh:energy.dischargeConversionLossKWh,
  newChargeAllocatedGCO2e:encode(charged),deliveredAllocatedGCO2e:encode(delivered),remainingCarriedGCO2e:encode(carried),
  deliveredIntensityGCO2ePerKWh:decode(energy.deliveredAcKWh)[0]?encode(div(delivered,decode(energy.deliveredAcKWh))):null,
  accountingUse:'RETROSPECTIVE_ONLY',lastAppliedObservedAt:energy.lastAppliedObservedAt,currentObservedStoredKWh:energy.currentObservedStoredKWh,currentObservationQuality:energy.currentObservationQuality,carriedInventoryStatus:'HISTORICAL_ALLOCATION_NOT_LIVE_SENSING',
  sourceImportAccounting:carbon,simulatedDeviceOpeningBound:true,energyAllocationConserved:true,carriedEmissionsConserved:true,
  additionalInventoryEmissions:false,idleSelfDischargeModelled:false,authenticatedOpeningHandoff:false,
  engineeringReview:'PENDING',physicalCertification:false,operationallyAuthorized:false,domainAdmission:false,behavioralCasesRun:0,controlAction:'DENY'};
}
