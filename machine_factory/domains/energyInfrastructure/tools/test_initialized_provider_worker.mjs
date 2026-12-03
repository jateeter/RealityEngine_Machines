import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {runBoundStorageOpening} from './run_bound_storage_opening.mjs';
import {StorageExecutionJournal} from './storage_execution_journal.mjs';
const script=fileURLToPath(new URL('./integrated_accounting_worker.mjs',import.meta.url));
function worker(request){const p=spawnSync(process.execPath,[script],{input:JSON.stringify(request),encoding:'utf8',timeout:30000,maxBuffer:2097152});assert.equal(p.status,0,p.stderr);return JSON.parse(p.stdout);}
test('worker builds predeclared initialized request and evaluates a received response',()=>{
 const x=runBoundStorageOpening(),built=worker({operation:'BUILD_INITIALIZED',journal:x.input.carbonLedger.journal});assert.equal(built.ok,true);
 const original=structuredClone(built.input.factorRequest),evaluated=worker({operation:'EVALUATE_INITIALIZED',input:built.input});assert.equal(evaluated.ok,true);assert.equal(evaluated.result.sourceImportAccounting.factorRequestBound,true);assert.deepEqual(built.input.factorRequest,original);
 const bad=structuredClone(built.input);bad.carbonLedger.factors[0].factor.revision='unapproved';assert.equal(worker({operation:'EVALUATE_INITIALIZED',input:bad}).ok,false);
});
test('worker refuses legacy unknown-opening journal before requesting provider factors',()=>{
 const j=new StorageExecutionJournal('legacy.provider.refusal');j.step({id:'idle',storagePowerKw:'0'});
 const r=worker({operation:'BUILD_INITIALIZED',journal:j.export()});assert.equal(r.ok,false);assert.match(r.error,/initialized journal required/);
});
