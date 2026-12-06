# ISO 3166 country context

[ISO 3166](https://www.iso.org/iso-3166-country-codes.html) is the country-code authority (OP25). Part 1 covers country alpha-2, alpha-3 and numeric-3 codes; Part 2 covers subdivisions; Part 3 covers former country names. Assignments and updates must be reconciled with the ISO Maintenance Agency and [Online Browsing Platform](https://www.iso.org/obp/ui/).

The pinned public [UN M49 crosswalk](https://unstats.un.org/unsd/methodology/m49/overview/) supplies 248 country/area triples, collected 2026-12-06. It is a UN-published crosswalk, not the full official ISO collection or a statement of geopolitical status. Unknown entries require reconciliation; they are not universally invalid ISO codes. Subdivision and former-country assignments have not been collected. Those lookups fail explicitly. Reserved and user-assigned classes must not be treated as assigned countries.

`tools/country_context.py` verifies the source/catalog hashes and resolves a known assignment. `schemas/iso3166-country-identity.schema.json` checks the resulting shape; a regular expression alone cannot validate assignment. Numeric codes remain three-character strings, including leading zeroes. Examples are synthetic design data and confer no jurisdiction authority.

Country and [ISO 4217 currency](iso4217-currency-reconciliation.md) identities remain separate even when their numeric codes coincide. Never infer currency, time zone, electrical grid region, utility, tax treatment or authority having jurisdiction from country identity. A country-to-currency association needs a separately sourced, dated many-to-many relation. Energy Interop country fields must use an explicit versioned mapping before wire acceptance; this context does not rewrite OASIS schemas or qualify a wire implementation.

Remaining work: obtain/reconcile the complete official assignment collection and updates, add Parts 2/3 datasets and historical effective-date handling, and qualify concrete wire mappings and dated country/currency relations. No purchase, complete ISO conformance, production activation or domain admission is implied.
