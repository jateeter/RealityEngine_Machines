import unittest
from country_context import identity,load_catalog
from currency_context import identity as currency_identity,load_catalog as currencies


class CountryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.catalog=load_catalog()

    def test_country_forms_and_numeric_leading_zero(self):
        for code in ['US','USA','840']:self.assertEqual(identity(self.catalog,code)['alpha2'],'US')
        af=identity(self.catalog,'004');self.assertEqual(af['alpha3'],'AFG');self.assertEqual(af['numeric3'],'004')

    def test_country_does_not_alias_currency(self):
        country=identity(self.catalog,'840');currency=currency_identity(currencies(),'840')
        self.assertEqual(country['standardId'],'OP25');self.assertEqual(currency['standardId'],'OP24')
        with self.assertRaises(ValueError):identity(self.catalog,'USD')
        with self.assertRaises(ValueError):currency_identity(currencies(),'USA')

    def test_regions_symbols_and_uncovered_codes_do_not_become_countries(self):
        for code in ['001','EU','UK','ZZ','us',840,'4']:
            with self.assertRaises(ValueError):identity(self.catalog,code)

    def test_country_and_subdivision_namespaces_are_distinct(self):
        self.assertEqual(identity(self.catalog,'CA')['alpha3'],'CAN')
        with self.assertRaisesRegex(ValueError,'not collected'):identity(self.catalog,'US-CA','3166-2')
        with self.assertRaisesRegex(ValueError,'not collected'):identity(self.catalog,'SUHH','3166-3')

    def test_partial_crosswalk_cannot_claim_complete_iso_collection(self):
        self.assertFalse(self.catalog['isoCollectionCoverageComplete'])
        self.assertFalse(self.catalog['subdivisionAssignmentsCollected'])
        self.assertFalse(self.catalog['formerCountryAssignmentsCollected'])


if __name__=='__main__':unittest.main()
