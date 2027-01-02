#!/usr/bin/env python3
"""Consumer census for the static re-index (Machines#557): every file OUTSIDE this
repo, at each sibling's origin/main, that holds a cell region ({offset, length} or
a [lo:hi] slice) landing on a corpus cell the re-index moves. Fixed ranges (service
lanes, reserved bands, EI02) do not move and are not counted. Run from the
workspace root: python3 .wt-557/scripts/static-reindex/consumer_census.py PLAN.json OUT.json REPO...
It over-reports by design (synthetic unit-test regions at small offsets land on
agriculture's cells); docs/static-reindex/CONSUMER_CENSUS.md is the curated result.
"""
import json,re,subprocess,sys,collections
plan=json.load(open(sys.argv[1]))
fixed=[(f['offset'],f['offset']+f['length'],f['id']) for f in plan['fixedRanges']]
cm={}
for d,m in plan['cellMap'].items():
    if d=='energy-infrastructure': continue
    for k,v in m.items(): cm.setdefault(int(k),set()).add(d)
def infixed(c): return next((i for a,b,i in fixed if a<=c<b),None)
REPOS=sys.argv[3:]
pat_json=re.compile(r'"offset"\s*:\s*(\d+)\s*,\s*"length"\s*:\s*(\d+)|"length"\s*:\s*(\d+)\s*,\s*"offset"\s*:\s*(\d+)')
pat_kw=re.compile(r'\b(?:offset|inputOffset|outputOffset|region_offset|OFFSET)\s*[=:]\s*(\d{2,6})\b')
pat_slice=re.compile(r'\[(\d{3,6}):(\d{3,6})\]')
res=[]
for r in REPOS:
    files=subprocess.run(['git','-C',r,'grep','-lIE',r'"offset"|offset *[=:] *[0-9]|\[[0-9]{3,6}:[0-9]{3,6}\]','origin/main','--',':!*.lock',':!package-lock.json',':!*.min.js'],capture_output=True,text=True).stdout.split()
    for f in files:
        path=f.split(':',1)[1]
        if r=='RealityEngine_CI' and path.startswith('config/ces-contracts/'): continue
        txt=subprocess.run(['git','-C',r,'show',f],capture_output=True,text=True,errors='replace').stdout
        regs=[]
        for m in pat_json.finditer(txt):
            o,l=(m.group(1),m.group(2)) if m.group(1) else (m.group(4),m.group(3)); regs.append((int(o),int(l)))
        for m in pat_slice.finditer(txt):
            a,b=int(m.group(1)),int(m.group(2))
            if b>a: regs.append((a,b-a))
        mov=0; doms=set(); fx=set()
        for o,l in regs:
            cells=range(o,o+max(l,1))
            hit=[c for c in cells if c in cm and not infixed(c)]
            if hit: mov+=1; [doms.update(cm[c]) for c in hit]
            for c in cells:
                i=infixed(c)
                if i: fx.add(i)
        if mov: res.append((r,path,mov,sorted(doms),sorted(fx)))
json.dump(res,open(sys.argv[2],'w'),indent=1)
by=collections.Counter(r for r,*_ in res)
print('files with moving corpus cells:',len(res),dict(by))
for r,p,n,d,fx in sorted(res,key=lambda x:(x[0],-x[2])):
    print(f"{r:28} {n:5}  {p[:80]:80} {','.join(d)[:60]}")
