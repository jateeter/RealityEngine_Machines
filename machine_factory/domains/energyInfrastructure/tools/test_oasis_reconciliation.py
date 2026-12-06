"""Independent expectations from EI OS pp82,98,101-103 and pinned XML declarations."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from reconcile_oasis_contract import ROOT, check


class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT/'acceptance/oasis-w02-reconciliation.json').read_text())
        self.rows = {r['operation']: r for r in self.data['rows']}

    def names(self, fields):
        return [f['element'].split('}', 1)[1] for f in fields]

    def test_distribution_operations_are_not_fabricated(self):
        for name in ['DistributeQuote', 'DistributeTender']:
            row = self.rows[name]
            self.assertEqual(row['disposition'], 'NO_INTERFACE_OPERATION')
            self.assertIsNone(row['actualInputMessage'])
            self.assertEqual(len(row['bindings']), 3)

    def test_quote_distribution_has_publisher_and_target(self):
        fields = self.rows['DistributeQuote']['associatedFields']
        self.assertEqual(self.names(fields), ['requestID','publisherPartyID','eiTarget','eiQuote'])
        self.assertEqual([(f['minOccurs'],f['maxOccurs']) for f in fields], [(1,'1'),(1,'1'),(1,'1'),(1,'unbounded')])

    def test_tender_distribution_preserves_distinct_party_field(self):
        fields = self.rows['DistributeTender']['associatedFields']
        self.assertEqual(self.names(fields), ['requestID','partyID','eiTarget','eiTender'])

    def test_equal_request_shape_does_not_erase_qname_discrepancy(self):
        row = self.rows['RequestPendingEvent']
        self.assertTrue(row['fieldShapeEqual'])
        self.assertEqual(self.names(row['associatedFields']), ['requestID','eventID','marketContext','venID','interval','eventFilter','replyLimit'])
        self.assertTrue(row['actualInputMessage'].endswith('}eiRequestEvent'))
        self.assertNotEqual(row['actualInputMessage'], row['proseAssociatedMessage'])

    def test_pending_reply_is_not_a_full_event_reply(self):
        row = self.rows['ReplyPendingEvent']
        self.assertFalse(row['fieldShapeEqual'])
        self.assertEqual(self.names(row['associatedFields']), ['eiResponse','qualifiedEventID'])
        self.assertEqual(self.names(row['actualFields']), ['eiResponse','venID','vtnID','eiEvent'])
        self.assertEqual(row['associatedFields'][1]['minOccurs'], 0)  # Empty reply is representable.

    def test_modification_number_is_optional_in_schema_not_invented_required(self):
        self.assertEqual(self.names(self.data['qualifiedEventIDFields']), ['eventID','modificationNumber'])
        self.assertEqual([f['minOccurs'] for f in self.data['qualifiedEventIDFields']], [1,0])

    def test_aligned_controls_and_all_lanes_remain_unexecuted(self):
        for name in ['RequestEvent','ReplyEvent','DistributeEvent']:
            self.assertEqual(self.rows[name]['disposition'], 'DECLARATIONS_ALIGNED')
        self.assertEqual(self.data['bindingLaneCount'],21)
        self.assertTrue(all(r['wireExecution']=='NOT_RUN' for r in self.data['rows']))

    def test_integrity_and_claim_tampering(self):
        self.assertEqual(check(), [])
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); (root/'acceptance').mkdir()
            inv=(ROOT/'acceptance/oasis-wire-inventory.json').read_bytes()
            (root/'acceptance/oasis-wire-inventory.json').write_bytes(inv)
            data=copy.deepcopy(self.data); data['peerExecution']=True
            (root/'acceptance/oasis-w02-reconciliation.json').write_text(json.dumps(data))
            self.assertIn('Static reconciliation cannot establish protocol/schema conformance',check(root))
            data=copy.deepcopy(self.data);data['rows'][3]['actualInputMessage']=data['rows'][3]['proseAssociatedMessage']
            (root/'acceptance/oasis-w02-reconciliation.json').write_text(json.dumps(data))
            self.assertIn('Pinned WSDL input/claim drift: ReplyPendingEvent',check(root))


if __name__ == '__main__':
    unittest.main()
