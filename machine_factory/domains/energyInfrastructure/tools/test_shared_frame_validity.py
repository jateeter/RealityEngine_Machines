import unittest
from run_shared_frame_validity import validity_cases,SCENARIOS
from run_voter_core_parity import validate_validity_records

class HistoricalValidityTests(unittest.TestCase):
    def row(self):return {'id':'signed-frame','input':[1]+[0]*31,'seedOutput':[0]*16,'expected':[0,0,1]+[0]*13}
    def test_each_named_scenario_preserves_signed_input(self):
        row=self.row();rows=validity_cases([row]);self.assertEqual(len(rows),13);validate_validity_records(rows)
        self.assertEqual([r['scenario'] for r in rows],list(SCENARIOS));self.assertEqual(len({r['id'] for r in rows}),13)
        self.assertTrue(all(r['input']==row['input'] for r in rows))
        self.assertEqual(next(r['expected'][:3] for r in rows if r['scenario']=='lease-expired'),[1,0,0])
        self.assertEqual(next(r['expected'][:3] for r in rows if r['scenario']=='fresh-after-expiry'),[1,0,1])
        rows[0]['input'][0]=0;self.assertEqual(row['input'][0],1)
    def test_unknown_scenario_boolean_and_reserved_output_rejected(self):
        row=validity_cases([self.row()])[0]
        for scenario in [True,'unknown-grant']:
            with self.assertRaises(ValueError):validate_validity_records([{**row,'scenario':scenario}])
        source=self.row();source['expected'][3]=1
        with self.assertRaises(ValueError):validity_cases([source])
    def test_bounded_expansion_and_duplicate_identity(self):
        rows=[{**self.row(),'id':str(i)} for i in range(20)]
        with self.assertRaises(ValueError):validity_cases(rows)
        with self.assertRaises(ValueError):validity_cases([self.row(),self.row()])

if __name__=='__main__':unittest.main()
