# BEDES-backed attributes and metrics

**Current delivery/compliance boundary (owner decision, 2026-12-06):** [MCP/A2A specialist-agent integration](../documents/workflow/standards-compliance.md) governs this document. Standards capabilities, including SOAP/WSDL when required by a selected peer, are integrated through existing specialist agents; a general-purpose standards toolchain is not a domain deliverable. Agent availability is owner-confirmed; concrete binding and compliance remain subject to independent integration evidence. Historical analyses and probes below do not override this boundary.

The owner selected BEDES/BuildingSync and directed EI04 to use its mappings for
the required attributes and metrics. This changes the immediate work from broad
standards acquisition to a traceable field-level crosswalk. FSGIM remains the
energy-function umbrella and OPC UA DI remains the native device identity/type
facet. Required capabilities and test evidence stay in scope.

## Sources actually inspected

The [LBNL BEDES page](https://bies.lbl.gov/cbs/bedes) links the dictionary/mapping
manager and distinguishes mapping compliance from exchange compliance. The
[official BuildingSync website source](https://github.com/BuildingSync/BuildingSync-website)
publishes the BEDES XML snapshots and per-schema mapping CSVs. Its mapping
maintenance instructions call for manual review/correction; an upstream string
match is not automatically a validated semantic relationship.

This audit pins website commit `cf0180b170180da190e5844bab9ef1ab5e45eeed`, its
**BEDES 2.5** dictionary/mappings, and **BuildingSync 2.7.0** schema commit
`b167d8b2867dfada909ed169ebd7ef71b43be1e8`. This is an explicit supported mapping
cohort, not a claim that 2.5 is the latest live BEDES dictionary.

| Source | Observed records | Records carrying a BEDES UUID |
|---|---:|---:|
| Term dictionary | 659 terms | Term identifiers retained |
| Constrained-list dictionary | 5,558 options | Option and parent-term identifiers retained |
| BuildingSync attribute mappings | 7,336 rows | 1,947 |
| BuildingSync enumeration mappings | 8,000 rows | 6,131 |

The remaining rows are not necessarily unusable: composite/word-based mappings
need explicit review. The inspected CSVs contain no literal IEEE/IEC references;
their direct mapping is BuildingSync-to-BEDES. This observation is limited to
these pinned CSVs, not every external BEDES-related application or source.
They provide attributes/metrics we can use without presuming a blanket protocol
or clause-conformance claim.

## Initial domain crosswalk

[The generated audit](bedes-attribute-map.json) retains 19 selected term UUIDs,
data types, source-unit declarations, selected list options, and exact upstream
BuildingSync paths/match types. Definitions and full website mapping tables are
not redistributed. Examples of usable field compositions follow.

| Domain information | BEDES composition | Context we must carry |
|---|---|---|
| Active power | Power Metric = Power; Power Metric Value; Unit Of Measure = W or kW | Asset, direction/sign, electrical boundary, time and quality |
| Voltage | Power Metric = Voltage; value; V | Terminal/phase, measurement method and quality |
| Current | Power Metric = Current; value; A | Conductor/phase, direction and timestamp |
| Frequency | Power Metric = Frequency; value; Hz | Measurement location, time and quality |
| Imported/exported electricity | Resource = Electricity; Resource Value; kWh; interval terms | Separate counters, explicit import/export mapping and meter boundary |
| PV asset | Energy Generation Technology = Photovoltaic | FSGIM Generator role plus native device/point bindings |
| Battery asset | Energy Storage Technology = Battery | FSGIM Load/Generator modes, stored energy and conversion-loss policy |
| Emissions factor | Emissions Factor; Emissions Factor Source; Emission Gas Type | Resource denominator, gas basis, geography, method and factor version |
| Electricity carbon intensity | Reviewed composite from electricity energy and CO2e emissions/factor information | Explicit gCO2e/kWh, interval/timezone, boundary, method, uncertainty and storage/export treatment |

These are project-authored draft compositions from the source facts, not claims
that upstream BEDES has approved our implementation. A source unit of `Unknown`
is preserved and must be qualified; it never silently becomes kWh or gCO2e/kWh.
Likewise a timestamp format without a timezone does not authorize assuming UTC.

Three contextual traps are explicitly rejected by the package gate:

- BEDES **Input Voltage** describes a lighting-system rating. Its BuildingSync
  path is under LightingSystems, so it is not our PCC-voltage mapping.
- BEDES **Emissions Intensity** is premises emissions per gross floor area.
  It is not electricity carbon intensity per kWh.
- BEDES **Emissions Flow Intensity** concerns water/wastewater plant flow.
  It is not electricity carbon intensity either.

## Reproduction and source handling

`intake/building-data/BuildingSync.xsd` and its four-condition `LICENSE.md` are
retained unmodified, with hashes and byte preservation. No external XSD import
is loaded; whole-instance XSD validation is not claimed by this audit.
The BEDES XML/CSV source cache was inspected outside the repository; raw website
files and their definitions are not republished or indexed. The selected factual
metadata and all source hashes are recorded in the audit.

Obtain the four dictionary/mapping files from the exact website commit above:
`bsyncviewer/lib/bedes/v2.5/` contains the two XML files, and its `schema2.7.0/`
subfolder contains the two mapping CSVs. Place them with the retained schema and
license in a local source-cache directory. Then run:

```bash
python3 machine_factory/domains/energyInfrastructure/tools/audit_bedes_mappings.py \
  --source-dir /absolute/path/to/source-cache
```

This replays the full source audit, including exact byte hashes. Without the
argument the command checks retained source integrity and the committed audit's
critical semantic constraints; it reports `fullSourceReplay: false`. No network
fetch or upstream script execution occurs implicitly.

## Next acceptance work

Expand the crosswalk by required asset/metric, bind it to actual FSGIM/DI instances
and native points, validate unit/time/boundary conversions and missing-data
behavior, then use genuine simulated-peer observations in the integrated cases.
Only uncovered requirements need further source work; available BEDES mappings
are the first route for attributes and metrics. No acquisition wait is imposed
on independent work that these sources support.

This is source/semantic review, not a wire test, native Source integration,
qualified RAG collection, independent engineering approval or domain admission.
All 43 integrated cases remain NOT_RUN; control remains DENY.
