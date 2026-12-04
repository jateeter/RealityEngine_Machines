"""Explicit offline source build for TEST_ONLY mTLS worker probes; preserves all logs."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
from observation_inbox import ROOT, encode
from run_voter_core_parity import run


def build(cpp_root,lsp_root,scala_root,compiler,library,reflect,dependencies,uuid,quicklisp,work,*,real_time=False):
    from run_voter_core_parity import cases
    from run_follower_realtime import realtime_cases
    fixtures=cases('validity')+realtime_cases() if real_time else None
    report=run(cpp_root,lsp_root,scala_root,compiler,library,reflect,dependencies,quicklisp,work,profile='validity',scala_pe_uuid=uuid,fixture_records=fixtures)
    if report['result']!='PASS':raise ValueError('Native worker prerequisite gate parity failed')
    bridge=ROOT/'tools/voter_bridge';inputs=[bridge/'Worker.scala',bridge/'worker.lisp',ROOT/'tools/tls_native_worker.py',ROOT/'tools/run_authenticated_voter_workers.py',bridge/'tls_refusal_fixture.py',Path(__file__).resolve()]
    pins={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    classes=work/'worker-classes';classes.mkdir()
    base=work/'scala-classes';cp=os.pathsep.join(str(p) for p in [base,dependencies,uuid])
    compiler_cp=os.pathsep.join(str(p) for p in [compiler,library,reflect])
    with (work/'worker-scala-build.log').open('w') as stream:
        result=subprocess.run(['java','-Xmx2g','-cp',compiler_cp,'scala.tools.nsc.Main','-classpath',cp,'-d',str(classes),str(bridge/'Worker.scala')],stdout=stream,stderr=subprocess.STDOUT,timeout=180)
    if result.returncode:raise ValueError('Native Scala worker build failed: '+str(work/'worker-scala-build.log'))
    if any(hashlib.sha256(p.read_bytes()).hexdigest()!=pins[str(p)] for p in inputs):raise ValueError('Worker source changed during build')
    commands={
        'scala':['java','-Xmx1g','-cp',str(classes)+os.pathsep+cp,'energybridge.Worker'],
        'lsp':['sbcl','--dynamic-space-size','1024','--noinform','--disable-debugger','--load',str(quicklisp),'--eval','(require :asdf)','--eval',f'(asdf:load-asd {json.dumps(str(lsp_root/"reality-engine-lsp.asd"))})','--eval','(ql:quickload :reality-engine-lsp :force t :silent t)','--script',str(bridge/'worker.lisp')]}
    artifact={str(p.relative_to(classes)):hashlib.sha256(p.read_bytes()).hexdigest() for p in classes.rglob('*.class')}
    provenance={'gatePrerequisite':report,'workerInputPins':pins,'workerClassesSHA256':hashlib.sha256(encode(artifact).encode()).hexdigest()}
    (work/'worker-build-provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
    return commands,provenance
