#!/usr/bin/env python3
"""Build (or verify) the CES contract registry at domains/ces-contract-registry.json.

**What it registers.** One entry per *scope* — a set of machines a CES
output-stream contract can be recorded for. There are two kinds:

- `domain:<name>`, one per directory under `machines/domains/`, discovered
  rather than listed, so a domain becomes registrable the moment it exists.
- `corpus:<name>`, one per configured test-environment selection in
  `RealityEngine_CI/config/*-corpus.txt` — the same lists `startUniverse.sh`
  boots from. These are cross-domain by construction: `regression` reaches into
  five domains and into localAIStack.

**Why sharded at all.** The predecessor was one artifact for everything. A
machine added to one domain meant re-recording all of it, against a live
N-of-N runtime quorum, and reviewing a diff nobody could read. Divergence is a
property of machine shape and the corpus grows a domain at a time, so the
shard boundary that matches how the corpus mutates is the domain.

**What "current" means.** A shard is a recording of what the voting runtimes
(scripts/voting_set.py) did with a set of machines; it stays true only while that set is
unchanged. Each shard therefore carries the fingerprint of the corpus it was
recorded against (`corpusFingerprint`, written by the recorder), and this
builder compares it with the corpus as it stands. The comparison is per-machine,
so a stale shard names the machines that arrived, changed or left rather than
only reporting that it is stale — incremental addition is the expected way this
corpus grows, and "which ones" is the question a reader actually has.

**Versioning is content-addressed, not counted.** A shard's version is its
contract version and the first twelve hex of the corpus digest it was recorded
against (`2.0.0+corpus.79f4300a2a5b`). No counter is carried across builds, so
this stays a pure function of the corpus and the shards on disk: two people
building it from the same inputs get the same file, and a version that changed
says exactly which input moved. A monotonic revision would have to be
remembered, and a remembered number is one that can be wrong.

**Recording is not this script's job.** Shards are derived from a live N-of-N
quorum by `RealityEngine_CI/scripts/record-ces-contracts.py` (the earlier
`regression-ces-contracts.py` and `record-ces-contract-shards.sh` are retired,
RealityEngine_CI#376). This repo owns the
corpus and therefore owns the question of whether a recording still describes
it; it does not own the runtimes and does not pretend to record anything. A
scope with no shard on disk is registered as `unrecorded` — a named gap, not an
absence.

Usage:
  python3 scripts/build-ces-contract-registry.py --write   # regenerate
  python3 scripts/build-ces-contract-registry.py --check   # fail if stale
  python3 scripts/build-ces-contract-registry.py --status  # human summary, no write
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ces_corpus_fingerprint as fp  # noqa: E402
from voting_set import QUORUM_NAME, VOTING_RUNTIMES  # noqa: E402


def _runtimes_phrase() -> str:
    """`cpp, lsp, scala, rust and go`: the voters, for the registry's prose."""
    return ", ".join(VOTING_RUNTIMES[:-1]) + " and " + VOTING_RUNTIMES[-1]

REPO_ROOT = Path(__file__).resolve().parent.parent
MACHINES = REPO_ROOT / "machines"
DOMAINS = MACHINES / "domains"
REGISTRY = REPO_ROOT / "domains" / "ces-contract-registry.json"

def _discover_ci_root() -> Path | None:
    """Where RealityEngine_CI is, across the layouts this runs in.

    Locally the two repos are siblings (`../RealityEngine_CI`). In the CI
    workflow the RealityEngine_CI checkout is the *workspace root* and this repo
    is a subdirectory of it, so the sibling path does not exist. Probing for a
    marker rather than assuming a layout, because assuming produced a gate that
    reported the registry stale in CI while it was correct on every developer
    machine -- the shards were simply unreachable, and unreachable was being
    read as absent.
    """
    marker = Path("scripts") / "record-ces-contracts.py"
    env = os.environ.get("REALITY_ENGINE_CI_DIR")
    if env:
        # Authoritative when set. Falling back to a probe would mean an explicit
        # override could be silently ignored, and the operator would be reading
        # results from a repo they did not name.
        root = Path(env)
        return root if (root / marker).is_file() else None
    for c in (REPO_ROOT.parent / "RealityEngine_CI", REPO_ROOT.parent):
        if (c / marker).is_file():
            return c
    return None


