import json
from pathlib import Path
import shutil
import tempfile
import unittest
from audit_bedes_mappings import ROOT, check, load, xml


class BedesMappingTests(unittest.TestCase):
    def fixture(self, mutate):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name); (root / 'assets').mkdir()
        shutil.copytree(ROOT / 'intake/building-data', root / 'intake/building-data')
        p = root / 'assets/bedes-attribute-map.json'
        d = json.loads((ROOT / 'assets/bedes-attribute-map.json').read_text()); mutate(d)
        p.write_text(json.dumps(d)); return root

    def test_audited_attributes_preserve_carbon_context(self):
        self.assertEqual(check(), [])
        d = json.loads((ROOT / 'assets/bedes-attribute-map.json').read_text())
        self.assertEqual(d['dictionaryCounts'], {'terms': 659, 'listOptions': 5558})
        self.assertEqual(len(d['selectedTerms']), 19)
        self.assertEqual(d['mappingTableObservations']['bedes-mappings-terms.csv']['rows'], 7336)
        self.assertFalse(d['electricityCarbonIntensityRecipe']['readyForComputation'])

    def test_area_flow_and_lighting_terms_cannot_be_relabelled(self):
        for name in ['Emissions Intensity', 'Emissions Flow Intensity', 'Input Voltage']:
            with self.subTest(name=name):
                r = self.fixture(lambda d: next(t for t in d['selectedTerms'] if t['name'] == name).update(useRestriction='DIRECT_PCC_CARBON_MAPPING'))
                self.assertTrue(check(r))

    def test_unknown_units_and_missing_qualifiers_cannot_enable_computation(self):
        for fn in [lambda d: d['electricityCarbonIntensityRecipe'].update(readyForComputation=True),
                   lambda d: d['electricityCarbonIntensityRecipe'].update(sourceUnitUnknownIsNotTargetUnit=False),
                   lambda d: d['electricityCarbonIntensityRecipe']['additionalRequiredContext'].remove('factorDenominatorUnit')]:
            self.assertTrue(check(self.fixture(fn)))

    def test_wrong_source_version_and_missing_term_rejected(self):
        self.assertTrue(check(self.fixture(lambda d: d['sources'].update(bedesVersion='latest'))))
        self.assertTrue(check(self.fixture(lambda d: d['selectedTerms'].pop())))
        self.assertTrue(check(self.fixture(lambda d: d['selectedTerms'][0].update(uuid='invented'))))

    def test_unverified_standards_and_mapping_authority_rejected(self):
        for key in ['normativeIeeeIecEquivalenceVerified', 'upstreamMappingIsIndependentSemanticApproval', 'ragIndexed']:
            self.assertTrue(check(self.fixture(lambda d: d.update({key: True}))))

    def test_modified_retained_schema_is_rejected(self):
        r = self.fixture(lambda d: None)
        p = r / 'intake/building-data/BuildingSync.xsd'; p.write_bytes(p.read_bytes() + b'changed')
        self.assertTrue(check(r))

    def test_source_cache_drift_is_rejected_before_parse(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        r = Path(temp.name); (r / 'bedes_online_dictionary_uuid-terms.xml').write_text('<nodes/>')
        with self.assertRaisesRegex(ValueError, 'Pinned source mismatch'):
            load(r)

    def test_entity_bearing_or_oversized_xml_is_rejected(self):
        for data in [b'<!DOCTYPE x><x/>', b'<!ENTITY x "data"><x/>', b' ' * 5000001]:
            with self.assertRaises(ValueError): xml(data)
        self.assertEqual(xml(b'<nodes><node/></nodes>').tag, 'nodes')


if __name__ == '__main__':
    unittest.main()
