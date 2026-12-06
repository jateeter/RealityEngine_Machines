# Calendar and interval engineering crosswalk

**Current delivery/compliance boundary (owner decision, 2026-12-06):** [MCP/A2A specialist-agent integration](../documents/workflow/standards-compliance.md) governs this document. Standards capabilities, including SOAP/WSDL when required by a selected peer, are integrated through existing specialist agents; a general-purpose standards toolchain is not a domain deliverable. Agent availability is owner-confirmed; concrete binding and compliance remain subject to independent integration evidence. Historical analyses and probes below do not override this boundary.

W06, issue #476. Status: **review specification, not implemented conversion or profile qualification**. Owner clarified that both OpenADR and OpenADE belong in this comparison.

## Standards relationship

[IETF RFC 5545](https://www.rfc-editor.org/rfc/rfc5545) defines iCalendar semantics; [RFC 6321](https://www.rfc-editor.org/rfc/rfc6321) defines the xCal XML representation. These are the base editions to compare against the pinned 2014 EI work product. Later RFC updates must be assessed explicitly rather than silently changing EI's source baseline.

The pinned EI `iCalendar-streams-extensions.xsd` imports WS-Calendar cs01 calendar properties and extensions. Its StreamBaseType has optional start/duration, a designated-interval reference and interval collection. Its StreamIntervalType carries calendar properties and one abstract stream payload. Source documentation explicitly distinguishes these restricted, transformable intervals from identical WS-Calendar intervals and from directly conformant RFC 5545 artifacts. Schema validity alone cannot demonstrate correct inheritance, sequence semantics or a lossless calendar conversion.

[OpenADR's explanation](https://www.openadr.org/faq) identifies EI, EMIX and WS-Calendar as foundations of its implementation profiles. [Its published program guide](https://www.openadr.org/assets/openadr_drprogramguide1.0.pdf) illustrates active periods, calendar start/duration properties and timed signal intervals. A selected OpenADR 2.0 profile needs its own pinned specification, schema and conformance rules. Do not infer complete OpenADR support from EI schema compilation or apply 2.0 XML assumptions to OpenADR 3.

[OpenADE](https://www.greenbuttonalliance.org/technical-committee) concerns authorized utility consumption-data exchange. In the [published ESPI schema documentation, version 3.3.20190408](https://dev.greenbuttonalliance.org/espiusecase.html), TimeType is signed epoch seconds, DateTimeInterval holds start and duration in seconds, and TimeConfiguration carries local offset and daylight-saving rules. These constructs share temporal concepts with calendaring but are not an xCal XML extension. The reviewed published schema version is a comparison source, not an approved latest-edition ESPI implementation target. A numeric UTC offset does not identify an IANA time zone.

## Mapping contract to review

| Concern | EI / WS-Calendar streams | OpenADR 2.0 | OpenADE / ESPI | Required review outcome |
| --- | --- | --- | --- | --- |
| Instant | Explicit or inherited calendar start | Profile-defined event/report start | Epoch-second start | Preserve the instant; retain original representation/provenance. |
| Duration | Calendar duration, potentially inherited | Profile-specific duration rules | Integer seconds | Pin allowed forms and precision; reject unrepresentable conversions without rounding. |
| Local time | EI requires UTC or inherited TZID | Verify selected profile's restrictions | Offset and DST configuration | Resolve ambiguity and applicable rule/version; never guess a zone from an offset. |
| Sequence | Designated interval and inheritance | Active-period and signal/report intervals | Measurement intervals in blocks | Expand inherited timing before comparing intervals; preserve ordering and gaps. |
| Business meaning | Signals, schedules, products, terms | Demand-response events and reporting | Consumption/measurement records | Schedule or commitment cannot become an actual measurement. |
| Identity | Party/resource/context and interval identity | Profile event/modification/interval identity | UsagePoint/MeterReading/IntervalReading context | Retain identity and revision links; do not equate unrelated IDs. |

## Required tests before accepting a bridge

1. Equal instants in UTC, explicit offsets and permitted inherited TZID forms normalize consistently.
2. DST spring gaps and repeated autumn hours are resolved from actual source rules, or rejected as ambiguous; test both transition directions.
3. A shared instant remains unchanged when only its local display offset changes.
4. A missing start/duration may inherit only where the selected standard permits it; missing timezone information cannot be silently assumed.
5. Expand a multi-interval stream using its designated interval; compare interval boundaries independently with expected results.
6. Test touching intervals, gaps, overlaps and zero-length/infinite/instantaneous representations against each selected profile. Explicitly establish boundary semantics before aggregation.
7. Fractional-second inputs, out-of-range epoch values and unsupported duration forms fail conversion when the target cannot represent them exactly. Handle leap-second forms through declared edition-specific rules rather than normalizing them silently.
8. Planned, committed, projected and measured quantities remain separate through conversion, including units, quality and source revisions.
9. Import/export direction and energy totals survive interval mapping. Resampling needs an explicit reviewed allocation rule; never duplicate energy at a boundary or invent measurements.
10. Round-trip representable values retain instant, interval, business identity and provenance. Nonrepresentable calendar features such as unsupported recurrence or inheritance produce an explicit diagnostic.

No bridge implementation, authorized data feed, schema redistribution, OpenADR certification, Green Button qualification or full EI conformance is asserted by this review specification. The existing 43 acceptance dispositions remain unchanged.