CI_ROOT = _discover_ci_root()
# Absent only when RealityEngine_CI is not checked out alongside. Shard paths
# stay well-formed so the registry still records where a shard *would* live.
# One resolved path, so no call site has to remember the fallback. CI_ROOT stays
# None-able because "is RealityEngine_CI reachable?" is a real question the check
# has to answer differently from "does the registry disagree?".
CI_DIR = CI_ROOT or (REPO_ROOT.parent / "RealityEngine_CI")
SHARD_DIR = CI_DIR / "config" / "ces-contracts"
LOCAL_AI_MACHINES = REPO_ROOT.parent / "localAIStack" / "data" / "machines"
# Machine-factory candidates: not admitted, so not under machines/, but a
# test-environment selection may name them (RealityEngine_CI
# config/extension-corpus.txt). Only each package's machines/ directory is a
# root; its manifests, Sources and agent candidates are not machines.
FACTORY_DOMAINS = REPO_ROOT / "machine_factory" / "domains"

# The regression corpus once had a shard of its own outside the directory,
# config/ces-contracts.json, written by the retired recorder. record-ces-contracts.py
# writes every scope as config/ces-contracts/<kind>-<name>.json, regression
# included, so that path is gone and pointing at it left corpus:regression
# `unrecorded` however often it was recorded (RealityEngine_CI#528).

MAX_CHAIN_DEPTH = 4  # the recorder's cap; mirrored so counts are comparable


# ── Scope discovery ─────────────────────────────────────────────────────────

def missing_corpus_roots() -> list[str]:
    """Corpus roots this checkout cannot see.

    A corpus selection can name machines owned by another repo -- the regression
    corpus draws `rag_corrective_cycle`, `session_rag_context` and
    `session_agent_context` from localAIStack. Where that repo is not checked
    out those three do not resolve, the scope silently shrinks from 21 machines
    to 18, its fingerprint changes, and a registry built with all three present
    is then reported stale.

    It is not stale. Three machines are invisible, which is a fact about the
    checkout and not about the corpus -- the same distinction the CI_ROOT
    handling draws, and the same one this artifact class exists to keep.
    """
    return [str(r) for r in (LOCAL_AI_MACHINES,) if not r.is_dir()]


def corpus_roots() -> list[Path]:
    """Where a selection's machines may live. More than one repo, deliberately.

    Three of the regression selection's entries are owned by localAIStack, and
    a scope that silently resolves 18 of 21 is a narrower scope wearing the name
    of a wider one.
    """
    return [MACHINES, LOCAL_AI_MACHINES]


def factory_machine_dirs() -> list[Path]:
    """Each factory package's machines/ directory, in name order."""
    if not FACTORY_DOMAINS.is_dir():
        return []
    return sorted(d / "machines" for d in FACTORY_DOMAINS.iterdir() if (d / "machines").is_dir())


def corpus_files() -> dict[str, Path]:
    """Basename → path across every corpus root. Corpus filenames are globally unique.

    Machine-factory candidates are not corpus roots: see factory_candidates().
    """
    out: dict[str, Path] = {}
    for root in corpus_roots():
        if root.is_dir():
            for f in sorted(root.rglob("*.json")):
                out.setdefault(f.name, f)
    return out


def factory_candidates() -> set[str]:
    """Basenames of every machine-factory candidate (machine_factory/domains/*/machines/).

    A test-environment selection may boot candidates (RealityEngine_CI
    config/extension-corpus.txt), but **a candidate is outside every registry
    check until it is admitted**. Its entry is neither a member of the scope,
    nor in its fingerprint or chain count, nor an unresolved entry. So a work in
    progress in the factory, its edits, additions and renames included, cannot
    make this registry stale. At admission the machine moves under
    machines/domains/<slug>/, resolves from the corpus root first and joins the
    scope as a member; the admission change regenerates this registry.
    """
    return {f.name for d in factory_machine_dirs() for f in d.glob("*.json")}


def domain_scopes() -> dict[str, list[Path]]:
    if not DOMAINS.is_dir():
        return {}
    return {f"domain:{d.name}": sorted(d.rglob("*.json"))
            for d in sorted(DOMAINS.iterdir()) if d.is_dir()}


def corpus_scopes(files: dict[str, Path]) -> tuple[dict[str, list[Path]], dict[str, list[str]]]:
    """The configured test-environment selections, and any entries that do not resolve.

    Unresolved entries are carried into the registry rather than dropped. A
    selection naming a machine that no longer exists is a finding about the
    selection; deleting it here would leave the registry describing a corpus
    nobody configured.
    """
    scopes: dict[str, list[Path]] = {}
    unresolved: dict[str, list[str]] = {}
    candidates = factory_candidates()
    config = CI_DIR / "config"
    if not config.is_dir():
        return scopes, unresolved
    for listing in sorted(config.glob("*-corpus.txt")):
        name = listing.stem[: -len("-corpus")]
        paths, missing = [], []
        for line in listing.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            base = line.split("/")[-1]
            if base in files:
                paths.append(files[base])
            elif base not in candidates:  # a candidate is outside the check until admitted
                missing.append(base)
        scopes[f"corpus:{name}"] = paths
        if missing:
            unresolved[f"corpus:{name}"] = sorted(missing)
    return scopes, unresolved


