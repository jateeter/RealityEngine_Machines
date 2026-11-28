In the RealityEngine specification (Version 0.18, Sections 5 and 6), machine **M-GOV-13 (ControlCrosswalkAssembler)** compiles runtime traces, cryptographic proofs, and Solid pod assets into a sealed **Auditor Evidence Pack** (audit-pack-{epochId}.jsonld).  
To enable automated offline validation by third-party auditors and regulatory authorities, each of the **seven individual evidence artifacts** conforms to an explicit JSON-LD / JSON Schema specification canonicalized under **RFC 8785 (JSON Canonicalization Scheme \- JCS)** and signed with **Ed25519**.  
Below are the formal JSON Schemas and structural specifications for all seven individual evidence artifacts, along with the top-level Evidence Pack manifest that binds them together.

### 1\. Task-Sufficiency & Impact Dossier Schema (task\_sufficiency\_dossier.jsonld)

* **Regulatory Crosswalk**: ISO/IEC 42001:2023 Controls **A.5.2–A.5.5** \| EU AI Act (Regulation 2024/1689) **Articles 9 & 27**.  
* **Governance Purpose**: Proves that every declared hazard \\\\(h \\in H(\\omega\_\\tau)\\\\) in the operational domain is either **fiber-saturated** (\\\\(\\ker(\\pi) \\parallel \\partial H\\\\)) or bounded by an **exposure budget** (\\\\(\\bar{\\mu}\\\\)) with mandatory human review continuations.

{  
  "\$schema": "https\://json-schema.org/draft/2020-12/schema",  
  "\$id": "\[suspicious link removed\]",  
  "title": "TaskSufficiencyAndImpactDossier",  
  "type": "object",  
  "required": \[  
    "@context",  
    "@id",  
    "@type",  
    "re:instanceUUID",  
    "re:targetDomainId",  
    "re:domainManifestSha256",  
    "re:regulatoryClassification",  
    "re:formalSufficiencyAnalysis",  
    "re:impactAssessments",  
    "re:signOffChain"  
  \],  
  "properties": {  
    "@context": {  
      "type": "array",  
      "items": { "type": "string" }  
    },  
    "@id": { "type": "string", "format": "uri" },  
    "@type": { "type": "string", "const": "re:TaskSufficiencyAndImpactDossier" },  
    "re:instanceUUID": { "type": "string", "format": "uuid" },  
    "re:targetDomainId": { "type": "string" },  
    "re:domainManifestSha256": { "type": "string", "pattern": "^sha256:\[a-f0-9\]{64}\$" },  
    "re:regulatoryClassification": {  
      "type": "object",  
      "required": \["euAiActRiskTier", "iso42005ImpactLevel", "intendedPurpose"\],  
      "properties": {  
        "euAiActRiskTier": {  
          "type": "string",  
          "enum": \["High-Risk-Annex-III", "GPAI-Systemic-Risk", "Specific-Transparency-Risk", "Minimal-Risk"\]  
        },  
        "iso42005ImpactLevel": {  
          "type": "string",  
          "enum": \["Very-High", "High", "Moderate-High", "Moderate", "Low"\]  
        },  
        "intendedPurpose": { "type": "string" }  
      }  
    },  
    "re:formalSufficiencyAnalysis": {  
      "type": "object",  
      "required": \["proposition1Reference", "declaredHazards"\],  
      "properties": {  
        "proposition1Reference": { "type": "string" },  
        "declaredHazards": {  
          "type": "array",  
          "items": {  
            "type": "object",  
            "required": \["hazardId", "name", "observationMode"\],  
            "properties": {  
              "hazardId": { "type": "string" },  
              "name": { "type": "string" },  
              "observationMode": {  
                "type": "string",  
                "enum": \["FiberSaturated", "TemporallyBoundedIncomplete"\]  
              },  
              "encodedIsreCells": {  
                "type": "array",  
                "items": { "type": "integer" }  
              },  
              "sourceBindings": {  
                "type": "array",  
                "items": { "type": "string" }  
              },  
              "completenessArgument": { "type": "string" },  
              "unencodedDirections": {  
                "type": "array",  
                "items": { "type": "string" }  
              },  
              "exposureBudgetMu": { "type": "integer", "minimum": 0 },  
              "separatrixMarginDelta": {  
                "type": "object",  
                "required": \["continuous", "binarized"\],  
                "properties": {  
                  "continuous": { "type": "number", "minimum": 0.0 },  
                  "binarized": { "type": "integer", "minimum": 0 }  
                }  
              },  
              "returnPathSource": { "type": "string" },  
              "stageableActionClass": { "type": "string" },  
              "failSafeVector": {  
                "type": "object",  
                "additionalProperties": { "type": "number" }  
              }  
            }  
          }  
        }  
      }  
    },  
    "re:impactAssessments": {  
      "type": "object",  
      "required": \["iso42005Assessment", "euAiActArt27Fria"\],  
      "properties": {  
        "iso42005Assessment": {  
          "type": "object",  
          "required": \["individualImpacts", "societalImpacts", "residualRiskAcceptance"\],  
          "properties": {  
            "individualImpacts": { "type": "string" },  
            "societalImpacts": { "type": "string" },  
            "residualRiskAcceptance": { "type": "string" }  
          }  
        },  
        "euAiActArt27Fria": {  
          "type": "object",  
          "required": \["affectedGroups", "fundamentalRightsImpacts", "humanOversightProtocol"\],  
          "properties": {  
            "affectedGroups": { "type": "array", "items": { "type": "string" } },  
            "fundamentalRightsImpacts": { "type": "string" },  
            "humanOversightProtocol": { "type": "string" }  
          }  
        }  
      }  
    },  
    "re:signOffChain": {  
      "type": "object",  
      "required": \["preparerWebId", "approverWebId", "approvalTimestamp", "recertificationExpiresAt", "ed25519Receipt"\],  
      "properties": {  
        "preparerWebId": { "type": "string", "format": "uri" },  
        "approverWebId": { "type": "string", "format": "uri" },  
        "approvalTimestamp": { "type": "string", "format": "date-time" },  
        "recertificationExpiresAt": { "type": "string", "format": "date-time" },  
        "ed25519Receipt": { "type": "string", "pattern": "^sig:ed25519:\[a-zA-Z0-9\_-\]+\$" }  
      }  
    }  
  }  
}

