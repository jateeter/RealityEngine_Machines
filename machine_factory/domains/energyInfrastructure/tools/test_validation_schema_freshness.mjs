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
