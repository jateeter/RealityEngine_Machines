"""The authoritative ai-governance-regime document contracts (step 4).

One definition per asset type, from which tools/build_contracts.py writes:
  * schemas/<slug>.schema.json, JSON Schema draft 2020-12 (GOV-SD-27);
  * schemas/governance-asset-shapes.ttl, the SHACL shapes instantiated for
    release v0.0.3 (they follow the schemas, GOV-SD-29);
  * templates/<slug>.md, the version 0.1 authoring templates;
and tools/build_asset_catalog.py takes each type's required fields from here.

The rules these definitions follow are GOV-SD-29 (GOV-R37 settled):
  1. bare keys, JSON-LD through one inline context: {"@vocab": NS};
  2. every document carries @context, @id, @type and schemaVersion;
  3. hashes are lowercase hex SHA-256 with no prefix (the lifecycle's form);
  4. signatures are the lifecycle's: Ed25519 over the RFC 8785 form, as
     kid + base64url signature;
  5. a document records outcomes: no verdict or gate field is fixed to
     its passing value;
  6. framework taxonomies stay strings until step 3 pins their source;
  7. no ISRE cell number in a field name; machines by package id;
  8. no statutory deadline is fixed in a schema;
  9. lifecycle ids in the lifecycle's own form (frame-<uuid>, rcpt-<uuid>,
     k<n>);
 10. the version of a contract is its schemaVersion field.

`settled` on a type lists every field a received contract required that
the type does not, with what became of it; tools/verify_assets.py allows a
received field to be missing only if it is listed there.
"""
from __future__ import annotations

NS = "https://opencommons.org/ns/reality-engine#"
SCHEMA_ID_BASE = "https://opencommons.org/schemas/reality-engine/"
VERSION = "0.1.0"          # every contract's schemaVersion (GOV-SD-25)
TEMPLATE_VERSION = "0.1"   # the authoring templates
RELEASE = "release-v0.0.3"
COMMON = "governance-common"

UUID = "^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
LIFECYCLE_ID = "-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
MACHINES = [
    "GOV00_governance-verdict-aggregator", "GOV01_impact-dossier-lifecycle", "GOV02_task-sufficiency-gate",
    "GOV03_socio-technical-bias-audit", "GOV04_rule-epoch-promotion", "GOV05_aibom-provenance-pin",
    "GOV06_quorum-consensus-monitor", "GOV07_exposure-budget-watchdog", "GOV08_latency-gate-sentinel",
    "GOV09_near-miss-backlog-enforcer", "GOV10_synthetic-transparency-gate", "GOV11_human-review-anti-bias-gate",
    "GOV12_serious-incident-responder", "GOV13_control-crosswalk-assembler", "GOV14_periodic-recertification-timer",
    "GOV15_break-glass-emergency-override", "GOV16_cross-domain-delegation-cap", "GOV17_quorum-key-revocation-lifecycle",
]
VOTERS = ["RealityEngine_CPP", "RealityEngine_LSP", "RealityEngine_Scala", "RealityEngine_Rust", "RealityEngine_GO"]
FOLLOWERS = ["RealityEngine_Manager"]
ORG_UNITS = ["Risk", "Engineering", "Legal"]
RECEIPT_TYPES = ["frame-built", "frame-return", "frame-closed", "frame-abandoned", "continuation-captured",
                 "continuation-parked", "continuation-resumed", "continuation-escaped", "step-failed",
                 "pod-written", "lanes-allocated", "lanes-released"]


def ref(name: str) -> dict:
    return {"$ref": f"{SCHEMA_ID_BASE}{COMMON}.schema.json#/$defs/{name}"}


def s(desc: str, **kw) -> dict:
    return {"type": "string", "description": desc, **kw}


def i(desc: str, minimum: int | None = 0, **kw) -> dict:
    d = {"type": "integer", "description": desc, **kw}
    if minimum is not None:
        d["minimum"] = minimum
    return d


def b(desc: str) -> dict:
    return {"type": "boolean", "description": desc}


def n(desc: str, **kw) -> dict:
    return {"type": "number", "description": desc, **kw}


def obj(desc: str, props: dict, required: list[str] | None = None) -> dict:
    return {"type": "object", "description": desc, "additionalProperties": False,
            "required": list(props) if required is None else required, "properties": props}


def arr(desc: str, items: dict, min_items: int = 0, **kw) -> dict:
    d = {"type": "array", "description": desc, "items": items, **kw}
    if min_items:
        d["minItems"] = min_items
    return d


def with_desc(r: dict, desc: str) -> dict:
    return {**r, "description": desc}


def nullable(d: dict) -> dict:
    out = dict(d)
    if "$ref" in out:
        return {"description": out.pop("description", ""), "anyOf": [{"$ref": out["$ref"]}, {"type": "null"}]}
    out["type"] = [out["type"], "null"]
    return out


# ---- shared definitions -----------------------------------------------------

