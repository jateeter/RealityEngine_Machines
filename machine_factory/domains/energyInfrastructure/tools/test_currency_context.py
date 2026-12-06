import copy
import json
from pathlib import Path
import tempfile
import unittest
from currency_context import ROOT, ei_compatibility, identity, inspect_legacy, load_catalog, value


class CurrencyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.catalog=load_catalog()

    def test_alpha_numeric_pair_and_leading_zero(self):
        self.assertEqual(identity(self.catalog,'USD')['numericCode'],'840')
        self.assertEqual(identity(self.catalog,'008')['alphabeticCode'],'ALL')
        self.assertEqual(identity(self.catalog,'ALL')['numericCode'],'008')

    def test_symbols_names_lowercase_and_numeric_values_refused(self):
        for code in ['$','US Dollar','usd',840,'8',True,'BTC']:
            with self.assertRaises(ValueError):identity(self.catalog,code)

    def test_minor_units_not_assumed_two(self):
        for code,minor in [('JPY',0),('USD',2),('KWD',3)]:
            self.assertEqual(identity(self.catalog,code)['minorUnit'],minor)
        self.assertEqual(identity(self.catalog,'XAU')['minorUnitStatus'],'NOT_APPLICABLE')
        self.assertIsNone(identity(self.catalog,'XAU')['minorUnit'])

    def test_historical_code_has_explicit_context_and_unknown_minor_unit(self):
        with self.assertRaises(ValueError):identity(self.catalog,'MRO')
        old=identity(self.catalog,'MRO','HISTORICAL_LIST')
        self.assertEqual(old['numericCode'],'478')
        self.assertEqual(old['minorUnitStatus'],'NOT_PROVIDED')
        self.assertEqual(old['withdrawalDate'],'2017-12')
        self.assertEqual(identity(self.catalog,'MRU')['numericCode'],'929')

    def test_reused_numeric_code_is_not_a_timeless_identity(self):
        self.assertEqual(identity(self.catalog,'532')['alphabeticCode'],'XCG')
        with self.assertRaises(ValueError):identity(self.catalog,'532','HISTORICAL_LIST')

    def test_current_iso_and_legacy_ei_are_separate_constraints(self):
        self.assertTrue(ei_compatibility(self.catalog,'USD')['representableInPinnedEIList'])
        self.assertFalse(ei_compatibility(self.catalog,'MRU')['representableInPinnedEIList'])
        self.assertTrue(ei_compatibility(self.catalog,'MRO','HISTORICAL_LIST')['representableInPinnedEIList'])
        self.assertFalse(ei_compatibility(self.catalog,'MRU')['currencyRewritten'])

    def test_exact_decimal_and_unit_price_do_not_round(self):
        number='123456789012345678901234567890.123456789'
        record=value(self.catalog,number,'USD','UNIT_PRICE','kWh')
        self.assertEqual(record['decimal'],number)
        self.assertFalse(record['rounded']);self.assertFalse(record['minorUnitCompatible'])
        self.assertFalse(record['fxConversionPerformed'])

    def test_settlement_compatibility_is_reported_not_imposed_on_amounts(self):
        self.assertTrue(value(self.catalog,'1.2300','USD')['minorUnitCompatible'])
        self.assertFalse(value(self.catalog,'1.234','USD')['minorUnitCompatible'])
        self.assertTrue(value(self.catalog,'0.000','JPY')['minorUnitCompatible'])
        self.assertIsNone(value(self.catalog,'1','XAU')['minorUnitCompatible'])

    def test_float_nonfinite_exponent_and_implicit_price_basis_refused(self):
        for amount in [1.2,True,'NaN','Infinity','1e3','01.0',' 1']:
            with self.assertRaises(ValueError):value(self.catalog,amount,'USD')
        for unit in [None,'','kWh\n']:
            with self.assertRaises(ValueError):value(self.catalog,'1','USD','UNIT_PRICE',unit)

    def test_catalog_drift_and_unpinned_legacy_source_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'assets').mkdir()
            for name in ['iso4217-currency-context.json','iso4217-currency-catalog.json']:
                (root/'assets'/name).write_bytes((ROOT/'assets'/name).read_bytes())
            p=root/'assets/iso4217-currency-catalog.json';p.write_bytes(p.read_bytes()+b' ')
            with self.assertRaisesRegex(ValueError,'changed'):load_catalog(root)
            bad=root/'substitute.xsd';bad.write_text('<schema/>')
            with self.assertRaisesRegex(ValueError,'pin mismatch'):inspect_legacy(bad)


if __name__=='__main__':unittest.main()
