"""One fresh three-voter build shared by two isolated native follower builds."""
import copy,json
from build_voter_workers import build as build_voters
from build_follower_worker import build_binary
from follower_tls_worker import FollowerTlsWorker
from tls_native_worker import TlsNativeWorker

def worker_type(name,*args,control_fence=False):
    if name in ('lsp','scala'):return TlsNativeWorker(name,*args)
    if name in ('rust','go'):return FollowerTlsWorker(name,*args,control_fence=control_fence)
    raise ValueError('Unknown role-separated worker')

def build(args,work):
    work.mkdir(mode=0o700)
    commands,voting=build_voters(args.cpp_root,args.lsp_root,args.scala_root,args.scala_compiler,args.scala_library,
        args.scala_reflect,args.scala_dependencies,args.scala_pe_uuid,args.quicklisp,work/'voters',real_time=True)
    provenance={'voters':voting,'followers':{}}
    for name in ('rust','go'):
        selected=copy.copy(args);selected.worker=name;part=work/name;part.mkdir(mode=0o700)
        extra,pins=build_binary(selected,part,voting['gatePrerequisite']);commands.update(extra);provenance['followers'][name]=pins
    (work/'role-worker-provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
    return commands,provenance