# ── Chain count (what a shard would have to cover) ──────────────────────────

def chain_count(path: Path) -> int:
    """Chains the recorder would enumerate from this machine.

    Registered so a scope states its size in the unit the recording actually
    costs. Machine count does not: a domain of 70 machines yields 104 chains and
    one of 71 yields 277, so planning a run from machine counts plans the wrong
    run.
    """
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return 0
    machine = raw.get("machine", raw) if isinstance(raw, dict) else {}
    mapping = machine.get("perceptualMapping") or {}
    if not mapping.get("input") or not mapping.get("output"):
        return 0
    total = 0
    for seq in machine.get("sequences") or []:
        events = seq.get("events") or []
        by_id = {e["id"]: e for e in events if "id" in e}

        def walk(trail: list[dict[str, Any]]) -> None:
            nonlocal total
            tail = trail[-1]
            if tail.get("outputEvents"):
                total += 1
            if len(trail) >= MAX_CHAIN_DEPTH:
                return
            seen = {e["id"] for e in trail}
            for nid in tail.get("nextEventIds") or []:
                nxt = by_id.get(nid)
                if nxt and nxt["id"] not in seen:
                    walk([*trail, nxt])

        for event in events:
            if event.get("isInitial"):
                walk([event])
    return total


# ── Shards ──────────────────────────────────────────────────────────────────

def shard_path(scope: str) -> Path:
    kind, _, name = scope.partition(":")
    return SHARD_DIR / f"{kind}-{name}.json"


def read_shard(path: Path) -> dict[str, Any] | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def rel_to_repo(path: Path) -> str:
    """A path as written into the registry: canonical, not resolved.

    Shards live in the CI repo, so most come out as `../RealityEngine_CI/...`.
    That the registry has to point outside this repo is the honest shape of the
    thing: the corpus is here, the runtimes that record against it are not.

    **Canonical, because the two repos sit differently in different places.**
    Locally they are siblings; in the e2e-tests workflow the RealityEngine_CI
    checkout is the workspace root and this repo is a subdirectory of it. A path
    computed from wherever CI happens to be resolves to `../RealityEngine_CI/...`
    in one and `../config/...` in the other, so the same corpus and the same
    shards produced two different registries and the gate called the committed
    one stale. It was not stale; it was written on a different machine layout.

    This field records where a shard *belongs*, which is a fact about the two
    repos and not about this checkout. So a path under the CI root is always
    spelled against the repository name.
    """
    resolved = path.resolve()
    try:
        return resolved.relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError:
        pass
    try:
        return "../RealityEngine_CI/" + resolved.relative_to(CI_DIR.resolve()).as_posix()
    except ValueError:
        try:
            return "../" + resolved.relative_to(REPO_ROOT.resolve().parent).as_posix()
        except ValueError:
            return path.as_posix()


def scope_entry(scope: str, paths: list[Path], unresolved: list[str]) -> dict[str, Any]:
    current = fp.fingerprint_paths(paths, MACHINES)
    kind, _, name = scope.partition(":")
    path = shard_path(scope)
    shard = read_shard(path)

    entry: dict[str, Any] = {
        "kind": kind,
        "name": name,
        "artifact": rel_to_repo(path),
        "machineCount": len(paths),
        "chainCount": sum(chain_count(p) for p in paths),
        "corpus": current,
    }
    if unresolved:
        entry["unresolvedSelectionEntries"] = unresolved

    if shard is None:
        entry["status"] = "unrecorded"
        entry["version"] = None
        return entry

    recorded = shard.get("corpusFingerprint")
    contract_version = shard.get("version", "unknown")
    entry["recording"] = {
        "contractVersion": contract_version,
        "generatedBy": shard.get("generatedBy"),
        # Shard schema 1.x carried quorum as {"rule": "3-of-3", ...}; 2.x, written
        # by record-ces-contracts.py, carries the rule string directly. Both are
        # read rather than one being migrated, because a shard states the terms it
        # was recorded under and rewriting that would be editing the record.
        "quorum": ((shard.get("quorum") or {}).get("rule")
                   if isinstance(shard.get("quorum"), dict) else shard.get("quorum")),
        "runtimes": shard.get("runtimes"),
        "machineCorpus": shard.get("machineCorpus"),
        "counts": shard.get("counts"),
        "recordedCorpusDigest": (recorded or {}).get("digest"),
    }

    if recorded is None:
        # A shard predating the fingerprint. It cannot be shown to describe the
        # current corpus, and cannot be shown not to — which is not the same as
        # being current, and is not recorded as though it were.
        entry["status"] = "undatable"
        entry["version"] = f"{contract_version}+corpus.unknown"
        entry["note"] = ("recorded before shards carried a corpus fingerprint; "
                         "re-record to make staleness decidable")
        return entry

    drift = fp.compare(recorded, current)
    if fp.is_current(recorded, current):
        entry["status"] = "recorded"
    else:
        entry["status"] = "stale"
        entry["drift"] = drift
    entry["version"] = f"{contract_version}+corpus.{recorded['digest'][7:19]}"
    entry["expectedVersion"] = f"{contract_version}+corpus.{current['digest'][7:19]}"
    return entry


