#!/usr/bin/env node
/** Actual local source-bound initialization/readback/arithmetic; not full AC30. */
import {readFileSync,lstatSync} from 'node:fs';
import {resolve,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {StorageExecutionJournal} from './storage_execution_journal.mjs';
import {createSyntheticFactorRequest} from './evaluate_carbon_ledger.mjs';
import {evaluateInitializedJournalStorage} from './evaluate_initialized_journal_storage.mjs';
const ROOT=resolve(dirname(fileURLToPath(import.meta.url)),'..');
export function buildBoundStorageAllocationInput(body,root=ROOT){
 const restored=StorageExecutionJournal.restore(body,root),evaluationAt=restored.observe().evaluationAt;
 if(restored.export().schemaVersion!=='1.1.0'||!restored.export().initialization)throw Error('Replay-bound initialized journal required before requesting factors');
 const basis=JSON.parse(readFileSync(resolve(root,'assets/import-carbon-ledger.json'))).basis;
 const ledger={schemaVersion:'1.0.0',kind:'SYNTHETIC_JOURNAL_IMPORT_CARBON_LEDGER',journal:body,evaluationAt,basis,factors:body.events.filter(event=>event.operation==='STEP'&&event.receipt.applied&&!event.receipt.replayed).map(event=>({eventSHA256:event.eventSHA256,factor:{providerId:'SYNTHETIC_PROVIDER',revision:'bound-opening-fixture.v1',basis,intervalStart:event.receipt.meterInterval.input.start.observedAt,intervalEnd:event.receipt.meterInterval.input.end.observedAt,issuedAt:new Date(Date.parse(event.receipt.meterInterval.input.end.observedAt)+500).toISOString(),validUntil:new Date(Date.parse(evaluationAt)+3600000).toISOString(),quality:'GOOD',rights:'SYNTHETIC_FIXTURE_ONLY',intensity:'100'}})),accountingUse:'RETROSPECTIVE_ONLY',engineeringReview:'PENDING',controlAction:'DENY',behavioralCasesRun:0};
 const request=createSyntheticFactorRequest(ledger);
 return {kind:'TEST_ONLY_INITIALIZED_JOURNAL_STORAGE_ALLOCATION',carbonLedger:structuredClone(ledger),factorRequest:request,controlAction:'DENY',engineeringReview:'PENDING'};
}

export function runBoundStorageOpening(root=ROOT){
 const path='assets/storage-device-opening-profile.json';const selector={kind:'TEST_ONLY_REPLAY_BOUND_INITIALIZATION',profilePath:path,profileSHA256:createHash('sha256').update(readFileSync(resolve(root,path))).digest('hex')};
 const journal=new StorageExecutionJournal('synthetic.bound-opening.v1',root,selector),opening=journal.observe();
 for(const [id,storagePowerKw] of [['ramp-charge','-1'],['discharge','1'],['idle','0'],['charge','-2']]){
  const receipt=journal.step({id,storagePowerKw,expectedStateSHA256:journal.stateToken().expectedStateSHA256});
  if(!receipt.applied)throw Error('Bound opening scenario command refused');
 }
 const input=buildBoundStorageAllocationInput(journal.export(),root);
 const allocation=evaluateInitializedJournalStorage(input,root);
 return {kind:'ACTUAL_LOCAL_BOUND_STORAGE_OPENING_EXECUTION_NOT_ACCEPTANCE',opening,input,allocation,
  providerAcquisition:'IN_MEMORY_PREDECLARED_SYNTHETIC_FIXTURE_NOT_NETWORK',fullAcceptanceCasesRun:0,domainAdmission:false,controlAction:'DENY'};
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 try{
  let result;
  if(process.argv.length===2)result=runBoundStorageOpening();
  else {
   if(process.argv.length!==4||process.argv[2]!=='--evaluate-journal')throw Error('Usage: run_bound_storage_opening.mjs [--evaluate-journal file]');
   const path=resolve(process.argv[3]),stat=lstatSync(path);if(!stat.isFile()||stat.isSymbolicLink()||stat.size>1048576)throw Error('Bounded regular journal file required');
   const input=buildBoundStorageAllocationInput(JSON.parse(readFileSync(path,'utf8')));
   result={kind:'ACTUAL_DURABLE_BOUND_OPENING_PROJECTION_NOT_ACCEPTANCE',input,allocation:evaluateInitializedJournalStorage(input),providerAcquisition:'IN_MEMORY_PREDECLARED_SYNTHETIC_FIXTURE_NOT_NETWORK',fullAcceptanceCasesRun:0,domainAdmission:false,controlAction:'DENY'};
  }
  console.log(JSON.stringify(result,null,2));
 }
 catch(error){console.error(error.message);process.exitCode=1;}
}
