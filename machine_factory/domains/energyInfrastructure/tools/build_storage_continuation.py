#!/usr/bin/env python3
"""Reproduce draft known-empty history and a replay-bound nonempty checkpoint."""
import argparse
import hashlib
import json
from pathlib import Path
from build_storage_carbon import build
ROOT=Path(__file__).resolve().parents[1]


def encode(value):return json.dumps(value,indent=2)+'\n'


def outputs(root):
    history=build(root)
    history.update(schemaVersion='1.1.0',accountingPolicy='DRAFT_WELL_MIXED_POOL_EXPLICIT_IDLE_AUXILIARY_LOSSES',evaluationAt='2026-01-01T00:35:00.000Z')
    history['events']=history['events'][:2]
    path='assets/storage-carbon-opening-history.json'
    continuation={k:history[k] for k in ['sourceLedger','sourceLedgerSHA256','storageAssetId','accountingUse','accountingPolicy','engineeringReview','controlAction','behavioralCasesRun']}
    continuation.update(schemaVersion='1.0.0',kind='SYNTHETIC_STORAGE_CARBON_CONTINUATION',evaluationAt='2026-01-01T01:00:01.000Z',openingCheckpoint={'at':history['evaluationAt'],'historyPath':path,'historySHA256':hashlib.sha256(encode(history).encode()).hexdigest(),'storedKWh':'1.7','carriedGCO2e':'500'},events=[{'id':'current.idle.1','type':'IDLE_LOSS_ALLOCATION','at':'2026-01-01T00:40:00.000Z','removedStoredKWh':'0.17'},{'id':'current.discharge.1','type':'DISCHARGE_ALLOCATION','at':'2026-01-01T00:45:00.000Z','removedStoredKWh':'0.765','deliveredAcKWh':'0.612'}])
    return {path:history,'assets/storage-carbon-continuation.json':continuation}


def check(root):
    try:
        return ['Storage continuation fixture drift: '+name for name,value in outputs(root).items() if not (root/name).is_file() or (root/name).read_text()!=encode(value)]
    except (OSError,ValueError,KeyError,TypeError,StopIteration) as error:return [str(error)]


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--write',action='store_true');a=p.parse_args()
    if a.write:
        for name,value in outputs(ROOT).items():(ROOT/name).write_text(encode(value))
    errors=check(ROOT);print(json.dumps({'result':'FAIL' if errors else 'PASS','errors':errors}));raise SystemExit(bool(errors))
