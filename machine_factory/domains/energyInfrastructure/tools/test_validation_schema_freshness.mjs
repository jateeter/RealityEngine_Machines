import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,mkdirSync,readFileSync,writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {validateInstances} from './validate_asset_instances.mjs';
import {validateFunctionBindings} from './validate_function_bindings.mjs';
for(const [name,validate] of [['asset-instance.schema.json',validateInstances],['fsgim-function-binding.schema.json',validateFunctionBindings]]){
 test(`${name}: compiled validator follows same-path schema changes`,()=>{
  const root=mkdtempSync(join(tmpdir(),'ei-schema-freshness-'));mkdirSync(join(root,'assets'));
  const original=readFileSync(new URL('../assets/'+name,import.meta.url),'utf8');
  const path=join(root,'assets',name);writeFileSync(path,original);
  const before=validate({},root);assert.ok(before.length);
  writeFileSync(path,JSON.stringify({type:'object',required:['freshSchemaMarker']}));
  assert.ok(validate({},root).some(e=>e.includes('freshSchemaMarker')));
  writeFileSync(path,original);assert.deepEqual(validate({},root),before);
 });
}

test('private parsed catalog reuse follows exact same-path byte changes',async()=>{
 const {cpSync}=await import('node:fs');
 const root=mkdtempSync(join(tmpdir(),'ei-catalog-freshness-'));
 for(const folder of ['assets','examples','acceptance'])cpSync(new URL('../'+folder,import.meta.url),join(root,folder),{recursive:true});
 const projection=JSON.parse(readFileSync(new URL('../assets/function-bindings/generic.json',import.meta.url),'utf8'));
 const fixture=JSON.parse(readFileSync(join(root,projection.sourceFixture),'utf8'));
 assert.deepEqual(validateInstances(fixture,root),[]);
 assert.deepEqual(validateFunctionBindings(projection,root),[]);
 const path=join(root,'assets/fsgim-integration-context.json'),raw=readFileSync(path,'utf8');
 const changed=JSON.parse(raw);changed.standardId='SUBSTITUTED';writeFileSync(path,JSON.stringify(changed));
 assert.ok(validateInstances(fixture,root).some(e=>e.includes('integration-context')));
 assert.ok(validateFunctionBindings(projection,root).some(e=>e.includes('integration-context')));
 writeFileSync(path,raw);assert.deepEqual(validateInstances(fixture,root),[]);assert.deepEqual(validateFunctionBindings(projection,root),[]);
});
