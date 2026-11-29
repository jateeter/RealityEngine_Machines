# FSGIM umbrella authority and public building-model candidates

Owner direction on 2026-11-29 makes ASHRAE Standard 201 FSGIM the authoritative
umbrella **where its scope fits** while the owner attempts to acquire non-public
standards. The [machine-readable policy](fsgim-authority-policy.json) records this
decision and is checked by the package verifier. It strengthens the standard's
selected integration role; it does not turn the supplementary SHACL translation
into the official UML model or establish clause-level conformance.

## Apply the umbrella by scope

Use the existing FSGIM Device, EnergyManager, Meter, Load and Generator context
to organize appropriate energy assets, function composition and accounting
relationships. Preserve the explicit dispositions for supporting devices,
external services and project extensions in the existing context. OPC UA DI
continues to provide its native device identity/type facet, with its identifiers,
inheritance and mandatory members preserved. A DI type name alone does not
establish equivalence to an FSGIM function.

Protocol-specific interconnection, protection, safety, security and message
requirements retain their own standards and verification gaps. Carbon intensity
remains the existing project extension until a reviewed normative mapping exists.
The umbrella grants no operating authority, source redistribution/indexing right,
blanket IEEE/IEC equivalence, coverage waiver or admission approval. All 47
standard obligations and all 43 acceptance cases remain in scope.

Independent template, simulator, adapter, accounting and controlled agent work
continues against available sources. Record unsupported/unverified requirements
explicitly and resolve them when the missing sources arrive. Acquisition is an
owner workstream, not a reason to suspend all implementation.

## Identify the DOE building standard before adoption

Two public candidates fit different aspects of the owner's description:

- **ASHRAE 223:** building-system semantics for equipment, spaces and
  measurement/control relationships. ASHRAE publishes supporting model material;
  DOE's semantic-interoperability project and NIST describe the associated effort.
  Sources: [ASHRAE](https://data.ashrae.org/standard223/),
  [DOE project](https://www.energy.gov/documents/bto-peer-2023-32619-semantic-interoperabilitypdf),
  [NIST](https://www.nist.gov/programs-projects/building-digitization-and-semantic-interoperability).
- **BEDES / BuildingSync:** DOE's building-energy dictionary and its compliant
  energy-audit exchange schema. This is a different role from operational
  grid-control interoperability. Sources:
  [DOE Building Energy Data](https://www.energy.gov/cmei/buildings/building-energy-data),
  [LBNL BEDES](https://bies.lbl.gov/cbs/bedes).

These are researched candidates, not an assertion of which standard the owner
intended. Neither is recorded as adopted or fully IEEE/IEC equivalent. Confirm
identity, pin its exact version and rights, and review concrete crosswalks before
adding it to the normative inventory, class coverage or RAG collection. No new
source was collected/indexed and no case was executed by this policy change.
