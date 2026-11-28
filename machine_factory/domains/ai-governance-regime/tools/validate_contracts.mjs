// Validate the governance contract fixtures against the package's schemas with
// the repository's Ajv setup (draft 2020-12, ajv-formats).
//   node tools/validate_contracts.mjs [repo-root]
// Prints one JSON line: {compiled, valid: {file: errors[]}, invalid: {file: rejected}}.
import { readFileSync, readdirSync } from "node:fs";
import { createRequire } from "node:module";
import { join, dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const PKG = join(dirname(fileURLToPath(import.meta.url)), "..");
const REPO = resolve(process.argv[2] || join(PKG, "..", "..", ".."));
const require = createRequire(join(REPO, "package.json"));
const Ajv2020 = require("ajv/dist/2020.js").default ?? require("ajv/dist/2020.js");
const addFormatsMod = require("ajv-formats");
const addFormats = addFormatsMod.default ?? addFormatsMod;

const ajv = new Ajv2020({ strict: true, strictRequired: false, allErrors: true, allowUnionTypes: true });
addFormats(ajv);
const dir = join(PKG, "schemas");
const schemas = readdirSync(dir).filter((n) => n.endsWith(".schema.json")).sort();
for (const f of schemas) ajv.addSchema(JSON.parse(readFileSync(join(dir, f), "utf8")));
const byType = {};
for (const f of schemas) {
  const s = JSON.parse(readFileSync(join(dir, f), "utf8"));
  ajv.getSchema(s.$id); // compile now, so a broken schema fails here
  const t = s.properties?.["@type"]?.const;
  if (t) byType[t] = s.$id;
}
const fx = join(PKG, "acceptance", "contract-fixtures");
const out = { compiled: schemas.length, valid: {}, invalid: {} };
for (const f of readdirSync(fx).filter((n) => n.endsWith(".json") && n !== "index.json").sort()) {
  const doc = JSON.parse(readFileSync(join(fx, f), "utf8"));
  const v = ajv.getSchema(byType[doc["@type"]]);
  const ok = v(doc);
  if (f.endsWith(".valid.json")) out.valid[f] = ok ? [] : v.errors.map((e) => `${e.instancePath || "/"} ${e.message}`);
  else out.invalid[f] = !ok;
}
console.log(JSON.stringify(out));
