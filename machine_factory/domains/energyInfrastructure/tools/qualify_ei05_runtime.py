#!/usr/bin/env python3
"""Read-only macOS runtime provenance and optional actual EI05 peer execution.

Supplier SBOM receipts are evidence of composition, never vulnerability approval.
No package installation, trust-store modification or production PKI is performed.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import shutil
import ssl
import subprocess
import sys
import sysconfig
import _ssl
from run_sunspec_peer_probe import ROOT


def receipt(path):
    path = Path(path).resolve(strict=True)
    return {'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':path.stat().st_size}


def supplier(root):
    root=Path(root)
    sbom=root/'sbom.spdx.json'
    data=json.loads(sbom.read_text())
    if not data.get('spdxVersion','').startswith('SPDX-2.') or not data.get('packages'):
        raise ValueError('Missing supplier SPDX composition: '+str(sbom))
    licenses=[p for p in [root/'LICENSE',root/'LICENSE.txt'] if p.is_file()]
    if not licenses: raise ValueError('Missing supplier license: '+str(root))
    return {'sbom':receipt(sbom),'spdxVersion':data['spdxVersion'],'packageCount':len(data['packages']),'relationshipCount':len(data.get('relationships',[])),'licenses':[receipt(p) for p in licenses],'installation':receipt(root/'INSTALL_RECEIPT.json'),'approval':'PENDING_INDEPENDENT_REVIEW'}


def cellar_root(path):
    p=Path(path).resolve()
    for parent in p.parents:
        if (parent/'INSTALL_RECEIPT.json').is_file(): return parent
    raise ValueError('No supplier installation receipt for '+str(path))


def native_graph(seeds):
    queue=[Path(p).resolve() for p in seeds];nodes={};edges=[]
    while queue:
        p=queue.pop()
        if str(p) in nodes: continue
        nodes[str(p)]=receipt(p)
        lines=subprocess.check_output(['otool','-L',str(p)],text=True).splitlines()[1:]
        for line in lines:
            target=line.strip().split(' (compatibility version',1)[0]
            if not target: continue
            if target.startswith(('/usr/lib/','/System/Library/')):
                disposition='OS_SHARED_CACHE_NOT_HASHED'
            elif target.startswith('/') and Path(target).is_file():
                disposition='HASHED';queue.append(Path(target).resolve())
            else: disposition='UNRESOLVED'
            edges.append({'from':str(p),'installName':target,'disposition':disposition})
    return {'files':sorted(nodes.values(),key=lambda x:x['path']),'links':edges}


def verify_unchanged(receipts):
    for item in receipts:
        if receipt(item['path']) != item: raise ValueError('Dependency changed during execution: '+item['path'])


def collect(ci, localai, execute=False):
    if sys.platform!='darwin': raise ValueError('This collector requires macOS otool; other platforms need their own measured linker collector')
    openssl=shutil.which('openssl')
    if not openssl: raise ValueError('PKI openssl executable unavailable')
    node=shutil.which('node')
    if not node: raise ValueError('Projection Node executable unavailable')
    source_paths=[ROOT/'tools/qualify_ei05_runtime.py',ROOT/'assets/ei05-meter-peer-profile.json',ROOT/'tools/run_ei05_meter_options.py',ROOT/'tools/run_sunspec_peer_probe.py',ROOT/'tools/sunspec_tls_peer.py',ci/'scripts/lib/re_pki.py',ci/'config/transport-profile.json',localai/'services/api/core/lane_tls.py']
    profile=json.loads(source_paths[1].read_text())
    source_paths += [ROOT/p for p in profile['sourcePins']]
    # Overinclusive local tool closure covers dynamically loaded Python helpers
    # and Node projection imports; this is not a claim every file executes.
    source_paths += [p for p in (ROOT/'tools').rglob('*') if p.is_file() and p.suffix in {'.py','.mjs','.json'}]
    sources=[receipt(p) for p in sorted(set(source_paths))]
    licenses=[receipt(p) for p in [ROOT.parents[2]/'LICENSE',ci/'LICENSE',localai/'LICENSE',ROOT/'intake/public-models/sunspec/LICENSE',Path(node).resolve().parents[1]/'LICENSE']]
    suppliers={'python':supplier(cellar_root(sys.executable)),'opensslCLI':supplier(cellar_root(openssl))}
    supplier_gaps=[]
    try: suppliers['node']=supplier(cellar_root(node))
    except (ValueError,OSError) as error:
        supplier_gaps.append({'component':'node','reason':str(error),'status':'BLOCKS_COMPLETE_DEPENDENCY_QUALIFICATION'})
    graph=native_graph([sys.executable,_ssl.__file__,openssl,node])
    unresolved=[e for e in graph['links'] if e['disposition']=='UNRESOLVED']
    if unresolved: raise ValueError('Unresolved native library links: '+json.dumps(unresolved))
    # Include supplier composition for the actual linked TLS library, which may differ from CLI.
    for item in graph['files']:
        if '/libssl.' in item['path']:
            suppliers['linkedTLS']=supplier(cellar_root(item['path']))
    before=sources+licenses+graph['files']
    for s in suppliers.values(): before += [s['sbom'],s['installation']]+s['licenses']
    runs={}
    if execute:
        from run_ei05_meter_options import run as options
        from run_sunspec_peer_probe import run as security
        runs={'options':options(ci,localai),'security':security(ci,localai)}
        if any(x['result']!='PASS' for x in runs.values()): raise ValueError('Actual EI05 peer execution failed')
    # Loaded standard-library source inventory supplements supplier package composition.
    stdlib=Path(sysconfig.get_path('stdlib')).resolve();loaded=[];unclassified=[]
    for name,mod in sorted(sys.modules.copy().items()):
        path=getattr(mod,'__file__',None)
        if path and Path(path).is_file():
            resolved=Path(path).resolve()
            if resolved.is_relative_to(stdlib) and 'site-packages' not in resolved.parts:
                loaded.append(receipt(resolved))
            elif not any(resolved.is_relative_to(p) for p in [ROOT,ci,localai]):
                unclassified.append({'module':name,'path':str(resolved)})
    verify_unchanged(before)
    return {'kind':'EI05_SCOPED_RUNTIME_COMPOSITION_NOT_SECURITY_APPROVAL','at':datetime.now(timezone.utc).isoformat(),'sourceCommit':subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip(),'host':{'system':platform.system(),'release':platform.release(),'machine':platform.machine(),'pythonVersion':sys.version,'linkedOpenSSL':ssl.OPENSSL_VERSION,'opensslCLI':subprocess.check_output([openssl,'version'],text=True).strip(),'nodeVersions':json.loads(subprocess.check_output([node,'-p','JSON.stringify(process.versions)'],text=True))},'sources':sources,'sourceLicenses':licenses,'supplierComposition':suppliers,'supplierGaps':supplier_gaps,'nativeDependencies':graph,'loadedStandardLibraryFiles':list({x['path']:x for x in loaded}.values()),'unclassifiedLoadedFiles':unclassified,'dependenciesUnchangedDuringExecution':True,'execution':runs,'vulnerabilityReview':{'status':'NOT_PERFORMED','databaseVintage':None},'independentLicenseApproval':'PENDING','fullAC06':False,'controlAction':'DENY','limitations':['OS shared-cache libraries identified but not hashed; OS and bundled-library review still required','Supplier SBOMs are received composition, not independently proven complete','No signed build provenance, vulnerability clearance or independent license approval','Only bounded meter/projection peer path; no full protocol fleet or domain admission']}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--ci-root',required=True,type=Path);p.add_argument('--localai-root',required=True,type=Path);p.add_argument('--execute-test-only',action='store_true');a=p.parse_args()
    print(json.dumps(collect(a.ci_root.resolve(),a.localai_root.resolve(),a.execute_test_only),indent=2))
