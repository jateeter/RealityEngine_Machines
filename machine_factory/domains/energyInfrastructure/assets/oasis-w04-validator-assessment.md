# W04 XSD 1.1 validator assessment

**Current delivery/compliance boundary (owner decision, 2026-12-06):** [MCP/A2A specialist-agent integration](../documents/workflow/standards-compliance.md) governs this document. Standards capabilities, including SOAP/WSDL when required by a selected peer, are integrated through existing specialist agents; a general-purpose standards toolchain is not a domain deliverable. Agent availability is owner-confirmed; concrete binding and compliance remain subject to independent integration evidence. Historical analyses and probes below do not override this boundary.

## Retained component assessment (historical tool evaluation)

Target: [W04 #474](https://github.com/jateeter/RealityEngine_Machines/issues/474), release-v0.0.4. Status: **approved isolated candidate executed; bounded component pass, complete EI closure blocked**. This does not qualify a validator, compile the complete EI schema graph, implement WSDL 2.0 services or grant domain admission.

## Selection and inspected environment

The hash-verified EI OS PDF p14 normatively references XSD 1.1. [xmlschema's documented XMLSchema11 class](https://xmlschema.readthedocs.io/en/stable/features.html) is the selected assessment candidate; its default XMLSchema class is XSD 1.0 and must not be substituted. The pinned wheels are xmlschema 4.3.2 and elementpath 5.1.4, both carrying MIT license metadata. Their PyPI SHA256 values, source URLs, metadata hashes and license-member pointers are recorded in `acceptance/oasis-w04-validator-selection.json`; the offline hash lock is `assets/xsd11-probe-requirements.txt`. The wheels were installed offline after explicit owner approval into a new task-owned environment. All 194 installed package members checked against the wheel bytes match. No wheel or library source is redistributed by the domain package.

Existing Python 3.13.12 is selected for the isolated probe. System Python 3.9 is below the packages' >=3.10 requirement. Inspection found no installed xmlschema/elementpath in the checked system/Homebrew interpreters. Cached Xerces 2.9.1/2.12.0 jars lack XMLSchema11Factory; cached Saxon-HE does not supply the required schema validator. Existing Java runtimes do not establish a qualified validator.

[Apache's separate Xerces-J XSD 1.1 distribution](https://xerces.apache.org/mirrors) remains a secondary candidate for independent processor comparison. [Saxon-EE](https://www.saxonica.com/html/documentation12/schema-processing/index.html) is a licensed alternative; no license acquisition or installation is authorized by this assessment. Upstream support statements are selection evidence, not project conformance.

## Resolver and qualification design

The probe selects XMLSchema11 with strict schema validation, local resource access only, entity defusing, no fallback locations and a pinned URI mapper. LocationSchemaLoader is selected from the inspected wheel because it processes different schema locations for an already-known namespace. Its actual repeated-namespace import fixture passed. This selected behavior is bounded component evidence, not complete processor qualification.

The resolver maps only explicitly approved identifiers to bounded, digest-verified local XML files. Unknown identifiers, conflicting aliases, path escapes, symlinks and changed bytes refuse. Because the library maps relative imports before resolving their base URL, only declared relative strings pass through normalization; a pinned local-file opener then verifies the final absolute identity and serves digest-checked bytes. This prevents a relative reference from gaining access to an unlisted final file. Artifact aliases derive from the retained source import graph; no replacement schema, new edition or invented network alias is introduced. DTD/entity declarations and XInclude refuse before parsing. A process-local Python guard blocks DNS/connect calls during the probe; this is not an operating-system packet-capture claim.

Dependency-free boundary tests: **12 PASS**, including final resource resolution. Actual external-processor component cases: **11 PASS**. These separately cover boundary behavior and selected XSD processing. Zero Python network attempts were recorded during the final component and EI compilation run.

Executed component cases cover a valid XSD 1.1 assertion, an assertion failure, required attributes, datatype/namespace/malformed-XML failures, DTD/entity and XInclude refusal, rejection of the assertion schema in XSD 1.0 mode, repeated-namespace imports and a missing import. Real EI entry-point attempts use the complete available hash-verified private artifact inventory. The missing UNECE dependency remains a separate expected blocker. This synthetic component pass does not establish complete W3C suite coverage or whole-validator qualification.

## Approved isolated installation and reproduction

The owner explicitly approved the isolated installation. Existing Python 3.13 created a task-owned virtual environment; pip installed only the two downloaded hash-verified wheels using the offline lock. No global package installation, configuration, credential or trust-store change was made.

To reproduce in a separately approved new task directory, use the prepared private wheel directory and hash lock:

```bash
/opt/homebrew/bin/python3.13 -m venv /absolute/private/task/venv
/absolute/private/task/venv/bin/python -I -m pip --isolated install --no-index --no-deps --require-hashes --no-cache-dir --disable-pip-version-check --find-links /absolute/private/task/wheels -r /absolute/private/task/requirements.txt
/absolute/private/task/venv/bin/python tools/probe_xsd11.py --output /absolute/private/task/new-probe --catalog-root /absolute/private/catalog --catalog-report /absolute/private/catalog/report.json
```

Private evidence retains the exact wheels, metadata, license pointers, lock, install log and installed-file verification. An initial adapter failure refused an unlisted absolute path; subsequent attempts exposed relative-reference handling. Failed attempts remain retained. The corrected final run returns exit 2 because complete EI compilation is blocked, even though all 11 synthetic cases passed. The runner never installs dependencies or marks validatorQualified true.

## Remaining acceptance

Complete source closure, supported-tool/runtime advisory assessment, broader resolver/processor qualification, independent expected results and authentic reviewer/owner disposition remain necessary. WSDL message-exchange and binding qualification is separately required; an XSD validator does not supply it. All EI wire and integrated-case dispositions remain unchanged. Installation approval was for this bounded environment only; it is not acceptance of full standards conformance.

## Actual EI compilation result

The final XSD 1.1 run compiles `iCalendar-streams-extensions.xsd` with strict validation and the selected loader/opener. EIClasses, EiEnrollment and EiPayloads reach and refuse the exact unavailable UNECE 20100407 currency dependency. These are first-blocker outcomes: additional errors may remain masked until the missing source is obtained. They do not prove that the earlier libxml import/declaration problems have all been resolved.

`acceptance/oasis-w04-xsd11-component.json` records sanitized actual results and raw-report/runner digests. A post-run regeneration of the 89-artifact inventory matches the published inventory exactly, confirming those upstream files were unchanged. Formal validator qualification, WSDL interoperability, the 43 full integrated cases and domain admission remain unpromoted.