# ── Document ────────────────────────────────────────────────────────────────

def build() -> dict[str, Any]:
    files = corpus_files()
    scopes: dict[str, list[Path]] = {}
    scopes.update(domain_scopes())
    corpus, unresolved = corpus_scopes(files)
    scopes.update(corpus)

    entries = {s: scope_entry(s, p, unresolved.get(s, [])) for s, p in sorted(scopes.items())}
    status_counts: dict[str, int] = {}
    for e in entries.values():
        status_counts[e["status"]] = status_counts.get(e["status"], 0) + 1

    return {
        "schemaVersion": "1.0.0",
        "purpose": ("Generated registry of CES output-stream contract shards — one per "
                    "corpus domain and per configured test-environment corpus. Regenerate "
                    "with scripts/build-ces-contract-registry.py --write; do not edit by hand."),
        "derivedFrom": f"{QUORUM_NAME} agreement across the {_runtimes_phrase()} runtimes",
        "contract": "../RealityEngine_CI/docs/QUORUM_CONTRACT.md",
        "recordedBy": "../RealityEngine_CI/scripts/record-ces-contracts.py",
        "fingerprintAlgorithm": fp.ALGORITHM,
        "candidatePolicy": ("A corpus selection may name machine-factory candidates "
                            "(machine_factory/domains/*/machines/). They are outside every scope's "
                            "members, fingerprint and counts until admitted, so factory work in "
                            "progress never makes this registry stale."),
        "scopeCount": len(entries),
        "statusCounts": dict(sorted(status_counts.items())),
        # Summed across scopes, which overlap: every corpus selection's
        # machines also belong to a domain. Not a count of distinct chains, and
        # named so it cannot be read as one.
        "chainCountAcrossScopes": sum(e["chainCount"] for e in entries.values()),
        "scopes": entries,
    }


def render(document: dict[str, Any]) -> str:
    return json.dumps(document, indent=2, sort_keys=True) + "\n"


def summarize(document: dict[str, Any]) -> None:
    order = {"stale": 0, "undatable": 1, "unrecorded": 2, "recorded": 3}
    rows = sorted(document["scopes"].items(),
                  key=lambda kv: (order.get(kv[1]["status"], 9), kv[0]))
    width = max(len(s) for s, _ in rows)
    for scope, e in rows:
        detail = ""
        if e["status"] == "stale":
            d = e["drift"]
            detail = (f"  +{len(d['added'])} added / ~{len(d['changed'])} changed"
                      f" / -{len(d['removed'])} removed")
        elif e["status"] == "recorded":
            c = e["recording"]["counts"] or {}
            detail = (f"  {c.get('agreed', '?')} agreed / {c.get('disagreement', '?')} disagreement"
                      f" / {c.get('noRuntimeEmits', '?')} silent / {c.get('unmeasurable', '?')} unmeasurable")
        print(f"{scope:<{width}}  {e['status']:<10} {e['machineCount']:>5} machines"
              f" {e['chainCount']:>6} chains{detail}")
    print()
    print(f"{document['scopeCount']} scopes, "
          f"{document['chainCountAcrossScopes']} chains across scopes (they overlap): "
          + ", ".join(f"{n} {s}" for s, n in document["statusCounts"].items()))