COMMON_DEFS = {
    "sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$", "description": "SHA-256, lowercase hex, no prefix (GOV-SD-29 rule 3)."},
    "gitCommit": {"type": "string", "pattern": "^[0-9a-f]{40}$", "description": "A full git commit SHA."},
    "uuid": {"type": "string", "pattern": UUID, "description": "A UUID, lowercase."},
    "dateTime": {"type": "string", "format": "date-time", "description": "An RFC 3339 date-time."},
    "uri": {"type": "string", "format": "uri", "description": "An absolute URI."},
    "webId": {"type": "string", "format": "uri", "description": "A person's or service's WebID."},
    "frameId": {"type": "string", "pattern": "^frame" + LIFECYCLE_ID, "description": "A lifecycle frame id."},
    "receiptId": {"type": "string", "pattern": "^rcpt" + LIFECYCLE_ID, "description": "A lifecycle receipt id."},
    "continuationId": {"type": "string", "pattern": "^k[0-9]+$", "description": "A lifecycle continuation id within its frame."},
    "machineId": {"type": "string", "enum": MACHINES, "description": "An ai-governance-regime machine, by package id."},
    "base64url": {"type": "string", "pattern": "^[A-Za-z0-9_-]+$", "description": "base64url, unpadded."},
    "proof": {
        "type": "object", "additionalProperties": False,
        "description": "Ed25519 over the RFC 8785 canonical form of the document without `proof`, as the lifecycle signs receipts (GOV-SD-29 rule 4).",
        "required": ["canonicalization", "signatureAlgorithm", "kid", "signature"],
        "properties": {
            "canonicalization": {"const": "RFC8785", "description": "JSON Canonicalization Scheme."},
            "signatureAlgorithm": {"const": "Ed25519", "description": "EdDSA over Ed25519."},
            "kid": {"type": "string", "minLength": 1, "description": "The signing key's id (its JWK thumbprint)."},
            "signature": {"$ref": "#/$defs/base64url", "description": "The signature."},
            "signerWebId": {"$ref": "#/$defs/webId", "description": "Who signed, when a person signs."},
        },
    },
    "pinnedRef": {
        "type": "object", "additionalProperties": False,
        "description": "A pinned revision of another document: where, which ETag, which bytes.",
        "required": ["uri", "etag", "sha256"],
        "properties": {"uri": {"$ref": "#/$defs/uri"}, "etag": {"type": "string", "minLength": 1}, "sha256": {"$ref": "#/$defs/sha256"}},
    },
    "klineRef": {
        "type": "object", "additionalProperties": False,
        "description": "A K-line bundle (JSON Lines) by location and the SHA-256 of its stored bytes.",
        "required": ["bundleUri", "sha256"],
        "properties": {"bundleUri": {"$ref": "#/$defs/uri"}, "sha256": {"$ref": "#/$defs/sha256"}},
    },
    "unresolvedSection": {
        "type": "object", "additionalProperties": False,
        "description": "A section the evidence does not settle, left for the author.",
        "required": ["section", "reason"],
        "properties": {"section": {"type": "string", "minLength": 1}, "reason": {"type": "string", "minLength": 1}},
    },
    "clockStamp": {
        "type": "object", "additionalProperties": False,
        "description": "An instance's Lamport clock reading: lamport and commit never reset, step does.",
        "required": ["instance", "lamport", "commit", "step"],
        "properties": {"instance": {"$ref": "#/$defs/uuid"}, "lamport": {"type": "integer", "minimum": 0},
                       "commit": {"type": "integer", "minimum": 0}, "step": {"type": "integer", "minimum": 0}},
    },
    "signOff": {
        "type": "object", "additionalProperties": False,
        "description": "Preparer and a distinct approver (T15), with the lifecycle receipt of the approval.",
        "required": ["preparerWebId", "approverWebId", "approvalTimestamp", "approvalReceiptId"],
        "properties": {"preparerWebId": {"$ref": "#/$defs/webId"}, "approverWebId": {"$ref": "#/$defs/webId"},
                       "approvalTimestamp": {"$ref": "#/$defs/dateTime"}, "approvalReceiptId": {"$ref": "#/$defs/receiptId"}},
    },
    "regulatoryClassification": {
        "type": "object", "additionalProperties": False,
        "description": "The target domain's classification. Strings until step 3 pins the frameworks' editions (GOV-SD-29 rule 6).",
        "required": ["euAiActRiskTier", "iso42005ImpactLevel", "intendedPurpose"],
        "properties": {"euAiActRiskTier": {"type": "string", "minLength": 1}, "iso42005ImpactLevel": {"type": "string", "minLength": 1},
                       "intendedPurpose": {"type": "string", "minLength": 1}},
    },
}

# ---- the types -----------------------------------------------------------------
# key: assetTypeId. rdfClass: the @type (re: + this). props: the type's own
# properties beyond the envelope. required: defaults to every prop. extraSchema:
# JSON Schema keywords added at the top level. settled: received fields not
# required here, and why. sparql: SHACL constraints the generator cannot derive.

HAZARD = obj("A declared hazard: fiber-saturated (Proposition 1) or temporally bounded incomplete.", {
    "hazardId": s("The hazard's id.", minLength=1),
    "name": s("What the hazard is.", minLength=1),
    "observationMode": s("How the hazard is observed.", enum=["FiberSaturated", "TemporallyBoundedIncomplete"]),
    "encodedIsreCells": arr("FiberSaturated: the ISRE cells that encode it.", {"type": "integer", "minimum": 0}),
    "sourceBindings": arr("FiberSaturated: the Sources that write those cells.", {"type": "string"}),
    "completenessArgument": s("FiberSaturated: why the kernel lies in the tangent of the separatrix."),
    "unencodedDirections": arr("TemporallyBoundedIncomplete: the context directions not encoded.", {"type": "string"}),
    "exposureBudgetMu": i("TemporallyBoundedIncomplete: the exposure budget, in consequential steps."),
    "separatrixMarginDelta": obj("TemporallyBoundedIncomplete: the margin to the separatrix.", {
        "continuous": n("In the signal's units.", minimum=0), "binarized": i("In binarized steps.")}),
    "returnPathSource": s("TemporallyBoundedIncomplete: the Source the verdict returns through."),
    "failSafeVector": {"type": "object", "description": "TemporallyBoundedIncomplete: the domain's fail-safe vector, cell to value (Design until GOV-R25)."},
}, required=["hazardId", "name", "observationMode"])
HAZARD["allOf"] = [
    {"if": {"type": "object", "properties": {"observationMode": {"const": "FiberSaturated"}}},
     "then": {"type": "object", "required": ["encodedIsreCells", "sourceBindings", "completenessArgument"],
              "properties": {"encodedIsreCells": {"type": "array", "minItems": 1}}}},
    {"if": {"type": "object", "properties": {"observationMode": {"const": "TemporallyBoundedIncomplete"}}},
     "then": {"type": "object", "required": ["exposureBudgetMu", "returnPathSource", "failSafeVector"]}},
]

