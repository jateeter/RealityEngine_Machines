/** Project-local policy projection, without market or operating authority. */
import {readFileSync} from 'node:fs';
import Ajv2020 from 'ajv/dist/2020.js';
import addFormats from 'ajv-formats';
const ajv = new Ajv2020({strict:true});
addFormats(ajv);
const validate = ajv.compile(JSON.parse(readFileSync(new URL('../schemas/transactive-participant.schema.json',import.meta.url))));
function check(value,kind) {
  if (!validate(value) || value.kind !== kind) throw new Error('Invalid '+kind+' contract');
  const start = Date.parse(value.interval.start), end = Date.parse(value.interval.end);
  if (!(start < end)) throw new Error('Empty or reversed interval');
  return [start,end];
}
export function projectParticipant(driver,policy,nowMs) {
  const [start,end] = check(driver,'ENERGY_DRIVER');
  check(policy,'OWNER_POLICY');
  if (!Number.isSafeInteger(nowMs)) throw new Error('Explicit finite clock required');
  if (driver.minImportWh > driver.maxImportWh) throw new Error('Infeasible driver');
  if (policy.driverId !== driver.id || policy.driverRevision !== driver.revision || policy.resourceId !== driver.resourceId)
    throw new Error('Policy is not bound to current resource and driver revision');
  if (driver.interval.start !== policy.interval.start || driver.interval.end !== policy.interval.end)
    throw new Error('Policy interval mismatch');
  const reasons = [];
  if (nowMs < start || nowMs >= end) reasons.push('OUTSIDE_INTERVAL');
  if (!policy.allowTrade) reasons.push('OWNER_VETO');
  const maxImportWh = Math.min(driver.maxImportWh,policy.maxImportWh);
  const maxExportWh = Math.min(driver.maxExportWh,policy.maxExportWh);
  if (maxImportWh < driver.minImportWh) reasons.push('OWNER_LIMIT_CANNOT_MEET_DRIVER_MINIMUM');
  const held = reasons.length !== 0;
  // Explicit allowlist keeps meter, topology and private limits out of market-facing data.
  return {
    schemaVersion:'1.0.0',kind:'PROJECT_CAPABILITY_PROJECTION_NOT_CTS_OFFER',
    partyId:policy.partyId,marketId:policy.marketId,interval:structuredClone(driver.interval),
    state:held?'HOLD':'SIMULATION_CAPABILITY',
    capability:held?null:{unit:'Wh',minImportWh:driver.minImportWh,maxImportWh,maxExportWh},
    reasons,commitmentCreated:false,controlAction:'DENY',nativeSourceWritten:false
  };
}
