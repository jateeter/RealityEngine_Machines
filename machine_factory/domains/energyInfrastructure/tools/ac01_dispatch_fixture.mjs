#!/usr/bin/env node
/** TEST_ONLY fixed held-interval dispatch fixture; no operating authority. */
import {StorageComponentSimulator} from './simulate_storage_component.mjs';
const sim=new StorageComponentSimulator(undefined,'synthetic.ac01.dispatch.1');
const initial=sim.observe(),events=[];
function step(id,power,token=sim.stateToken().expectedStateSHA256){
 const before=sim.observe();
 const receipt=sim.step({id,storagePowerKw:power,expectedStateSHA256:token});
 events.push({id,power,before,receipt,after:sim.observe()});
}
step('discharge','2');
step('charge','-1');
const stale=sim.stateToken().expectedStateSHA256;
step('idle','0');
step('stale','0',stale);
step('limit','9');
sim.injectFault('PROTECTION_BLOCKED');
step('protection','0');
console.log(JSON.stringify({kind:'TEST_ONLY_AC01_DISPATCH_FIXTURE',initial,events}));
