#!/usr/bin/env node
/**
 * JSON-Schema validation of the machine corpus and its contract artifacts.
 *
 * Loads every schema in schemas/ into Ajv (draft 2020-12) and validates:
 *   - machines/**.json              -> machine.schema.json
 *   - schemas/examples/machines/valid/*   -> machine.schema.json (the don't-care symbol -1)
 *     schemas/examples/machines/invalid/* -> each must be refused by it
 *   - domains/domain-manifest.json  -> domain-manifest.schema.json
 *   - domains/factory-domain-paths.json -> factory-domain-paths.schema.json
 *   - domains/domain-registry.json  -> domain-registry.schema.json
 *   - domains/semantic-bus-registry.json -> semantic-bus-registry.schema.json
 *   - domains/clone-space.json      -> clone-space.schema.json
 *   - domains/lane-contracts.json   -> lane-contract.schema.json
 *   - schemas/source-kinds/*.json   -> source-kinds.schema.json
 *   - domains/review-rules/*.json   -> review-rules.schema.json
 *   - schemas/examples/klines/valid/*   -> re-kline (/1, -v2 for /2) / re-kline-event / re-isre-composition,
 *                                          and the bundle headers re-kline-bundle (/1, -v2) / re-isre-bundle
 *     schemas/examples/klines/invalid/* -> each must be refused by its schema
 *   - triggers/*.example.json       -> ai-trigger-envelope.schema.json
 *   - triggers/*scenario*.json      -> trigger-scenario.schema.json
 *   (triggers/*.template.json is a documentation scaffold and is skipped.)
 *   - scripts/build-dispatch-envelope.py output -> ai-trigger-envelope.schema.json
 *
 * Exits non-zero on any schema violation. This is the enforcement the hand-coded
 * audit-corpus.py cannot provide (it once missed matchAlgorithm:"exact").
 */
