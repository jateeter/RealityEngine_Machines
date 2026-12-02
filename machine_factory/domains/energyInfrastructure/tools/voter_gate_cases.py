"""Named synthetic validity cases; expected decisions, not authenticated observations."""
import json
from observation_inbox import ROOT

def cases():
    inputs=json.loads((ROOT/'candidate-machines/ENI_EXT_ObservationQualification.json').read_text())['machine']['inputSequences']
    selected={next(i for i,v in enumerate(json.loads(f['metadata']['expectedOutputVector'])) if v):f['events'][0] for f in inputs}
    specifications=[
        ('zero-after-eligible',2,[1,0,0]),('never-fed',2,[0,0,0]),('fresh-eligible',2,[1,1,0]),('hold',1,[1,0,0]),('unknown',0,[1,0,0]),
        ('wrong-epoch',2,[0,0,0]),('wrong-revision',2,[0,0,0]),('short-frame',2,[0,0,0]),('nonbinary',2,[0,0,0]),
        ('revoked',2,[0,0,0]),('lease-expired',2,[1,0,0]),('clock-regressed',2,[1,0,0]),('paused',2,[1,0,0]),
        ('removed',2,[1,0,0]),('value-mutated',2,[1,0,0]),('sensor-alias',2,[1,0,0]),('active-overlap',2,[1,0,0]),
        ('composition-mutated',2,[1,0,0]),('owner-denied',2,[1,0,0]),('owner-lost-at-use',2,[1,0,0]),
        ('restarted',2,[1,0,0]),('repeat-live',2,[1,1,1]),('fresh-after-expiry',2,[1,0,1]),
        ('bad-ingress-clears-lease',2,[0,0,0]),('revoked-cannot-reingest',2,[0,0,0]),('source-ttl-expired',2,[1,0,0])]
    return [{'id':name,'input':selected[status],'held':selected[1],'expected':expected+[0]*13} for name,status,expected in specifications]
