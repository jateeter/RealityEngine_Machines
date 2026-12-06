"""Explicit healthy-grid reading bounds for the declared RC reference fixture."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def render(root=ROOT):
    from build_observation_oracle import render as original
    base=original(root)
    electrical=json.loads((root/'assets/ac01-electrical-profile.json').read_text())
    if electrical['engineeringReview']!='PENDING' or electrical['gridPhaseVoltageV']!=240:
        raise ValueError('Coupled reading profile requires the declared generic network')
    limits={'A':('0','9'),'PhV':('237','241'),'PPV':('410','418'),'Hz':('59.9','60.1')}
    for rule in base['rules']:rule['minimum'],rule['maximum']=limits[rule['pointName']]
    base['scenarioId']='healthy-rc-coupled-ref01-v1'
    base['electricalProfileSHA256']=hashlib.sha256((root/'assets/ac01-electrical-profile.json').read_bytes()).hexdigest()
    return base

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');a=p.parse_args()
    target=ROOT/'assets/coupled-observation-oracle.json';value=render()
    if a.write:target.write_text(json.dumps(value,indent=2)+'\n')
    if json.loads(target.read_text())!=value:raise SystemExit('Coupled oracle drift')
    print('Coupled observation oracle PASS')