import { readFileSync, readdirSync, existsSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { join, dirname, basename } from "node:path";
import { fileURLToPath } from "node:url";
import Ajv2020 from "ajv/dist/2020.js";
import addFormats from "ajv-formats";

const REPO = join(dirname(fileURLToPath(import.meta.url)), "..");
const SCHEMA_DIR = join(REPO, "schemas");

const ajv = new Ajv2020({ strict: false, allErrors: true, allowUnionTypes: true });
addFormats.default ? addFormats.default(ajv) : addFormats(ajv);

// register every schema by its $id (refs resolve $id-to-$id; $ids are filename-based)
for (const f of readdirSync(SCHEMA_DIR).filter((n) => n.endsWith(".schema.json"))) {
  ajv.addSchema(JSON.parse(readFileSync(join(SCHEMA_DIR, f), "utf8")));
}

const BASE = "https://realityengine.example.org/schemas/";
const validators = {};
function V(schemaFile) {
  if (!validators[schemaFile]) validators[schemaFile] = ajv.getSchema(BASE + schemaFile);
  const v = validators[schemaFile];
  if (!v) throw new Error(`schema not registered: ${schemaFile}`);
  return v;
}

function walk(dir) {
  const out = [];
  for (const e of readdirSync(dir, { withFileTypes: true })) {
    const p = join(dir, e.name);
    if (e.isDirectory()) out.push(...walk(p));
    else if (e.name.endsWith(".json")) out.push(p);
  }
  return out;
}

let total = 0, failed = 0;
const failures = [];

function validateSet(label, files, schemaFile) {
  const v = V(schemaFile);
  let ok = 0, bad = 0;
  for (const f of files) {
    total++;
    let data;
    try { data = JSON.parse(readFileSync(f, "utf8")); }
    catch (e) { bad++; failed++; failures.push([f, `unparseable: ${e.message}`]); continue; }
    if (v(data)) { ok++; }
    else {
      bad++; failed++;
      const e = v.errors[0];
      failures.push([f, `${e.instancePath || "(root)"} ${e.message}`]);
    }
  }
  console.log(`  ${bad === 0 ? "ok  " : "FAIL"} ${label.padEnd(46)} ${ok} valid / ${bad} invalid  (vs ${schemaFile})`);
}

const machines = existsSync(join(REPO, "machines")) ? walk(join(REPO, "machines")) : [];
validateSet(`machines (${machines.length})`, machines, "machine.schema.json");
// The don't-care symbol {"value": -1} (RealityEngine_CI SURFACE_SPEC.md, "A
// machine's alphabets"): every valid example must pass, and every invalid one,
// each carrying one defect, must be refused. They live outside machines/ so no
// engine loads them.
const machineExamples = join(SCHEMA_DIR, "examples", "machines");
if (existsSync(machineExamples)) {
  validateSet("machine examples, valid", walk(join(machineExamples, "valid")), "machine.schema.json");
  const invalid = walk(join(machineExamples, "invalid"));
  let refused = 0;
  for (const f of invalid) {
    total++;
    if (V("machine.schema.json")(JSON.parse(readFileSync(f, "utf8")))) {
      failed++;
      failures.push([f, "an invalid machine example passed its schema"]);
    } else refused++;
  }
  console.log(`  ${refused === invalid.length ? "ok  " : "FAIL"} ${"machine examples, invalid (each refused)".padEnd(46)} ${refused} refused / ${invalid.length - refused} passed`);
}
// Machine-authored clone fanout rules: invalid examples must be refused.
const fanoutExamples = join(SCHEMA_DIR, "examples", "fanout-normalization");
if (existsSync(fanoutExamples)) {
  validateSet("fanout normalization, valid", walk(join(fanoutExamples, "valid")), "fanout-normalization.schema.json");
  const invalid = walk(join(fanoutExamples, "invalid"));
  for (const f of invalid) {
    total++;
    if (V("fanout-normalization.schema.json")(JSON.parse(readFileSync(f, "utf8")))) {
      failed++;
      failures.push([f, "an invalid fanout normalization example passed its schema"]);
    }
  }
}
// AAuth agentBinding contract (AAUTH-09, RealityEngine_Machines#597): valid
// bindings (standard, depth-1 clone sub-agent, legacy without aauthAgent) must
// pass; invalid agent identifiers and embedded credentials must be refused.
const agentBindingExamples = join(SCHEMA_DIR, "examples", "agent-binding");
if (existsSync(agentBindingExamples)) {
  validateSet("agent-binding examples, valid", walk(join(agentBindingExamples, "valid")), "agent-binding.schema.json");
  const invalidBindings = walk(join(agentBindingExamples, "invalid"));
  let refusedBindings = 0;
  for (const f of invalidBindings) {
    total++;
    if (V("agent-binding.schema.json")(JSON.parse(readFileSync(f, "utf8")))) {
      failed++;
      failures.push([f, "an invalid agent-binding example passed its schema"]);
    } else refusedBindings++;
  }
  console.log(`  ${refusedBindings === invalidBindings.length ? "ok  " : "FAIL"} ${"agent-binding examples, invalid (each refused)".padEnd(46)} ${refusedBindings} refused / ${invalidBindings.length - refusedBindings} passed`);
}
validateSet("domain-manifest", [join(REPO, "domains/domain-manifest.json")], "domain-manifest.schema.json");
validateSet("factory-domain paths", [join(REPO, "domains/factory-domain-paths.json")], "factory-domain-paths.schema.json");
validateSet("domain-registry", [join(REPO, "domains/domain-registry.json")], "domain-registry.schema.json");
validateSet("semantic-bus-registry", [join(REPO, "domains/semantic-bus-registry.json")], "semantic-bus-registry.schema.json");
validateSet("region-allocation", [join(REPO, "domains/region-allocation.json")], "region-allocation.schema.json");
validateSet("clone-space", [join(REPO, "domains/clone-space.json")], "clone-space.schema.json");
validateSet("arbitration-registry", [join(REPO, "domains/arbitration-registry.json")], "arbitration-registry.schema.json");
validateSet("lane-contracts", [join(REPO, "domains/lane-contracts.json")], "lane-contract.schema.json");
// The source-kind taxonomy versions (RealityEngine_CI SURFACE_SPEC.md, "The PE
// half: ISRE composition"). A PE refuses to boot without its version.
const sourceKindsDir = join(SCHEMA_DIR, "source-kinds");
validateSet("source-kind taxonomy", existsSync(sourceKindsDir) ? walk(sourceKindsDir) : [], "source-kinds.schema.json");

// The domains' review rules, enacted by the localAssetStorageStack lifecycle
// (owner, 2026-12-14; localAssetStorageStack#8).
const reviewRulesDir = join(REPO, "domains", "review-rules");
validateSet("domain review rules", existsSync(reviewRulesDir) ? walk(reviewRulesDir) : [], "review-rules.schema.json");

// The K-line records (RealityEngine_CI#603, SURFACE_SPEC.md "Record" and "The
// PE half: ISRE composition"): every valid example must pass its schema, and
// every invalid one, each carrying one defect, must be refused by it.
const klineExamples = join(SCHEMA_DIR, "examples", "klines");
const klineSchemaFor = (name) =>
  name.startsWith("re-kline-bundle-v4") ? "re-kline-bundle-v4.schema.json"
  : name.startsWith("re-kline-bundle-v3") ? "re-kline-bundle-v3.schema.json"
  : name.startsWith("re-kline-bundle-v2") ? "re-kline-bundle-v2.schema.json"
  : name.startsWith("re-kline-v4") ? "re-kline-v4.schema.json"
  : name.startsWith("re-kline-v3") ? "re-kline-v3.schema.json"
  : name.startsWith("re-kline-v2") ? "re-kline-v2.schema.json"
  : name.startsWith("re-kline-bundle") ? "re-kline-bundle.schema.json"
  : name.startsWith("re-isre-bundle") ? "re-isre-bundle.schema.json"
  : name.startsWith("re-kline-event") ? "re-kline-event.schema.json"
  : name.startsWith("re-isre-composition") ? "re-isre-composition.schema.json"
  : "re-kline.schema.json";
if (existsSync(klineExamples)) {
  for (const schema of ["re-kline.schema.json", "re-kline-v2.schema.json", "re-kline-v3.schema.json", "re-kline-v4.schema.json",
                        "re-kline-event.schema.json", "re-isre-composition.schema.json", "re-kline-bundle.schema.json",
                        "re-kline-bundle-v2.schema.json", "re-kline-bundle-v3.schema.json", "re-kline-bundle-v4.schema.json",
                        "re-isre-bundle.schema.json"]) {
    const valid = readdirSync(join(klineExamples, "valid")).filter((n) => klineSchemaFor(n) === schema)
      .map((n) => join(klineExamples, "valid", n));
    validateSet(`K-line examples, valid (${schema.replace(".schema.json", "")})`, valid, schema);
  }
  const invalid = readdirSync(join(klineExamples, "invalid")).filter((n) => n.endsWith(".json"));
  let refused = 0;
  for (const n of invalid) {
    total++;
    const f = join(klineExamples, "invalid", n);
    if (V(klineSchemaFor(n))(JSON.parse(readFileSync(f, "utf8")))) {
      failed++;
      failures.push([f, "an invalid K-line example passed its schema"]);
    } else refused++;
  }
  console.log(`  ${refused === invalid.length ? "ok  " : "FAIL"} ${"K-line examples, invalid (each refused)".padEnd(46)} ${refused} refused / ${invalid.length - refused} passed`);
}

const approvalsDir = join(REPO, "domains/approvals");
validateSet("domain admission ledgers", existsSync(approvalsDir) ? walk(approvalsDir) : [], "domain-admission-ledger.schema.json");

// Versioned runtime deployment receipts, current pointers, factory payload
// manifests, and promote --json NDJSON progress event fixtures (RealityEngine_CI#1083).
const deploymentsDir = join(REPO, "domains/deployments");
if (existsSync(deploymentsDir)) {
  const allDeployJson = walk(deploymentsDir);
  const currentPointers = allDeployJson.filter((f) => basename(f) === "current.json");
  const receipts = allDeployJson.filter((f) => basename(f) !== "current.json");
  validateSet("deployment current pointers", currentPointers, "deployment-current.schema.json");
  validateSet("deployment receipts", receipts, "deployment-receipt.schema.json");
}
const factoryDomainsDir = join(REPO, "machine_factory/domains");
if (existsSync(factoryDomainsDir)) {
  const payloadManifests = [];
  for (const dom of readdirSync(factoryDomainsDir, { withFileTypes: true })) {
    if (!dom.isDirectory()) continue;
    const depDir = join(factoryDomainsDir, dom.name, "deployments");
    if (!existsSync(depDir)) continue;
    for (const ver of readdirSync(depDir, { withFileTypes: true })) {
      if (!ver.isDirectory()) continue;
      const pm = join(depDir, ver.name, "payload-manifest.json");
      if (existsSync(pm)) payloadManifests.push(pm);
    }
  }
  validateSet("deployment payload manifests", payloadManifests, "deployment-payload-manifest.schema.json");
}
const deployExamples = join(SCHEMA_DIR, "examples", "deployments");
if (existsSync(deployExamples)) {
  validateSet("promote progress examples, valid", walk(join(deployExamples, "valid")), "promote-progress-event.schema.json");
  const invalidDeploy = walk(join(deployExamples, "invalid"));
  let refusedDeploy = 0;
  for (const f of invalidDeploy) {
    total++;
    if (V("promote-progress-event.schema.json")(JSON.parse(readFileSync(f, "utf8")))) {
      failed++;
      failures.push([f, "an invalid promote-progress-event example passed its schema"]);
    } else refusedDeploy++;
  }
  console.log(`  ${refusedDeploy === invalidDeploy.length ? "ok  " : "FAIL"} ${"promote progress examples, invalid (refused)".padEnd(46)} ${refusedDeploy} refused / ${invalidDeploy.length - refusedDeploy} passed`);
}

const trig = existsSync(join(REPO, "triggers")) ? readdirSync(join(REPO, "triggers")).filter((n) => n.endsWith(".json")) : [];
const examples = trig.filter((n) => n.endsWith(".example.json")).map((n) => join(REPO, "triggers", n));
const scenarios = trig.filter((n) => n.includes("scenario")).map((n) => join(REPO, "triggers", n));
validateSet(`trigger envelopes (${examples.length})`, examples, "ai-trigger-envelope.schema.json");
validateSet(`trigger scenarios (${scenarios.length})`, scenarios, "trigger-scenario.schema.json");

// scripts/build-dispatch-envelope.py is a producer too. It emitted a shape no
// runtime used, and nothing checked it, so it stayed "canonical" in the README
// while every engine disagreed with it. Validate what it builds, not only the
// files it once built.
{
  const sample = join(REPO, "machines/domains/agriculture/AGX051_yuma-aqua-maintenance-forecaster.json");
  const built = spawnSync("python3", [join(REPO, "scripts/build-dispatch-envelope.py"), sample], { encoding: "utf8" });
  const v = V("ai-trigger-envelope.schema.json");
  total++;
  let msg = null;
  if (built.status !== 0) msg = `builder exited ${built.status}: ${built.stderr.trim().split("\n").pop()}`;
  else {
    try { if (!v(JSON.parse(built.stdout))) msg = `${v.errors[0].instancePath || "(root)"} ${v.errors[0].message}`; }
    catch (e) { msg = `unparseable builder output: ${e.message}`; }
  }
  if (msg) { failed++; failures.push([join(REPO, "scripts/build-dispatch-envelope.py"), msg]); }
  console.log(`  ${msg ? "FAIL" : "ok  "} ${"build-dispatch-envelope.py output".padEnd(46)} ${msg ? 0 : 1} valid / ${msg ? 1 : 0} invalid  (vs ai-trigger-envelope.schema.json)`);
}

console.log(`\n  total=${total} failed=${failed}`);
if (failed) {
  console.log("\n  first failures:");
  for (const [f, msg] of failures.slice(0, 25)) console.log(`    ${basename(f)}: ${msg}`);
  process.exit(1);
}
console.log("  all corpus artifacts are schema-valid.");
