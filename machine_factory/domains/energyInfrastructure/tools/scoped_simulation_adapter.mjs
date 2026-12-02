#!/usr/bin/env node
/** Fixed single-opening-state TEST_ONLY adapter. No physical device path. */
import {readFileSync} from 'node:fs';
import {StorageComponentSimulator} from './simulate_storage_component.mjs';
const text=readFileSync(0,'utf8');
if(Buffer.byteLength(text)>2048)throw Error('Request too large');
const request=JSON.parse(text),sim=new StorageComponentSimulator(undefined,'synthetic.scoped.dispatch.1');
if(request.operation==='OBSERVE'&&Object.keys(request).length===1){
 console.log(JSON.stringify({token:sim.stateToken(),observation:sim.observe()}));
}else if(request.operation==='STEP'&&Object.keys(request).sort().join(',')==='command,operation'){
 const before=sim.observe(),receipt=sim.step(request.command);
 console.log(JSON.stringify({before,receipt,after:sim.observe()}));
}else throw Error('Unsupported operation');