def rerecord_commands(scopes) -> list[str]:
    """How to re-record each scope, in RealityEngine_CI, with the current recorder.

    A shard must be re-recorded under the stimulus it was recorded under: a
    domain from a full-corpus universe (`--only`), a test-environment corpus
    from a universe booted on that manifest (`--corpus`). The retired
    `record-ces-contract-shards.sh` refuses to run, so it must never be the
    advice a stale gate gives.
    """
    lines = []
    for scope in sorted(scopes):
        kind, _, name = scope.partition(":")
        if kind == "domain":
            lines.append(f"cd ../RealityEngine_CI && python3 scripts/record-ces-contracts.py --only {name} --write"
                         f"   # {scope}: universe booted on the full corpus")
        elif kind == "corpus":
            lines.append(f"cd ../RealityEngine_CI && python3 scripts/record-ces-contracts.py --corpus {name} --write"
                         f"   # {scope}: universe booted on config/{name}-corpus.txt")
        else:
            lines.append(f"# {scope}: no recorder mapping for scope kind {kind!r}")
    return lines

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="regenerate the registry")
    mode.add_argument("--check", action="store_true", help="fail when the registry is stale")
    mode.add_argument("--status", action="store_true", help="print a summary; write nothing")
    parser.add_argument("--require-recorded", action="store_true",
                        help="with --check, also fail on any scope not currently recorded")
    args = parser.parse_args()

    document = build()
    serialized = render(document)

    if args.status:
        summarize(document)
        return 0

    if args.check:
        existing = REGISTRY.read_text(encoding="utf-8") if REGISTRY.exists() else None
        absent_roots = missing_corpus_roots()
        if CI_ROOT is None or absent_roots:
            # The shards live in RealityEngine_CI. Without it there is nothing to
            # read a recording status from, and every scope would resolve
            # `unrecorded` -- which compared against a registry recording them as
            # recorded reads as "stale" when the truth is "not visible from here".
            # Absence of evidence is not evidence of drift; that conflation is
            # what this whole artifact class exists to stop.
            #
            # The corpus-derived half is still checked, and it is the half this
            # repo owns: which scopes exist, how big they are, and the fingerprint
            # of each. A machine added here without rebuilding the registry still
            # fails, so the gate is not hollowed out.
            def corpus_half(doc: dict[str, Any]) -> Any:
                # Domain scopes only. A `corpus:` selection can name machines
                # from an absent root, so its size and fingerprint are a
                # property of the checkout here, not of the corpus. Domains are
                # wholly owned by this repo and are always comparable.
                return {s: {k: e[k] for k in ("kind", "name", "machineCount",
                                              "chainCount", "corpus")}
                        for s, e in doc["scopes"].items() if e["kind"] == "domain"}
            if existing is None:
                print(f"missing: {REGISTRY.relative_to(REPO_ROOT)}", file=sys.stderr)
                return 1
            if corpus_half(json.loads(existing)) != corpus_half(document):
                print(f"stale: {REGISTRY.relative_to(REPO_ROOT)} does not match the corpus",
                      file=sys.stderr)
                print("regenerate with: python3 scripts/build-ces-contract-registry.py --write",
                      file=sys.stderr)
                return 1
            why = []
            if CI_ROOT is None:
                why.append("RealityEngine_CI is not checked out alongside, so the "
                           "shards are unreachable (set REALITY_ENGINE_CI_DIR)")
            if absent_roots:
                why.append("these corpus roots are absent, so selections naming "
                           "their machines resolve short: " + ", ".join(absent_roots))
            print(f"ces-contract-registry: corpus half verified — "
                  f"{document['scopeCount']} scopes. Full check SKIPPED because "
                  + "; ".join(why) + ".")
            return 0
        if existing != serialized:
            print(f"stale: {REGISTRY.relative_to(REPO_ROOT)} does not match the corpus",
                  file=sys.stderr)
            print("regenerate with: python3 scripts/build-ces-contract-registry.py --write",
                  file=sys.stderr)
            return 1
        if args.require_recorded:
            unmet = {s: e["status"] for s, e in document["scopes"].items()
                     if e["status"] != "recorded"}
            if unmet:
                for scope, status in sorted(unmet.items()):
                    print(f"{status}: {scope}", file=sys.stderr)
                print(f"re-record against a live {QUORUM_NAME} universe:", file=sys.stderr)
                for line in rerecord_commands(unmet):
                    print(f"    {line}", file=sys.stderr)
                return 1
        print(f"ces-contract-registry: verified — {document['scopeCount']} scopes, "
              + ", ".join(f"{n} {s}" for s, n in document["statusCounts"].items()))
        return 0

    REGISTRY.parent.mkdir(parents=True, exist_ok=True)
    REGISTRY.write_text(serialized, encoding="utf-8")
    print(f"wrote {REGISTRY.relative_to(REPO_ROOT)}")
    summarize(document)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
