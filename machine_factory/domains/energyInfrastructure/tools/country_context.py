#!/usr/bin/env python3
"""ISO 3166 country context from a pinned UN crosswalk; no jurisdiction authority."""
import argparse
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from probe_xsd11 import ROOT


class Rows(HTMLParser):
    def __init__(self):
        super().__init__();self.rows=[];self.row=None;self.cell=None
    def handle_starttag(self,tag,attrs):
        if tag=='tr':self.row=[]
        if tag in {'td','th'} and self.row is not None:self.cell=[]
    def handle_data(self,data):
        if self.cell is not None:self.cell.append(data)
    def handle_endtag(self,tag):
        if tag in {'td','th'} and self.cell is not None:
            self.row.append(' '.join(''.join(self.cell).split()));self.cell=None
        if tag=='tr' and self.row is not None:self.rows.append(self.row);self.row=None


def build(source,profile):
    profile=json.loads(Path(profile).read_text());path=Path(source)
    if path.is_symlink() or path.stat().st_size>2*1024*1024:raise ValueError('Bounded regular crosswalk required')
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=profile['source']['sha256']:raise ValueError('Country crosswalk digest mismatch')
    parser=Rows();parser.feed(raw.decode('utf-8'));records={};columns=None
    for row in parser.rows:
        if all(x in row for x in ['M49 Code','ISO-alpha2 Code','ISO-alpha3 Code']):
            columns=[row.index(x) for x in ['ISO-alpha2 Code','ISO-alpha3 Code','M49 Code']];continue
        if columns is None or len(row)<=max(columns):continue
        a2,a3,n3=[row[i] for i in columns]
        if not re.fullmatch('[A-Z]{2}',a2) or not re.fullmatch('[A-Z]{3}',a3) or not re.fullmatch('[0-9]{3}',n3):continue
        record={'alpha2':a2,'alpha3':a3,'numeric3':n3}
        if a2 in records and records[a2]!=record:raise ValueError('Ambiguous country crosswalk')
        records[a2]=record
    if not records:raise ValueError('No published ISO country crosswalk rows')
    return {'kind':'UN_PUBLISHED_ISO3166_1_CROSSWALK_NOT_COMPLETE_ISO_COLLECTION','standardId':'OP25',
            'source':profile['source'],'records':sorted(records.values(),key=lambda r:r['alpha2']),
            'isoCollectionCoverageComplete':False,'subdivisionAssignmentsCollected':False,'formerCountryAssignmentsCollected':False,
            'fullConformance':False,'domainAdmission':False}


def load_catalog(root=ROOT):
    root=Path(root);profile=json.loads((root/'assets/iso3166-country-context.json').read_text())
    data=(root/'assets/iso3166-country-catalog.json').read_bytes()
    if hashlib.sha256(data).hexdigest()!=profile['catalogSHA256']:raise ValueError('Country catalog changed')
    return json.loads(data)


def identity(catalog,code,part='3166-1'):
    if part!='3166-1':raise ValueError('Subdivision/former assignment dataset not collected; no lexical-only acceptance')
    if not isinstance(code,str) or not re.fullmatch('[A-Z]{2}|[A-Z]{3}|[0-9]{3}',code):
        raise ValueError('Explicit ISO country code string required')
    rows=[r for r in catalog['records'] if code in r.values()]
    if len(rows)!=1:raise ValueError('Country not represented unambiguously in pinned crosswalk; not a universal ISO-validity verdict')
    return {'standardId':'OP25','part':'3166-1',**rows[0],
            'sourceSHA256':catalog['source']['sha256'],'sourceRole':catalog['source']['role']}


def check(root=ROOT):
    root=Path(root);data=load_catalog(root);errors=[]
    if data['standardId']!='OP25' or any(data[k] is not False for k in ['isoCollectionCoverageComplete','fullConformance','domainAdmission']):
        errors.append('Country crosswalk cannot grant complete ISO coverage/admission')
    for key in ['alpha2','alpha3','numeric3']:
        if len({r[key] for r in data['records']})!=len(data['records']):errors.append('Country identity ambiguity')
    return errors


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',required=True,type=Path)
    p.add_argument('--profile',type=Path,default=ROOT/'assets/iso3166-country-context.json');args=p.parse_args()
    print(json.dumps(build(args.source,args.profile),indent=2))
