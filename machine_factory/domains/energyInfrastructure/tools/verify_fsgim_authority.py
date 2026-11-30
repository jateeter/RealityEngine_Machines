"""Check the owner's umbrella selection without granting unsupported equivalence."""
import json


def check(root):
    try:
        def read(rel):
            return json.loads((root / rel).read_text())
        p = read('assets/fsgim-authority-policy.json')
        c = read('assets/fsgim-integration-context.json')
        standards = read('standards-inventory.json')
        errors = []
        def require(ok, message):
            if not ok:
                errors.append(message)
        require(p['domain'] == 'energyInfrastructure' and p['schemaVersion'] == '1.0.0', 'Wrong authority policy identity')
        require(p['decision']['source'] == 'EXPLICIT_OWNER_INSTRUCTION', 'Missing owner decision basis')
        u = p['umbrella']
        require(u['standardId'] == standards['integrationContextStandardId'] == c['standardId'] == 'OP23', 'Umbrella must remain the selected FSGIM standard')
        require(u['authority'] == 'AUTHORITATIVE_ENERGY_INFORMATION_MODEL_WHERE_APPLICABLE', 'FSGIM umbrella authority changed')
        require(u['contextArtifact'] == 'assets/fsgim-integration-context.json', 'Unknown umbrella model source')
        require(len(u['conceptScope']) == len(c['concepts']) and set(u['conceptScope']) == set(c['concepts']), 'Umbrella concept scope drift')
        require(u['normativeModelEquivalenceVerified'] is False, 'Unverified FSGIM model-equivalence claim')
        n = p['nativeDeviceFacet']
        require(n['standardId'] == 'OP17' and n['catalog'] == 'assets/device-class-catalog.json', 'Missing native OPC UA DI facet')
        require(n['nativeIdentifiersAndSemanticsPreserved'] is True and n['automaticFsgimClassEquivalence'] is False, 'Native device semantics cannot be replaced by inferred equivalence')
        for key in ['replacesProtocolSpecificStandards', 'blanketIeeeIecEquivalenceVerified',
                    'carbonIntensityIsNormativeFsgimProperty', 'sourceRightsGranted',
                    'controlAuthorityGranted', 'coverageRequirementsWaived']:
            require(p['boundaries'].get(key) is False, 'Unsupported authority/equivalence/waiver: ' + key)
        s = p['nonPublicSources']
        require(s['responsibleParty'] == 'OWNER' and s['status'] == 'OWNER_ATTEMPTING_ACQUISITION', 'Source acquisition must preserve the owner direction')
        require(s['independentImplementationMayContinue'] is True and s['requiredForTheirOwnCoverageClosure'] is True, 'Acquisition cannot block all work or waive remaining coverage')
        require(s['uncoveredRequirementDisposition'] == 'PRESERVE_EXPLICIT_SOURCE_AND_VERIFICATION_GAP', 'Uncovered requirements must stay explicit')
        d = p['doeBuildingStandard']
        require(d['selectionState'] == 'OWNER_CONFIRMED_SELECTED_REFERENCE' and d['selectedId'] == 'BEDES_BUILDINGSYNC' and d['selectedForIntegration'] is True, 'Owner-selected DOE reference must be BEDES/BuildingSync')
        require(d['adopted'] is False and d['qualificationState'] == 'VERSION_RIGHTS_AND_CROSSWALK_VERIFICATION_PENDING', 'Unqualified DOE profile cannot claim completed adoption')
        require(d['blanketIeeeIecEquivalenceVerified'] is False, 'Unsupported DOE IEEE/IEC alignment claim')
        require(len(d['candidates']) == 2 and {x['id'] for x in d['candidates']} == {'ASHRAE_223', 'BEDES_BUILDINGSYNC'}, 'DOE candidate inventory drift')
        for candidate in d['candidates']:
            expected = 'OWNER_SELECTED' if candidate['id'] == d['selectedId'] else 'RESEARCHED_NOT_SELECTED'
            require(candidate.get('selectionDisposition') == expected, 'DOE candidate disposition contradicts owner selection')
            require(bool(candidate.get('primarySources')) and all(u.startswith('https://') for u in candidate['primarySources']), 'DOE candidate needs secure primary-source locators')
        require(p['behavioralCasesRun'] == 0 and p['controlAction'] == 'DENY' and p['domainAdmission'] == 'NOT_PERFORMED', 'Policy selection cannot establish execution or admission')
        return errors
    except (OSError, ValueError, KeyError, TypeError) as e:
        return [str(e)]