### 2\. AI Bill of Materials Schema (aibom\_manifest.jsonld)

* **Regulatory Crosswalk**: ISO/IEC 42001:2023 Controls **A.4.2, A.4.3, A.7.2–A.7.5** \| EU AI Act **Articles 10, 11, 53 & Annex IV**.  
* **Governance Purpose**: Cryptographically pins base model weights, quantizations, residual stream neuralese tap offsets, Sparse Autoencoder (SAE) top-\\\\(k\\\\) feature dictionaries, and multi-runtime binary builds.

{  
  "\$schema": "https\://json-schema.org/draft/2020-12/schema",  
  "\$id": "\[suspicious link removed\]",  
  "title": "AIBOMManifest",  
  "type": "object",  
  "required": \[  
    "@context",  
    "@id",  
    "@type",  
    "re:instanceUUID",  
    "re:ruleEpoch",  
    "re:createdAt",  
    "re:foundationModel",  
    "re:topKSaeDictionary",  
    "re:runtimeBinaries",  
    "re:proof"  
  \],  
  "properties": {  
    "@context": { "type": "array", "items": { "type": "string" } },  
    "@id": { "type": "string", "format": "uri" },  
    "@type": {  
      "type": "array",  
      "items": { "type": "string" }  
    },  
    "re:instanceUUID": { "type": "string", "format": "uuid" },  
    "re:ruleEpoch": { "type": "integer", "minimum": 0 },  
    "re:createdAt": { "type": "string", "format": "date-time" },  
    "re:foundationModel": {  
      "type": "object",  
      "required": \["modelId", "modelDigestSha256", "quantizationBuild", "architecture", "neuraleseTap"\],  
      "properties": {  
        "modelId": { "type": "string" },  
        "modelDigestSha256": { "type": "string", "pattern": "^sha256:\[a-f0-9\]{64}\$" },  
        "quantizationBuild": { "type": "string" },  
        "architecture": {  
          "type": "object",  
          "required": \["hiddenDimension", "totalLayers", "layerComposition"\],  
          "properties": {  
            "hiddenDimension": { "type": "integer" },  
            "totalLayers": { "type": "integer" },  
            "layerComposition": {  
              "type": "object",  
              "required": \["mamba2", "attention", "mlp"\],  
              "properties": {  
                "mamba2": { "type": "integer" },  
                "attention": { "type": "integer" },  
                "mlp": { "type": "integer" }  
              }  
            }  
          }  
        },  
        "neuraleseTap": {  
          "type": "object",  
          "required": \["enabled", "tapLayer", "selectedNodesCount", "isreBandOffset", "calibrationRule"\],  
          "properties": {  
            "enabled": { "type": "boolean" },  
            "tapLayer": { "type": "integer" },  
            "selectedNodesCount": { "type": "integer" },  
            "isreBandOffset": { "type": "integer" },  
            "calibrationRule": { "type": "string" }  
          }  
        }  
      }  
    },  
    "re:topKSaeDictionary": {  
      "type": "object",  
      "required": \["dictionaryId", "dictionarySha256", "sparsityKf", "deadFeatureRateMeasured", "tcNeu01GatePass", "tcNeu02GatePass"\],  
      "properties": {  
        "dictionaryId": { "type": "string" },  
        "dictionarySha256": { "type": "string", "pattern": "^sha256:\[a-f0-9\]{64}\$" },  
        "sparsityKf": { "type": "integer" },  
        "deadFeatureRateMeasured": { "type": "number", "minimum": 0.0, "maximum": 1.0 },  
        "tcNeu01GatePass": { "type": "boolean" },  
        "tcNeu02GatePass": { "type": "boolean" }  
      }  
    },  
    "re:runtimeBinaries": {  
      "type": "object",  
      "required": \["votingEngines", "parityOracleRecordSha256"\],  
      "properties": {  
        "votingEngines": {  
          "type": "array",  
          "minItems": 3,  
          "items": {  
            "type": "object",  
            "required": \["runtime", "commitSha", "buildHash"\],  
            "properties": {  
              "runtime": { "type": "string", "enum": \["RealityEngine\_CPP", "RealityEngine\_Scala", "RealityEngine\_LSP"\] },  
              "commitSha": { "type": "string" },  
              "buildHash": { "type": "string", "pattern": "^sha256:\[a-f0-9\]{64}\$" }  
            }  
          }  
        },  
        "parityOracleRecordSha256": { "type": "string", "pattern": "^sha256:\[a-f0-9\]{64}\$" }  
      }  
    },  
    "re:proof": {  
      "type": "object",  
      "required": \["canonicalization", "signatureAlgorithm", "signerWebId", "signatureValue"\],  
      "properties": {  
        "canonicalization": { "type": "string", "const": "RFC8785" },  
        "signatureAlgorithm": { "type": "string", "const": "Ed25519" },  
        "signerWebId": { "type": "string", "format": "uri" },  
        "signatureValue": { "type": "string", "pattern": "^sig:ed25519:\[a-zA-Z0-9\_-\]+\$" }  
      }  
    }  
  }  
}

