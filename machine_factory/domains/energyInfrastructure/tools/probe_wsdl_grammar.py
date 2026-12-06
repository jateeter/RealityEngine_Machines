#!/usr/bin/env python3
"""Pinned W3C/JDK grammar diagnostics, not complete WSDL qualification."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from inventory_oasis_wire import ROOT, inventory
from probe_xsd11 import bounded_xml

GRAMMARS = {
    'xml.xsd':'61960fb3131e38022caad5360e2f33a3382578ab3c80cd58bd74320ede61b20c',
    'XMLSchema.xsd':'e767a159c179bd6e4dc2bac2a63a62f50cbd027ec19d6b5cc9eb1c2f33e0cb2e',
    'wsdl20.xsd':'43d9da237c5f667e0627c8b86f66756aa15e85cde534a28f494407c6b0632d40',
    'soap.xsd':'14865ce0158a879ba976b645442719a4fd56be90df28b63d5b7529567aac9642',
    'http.xsd':'8a43af079972b563fc0c9c5ba56e1a6d1f6e0f304bbb720636d3532bfe081ca8'}


def run(java, grammar_root, catalog_root, catalog_report, output):
    java=Path(java).resolve();grammar_root=Path(grammar_root).resolve();catalog_root=Path(catalog_root).resolve();output=Path(output)
    if not java.is_file() or output.exists() or output.resolve().is_relative_to(ROOT):
        raise ValueError('Existing Java and new private output directory required')
    grammars=[]
    for name,digest in GRAMMARS.items():
        p=grammar_root/name
        if p.is_symlink() or not p.is_file() or p.stat().st_size>2*1024*1024:
            raise ValueError('Bounded regular grammar required')
        if hashlib.sha256(p.read_bytes()).hexdigest()!=digest:
            raise ValueError('W3C grammar digest mismatch')
        # Original W3C grammars declare an external DTD. Keep bytes intact;
        # the JDK probe disables all external DTD/schema access and entity loads.
        grammars.append(str(p))
    audit=json.loads((ROOT/'acceptance/oasis-archive-audit.json').read_text())
    inspected=inventory(catalog_root,json.loads(Path(catalog_report).read_text()),audit)
    paths=[catalog_root/a['path'] for a in inspected['artifacts'] if a['path'].endswith('.wsdl')]
    for p in paths:bounded_xml(p)
    output.mkdir(mode=0o700)
    positive='<description xmlns="http://www.w3.org/ns/wsdl" targetNamespace="urn:fixture"><interface name="I"/></description>'
    fixtures={'positive.wsdl':positive,
              'missing-namespace.wsdl':positive.replace(' targetNamespace="urn:fixture"',''),
              'bad-name.wsdl':positive.replace('name="I"','name="1bad"'),
              'missing-binding-type.wsdl':positive.replace('<interface name="I"/>','<binding name="B"/>')}
    for name,text in fixtures.items():(output/name).write_text(text)
    tool=ROOT/'tools/WsdlGrammarProbe.java'
    command=[str(java),str(tool),*grammars,*map(str,paths),*[str(output/n) for n in fixtures]]
    result=subprocess.run(command,capture_output=True,text=True,timeout=90,check=True)
    (output/'stdout.log').write_text(result.stdout);(output/'stderr.log').write_text(result.stderr)
    lines=[line.split('\t',2) for line in result.stdout.splitlines()]
    if not lines or lines[0][0]!='JAVA' or result.stderr:
        raise ValueError('Unexpected JDK probe output')
    rows=[{'file':line[0],'status':line[1],**({'diagnostic':line[2]} if len(line)>2 else {})} for line in lines[1:]]
    expected={p.name for p in paths}|set(fixtures)
    if len(rows)!=len(expected) or {r['file'] for r in rows}!=expected:
        raise ValueError('Missing or duplicated grammar results')
    for row in rows:
        accept=row['file'] not in fixtures or row['file']=='positive.wsdl'
        row['expected']='GRAMMAR_VALID' if accept else 'GRAMMAR_INVALID'
        row['result']='PASS' if row['status']==row['expected'] else 'FAIL'
    jdk_home=java.parent.parent
    provenance={str(p.relative_to(jdk_home)):hashlib.sha256(p.read_bytes()).hexdigest()
                for p in [java,jdk_home/'release',jdk_home/'lib/modules'] if p.is_file()}
    report={'kind':'JDK_W3C_GRAMMAR_DIAGNOSTICS_NOT_FULL_QUALIFICATION','javaVersion':lines[0][1],
            'jdkProvenance':provenance,'grammars':GRAMMARS,'toolSHA256':hashlib.sha256(tool.read_bytes()).hexdigest(),
            'sources':[a for a in inspected['artifacts'] if a['path'].endswith('.wsdl')],
            'results':rows,'pass':all(r['result']=='PASS' for r in rows),
            'externalDTDAndSchemaAccess':'DISABLED','networkAttempts':'NOT_INSTRUMENTED_FOR_JVM',
            'wsdlQualified':False,'wireQualified':False,'fullConformance':False,'domainAdmission':False}
    (output/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['java','grammar-root','catalog-root','catalog-report','output']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();r=run(a.java,a.grammar_root,a.catalog_root,a.catalog_report,a.output)
    print(json.dumps(r,indent=2));raise SystemExit(not r['pass'])