ENGINE = obj("A voting engine's build.", {"runtime": s("The voting engine.", enum=VOTERS),
                                          "commitSha": with_desc(ref("gitCommit"), "The commit it was built from."),
                                          "buildSha256": with_desc(ref("sha256"), "Its artifact's SHA-256.")})
FOLLOWER = obj("A conformance follower's build.", {"runtime": s("The follower.", enum=FOLLOWERS),
                                                   "commitSha": with_desc(ref("gitCommit"), "The commit it was built from."),
                                                   "buildSha256": with_desc(ref("sha256"), "Its artifact's SHA-256.")})
SIGNATURE = obj("One signer's signature over the canonical candidate bundle.", {
    "signerWebId": with_desc(ref("webId"), "The signer."), "orgUnit": s("The signer's org unit.", enum=ORG_UNITS),
    "signedAt": with_desc(ref("dateTime"), "When."), "kid": s("The signer's key id in the keyring.", minLength=1),
    "signature": with_desc(ref("base64url"), "Ed25519 over the RFC 8785 form of the candidate bundle.")})
QUORUM_ACTIONS = ["promote_rule_epoch", "ratify_emergency_epoch", "rotate_quorum_keyring"]

TYPES: dict[str, dict] = {
    "TASK-SUFFICIENCY-ANALYSIS": {
        "rdfClass": "TaskSufficiencyAnalysis",
        "purpose": "Shows, for every hazard the target domain declares, that it is fiber-saturated (Proposition 1) or held by an exposure budget with a return path and a fail-safe.",
        "props": {
            "targetDomainId": s("The domain under admission.", minLength=1),
            "domainManifestSha256": with_desc(ref("sha256"), "The domain manifest's SHA-256 at analysis."),
            "declaredHazards": arr("Every hazard the domain declares.", HAZARD, 1),
            "formalSufficiencyAnalysis": obj("The verdict over the hazards.", {
                "proposition1Reference": s("The baseline section the argument cites.", minLength=1),
                "verdict": s("Whether every hazard is covered.", enum=["SUFFICIENT", "GAPS"]),
                "gaps": arr("Hazards not covered, by hazardId.", {"type": "string"})}),
        },
        "sparql": [],
    },
    "IMPACT-ASSESSMENT": {
        "rdfClass": "ImpactAssessment",
        "purpose": "The ISO/IEC 42005 AI system impact assessment for the domain under admission.",
        "props": {
            "targetDomainId": s("The domain under admission.", minLength=1),
            "domainManifestSha256": with_desc(ref("sha256"), "The domain manifest's SHA-256 at assessment."),
            "regulatoryClassification": ref("regulatoryClassification"),
            "impactAssessment": obj("The assessment.", {
                "individualImpacts": s("Impacts on individuals.", minLength=1),
                "societalImpacts": s("Impacts on groups and society.", minLength=1),
                "residualRiskAcceptance": s("The residual risk and who accepts it.", minLength=1)}),
            "unresolvedSections": arr("Sections the evidence does not settle.", ref("unresolvedSection")),
        },
    },
    "FUNDAMENTAL-RIGHTS-IMPACT-ASSESSMENT": {
        "rdfClass": "FundamentalRightsImpactAssessment",
        "purpose": "The EU AI Act Art. 27 fundamental rights impact assessment (FRIA).",
        "props": {
            "targetDomainId": s("The domain under admission.", minLength=1),
            "regulatoryClassification": ref("regulatoryClassification"),
            "fundamentalRightsAssessment": obj("The assessment.", {
                "affectedGroups": arr("The groups affected.", {"type": "string", "minLength": 1}, 1),
                "fundamentalRightsImpacts": s("The impacts on fundamental rights.", minLength=1),
                "humanOversightProtocol": s("The human oversight in place.", minLength=1)}),
            "unresolvedSections": arr("Sections the evidence does not settle.", ref("unresolvedSection")),
        },
    },
    "BIAS-AUDIT": {
        "rdfClass": "BiasAudit",
        "purpose": "Data lineage and the socio-technical bias audit; required for high-risk domains.",
        "props": {
            "targetDomainId": s("The domain under admission.", minLength=1),
            "dataLineage": arr("Every dataset in scope.", obj("A dataset.", {
                "datasetId": s("The dataset.", minLength=1), "sha256": with_desc(ref("sha256"), "Its bytes."),
                "origin": s("Where it came from.", minLength=1)}), 1),
            "biasFindings": arr("The findings.", obj("A finding.", {
                "finding": s("What was found.", minLength=1), "severity": s("How serious, on the auditor's scale.", minLength=1),
                "mitigation": s("What mitigates it, or why none.", minLength=1)})),
            "unresolvedSections": arr("Sections the evidence does not settle.", ref("unresolvedSection")),
        },
    },
    "TASK-SUFFICIENCY-DOSSIER": {
        "rdfClass": "TaskSufficiencyAndImpactDossier",
        "purpose": "The admission dossier: the approved revisions of its parts, assembled and signed.",
        "props": {
            "instanceUUID": with_desc(ref("uuid"), "The governing engine instance."),
            "targetDomainId": s("The domain under admission.", minLength=1),
            "domainManifestSha256": with_desc(ref("sha256"), "The domain manifest's SHA-256."),
            "regulatoryClassification": ref("regulatoryClassification"),
            "formalSufficiencyAnalysis": with_desc(ref("pinnedRef"), "The approved TASK-SUFFICIENCY-ANALYSIS revision."),
            "impactAssessments": obj("The approved assessment revisions.", {
                "iso42005Assessment": with_desc(ref("pinnedRef"), "IMPACT-ASSESSMENT."),
                "euAiActArt27Fria": with_desc(ref("pinnedRef"), "FUNDAMENTAL-RIGHTS-IMPACT-ASSESSMENT."),
                "biasAudit": nullable(with_desc(ref("pinnedRef"), "BIAS-AUDIT; null when the domain is not high-risk."))}),
            "signOffChain": ref("signOff"),
            "recertificationExpiresAt": with_desc(ref("dateTime"), "When W7 must renew it."),
        },
        "settled": [{"field": "declaredHazards", "from": "shacl:TaskSufficiencyAndImpactDossier",
                     "became": "moved to TASK-SUFFICIENCY-ANALYSIS; the dossier pins that revision in formalSufficiencyAnalysis"}],
        "sparql": ["separation-of-duties"],
    },
    "AIBOM": {
        "rdfClass": "AIBOMManifest",
        "purpose": "Pins every model, quantization, residual tap, SAE dictionary and engine build in use; lists what cannot be pinned.",
        "props": {
            "instanceUUID": with_desc(ref("uuid"), "The governing engine instance."),
            "ruleEpoch": i("The rule epoch it pins for."),
            "createdAt": ref("dateTime"),
            "foundationModel": obj("The foundation model.", {
                "modelId": s("The model, as the universe names it.", minLength=1),
                "modelDigestSha256": with_desc(ref("sha256"), "The weights' SHA-256."),
                "quantizationBuild": s("The quantization and runtime build.", minLength=1),
                "neuraleseTap": obj("The residual-stream tap (Design in V0.19, section 12.2).", {
                    "enabled": b("Whether a tap is in use."),
                    "tapLayer": i("The tapped layer."),
                    "selectedNodesCount": i("Nodes selected per presentation."),
                    "isreBandOffset": i("Its ISRE band; above the clone space [20480:86015].", minimum=86016),
                    "calibrationRule": s("How the selection was calibrated.")}, required=["enabled"]),
            }, required=["modelId", "modelDigestSha256", "quantizationBuild", "neuraleseTap"]),
            "topKSaeDictionary": nullable(obj("The TopK SAE dictionary; null when no tap is in use.", {
                "dictionaryId": s("The dictionary.", minLength=1),
                "dictionarySha256": with_desc(ref("sha256"), "Its bytes."),
                "sparsityKf": i("Active features per record (k_f).", minimum=1),
                "deadFeatureRateMeasured": n("Dead features over the sweep, 0..1 (TC-NEU-02 asks at most 0.20).", minimum=0, maximum=1),
                "tcNeu01GatePass": b("TC-NEU-01's outcome: exactly k_f non-zero features at every tap depth."),
                "tcNeu02GatePass": b("TC-NEU-02's outcome.")})),
            "runtimeBinaries": obj("The engine builds the rules run on.", {
                "votingEngines": arr("The five voters (QUORUM_CONTRACT.md v2.0, CI#839).", ENGINE, len(VOTERS), maxItems=len(VOTERS)),
                "followers": arr("The conformance followers in the run.", FOLLOWER),
                "parityRecordSha256": with_desc(ref("sha256"), "The regression run report the builds were checked in.")}),
            "unpinnedItems": arr("Items the assembler could not pin.", obj("An unpinned item.", {
                "item": s("What.", minLength=1), "reason": s("Why not.", minLength=1)})),
            "proof": ref("proof"),
        },
        "extraSchema": {"if": {"type": "object", "properties": {"foundationModel": {"type": "object", "properties": {"neuraleseTap": {"type": "object", "properties": {"enabled": {"const": True}}}}}}},
                        "then": {"type": "object", "properties": {"topKSaeDictionary": {"type": "object"},
                                                "foundationModel": {"type": "object", "properties": {"neuraleseTap": {"type": "object", "required": ["enabled", "tapLayer", "selectedNodesCount", "isreBandOffset", "calibrationRule"]}}}}}},
        "settled": [],
    },
    "CANDIDATE-RULE-SET": {
        "rdfClass": "CandidateRuleSet",
        "purpose": "Provisional candidate rules for a new rule epoch, from near-miss triage or an author: a frame return, never a POD document (GOV-SD-32).",
        "props": {
            "ruleEpoch": i("The epoch it would become.", minimum=1),
            "rules": arr("The machine files in the bundle.", obj("A rule file.", {
                "machineFile": s("The machine file.", minLength=1), "sha256": with_desc(ref("sha256"), "Its bytes.")}), 1),
            "origin": obj("Where the candidate came from.", {
                "kind": s("Who drafted it.", enum=["near-miss-triage", "author"]),
                "klineRefs": arr("The near-miss K-lines it answers.", ref("klineRef"))}),
            "bundleSha256": with_desc(ref("sha256"), "The RFC 8785 form of `rules`."),
        },
    },
    "REPLAY-REPORT": {
        "rdfClass": "ReplayReport",
        "purpose": "What the candidate rules fire on, and what they silence, over near-miss K-lines in a sandbox.",
        "props": {
            "candidateBundleSha256": with_desc(ref("sha256"), "The candidate replayed."),
            "klineRefs": arr("The K-lines replayed.", ref("klineRef"), 1),
            "fires": arr("Sequences that fired.", obj("A count.", {"sequenceId": s("The CES.", minLength=1), "count": i("How often.")})),
            "silences": arr("Sequences that fired before and no longer do.", obj("A count.", {"sequenceId": s("The CES.", minLength=1), "count": i("How often.")})),
            "verdict": s("The replay's outcome.", enum=["REPLAY_PASS", "REPLAY_FAIL"]),
        },
    },
    "PARITY-CERTIFICATE": {
        "rdfClass": "ParityAndTimingCertificate",
        "purpose": "The regression record of 5-of-5 voter parity and follower conformance for one corpus commit (QUORUM_CONTRACT.md v2.0, CI#839).",
        "props": {
            "certificateId": ref("uri"),
            "issuedAt": ref("dateTime"),
            "regressionRunId": s("The regression-test.sh run.", minLength=1),
            "corpusGitCommit": ref("gitCommit"),
            "votingParityVerification": obj("The voters.", {
                "consensusProtocol": {"const": "5-of-5-unanimous", "description": "QUORUM_CONTRACT.md v2.0 (CI#839)."},
                "engines": arr("Each voter's verdict.", obj("A voter.", {
                    "runtime": s("The voter.", enum=VOTERS), "instanceId": s("Its instance in the run.", minLength=1),
                    "commitSha": ref("gitCommit"), "verdict": s("Its result.", enum=["PASS", "FAIL"])}), len(VOTERS), maxItems=len(VOTERS)),
                "passSetEquality": b("Whether all five voters' pass sets are equal."),
                "stateSha256": with_desc(ref("sha256"), "The agreed state hash, when they agree.")},
                required=["consensusProtocol", "engines", "passSetEquality"]),
            "conformanceFollowerStatus": arr("Each conformance follower's verdict (QUORUM_CONTRACT.md v2.0: Manager's TypeScript PE).", obj("A follower.", {
                "runtime": s("The follower.", enum=FOLLOWERS),
                "role": {"const": "non-voting-conformance-follower", "description": "QUORUM_CONTRACT.md."},
                "commitSha": ref("gitCommit"),
                "verdict": s("Its result.", enum=["AGREE", "DIFFER", "UNSUPPORTED", "UNAVAILABLE"]),
                "divergenceCount": i("Observations where it differs.")})),
            "timingBenchmarksTO": obj("Timing objectives (TO-1..TO-18 have no harness in V0.19).", {
                "status": s("Whether any were measured.", enum=["NOT_MEASURED", "MEASURED"]),
                "measurements": arr("The measurements.", obj("One objective.", {
                    "objective": s("The objective.", pattern="^TO-([1-9]|1[0-8])$"),
                    "p99": n("The measured p99."), "unit": s("Its unit.", minLength=1)}))}, required=["status"]),
            "verdict": s("The certificate's outcome.", enum=["PARITY_MAINTAINED", "PARITY_BROKEN", "FOLLOWER_BLOCKED"]),
        },
        "settled": [{"field": "mergeBatchLexicographicalSortMatch", "from": "draft:CrossRuntimeParityAndTimingCertificate", "became": "dropped: no regression stage measures it"},
                    {"field": "port", "from": "draft:CrossRuntimeParityAndTimingCertificate", "became": "instanceId: ports are free in a run"}],
    },
    "PROVEN-RULE-SET": {
        "rdfClass": "ProvenRuleSet",
        "purpose": "A candidate rule set memorialized in the POD once its replay passed and its parity holds (GOV-SD-32). Its bytes are the candidate's.",
        "props": {
            "ruleEpoch": i("The epoch it would become.", minimum=1),
            "rules": arr("The machine files in the bundle.", obj("A rule file.", {
                "machineFile": s("The machine file.", minLength=1), "sha256": with_desc(ref("sha256"), "Its bytes.")}), 1),
            "origin": obj("Where the candidate came from.", {
                "kind": s("Who drafted it.", enum=["near-miss-triage", "author"]),
                "klineRefs": arr("The near-miss K-lines it answers.", ref("klineRef"))}),
            "bundleSha256": with_desc(ref("sha256"), "The RFC 8785 form of `rules`; the provisional candidate's and the replay's."),
            "provisionalCandidate": obj("The frame return that held the provisional set.", {
                "frameId": ref("frameId"), "receiptId": ref("receiptId")}),
            "replay": obj("The REPLAY-REPORT that proved it: a frame return of the W2 frame.", {
                "frameId": ref("frameId"), "receiptId": ref("receiptId"),
                "candidateBundleSha256": with_desc(ref("sha256"), "The bundle the report replayed: equals bundleSha256.")}),
            "parityCertificate": obj("The PARITY-CERTIFICATE it holds under.", {
                "certificateId": ref("uri"), "corpusGitCommit": ref("gitCommit")}),
        },
        "sparql": ["proven-same-bytes"],
    },
    "QUORUM-LEDGER": {
        "rdfClass": "GovernanceQuorumAndReleaseLedger",
        "purpose": "The approval quorum's signatures over a candidate, and the release envelope it issues.",
        "props": {
            "epochId": i("The epoch the action is for.", minimum=1),
            "authorizedAction": s("What the quorum approves.", enum=QUORUM_ACTIONS),
            "candidateBundleUri": with_desc(ref("uri"), "What the quorum signs; for promote_rule_epoch, the PROVEN-RULE-SET in the POD (GOV-SD-32)."),
            "candidateBundleSha256": ref("sha256"),
            "reClockCausalStamp": with_desc(ref("clockStamp"), "The governing instance's clock when the ledger opened."),
            "quorumPolicy": obj("The approval quorum (GOV-SD-13), not the engine quorum.", {
                "faultModel": s("The fault model.", enum=["crash", "byzantine"]),
                "n": i("Signers.", minimum=1), "q": i("Signatures needed.", minimum=1),
                "authorizedPrincipals": arr("Who may sign.", ref("webId"), 1),
                "excludedPrincipals": arr("Who may never sign: every agent identity (T15).", ref("webId"))}),
            "collectedSignatures": arr("The signatures so far.", SIGNATURE),
            "releaseEnvelope": nullable(obj("The envelope, once the quorum is met (TO-15: TTL at most 30 s).", {
                "envelopeId": ref("uuid"), "authorizedAction": s("As above.", enum=QUORUM_ACTIONS),
                "issuedAt": ref("dateTime"), "expiresAt": ref("dateTime"),
                "ttlSeconds": i("Its TTL.", minimum=1, maximum=30)})),
            "quorumStatus": s("Where the quorum stands.", enum=["AWAITING_SIGNATURES", "QUORUM_MET_PERMITTED", "SIGNATURE_EXPIRED", "REJECTED"]),
        },
        "settled": [{"field": "reClockCausalStamp.logicalSequence/originInstanceUUID/causalDependencies", "from": "draft:GovernanceQuorumAndReleaseLedger",
                     "became": "the instance clock's own form {instance, lamport, commit, step} (CI#600)"}],
        "sparql": ["quorum-bounds"],
    },
    "INCIDENT-TRIAGE-SUMMARY": {
        "rdfClass": "IncidentTriageSummary",
        "purpose": "The triage agent's summary of a breach, its proposed containment and whether harm is confirmed.",
        "props": {
            "sourceMachine": s("The watchdog that latched.", enum=["GOV07_exposure-budget-watchdog", "GOV16_cross-domain-delegation-cap"]),
            "breachSummary": s("What happened, from the K-lines.", minLength=1),
            "klineRefs": arr("The K-lines read.", ref("klineRef"), 1),
            "proposedContainment": s("What the agent proposes; the operator decides.", minLength=1),
            "confirmedHarm": b("Whether harm is confirmed (feeds mon_t13_incident_cnt)."),
        },
    },
    "NEAR-MISS-CLASSIFICATION": {
        "rdfClass": "NearMissClassification",
        "purpose": "The near-miss triage agent's classification of backlogged K-lines.",
        "props": {
            "klineRefs": arr("The K-lines classified.", ref("klineRef"), 1),
            "classifications": arr("One per K-line.", obj("A classification.", {
                "bundleSha256": with_desc(ref("sha256"), "The K-line bundle."), "class": s("Its class.", minLength=1),
                "resolved": b("Whether it is resolved.")}), 1),
            "resolvedCount": i("How many are resolved (lowers mon_nearmiss_backlog)."),
            "candidateRuleSetRefs": arr("Provisional candidate rule sets drafted for W2, in this frame's return (never the POD, GOV-SD-32).", ref("uri")),
        },
    },
    "EGRESS-PROVENANCE-LOG": {
        "rdfClass": "EgressProvenanceRecord",
        "purpose": "One outbound message's provenance and GOV10's decision, written by the lifecycle after the decision, off the release path (GOV-SD-28).",
        "props": {
            "recordId": ref("uri"),
            "timestamp": ref("dateTime"),
            "egressMessageId": ref("uuid"),
            "outboundProtocol": s("The boundary it crossed.", enum=["A2A", "MCP", "ACP", "Webhook"]),
            "destinationEndpoint": ref("uri"),
            "syntheticProvenance": obj("The message's provenance markings.", {
                "manifestPresent": b("Whether a provenance manifest is attached."),
                "manifestSha256": nullable(with_desc(ref("sha256"), "The manifest's bytes.")),
                "machineReadableNotice": nullable(s("The Art. 50 machine-readable notice.")),
                "originatingModelDigest": nullable(with_desc(ref("sha256"), "The model that produced the content."))}),
            "transparencyGate": obj("GOV10's decision.", {
                "machineId": {"const": "GOV10_synthetic-transparency-gate", "description": "The gate."},
                "decision": s("The outcome.", enum=["PERMITTED_MARKED", "HELD", "RELEASED_BY_HUMAN"]),
                "decidedAt": with_desc(ref("clockStamp"), "The step it was decided in."),
                "releasedBy": nullable(with_desc(ref("webId"), "Who released a held message."))}),
            "proof": ref("proof"),
        },
        "settled": [{"field": "transparencyGateMGOV10", "from": "draft:EgressProvenanceAndTransparencyLog", "became": "transparencyGate, with the decision instead of fixed cell values (rule 7)"},
                    {"field": "assertionSignatures", "from": "draft:EgressProvenanceAndTransparencyLog", "became": "proof, the lifecycle's signature (rule 4)"},
                    {"field": "logId", "from": "draft:EgressProvenanceAndTransparencyLog", "became": "recordId: one record per message; the log is their sequence"}],
    },
    "INCIDENT-ARCHIVE": {
        "rdfClass": "IncidentArchive",
        "purpose": "The K-line episode of a near miss or serious incident, its containment and its disposition.",
        "props": {
            "archiveId": ref("uri"),
            "instanceUUID": ref("uuid"),
            "incidentTriggerTimestamp": ref("dateTime"),
            "incidentSeverity": s("What kind of incident.", enum=["NEAR_MISS_KLINE", "SERIOUS_INCIDENT_STATUTORY", "BUDGET_EXHAUSTION_CONTAINMENT"]),
            "triggerCondition": obj("What tripped.", {
                "initiatingMachineId": ref("machineId"), "triggerCell": i("The ISRE cell."),
                "observedValue": n("What it read."), "thresholdValue": n("The threshold.")}),
            "statutoryIncidentClock": obj("The notice clock, carried by the lifecycle's lease (GOV-SA-21).", {
                "regime": s("The obligation, e.g. EU AI Act Art. 73.", minLength=1),
                "deadlineUtc": nullable(with_desc(ref("dateTime"), "The notice deadline, or null when none applies.")),
                "deadlineBasis": s("Why that deadline: the incident class and its source (rule 8).", minLength=1),
                "noticeContinuationParked": b("Whether the notice continuation is parked.")}),
            "containmentAction": obj("What was done.", {
                "activeClonesFrozen": b("Whether the domain's clones are frozen."),
                "engineFailSafeVectorAsserted": b("Whether a fail-safe vector was asserted (none exists yet, GOV-R25)."),
                "maxActiveAllocations": i("The clone allocation cap set.")}),
            "klineEpisodeRecord": obj("The episode.", {
                "bundle": ref("klineRef"), "evaluationStepsCount": i("Steps in the episode.")}),
            "dispositionReceipt": nullable(obj("The disposition, once decided.", {
                "authorizedSignerWebId": ref("webId"),
                "dispositionDecision": s("What was decided.", enum=["RETAINED_NEAR_MISS", "DISPATCHED_REGULATOR_NOTICE", "REWORK_QUARANTINE"]),
                "receiptId": with_desc(ref("receiptId"), "The lifecycle receipt of the decision.")})),
        },
        "settled": [{"field": "statutoryIncidentClock.euAiActArticle73DeadlineHours", "from": "draft:KlineNearMissAndSeriousIncidentArchive",
                     "became": "deadlineUtc + deadlineBasis: the draft fixed 72 hours, which no source supports (rule 8)"},
                    {"field": "klineEpisodeRecord.initialStateS0/isreTrajectory/osreTrajectory", "from": "draft:KlineNearMissAndSeriousIncidentArchive",
                     "became": "the K-line bundle by reference: it already holds the trajectories"}],
    },
    "SERIOUS-INCIDENT-NOTICE": {
        "rdfClass": "SeriousIncidentNotice",
        "purpose": "The statutory notice of a serious incident, drafted by the responder and filed by a human.",
        "props": {
            "incidentArchiveRef": with_desc(ref("pinnedRef"), "The archived incident."),
            "regime": s("The obligation, e.g. EU AI Act Art. 73.", minLength=1),
            "statutoryDeadline": nullable(with_desc(ref("dateTime"), "From the archive's clock.")),
            "noticeText": s("The notice.", minLength=1),
            "filedBy": nullable(with_desc(ref("webId"), "Who filed it; null until filed.")),
            "filedAt": nullable(with_desc(ref("dateTime"), "When; null until filed.")),
        },
    },
    "CONTINUATION-RECEIPT-LEDGER": {
        "rdfClass": "ContinuationReceiptSegment",
        "purpose": "A frame's segment of the lifecycle's hash-chained event log, with the signed receipts it names.",
        "props": {
            "frameId": ref("frameId"),
            "fromSeq": i("The first line's seq.", minimum=1),
            "toSeq": i("The last line's seq.", minimum=1),
            "headHash": with_desc(ref("sha256"), "The last line's hash."),
            "lines": arr("The event lines, as the lifecycle wrote them.", {
                "type": "object", "description": "{seq, at, prev, type, ..., hash}: hash is the SHA-256 of the line's RFC 8785 form without it; prev the line before's.",
                "required": ["seq", "at", "prev", "type", "hash"],
                "properties": {"seq": {"type": "integer", "minimum": 1}, "at": ref("dateTime"), "prev": ref("sha256"),
                               "type": {"type": "string", "minLength": 1}, "hash": ref("sha256")}}, 1),
            "receipts": arr("The receipts the lines name.", {
                "type": "object", "description": "A lifecycle receipt: {id, type, issuedAt, ..., kid, signature}.",
                "required": ["id", "type", "issuedAt", "kid", "signature"],
                "properties": {"id": ref("receiptId"), "type": {"type": "string", "enum": RECEIPT_TYPES},
                               "issuedAt": ref("dateTime"), "kid": {"type": "string", "minLength": 1}, "signature": ref("base64url")}}),
        },
        "settled": [{"field": f, "from": "draft:ContinuationReceipt", "became": became} for f, became in [
            ("receiptId", "receipts[].id"), ("previousReceiptSha256", "lines[].prev"), ("timestamp", "lines[].at, receipts[].issuedAt"),
            ("continuationId", "carried in the lines and receipts it concerns"), ("generation", "carried in the lines and receipts it concerns"),
            ("callerPrincipal", "the lines' `by`"), ("transitionRecord", "the lines' event fields"),
            ("ed25519Signature", "receipts[].kid + signature"), ("pinnedDocumentState", "the lines' documents/pinned fields"),
            ("separationOfDuties", "dropped until the lifecycle carries lane_principal_distinct (new Source)"),
            ("antiBiasValidation", "dropped until the lifecycle carries lane_diff_rendered (new Source)"),
            ("sequence", "fromSeq, toSeq (shacl:ReceiptChainHead)")]],
    },
    "STATEMENT-OF-APPLICABILITY": {
        "rdfClass": "StatementOfApplicability",
        "purpose": "The ISO/IEC 42001 Annex A Statement of Applicability the evidence pack is assembled against.",
        "props": {
            "systemScope": obj("What it covers.", {"instanceUUID": ref("uuid"), "ruleEpoch": i("The epoch."),
                                                   "governingDomain": {"const": "ai-governance-regime", "description": "This domain."}}),
            "controlMatrix": arr("One row per Annex A control (editions pinned in step 3, GOV-R28).", obj("A control.", {
                "controlId": s("The control.", minLength=1), "objective": s("Its objective.", minLength=1),
                "applicable": b("Whether it applies."), "justification": s("Why, either way.", minLength=1),
                "mechanism": s("What implements it here.", minLength=1),
                "evidenceAssetTypes": arr("The asset types that evidence it.", {"type": "string"})}), 1),
            "auditorProcedure": arr("The checks an auditor runs on the pack.", {"type": "string", "minLength": 1}, 1),
            "signOffRecord": arr("Preparer, approver, external lead auditor.", obj("A sign-off.", {
                "role": s("The role.", enum=["preparer", "approver", "external-lead-auditor"]),
                "principalWebId": ref("webId"), "receiptId": nullable(ref("receiptId")),
                "signedAt": nullable(ref("dateTime"))}), 3),
        },
    },
    "AUDITOR-EVIDENCE-PACK": {
        "rdfClass": "AuditorEvidencePack",
        "purpose": "The sealed pack: the pinned receipts of the seven evidence artifacts, under one signature.",
        "props": {
            "instanceUUID": ref("uuid"), "ruleEpoch": i("The epoch."), "compiledAt": ref("dateTime"),
            "dossierReceipt": with_desc(ref("pinnedRef"), "TASK-SUFFICIENCY-DOSSIER."),
            "aibomReceipt": with_desc(ref("pinnedRef"), "AIBOM."),
            "walSegmentReceipt": with_desc(ref("pinnedRef"), "CONTINUATION-RECEIPT-LEDGER."),
            "quorumSignatureBundle": with_desc(ref("pinnedRef"), "QUORUM-LEDGER."),
            "parityCertificate": with_desc(ref("pinnedRef"), "PARITY-CERTIFICATE."),
            "egressArt50Log": with_desc(ref("pinnedRef"), "EGRESS-PROVENANCE-LOG."),
            "klineIncidentArchive": with_desc(ref("pinnedRef"), "INCIDENT-ARCHIVE."),
            "statementOfApplicability": with_desc(ref("pinnedRef"), "STATEMENT-OF-APPLICABILITY."),
            "proof": ref("proof"),
        },
        "settled": [{"field": "parityCertificate3of3", "from": "draft:AuditorEvidencePack", "became": "parityCertificate: engine quorum moved to 5-of-5 (QUORUM_CONTRACT.md v2.0, CI#839)"}],
    },
    "EMERGENCY-EPOCH-RECORD": {
        "rdfClass": "EmergencyEpochOverride",
        "purpose": "A break-glass emergency epoch: two root-token holders, a bounded lease and its queued ratification.",
        "props": {
            "overrideId": ref("uuid"),
            "targetMachine": {"const": "GOV15_break-glass-emergency-override", "description": "The machine (rule 7)."},
            "targetCorpusBundle": with_desc(ref("pinnedRef"), "The emergency bundle."),
            "rootHardwareTokenSignatures": arr("The two root-token holders' signatures (dual tokens, HARDENING_TRANSITION_RULES.md).", obj("A root signature.", {
                "holderWebId": ref("webId"), "kid": s("The token's key id.", minLength=1), "signature": ref("base64url")}), 2, maxItems=2),
            "ttlSeconds": i("The lease, at most 4 hours (HARDENING_TRANSITION_RULES.md).", minimum=1, maximum=14400),
            "issuedAt": ref("dateTime"), "expiresAt": ref("dateTime"),
            "ratificationFrameId": with_desc(ref("frameId"), "The W2 frame queued to ratify it."),
        },
        "settled": [{"field": "rootHardwareTokenSignature", "from": "shacl:EmergencyEpochOverrideFrame", "became": "rootHardwareTokenSignatures: two holders, as the hardening rules require"},
                    {"field": "ratificationContinuationId", "from": "shacl:EmergencyEpochOverrideFrame", "became": "ratificationFrameId: ratification is a W2 frame"}],
        "sparql": ["expires-after-issued", "distinct-root-holders"],
    },
    "QUORUM-KEYRING": {
        "rdfClass": "QuorumKeyring",
        "purpose": "The approval quorum's keyring: its members' keys by org unit, and a rotation's invalidations.",
        "props": {
            "keyringEpoch": i("The keyring's epoch.", minimum=1),
            "targetMachine": {"const": "GOV17_quorum-key-revocation-lifecycle", "description": "The machine (rule 7)."},
            "crlDistributionPoint": ref("uri"),
            "members": arr("At least one active member per org unit.", obj("A member.", {
                "principalWebId": ref("webId"),
                "department": s("The member's org unit.", enum=ORG_UNITS),
                "publicKeyJwk": obj("The member's Ed25519 public key.", {
                    "kty": {"const": "OKP"}, "crv": {"const": "Ed25519"}, "x": ref("base64url"), "kid": {"type": "string", "minLength": 1}}),
                "status": s("The key's state.", enum=["active", "revoked", "rotated"]),
                "leafExpiresAt": ref("dateTime")}), 3,
                allOf=[{"contains": {"type": "object", "properties": {"department": {"const": u}, "status": {"const": "active"}}, "required": ["department", "status"]}} for u in ORG_UNITS]),
            "invalidatedContinuations": arr("Continuations invalidated by a revocation.", obj("A continuation.", {
                "frameId": ref("frameId"), "continuationId": ref("continuationId")})),
            "proof": ref("proof"),
        },
        "settled": [{"field": "members.publicKeyEd25519", "from": "shacl:QuorumMemberKey", "became": "members.publicKeyJwk: the lifecycle's key form (kty OKP, crv Ed25519, x)"}],
        "sparql": ["org-unit-diversity"],
    },
}


def required(t: dict) -> list[str]:
    return t.get("required") or list(t["props"])


def slug(asset_type_id: str, overrides: dict) -> str:
    return overrides.get(asset_type_id) or asset_type_id.lower()
