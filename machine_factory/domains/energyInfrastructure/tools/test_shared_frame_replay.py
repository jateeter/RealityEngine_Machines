import hashlib
from pathlib import Path
import tempfile
import unittest
from copy import deepcopy
from shared_frame_replay import frozen,member_evidence
from run_voter_core_parity import validate_classifier_records

class FrozenReplayTests(unittest.TestCase):
    def test_frozen_bytes_require_external_commitment_and_bound(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'proof';p.write_bytes(b'original');sha=hashlib.sha256(p.read_bytes()).hexdigest()
            self.assertEqual(frozen(p,sha,8),b'original')
            with self.assertRaises(ValueError):frozen(p,'0'*64,8)
            with self.assertRaises(ValueError):frozen(p,sha,2)
            p.write_bytes(b'modified')
            with self.assertRaises(ValueError):frozen(p,sha,8)
    def test_frozen_member_disagreement_cannot_be_used_as_reference(self):
        common={'ingested':True,'simulationInvoked':True,'reason':'LOCAL_SIMULATION_ONLY_NOT_COMMAND_AUTHORIZATION',
                'simulationCallbacks':2,'nativePeCoreSourceRegistered':True,'acceptedDomainSourceActivationPerformed':False,
                'controlAction':'DENY','behavioralCasesRun':0}
        result={**common,'requiredMembers':['cpp','lsp','scala'],'memberResults':{k:dict(common) for k in ['cpp','lsp','scala']},
                'fanoutScope':'TEST_ONLY_THREE_RUNTIME_AGREEMENT_NOT_DEPLOYED_QUORUM'}
        member_evidence(result)
        x=deepcopy(result);x['memberResults']['lsp']['simulationInvoked']=False
        with self.assertRaises(ValueError):member_evidence(x)
        x=deepcopy(result);x['memberResults'].pop('scala')
        with self.assertRaises(ValueError):member_evidence(x)
        x=deepcopy(result);x['approved']=True
        with self.assertRaises(ValueError):member_evidence(x)
    def test_custom_classifier_records_require_exact_binary_coverage(self):
        row={'id':'frame','input':[0]*32,'seedOutput':[0]*16,'expected':[0]*16}
        validate_classifier_records([row])
        for records in [[],[row,row],[{**row,'input':[0]*31}],[{**row,'expected':[True]*16}],[{**row,'approved':True}]]:
            with self.assertRaises(ValueError):validate_classifier_records(records)

if __name__=='__main__':unittest.main()
