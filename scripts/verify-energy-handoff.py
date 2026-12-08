#!/usr/bin/env python3
"""Verify portable handoff bytes; never reads the original task directories."""
import hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HANDOFF=ROOT/'docs/handoffs/energy-infrastructure'
def digest(raw):return hashlib.sha256(raw).hexdigest()
def local(rel):
    path=(HANDOFF/rel).resolve()
    if not path.is_relative_to(HANDOFF.resolve()):raise ValueError('Unsafe handoff path')
    return path.read_bytes()
def main():
    index=json.loads(local('artifact-index.json'));checks=0
    tracked=set(subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode().split('\0'))
    for item in index['artifacts']:
        rel=(HANDOFF/item['repositoryPath']).relative_to(ROOT).as_posix()
        assert rel in tracked,'Indexed handoff asset is not tracked: '+rel
        assert digest(local(item['repositoryPath']))==item['sha256'],item['repositoryPath'];checks+=1
    for item in index['originalPacketReconstruction']:
        if 'repositoryPath' in item:raw=local(item['repositoryPath'])
        else:
            subprocess.run(['git','merge-base','--is-ancestor',item['gitCommit'],'HEAD'],cwd=ROOT,check=True)
            raw=subprocess.check_output(['git','show',item['gitCommit']+':'+item['gitPath']],cwd=ROOT)
        assert digest(raw)==item['sha256'],item['packetPath'];checks+=1
    print(json.dumps({'result':'PASS','checks':checks,'usesOriginalWorktreePaths':False,'verification':'BYTE_INTEGRITY_NOT_APPROVAL'}))
if __name__=='__main__':main()
