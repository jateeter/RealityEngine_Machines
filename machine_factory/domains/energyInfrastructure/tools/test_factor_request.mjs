import test from 'node:test';
import assert from 'node:assert/strict';
import {createSyntheticFactorRequest,evaluateRequestedJournalCarbonLedger,evaluateJournalCarbonLedger} from './evaluate_carbon_ledger.mjs';
import {buildJournalCarbonScenario} from './run_journal_carbon_scenario.mjs';
const fresh=()=>{const input=buildJournalCarbonScenario();return {input,request:createSyntheticFactorRequest(input)};};
test('predeclared request admits original factors without granting operational authority',()=>{
 const {input,request}=fresh(),before=structuredClone(request),r=evaluateRequestedJournalCarbonLedger(input,request);
 assert.equal(r.factorRequestBound,true);assert.equal(r.eligible,true);assert.equal(r.factorRequestAuthenticated,false);assert.equal(r.operationallyAuthorized,false);assert.equal(r.controlAction,'DENY');assert.deepEqual(request,before);
});
test('legacy offline arithmetic cannot claim requested-factor qualification',()=>{
 const {input}=fresh();assert.equal(evaluateJournalCarbonLedger(input).factorRequestBound,false);
});
for(const [name,mutate] of [
 ['revision',x=>x.factors[0].factor.revision='UNAPPROVED_REVISION'],
 ['same-label content',x=>x.factors[0].factor.intensity='1'],
 ['provider',x=>x.factors[0].factor.providerId='OTHER'],
 ['region',x=>x.factors[0].factor.basis.geography='OTHER'],
 ['rights',x=>x.factors[0].factor.rights='OTHER'],
 ['interval',x=>x.factors[0].factor.intervalEnd='2026-11-25T00:14:00.000Z'],
 ['event/order',x=>x.factors.reverse()],
 ['evaluation vintage',x=>x.evaluationAt='2026-11-25T00:46:00.000Z'],
 ['missing response',x=>x.factors.pop()]
])test(`provider substitution refused: ${name}`,()=>{const {input,request}=fresh();mutate(input);assert.throws(()=>evaluateRequestedJournalCarbonLedger(input,request));});
test('missing or forged request shape cannot silently use legacy arithmetic',()=>{
 const {input,request}=fresh();
 for(const r of [undefined,null,{}, {...request,kind:'PROVIDER_SELF_APPROVED'}, {...request,extra:true}])assert.throws(()=>evaluateRequestedJournalCarbonLedger(input,r));
});
test('request is scoped to an exact journal, ordered events and unique coverage',()=>{
 const {input,request}=fresh();
 for(const mutate of [r=>r.journalHeadSHA256='0'.repeat(64),r=>r.factors.reverse(),r=>r.factors[1]=structuredClone(r.factors[0]),r=>r.factors[0].factorSHA256='invalid']){
  const changed=structuredClone(request);mutate(changed);assert.throws(()=>evaluateRequestedJournalCarbonLedger(input,changed));
 }
});
test('explicit new synthetic request can select a revised vintage; old one remains refused',()=>{
 const {input,request}=fresh();input.factors[0].factor.revision='approved.fixture.revision2';input.factors[0].factor.intensity='300';
 assert.throws(()=>evaluateRequestedJournalCarbonLedger(input,request));
 const next=createSyntheticFactorRequest(input);assert.equal(evaluateRequestedJournalCarbonLedger(input,next).factorRequestBound,true);
 assert.equal(request.factors[0].revision,'synthetic.journal.factor.1');
});
