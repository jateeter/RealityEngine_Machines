#!/usr/bin/env node
/** Actual simulator journal and accounting implementation; no unit-test runner. */
import {readFileSync} from 'node:fs';
import {buildBoundStorageAllocationInput} from './run_bound_storage_opening.mjs';
import {evaluateInitializedJournalStorage} from './evaluate_initialized_journal_storage.mjs';
import {evaluateBoundaryFlows} from './evaluate_boundary_flows.mjs';
import {StorageExecutionJournal} from './storage_execution_journal.mjs';
import {buildJournalCarbonScenario} from './run_journal_carbon_scenario.mjs';
import {evaluateRequestedJournalCarbonLedger,createSyntheticFactorRequest} from './evaluate_carbon_ledger.mjs';
const request=JSON.parse(readFileSync(0,'utf8'));
try {
 if(request.operation==='BUILD_INITIALIZED'){
  console.log(JSON.stringify({ok:true,input:buildBoundStorageAllocationInput(request.journal)}));
 }else if(request.operation==='EVALUATE_INITIALIZED'){
  console.log(JSON.stringify({ok:true,result:evaluateInitializedJournalStorage(request.input)}));
 }else if(request.operation==='BUILD_BOUNDARY'){
  console.log(JSON.stringify({ok:true,input:JSON.parse(readFileSync(new URL('../assets/two-zone-boundary-scenario.json',import.meta.url)))}));
 }else if(request.operation==='EVALUATE_BOUNDARY'){
  console.log(JSON.stringify({ok:true,result:evaluateBoundaryFlows(request.input)}));
 }else if(request.operation==='BUILD'){
  const base=buildJournalCarbonScenario();
  if(request.variant==='weighted'){console.log(JSON.stringify({ok:true,input:base,factorRequest:createSyntheticFactorRequest(base)}));}
  else {
   if(!['baseline','increased','zero'].includes(request.variant))throw Error('Unknown scenario');
   const journal=new StorageExecutionJournal('integrated.accounting.'+request.variant);
   for(const [i,power] of (request.variant==='baseline'?['0']:request.variant==='increased'?['0','0']:['2','3']).entries())journal.step({id:'interval.'+i,storagePowerKw:power});
   base.journal=journal.export();
   base.factors=base.journal.events.map((e,i)=>({eventSHA256:e.eventSHA256,factor:{providerId:'SYNTHETIC_PROVIDER',revision:'approved.fixture.'+request.variant+'.'+i,basis:structuredClone(base.basis),intervalStart:e.receipt.meterInterval.input.start.observedAt,intervalEnd:e.receipt.meterInterval.input.end.observedAt,issuedAt:base.evaluationAt,validUntil:'2026-11-25T01:45:01.000Z',quality:'GOOD',rights:'SYNTHETIC_FIXTURE_ONLY',intensity:request.variant==='increased'?'300':'400'}}));
   console.log(JSON.stringify({ok:true,input:base,factorRequest:createSyntheticFactorRequest(base)}));
  }
 }else if(request.operation==='EVALUATE')console.log(JSON.stringify({ok:true,result:evaluateRequestedJournalCarbonLedger(request.input,request.factorRequest)}));
 else throw Error('Unsupported operation');
}catch(error){console.log(JSON.stringify({ok:false,error:error.message}));}
