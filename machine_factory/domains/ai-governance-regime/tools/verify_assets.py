#!/usr/bin/env python3
"""Verify the ai-governance-regime document asset catalog, offline.

    python3 tools/verify_assets.py

Checks document-asset-catalog.json and document-dependencies.json:
  * build     - both files are byte-identical to tools/build_asset_catalog.py;
  * ids       - asset type ids unique, every producer machine in machines/,
                every producer agent in agent-candidates/;
  * agents    - every agent behavior maps to an asset type or to notAssets;
  * writers   - a POD document's producing agent holds pod.write and the
                frame's pod:write scope, and no other agent holds pod.write;
                a frame return's producer can write the return (GOV-SD-30);
  * proven    - a provisional candidate rule set is a frame return, never a
                POD document; the POD holds only the proven set, which
                follows a passing replay and parity (GOV-SD-32);
  * frames    - every workflow runs in a frame and every agent is dispatched
                with its frame's scopes (GOV-SD-31);
  * contracts - every received SHACL target class is an asset type's
                rdfClass, a class it replaces, or a frame contract; every
                draft schema is some type's primaryFor; a field a received
                contract requires is required, or settled with what became
                of it (GOV-SD-29);
  * graph     - dependencies name known types and are acyclic;
  * lifecycle - a pod asset uses exactly the lifecycle's document states;
                any other storage carries none;
  * storage   - storage is a known kind, and open storage names its finding;
  * sources   - closesSignal and completionSensor exist in
                governance-sources.json;
  * schemas   - planned $id values unique, under opencommons.org, with no
                version segment; the version goes in a field (GOV-SD-25);
  * framework - crosswalk refs stay marked unpinned while step 3 has no
                source-requirements.json;
  * paths     - every referenced template and contract file exists.

It does not validate any document instance, write a schema or call the
lifecycle.
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent


def load_builder():
    spec = importlib.util.spec_from_file_location("build_asset_catalog", PKG / "tools" / "build_asset_catalog.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    errors: list[str] = []
    fail = errors.append
    b = load_builder()

    catalog_text = (PKG / "document-asset-catalog.json").read_text()
    deps_text = (PKG / "document-dependencies.json").read_text()
    built_catalog, built_deps = b.build()
    if catalog_text != b.render(built_catalog) or deps_text != b.render(built_deps):
        fail("build: catalog files differ from tools/build_asset_catalog.py output (run it, review the diff)")
    catalog, deps = json.loads(catalog_text), json.loads(deps_text)
    types = catalog["assetTypes"]
    by_id = {t["assetTypeId"]: t for t in types}

    # ids
    if len(by_id) != len(types):
        fail("ids: duplicate assetTypeId")
    machines = {p.stem for p in (PKG / "machines").glob("*.json")}
    agents = {}
    for p in sorted((PKG / "agent-candidates" / "ai-governance-regime").glob("*.agent.json")):
        d = json.loads(p.read_text())
        agents[d["behaviorId"]] = d
    for t in types:
        prod = t["producer"]
        if "machine" in prod and prod["machine"] not in machines:
            fail(f"ids: {t['assetTypeId']} producer machine {prod['machine']} not in machines/")
        if "agent" in prod:
            if prod["agent"] not in agents:
                fail(f"ids: {t['assetTypeId']} producer agent {prod['agent']} not in agent-candidates/")
            elif agents[prod["agent"]]["machine"]["id"] != prod["machine"]:
                fail(f"ids: {t['assetTypeId']}: {prod['agent']} belongs to {agents[prod['agent']]['machine']['id']}, not {prod['machine']}")

    # agents
    producing = {t["producer"].get("agent") for t in types}
    excused = {n["agent"] for n in catalog["notAssets"]}
    for a in agents:
        if a not in producing and a not in excused:
            fail(f"agents: {a} produces no catalogued asset type and is not listed in notAssets")
        if a in producing and a in excused:
            fail(f"agents: {a} is both a producer and in notAssets")

    pending: list[str] = []
    # writers (GOV-SD-30): an agent that produces a POD document holds pod.write
    # and the frame's pod:write scope, and only such an agent does; an agent
    # that produces a frame return can write the return. A new writer is a new
    # grant here and in tools/build_machines.py, never an exception.
    for t in types:
        a = agents.get(t["producer"].get("agent", ""))
        if not a:
            continue
        caps, scopes = set(a["capabilities"]), set(a["dispatch"].get("frameScopes", []))
        if t["storage"] == "pod-asset" and not ({"pod.write"} <= caps and {"pod:write"} <= scopes):
            if t.get("pendingWriterGrant"):
                pending.append(f"{a['behaviorId']} -> {t['assetTypeId']}")
                continue
            fail(f"writers: {a['behaviorId']} produces pod asset {t['assetTypeId']} without pod.write and the pod:write frame scope (GOV-SD-30)")
        if t["storage"] == "frame-return" and not ({"frame.return.write"} <= caps and {"frame:return"} <= scopes):
            fail(f"writers: {a['behaviorId']} produces frame return {t['assetTypeId']} without frame.return.write and the frame:return scope")
    pod_producers = {t["producer"].get("agent") for t in types if t["storage"] == "pod-asset"}
    for name, a in agents.items():
        if "pod.write" in a["capabilities"] and name not in pod_producers:
            fail(f"writers: {name} holds pod.write but produces no pod asset (GOV-SD-30: only then)")

    # proven (GOV-SD-32): provisional rule sets are not memorialized in the POD
    cand, proven = by_id.get("CANDIDATE-RULE-SET"), by_id.get("PROVEN-RULE-SET")
    if not cand or cand["storage"] != "frame-return":
        fail("proven: CANDIDATE-RULE-SET (provisional) must be a frame return, never a POD document (GOV-SD-32)")
    if not proven or proven["storage"] != "pod-asset":
        fail("proven: PROVEN-RULE-SET must be the POD document (GOV-SD-32)")
    else:
        ups = {e["upstream"] for e in deps["edges"] if e["downstream"] == "PROVEN-RULE-SET"}
        for need in ("CANDIDATE-RULE-SET", "REPLAY-REPORT", "PARITY-CERTIFICATE"):
            if need not in ups:
                fail(f"proven: PROVEN-RULE-SET does not follow {need} (GOV-SD-32)")
        signed = {e["upstream"] for e in deps["edges"] if e["downstream"] == "QUORUM-LEDGER"}
        if "CANDIDATE-RULE-SET" in signed or "PROVEN-RULE-SET" not in signed:
            fail("proven: the quorum signs the proven set, never the provisional one (GOV-SD-32)")

    # frames (GOV-SD-31): every workflow runs in a frame, every agent is
    # dispatched with its frame's capability
    contract = json.loads((PKG / "agentic-workflow-contract.json").read_text())
    for w in contract["workflows"]:
        if w["frame"].lower().startswith("no frame"):
            fail(f"frames: {w['id']} runs without a frame (GOV-SD-31)")
    for name, a in agents.items():
        if not {"frame:read", "frame:return"} <= set(a["dispatch"].get("frameScopes", [])):
            fail(f"frames: {name} is not dispatched with a frame (GOV-SD-31)")

    # contracts
    shapes, drafts = b.shacl_shapes(), b.draft_schemas()
    classes = ({t.get("rdfClass") for t in types} | {f["rdfClass"] for f in catalog["frameContracts"]}
               | {c for t in types for c in t.get("receivedClasses", [])})
    for name, s in shapes.items():
        if s["targetClass"] and f"re:{s['targetClass']}" not in classes:
            fail(f"contracts: SHACL target class re:{s['targetClass']} is neither an asset type nor a frame contract")
    primary_drafts = {t["primaryFor"]["draft"] for t in types if "draft" in t.get("primaryFor", {})}
    for name in drafts:
        if name not in primary_drafts:
            fail(f"contracts: draft schema {name} is no asset type's primaryFor")
    for t in types:
        p = t.get("primaryFor", {})
        need = set()
        if "shacl" in p:
            need |= set(shapes[p["shacl"]]["required"])
        if "draft" in p:
            need |= {b.bare(f) for f in drafts[p["draft"]] if f not in b.ENVELOPE}
        settled = {st["field"].split(".")[0] for st in t.get("settled", [])}
        missing = sorted(need - set(t["requiredFields"]) - settled)
        if missing:
            fail(f"contracts: {t['assetTypeId']} drops received fields without settling them: {missing}")
        for st in t.get("settled", []):
            if not st.get("became"):
                fail(f"contracts: {t['assetTypeId']} settles {st['field']} without saying what became of it")

    # graph
    nodes = set(deps["nodes"])
    if nodes != set(by_id):
        fail("graph: dependency nodes differ from the asset types")
    adj: dict[str, list[str]] = {n: [] for n in nodes}
    for e in deps["edges"]:
        if e["upstream"] not in nodes or e["downstream"] not in nodes:
            fail(f"graph: edge names an unknown type: {e}")
            continue
        adj[e["upstream"]].append(e["downstream"])
    state: dict[str, int] = {}

    def visit(n: str) -> bool:
        state[n] = 1
        for m in adj[n]:
            if state.get(m) == 1 or (m not in state and not visit(m)):
                return False
        state[n] = 2
        return True

    if not all(visit(n) for n in sorted(nodes) if n not in state):
        fail("graph: dependencies are cyclic")

    # lifecycle and storage
    states = catalog["lifecycleStates"]["states"]
    for t in types:
        if t["storage"] not in b.STORAGE:
            fail(f"storage: {t['assetTypeId']} has unknown storage {t['storage']}")
        if t["storage"] == "pod-asset" and t["lifecycle"] != states:
            fail(f"lifecycle: {t['assetTypeId']} is a pod asset without the lifecycle's states")
        if t["storage"] != "pod-asset" and t["lifecycle"] is not None:
            fail(f"lifecycle: {t['assetTypeId']} is not a pod asset but carries lifecycle states")
        if t["storage"] == "open" and not re.search(r"GOV-R\d+", t.get("storageNote", "")):
            fail(f"storage: {t['assetTypeId']} storage is open without naming its finding")

    # sources
    sources = json.loads((PKG / "governance-sources.json").read_text())
    signals = {s["signal"] for s in sources["signals"]}
    sensors = {c["sensorId"]: c for c in sources["completionSources"]}
    for t in types:
        if "closesSignal" in t and t["closesSignal"] not in signals:
            fail(f"sources: {t['assetTypeId']} closesSignal {t['closesSignal']} not in governance-sources.json")
        if "completionSensor" in t:
            c = sensors.get(t["completionSensor"])
            if not c:
                fail(f"sources: {t['assetTypeId']} completionSensor {t['completionSensor']} not in governance-sources.json")
            elif c["agent"] != t["producer"].get("agent"):
                fail(f"sources: {t['assetTypeId']} completionSensor belongs to {c['agent']}")

    # schemas
    ids = [t["schema"]["$id"] for t in types]
    if len(set(ids)) != len(ids):
        fail("schemas: duplicate planned $id")
    for t in types:
        sid = t["schema"]["$id"]
        if not sid.startswith(b.SCHEMA_ID_BASE):
            fail(f"schemas: {t['assetTypeId']} $id outside {b.SCHEMA_ID_BASE}")
        if re.search(r"/v?\d+(\.\d+)*/", sid[len("https://"):]):
            fail(f"schemas: {t['assetTypeId']} $id carries a version segment (GOV-SD-25)")
        if t["schema"]["status"] == "written":
            path = PKG / t["schema"]["path"]
            if not path.exists():
                fail(f"schemas: {t['assetTypeId']} marked written but {t['schema']['path']} is missing")
                continue
            sch = json.loads(path.read_text())
            if sch.get("$id") != sid:
                fail(f"schemas: {t['assetTypeId']} schema file $id differs from the catalog's")
            if sch["properties"].get("schemaVersion", {}).get("const") != t["schema"]["version"] or "schemaVersion" not in sch["required"]:
                fail(f"schemas: {t['assetTypeId']} does not carry its version in a required schemaVersion field (GOV-SD-25)")
            if sch["properties"].get("@type", {}).get("const") != t["rdfClass"].removeprefix("re:"):
                fail(f"schemas: {t['assetTypeId']} @type differs from the catalog's rdfClass")

    # framework
    pinned = (PKG / "source-requirements.json").exists()
    for t in types:
        refs = t["frameworkRefs"]
        if refs and not pinned and "not pinned" not in refs["status"]:
            fail(f"framework: {t['assetTypeId']} crosswalk presented as pinned before step 3")

    # paths
    for rel in (b.SHACL, b.DRAFTS):
        if not rel.exists():
            fail(f"paths: {rel.relative_to(PKG)} missing")
    for t in types:
        for rel in (t.get("template", {}).get("path"), t.get("receivedTemplate")):
            if rel and not (PKG / rel).exists():
                fail(f"paths: {t['assetTypeId']} template {rel} missing")

    if pending:
        print("writers: pending grants (GOV-SD-30, awaiting the owner): " + "; ".join(pending))
    open_storage = sorted(t["assetTypeId"] for t in types if t["storage"] == "open")
    print(f"asset types: {len(types)}; edges: {len(deps['edges'])}; not assets: {len(catalog['notAssets'])}; "
          f"frame contracts: {len(catalog['frameContracts'])}; open storage: {', '.join(open_storage) or 'none'}")
    for e in errors:
        print("FAIL: " + e)
    print("PASS" if not errors else f"{len(errors)} failure(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
