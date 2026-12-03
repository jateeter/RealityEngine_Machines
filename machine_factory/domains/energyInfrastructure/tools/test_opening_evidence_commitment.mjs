import test from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {StorageExecutionJournal} from './storage_execution_journal.mjs';
const selector=()=>({kind:'TEST_ONLY_REPLAY_BOUND_INITIALIZATION',profilePath:'assets/storage-device-opening-profile.json',profileSHA256:createHash('sha256').update(readFileSync(new URL('../assets/storage-device-opening-profile.json',import.meta.url))).digest('hex')});
test('evidence byte commitment survives journal restore without granting authentication authority',()=>{
 const j=new StorageExecutionJournal('opening.evidence',undefined,{...selector(),handoffEvidenceSHA256:'1'.repeat(64)});
 const r=StorageExecutionJournal.restore(j.export()).observe().openingInitialization;
 assert.equal(r.handoffEvidenceSHA256,'1'.repeat(64));assert.equal(r.sourceHandoff,'DECLARED_SYNTHETIC_SNAPSHOT_NOT_AUTHENTICATED_SENSOR_HANDOFF');assert.equal(r.operationallyAuthorized,false);
});
test('malformed evidence or self-declared authority cannot become initialization fields',()=>{
 for(const extra of [{handoffEvidenceSHA256:'invalid'},{handoffEvidenceSHA256:null},{authenticatedOpeningHandoff:true},{handoffEvidenceSHA256:'1'.repeat(64),operationallyAuthorized:true}])assert.throws(()=>new StorageExecutionJournal('bad.evidence',undefined,{...selector(),...extra}));
});
