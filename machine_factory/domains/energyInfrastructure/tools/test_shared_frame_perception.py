import unittest
from run_shared_frame_perception import perception_cases

class HistoricalPerceptionTests(unittest.TestCase):
    def row(self):return {'id':'historical-frame','input':[1]+[0]*31,'seedOutput':[0]*16,'expected':[0,0,1]+[0]*13}
    def test_fresh_composition_and_classifier_oracle(self):
        row=self.row();result=perception_cases([row])[0]
        self.assertEqual(result,{'id':row['id'],'input':row['input'],'bridgeClassifier':True,'expected':[1,1,1,0,0,0,1]+[0]*9})
        self.assertNotIn('seedOutput',result)
    def test_historical_id_cannot_select_lifecycle_behavior(self):
        for name in ['never-fed','paused','removed','ttl-expired','refreshed']:
            row=self.row();row['id']=name
            with self.assertRaises(ValueError):perception_cases([row])
    def test_reserved_output_and_boolean_rejected(self):
        row=self.row();row['expected'][5]=1
        with self.assertRaises(ValueError):perception_cases([row])
        row=self.row();row['input'][0]=True
        with self.assertRaises(ValueError):perception_cases([row])

if __name__=='__main__':unittest.main()