### 3\. Durable Write-Ahead Log & Continuation Receipts (receipts/{id}.json)

* **Regulatory Crosswalk**: ISO/IEC 42001:2023 Controls **A.6.2.6, A.6.2.8 & Clause 9.1** \| EU AI Act **Articles 12, 14, 26(2) & 26(6)**.  
* **Governance Purpose**: Proves tamper-evident execution sequencing, cryptographic separation of duties (approver \!= preparer), and anti-bias verification (lane\_diff\_rendered \== 1).

{  
  "\$schema": "https\://json-schema.org/draft/2020-12/schema",  
  "\$id": "\[suspicious link removed\]",  
  "title": "ContinuationReceipt",  
  "type": "object",  
  "required": \[  
    "receiptId",  
    "previousReceiptSha256",  
    "timestamp",  
    "frameId",  
    "continuationId",  
    "generation",  
    "callerPrincipal",  
    "separationOfDuties",  
    "antiBiasValidation",  
    "pinnedDocumentState",  
    "transitionRecord",  
    "ed25519Signature"  
  \],  
  "properties": {  
    "receiptId": { "type": "string", "format": "uri" },  
    "previousReceiptSha256": { "type": "string", "pattern": "^sha256:\[a-f0-9\]{64}\$" },  
    "timestamp": { "type": "string", "format": "date-time" },  
    "frameId": { "type": "string" },  
    "continuationId": { "type": "string" },  
    "generation": { "type": "integer", "minimum": 1 },  
    "callerPrincipal": {  
      "type": "object",  
      "required": \["type", "webId", "roles", "dpopJkt"\],  
      "properties": {  
        "type": { "type": "string", "enum": \["person", "service", "agent"\] },  
        "webId": { "type": "string", "format": "uri" },  
        "roles": { "type": "array", "items": { "type": "string" } },  
        "dpopJkt": { "type": "string" }  
      }  
    },  
    "separationOfDuties": {  
      "type": "object",  
      "required": \["preparerWebId", "approverWebId", "principalDistinctAssertion"\],  
      "properties": {  
        "preparerWebId": { "type": "string", "format": "uri" },  
        "approverWebId": { "type": "string", "format": "uri" },  
        "principalDistinctAssertion": { "type": "boolean", "const": true }  
      }  
    },  
    "antiBiasValidation": {  
      "type": "object",  
      "required": \["diffRenderedTimestamp", "diffCanonicalHashSha256", "laneDiffRenderedCellAsserted"\],  
      "properties": {  
        "diffRenderedTimestamp": { "type": "string", "format": "date-time" },  
        "diffCanonicalHashSha256": { "type": "string", "pattern": "^sha256:\[a-f0-9\]{64}\$" },  
        "laneDiffRenderedCellAsserted": { "type": "boolean", "const": true }  
      }  
    },  
    "pinnedDocumentState": {  
      "type": "array",  
      "items": {  
        "type": "object",  
        "required": \["uri", "etag", "sha256"\],  
        "properties": {  
          "uri": { "type": "string", "format": "uri" },  
          "etag": { "type": "string" },  
          "sha256": { "type": "string", "pattern": "^sha256:\[a-f0-9\]{64}\$" }  
        }  
      }  
    },  
    "transitionRecord": {  
      "type": "object",  
      "required": \["machineId", "fromState", "toState", "emittedOutputs"\],  
      "properties": {  
        "machineId": { "type": "string" },  
        "fromState": { "type": "string" },  
        "toState": { "type": "string" },  
        "emittedOutputs": {  
          "type": "object",  
          "additionalProperties": { "type": "number" }  
        }  
      }  
    },  
    "ed25519Signature": {  
      "type": "object",  
      "required": \["signerKeyId", "canonicalization", "signatureValue"\],  
      "properties": {  
        "signerKeyId": { "type": "string", "format": "uri" },  
        "canonicalization": { "type": "string", "const": "RFC8785" },  
        "signatureValue": { "type": "string", "pattern": "^sig:ed25519:\[a-zA-Z0-9\_-\]+\$" }  
      }  
    }  
  }  
}

