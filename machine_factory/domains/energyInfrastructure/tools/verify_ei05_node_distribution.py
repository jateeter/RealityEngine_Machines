#!/usr/bin/env python3
"""Verify existing Node files against an official-checksum archive without extraction.

No archive code executes. Derived license composition is not a supplier SBOM or
signature verification, and does not imply security or independent legal approval.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tarfile
from qualify_ei05_runtime import receipt


def checksum(text, name):
    matches=[]
    for line in text.splitlines():
        match=re.fullmatch(r'([0-9a-f]{64})\s+\*?(.+)',line)
        if match and match[2]==name: matches.append(match[1])
    if len(matches)!=1: raise ValueError('Expected one exact archive checksum')
    return matches[0]


def license_sections(text):
    lines=text.splitlines(keepends=True)
    starts=[i for i,line in enumerate(lines) if line.startswith('- ') and 'licensed as follows:' in line]
    result=[]
    for n,start in enumerate(starts):
        end=starts[n+1] if n+1<len(starts) else len(lines)
        result.append({'heading':lines[start].strip(),'startLine':start+1,'endLine':end,'sha256':hashlib.sha256(''.join(lines[start:end]).encode()).hexdigest(),'licenseExpression':'NOASSERTION_REQUIRES_REVIEW'})
    if not result: raise ValueError('No bundled license sections identified')
    return result


def verify(archive, checksums, node, release, signature=None):
    if not re.fullmatch(r'v\d+\.\d+\.\d+',release):raise ValueError('Exact release required')
    name=f'node-{release}-darwin-arm64.tar.xz'
    if archive.name!=name:raise ValueError('Expected selected macOS arm64 archive name')
    ar=receipt(archive)
    if ar['sha256']!=checksum(checksums.read_text(),name):raise ValueError('Archive checksum mismatch')
    prefix=name.removesuffix('.tar.xz');installed=node.resolve().parents[1]
    selected={'bin/node':node,'LICENSE':installed/'LICENSE'};comparisons=[];license_text=None
    with tarfile.open(archive,'r:xz') as tar:
        for relative,path in selected.items():
            matches=[m for m in tar.getmembers() if m.name==prefix+'/'+relative]
            if len(matches)!=1 or not matches[0].isfile() or matches[0].size>512*1024*1024:raise ValueError('Unsafe or ambiguous selected archive member')
            stream=tar.extractfile(matches[0]);digest=hashlib.sha256();body=[]
            with stream:
                while chunk:=stream.read(1024*1024):
                    digest.update(chunk)
                    if relative=='LICENSE':body.append(chunk)
            found=receipt(path)
            if found['sha256']!=digest.hexdigest():raise ValueError('Installed file differs from archive: '+relative)
            comparisons.append({'member':prefix+'/'+relative,'installed':found,'archiveMemberSHA256':digest.hexdigest(),'match':True})
            if relative=='LICENSE':license_text=b''.join(body).decode()
    versions=json.loads(subprocess.check_output([str(node),'-p','JSON.stringify(process.versions)'],text=True))
    if 'v'+versions['node']!=release:raise ValueError('Runtime reports a different release')
    return {'kind':'EI05_NODE_ARCHIVE_AND_DERIVED_LICENSE_COMPOSITION','at':datetime.now(timezone.utc).isoformat(),'verifierSource':receipt(__file__),'archive':ar,'checksums':receipt(checksums),'checksumSource':'https://nodejs.org/dist/'+release+'/SHASUMS256.txt','selectedFileComparisons':comparisons,'reportedBundledVersions':versions,'licenseSections':license_sections(license_text),'signature':{'receipt':receipt(signature) if signature else None,'verification':'NOT_VERIFIED_RELEASE_KEY_TRUST_PENDING'},'supplierSBOM':'NOT_PRESENT_OR_VERIFIED','derivedComposition':'Runtime-reported versions plus archive-matched license section pointers; not complete supplier composition','vulnerabilityReview':'NOT_PERFORMED','independentLicenseApproval':'PENDING','fullAC06':False,'controlAction':'DENY'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ['archive','checksums','node']:p.add_argument('--'+arg,required=True,type=Path)
    p.add_argument('--release',required=True);p.add_argument('--signature',type=Path);a=p.parse_args()
    print(json.dumps(verify(a.archive,a.checksums,a.node,a.release,a.signature),indent=2))