### 4\. Governance Quorum & Release Envelope Ledger (quorum\_ledger.jsonld)

* **Regulatory Crosswalk**: ISO/IEC 42001:2023 Controls **A.3.2, A.3.3, A.6.2.4** \| EU AI Act **Articles 15(4) & 17**.  
* **Governance Purpose**: Enforces Byzantine multi-signature consensus (\\\\(q\\\\)-of-\\\\(n\\\\)) over new rule epochs (\\\\(\\tau \\to \\tau'\\\\)) with RE-Clock causal order stamps and 30-second bounded release TTLs.

{  
  "\$schema": "https\://json-schema.org/draft/2020-12/schema",  
  "\$id": "\[suspicious link removed\]",  
  "title": "GovernanceQuorumAndReleaseLedger",  
  "type": "object",  
  "required": \[  
    "@context",  
    "@id",  
    "epochId",  
    "candidateBundleUri",  
    "candidateBundleSha256",  
    "reClockCausalStamp",  
    "quorumPolicy",  
    "collectedSignatures",  
    "releaseEnvelope",  
    "quorumStatus"  
  \],  
  "properties": {  
    "@context": { "type": "array", "items": { "type": "string" } },  
    "@id": { "type": "string", "format": "uri" },  
    "epochId": { "type": "integer", "minimum": 1 },  
    "candidateBundleUri": { "type": "string", "format": "uri" },  
    "candidateBundleSha256": { "type": "string", "pattern": "^sha256:\[a-f0-9\]{64}\$" },  
    "reClockCausalStamp": {  
      "type": "object",  
      "required": \["logicalSequence", "originInstanceUUID", "causalDependencies"\],  
      "properties": {  
        "logicalSequence": { "type": "integer" },  
        "originInstanceUUID": { "type": "string", "format": "uuid" },  
        "causalDependencies": { "type": "array", "items": { "type": "string" } }  
      }  
    },  
    "quorumPolicy": {  
      "type": "object",  
      "required": \["faultModel", "n", "q", "authorizedPrincipals", "excludedPrincipals"\],  
      "properties": {  
        "faultModel": { "type": "string", "const": "byzantine" },  
        "n": { "type": "integer", "minimum": 1 },  
        "q": { "type": "integer", "minimum": 1 },  
        "authorizedPrincipals": {  
          "type": "array",  
          "items": { "type": "string", "format": "uri" }  
        },  
        "excludedPrincipals": {  
          "type": "array",  
          "items": { "type": "string", "format": "uri" }  
        }  
      }  
    },  
    "collectedSignatures": {  
      "type": "array",  
      "items": {  
        "type": "object",  
        "required": \["signerWebId", "role", "timestamp", "signatureValue"\],  
        "properties": {  
          "signerWebId": { "type": "string", "format": "uri" },  
          "role": { "type": "string" },  
          "timestamp": { "type": "string", "format": "date-time" },  
          "signatureValue": { "type": "string", "pattern": "^sig:ed25519:\[a-zA-Z0-9\_-\]+\$" }  
        }  
      }  
    },  
    "releaseEnvelope": {  
      "type": "object",  
      "required": \["envelopeId", "authorizedAction", "issuedAt", "expiresAt", "ttlSeconds"\],  
      "properties": {  
        "envelopeId": { "type": "string", "format": "uuid" },  
        "authorizedAction": { "type": "string", "const": "promote\_rule\_epoch" },  
        "issuedAt": { "type": "string", "format": "date-time" },  
        "expiresAt": { "type": "string", "format": "date-time" },  
        "ttlSeconds": { "type": "integer", "maximum": 30 }  
      }  
    },  
    "quorumStatus": {  
      "type": "string",  
      "enum": \["AWAITING\_SIGNATURES", "QUORUM\_MET\_PERMITTED", "SIGNATURE\_EXPIRED", "REJECTED"\]  
    }  
  }  
}

### 5\. 3-of-3 Parity & Timing Certificate (kperf\_parity\_cert.json)

* **Regulatory Crosswalk**: ISO/IEC 42001:2023 Controls **A.6.2.2, A.6.2.3** \| EU AI Act **Article 15(1)–(3)**.  
* **Governance Purpose**: Proves bit-identical transition matching across voting runtimes (C++, Scala, LSP), reports conformance follower status (Rust), and records latency compliance against sub-microsecond benchmarks (TO-1–TO-18).

{  
  "\$schema": "https\://json-schema.org/draft/2020-12/schema",  
  "\$id": "\[suspicious link removed\]",  
  "title": "CrossRuntimeParityAndTimingCertificate",  
  "type": "object",  
  "required": \[  
    "certificateId",  
    "issuedAt",  
    "corpusGitCommit",  
    "votingParityVerification",  
    "conformanceFollowerStatus",  
    "timingBenchmarksTO",  
    "verdict"  
  \],  
  "properties": {  
    "certificateId": { "type": "string", "format": "uri" },  
    "issuedAt": { "type": "string", "format": "date-time" },  
    "corpusGitCommit": { "type": "string" },  
    "votingParityVerification": {  
      "type": "object",  
      "required": \["consensusProtocol", "engines", "mergeBatchLexicographicalSortMatch", "passSetEquality", "stateHashSha256"\],  
      "properties": {  
        "consensusProtocol": { "type": "string", "const": "3-of-3-unanimous" },  
        "engines": {  
          "type": "array",  
          "items": {  
            "type": "object",  
            "required": \["runtime", "port", "commitSha", "verdict"\],  
            "properties": {  
              "runtime": { "type": "string", "enum": \["RealityEngine\_CPP", "RealityEngine\_Scala", "RealityEngine\_LSP"\] },  
              "port": { "type": "integer" },  
              "commitSha": { "type": "string" },  
              "verdict": { "type": "string", "const": "PASS" }  
            }  
          }  
        },  
        "mergeBatchLexicographicalSortMatch": { "type": "boolean", "const": true },  
        "passSetEquality": { "type": "boolean", "const": true },  
        "stateHashSha256": { "type": "string", "pattern": "^sha256:\[a-f0-9\]{64}\$" }  
      }  
    },  
    "conformanceFollowerStatus": {  
      "type": "object",  
      "required": \["runtime", "role", "commitSha", "verdict", "divergenceCount"\],  
      "properties": {  
        "runtime": { "type": "string", "const": "RealityEngine\_Rust" },  
        "role": { "type": "string", "const": "non-voting-conformance-follower" },  
        "commitSha": { "type": "string" },  
        "verdict": { "type": "string", "enum": \["PASS", "DIVERGENCE\_REPORTED"\] },  
        "divergenceCount": { "type": "integer", "minimum": 0 }  
      }  
    },  
    "timingBenchmarksTO": {  
      "type": "object",  
      "required": \["to1\_p99\_evaluation\_ns", "to1\_benchmark\_baseline\_ns", "latencyDriftRatio", "withinSla"\],  
      "properties": {  
        "to1\_p99\_evaluation\_ns": { "type": "number" },  
        "to1\_benchmark\_baseline\_ns": { "type": "number", "const": 820.0 },  
        "latencyDriftRatio": { "type": "number", "maximum": 0.10 },  
        "withinSla": { "type": "boolean", "const": true }  
      }  
    },  
    "verdict": { "type": "string", "const": "CERTIFIED\_PARITY\_MAINTAINED" }  
  }  
}

### 6\. Egress Provenance & Transparency Log (egress\_log.jsonld)

* **Regulatory Crosswalk**: ISO/IEC 42001:2023 Controls **A.8.2–A.8.5** \| EU AI Act **Articles 13 & 50**.  
* **Governance Purpose**: Validates that all outbound external ACP/MCP agent communications carry machine-readable C2PA provenance headers, cryptographic watermarks, and deployer notifications.

{  
  "\$schema": "https\://json-schema.org/draft/2020-12/schema",  
  "\$id": "\[suspicious link removed\]",  
  "title": "EgressProvenanceAndTransparencyLog",  
  "type": "object",  
  "required": \[  
    "@context",  
    "logId",  
    "timestamp",  
    "egressMessageId",  
    "outboundProtocol",  
    "destinationEndpoint",  
    "syntheticProvenance",  
    "transparencyGateMGOV10",  
    "assertionSignatures"  
  \],  
  "properties": {  
    "@context": { "type": "array", "items": { "type": "string" } },  
    "logId": { "type": "string", "format": "uri" },  
    "timestamp": { "type": "string", "format": "date-time" },  
    "egressMessageId": { "type": "string", "format": "uuid" },  
    "outboundProtocol": { "type": "string", "enum": \["ACP", "MCP", "A2A", "Webhook"\] },  
    "destinationEndpoint": { "type": "string", "format": "uri" },  
    "syntheticProvenance": {  
      "type": "object",  
      "required": \["c2paManifestPresent", "c2paManifestSha256", "machineReadableNotice", "originatingFoundationModelDigest"\],  
      "properties": {  
        "c2paManifestPresent": { "type": "boolean", "const": true },  
        "c2paManifestSha256": { "type": "string", "pattern": "^sha256:\[a-f0-9\]{64}\$" },  
        "machineReadableNotice": { "type": "string" },  
        "originatingFoundationModelDigest": { "type": "string", "pattern": "^sha256:\[a-f0-9\]{64}\$" }  
      }  
    },  
    "transparencyGateMGOV10": {  
      "type": "object",  
      "required": \["gateState", "isreCell16977\_EgressExternalComm", "isreCell16978\_EgressArt50Marked", "permitDeployOutputAsserted"\],  
      "properties": {  
        "gateState": { "type": "string", "const": "S2\_PassMarked" },  
        "isreCell16977\_EgressExternalComm": { "type": "number", "const": 1.0 },  
        "isreCell16978\_EgressArt50Marked": { "type": "number", "const": 1.0 },  
        "permitDeployOutputAsserted": { "type": "number", "const": 1.0 }  
      }  
    },  
    "assertionSignatures": {  
      "type": "object",  
      "required": \["signerKeyId", "ed25519Signature"\],  
      "properties": {  
        "signerKeyId": { "type": "string", "format": "uri" },  
        "ed25519Signature": { "type": "string", "pattern": "^sig:ed25519:\[a-zA-Z0-9\_-\]+\$" }  
      }  
    }  
  }  
}

### 7\. K-Line Near-Miss & Serious Incident Archive (incident\_archive.jsonld)

* **Regulatory Crosswalk**: ISO/IEC 42001:2023 Controls **Clause 10.2, Control A.6.2.7** \| EU AI Act **Articles 72 & 73**.  
* **Governance Purpose**: Exports self-verifying near-miss K-line episodes (\\\\(S\_0\\\\), ISRE/OSRE sequences) and records statutory regulatory notice countdowns upon hazard detection or exposure budget exhaustion (\\\\(\\bar{\\mu} \\le 0\\\\)).

{  
  "\$schema": "https\://json-schema.org/draft/2020-12/schema",  
  "\$id": "\[suspicious link removed\]",  
  "title": "KlineNearMissAndSeriousIncidentArchive",  
  "type": "object",  
  "required": \[  
    "@context",  
    "archiveId",  
    "instanceUUID",  
    "incidentTriggerTimestamp",  
    "incidentSeverity",  
    "triggerCondition",  
    "statutoryIncidentClock",  
    "containmentAction",  
    "klineEpisodeRecord",  
    "dispositionReceipt"  
  \],  
  "properties": {  
    "@context": { "type": "array", "items": { "type": "string" } },  
    "archiveId": { "type": "string", "format": "uri" },  
    "instanceUUID": { "type": "string", "format": "uuid" },  
    "incidentTriggerTimestamp": { "type": "string", "format": "date-time" },  
    "incidentSeverity": {  
      "type": "string",  
      "enum": \["NEAR\_MISS\_KLINE", "SERIOUS\_INCIDENT\_STATUTORY", "BUDGET\_EXHAUSTION\_CONTAINMENT"\]  
    },  
    "triggerCondition": {  
      "type": "object",  
      "required": \["initiatingMachineId", "triggerIsreCell", "observedValue", "thresholdValue"\],  
      "properties": {  
        "initiatingMachineId": { "type": "string" },  
        "triggerIsreCell": { "type": "integer" },  
        "observedValue": { "type": "number" },  
        "thresholdValue": { "type": "number" }  
      }  
    },  
    "statutoryIncidentClock": {  
      "type": "object",  
      "required": \["euAiActArticle73DeadlineHours", "notificationDeadlineUtc", "incidentContinuationParked"\],  
      "properties": {  
        "euAiActArticle73DeadlineHours": { "type": "integer", "const": 72 },  
        "notificationDeadlineUtc": { "type": "string", "format": "date-time" },  
        "incidentContinuationParked": { "type": "boolean", "const": true }  
      }  
    },  
    "containmentAction": {  
      "type": "object",  
      "required": \["activeClonesFrozen", "engineFailSafeVectorAsserted", "maxActiveAllocationsSet"\],  
      "properties": {  
        "activeClonesFrozen": { "type": "boolean", "const": true },  
        "engineFailSafeVectorAsserted": { "type": "boolean", "const": true },  
        "maxActiveAllocationsSet": { "type": "integer", "const": 0 }  
      }  
    },  
    "klineEpisodeRecord": {  
      "type": "object",  
      "required": \["initialStateS0", "isreTrajectory", "osreTrajectory", "evaluationStepsCount"\],  
      "properties": {  
        "initialStateS0": { "type": "string" },  
        "isreTrajectory": {  
          "type": "array",  
          "items": {  
            "type": "object",  
            "additionalProperties": { "type": "number" }  
          }  
        },  
        "osreTrajectory": {  
          "type": "array",  
          "items": {  
            "type": "object",  
            "additionalProperties": { "type": "number" }  
          }  
        },  
        "evaluationStepsCount": { "type": "integer" }  
      }  
    },  
    "dispositionReceipt": {  
      "type": "object",  
      "required": \["authorizedSignerWebId", "dispositionDecision", "ed25519Signature"\],  
      "properties": {  
        "authorizedSignerWebId": { "type": "string", "format": "uri" },  
        "dispositionDecision": { "type": "string", "enum": \["RETAINED\_NEAR\_MISS", "DISPATCHED\_REGULATOR\_NOTICE", "REWORK\_QUARANTINE"\] },  
        "ed25519Signature": { "type": "string", "pattern": "^sig:ed25519:\[a-zA-Z0-9\_-\]+\$" }  
      }  
    }  
  }  
}

### Top-Level Packaging: The Auditor Evidence Pack Manifest (audit-pack-{epochId}.jsonld)

When machine M-GOV-13 compiles the complete audit bundle, it outputs this root manifest referencing the exact SHA-256 digests and relative pod URIs of all seven artifacts:  
{  
  "@context": \[  
    "https\://www\.w3.org/ns/solid/terms\#",  
    "https\://opencommons.org/ns/reality-engine/v0.18\#"  
  \],  
  "@id": "\[suspicious link removed\]",  
  "@type": "re:AuditorEvidencePack",  
  "re:instanceUUID": "7f8c2a10-4b9e-4d1a-8e3f-9a0b1c2d3e4f",  
  "re:ruleEpoch": 42,  
  "re:compiledAt": "2026-11-20T14:30:00Z",  
  "re:evidenceManifest": {  
    "taskSufficiencyDossier": {  
      "uri": "./dossiers/ifrs-accounting-v1.5.0.jsonld",  
      "sha256": "sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"  
    },  
    "aibomManifest": {  
      "uri": "./aibom/epoch-0042.jsonld",  
      "sha256": "sha256:8f434346648f6b96df89dda901c5176b10a6d83961dd3c1ac88b59b2dc327aa4"  
    },  
    "continuationReceiptLedger": {  
      "uri": "./receipts/events-epoch-0042.jsonl",  
      "sha256": "sha256:3a41e97d19024f2b1d382410a5628b03e05a8f902410bc39e1a90d402120e8b1"  
    },  
    "governanceQuorumLedger": {  
      "uri": "./ledger/quorum-epoch-0042.jsonld",  
      "sha256": "sha256:719a842b10928e37bc901a542b82142e01b4421ef19a820b1c9052ea741bc019"  
    },  
    "crossRuntimeParityCertificate": {  
      "uri": "./certs/kperf-parity-cert-epoch-0042.json",  
      "sha256": "sha256:11942ab012984f18392be37a9015c8901235fa7812bc590214ac3901bcefa190"  
    },  
    "egressTransparencyLog": {  
      "uri": "./logs/egress-transparency-epoch-0042.jsonld",  
      "sha256": "sha256:4901ba392015ef9820bc1920acfa109823541bc89012ea39018bcfa1904bca28"  
    },  
    "klineIncidentArchive": {  
      "uri": "./archives/incident-archive-epoch-0042.jsonld",  
      "sha256": "sha256:990152ba90128e47190bca481902bcfa710923841bcfa0192837bc901a542b82"  
    }  
  },  
  "re:sealingProof": {  
    "canonicalization": "RFC8785",  
    "signatureAlgorithm": "Ed25519",  
    "signerWebId": "https\://id.enterprise.org/instances/7f8c2a10-4b9e-4d1a-8e3f-9a0b1c2d3e4f\#key-1",  
    "signatureValue": "sig:ed25519:7b3a9c812d094eb8f12a...e9014bca"  
  }  
}  
This modular, schema-enforced structure allows compliance tools to ingest either single evidence files (e.g., pulling only aibom\_manifest.jsonld for a software supply-chain audit) or verify the entire cryptographic chain offline.  
