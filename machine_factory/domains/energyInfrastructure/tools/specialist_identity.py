"""Authenticate a specialist endpoint against an operator-pinned execution context.

WSDL service addresses are target protocol addresses, never evidence of agent
identity. Discovery cannot promote an absent service or unreviewed capability.
"""
import hashlib
import http.client
import json
import ssl
from urllib.parse import urlsplit
from specialist_behaviors import canonical,digest


def validate_context(context):
    required={'contextId','adapter','principal','endpoint','endpointIdentitySHA256','capabilitySHA256','artifacts'}
    if not isinstance(context,dict) or set(context)!=required:raise ValueError('Exact target execution context required')
    if context['adapter'] not in ('A2A','LOCAL_OPENCLAW'):raise ValueError('Unsupported specialist adapter')
    for key in ('contextId','principal'):
        if not isinstance(context[key],str) or not 1<=len(context[key])<=160:raise ValueError('Named execution context and principal required')
    url=urlsplit(context['endpoint'])
    if url.scheme!='https' or not url.hostname or url.username or url.password or url.query or url.fragment:raise ValueError('Explicit authenticated HTTPS specialist endpoint required')
    for value in (context['endpointIdentitySHA256'],context['capabilitySHA256']):
        if not isinstance(value,str) or len(value)!=64 or any(c not in '0123456789abcdef' for c in value):raise ValueError('Expected identity and capability pins required')
    if not isinstance(context['artifacts'],list) or not 1<=len(context['artifacts'])<=64:raise ValueError('Pinned WSDL/XML execution artifacts required')
    kinds=set();uris=set()
    for artifact in context['artifacts']:
        if not isinstance(artifact,dict) or set(artifact)!={'kind','uri','sha256'}:raise ValueError('Exact artifact identity required')
        if artifact['kind'] not in ('WSDL','XSD') or not isinstance(artifact['uri'],str) or not artifact['uri'] or artifact['uri'] in uris:raise ValueError('Unique WSDL/XSD identities required')
        if not isinstance(artifact['sha256'],str) or len(artifact['sha256'])!=64 or any(c not in '0123456789abcdef' for c in artifact['sha256']):raise ValueError('Pinned artifact bytes required')
        kinds.add(artifact['kind']);uris.add(artifact['uri'])
    if kinds!={'WSDL','XSD'}:raise ValueError('Both WSDL and XML schema context required')
    return url


def authenticate_context(context,capability,fetch_identity):
    """fetch_identity authenticates TLS and returns evidence, never model text.

    OpenClaw inventory evidence must come from a trusted host integration; a
    response from a default model or /healthz does not establish a named agent.
    """
    validate_context(context)
    if digest(capability)!=context['capabilitySHA256']:raise ValueError('Reviewed capability changed')
    if (not isinstance(capability,dict) or capability.get('principal')!=context['principal']
            or capability.get('executionContextSHA256')!=digest(context['artifacts'])
            or capability.get('operations')!=['inspect-wsdl','validate-xml']):raise ValueError('WSDL/XML specialist capability scope differs')
    observed=fetch_identity(context)
    if (observed.get('endpoint')!=context['endpoint']
            or observed.get('certificateSHA256')!=context['endpointIdentitySHA256']
            or observed.get('principal')!=context['principal']
            or observed.get('capabilitySHA256')!=context['capabilitySHA256']
            or observed.get('authenticated') is not True):raise ValueError('Endpoint or named specialist identity is unverified')
    return {'status':'ENDPOINT_AND_IDENTITY_BOUND_EXECUTION_UNQUALIFIED','contextSHA256':digest(context),
            'contextId':context['contextId'],'principal':context['principal'],'endpoint':context['endpoint'],
            'endpointIdentitySHA256':observed['certificateSHA256'],'capabilitySHA256':context['capabilitySHA256'],
            'liveModelQualified':False,'wireQualified':False,'actuationAuthorized':False}


def fetch_a2a_identity(context,tls_context):
    url=validate_context(context)
    if context['adapter']!='A2A':raise ValueError('A2A Agent Card only; OpenClaw needs trusted host inventory')
    if (tls_context.minimum_version!=ssl.TLSVersion.TLSv1_3 or tls_context.maximum_version!=ssl.TLSVersion.TLSv1_3
            or tls_context.verify_mode!=ssl.CERT_REQUIRED or not tls_context.check_hostname):raise ValueError('Canonical verified TLS1.3 context required')
    conn=http.client.HTTPSConnection(url.hostname,url.port or 443,context=tls_context,timeout=10)
    try:
        conn.connect();pin=hashlib.sha256(conn.sock.getpeercert(binary_form=True)).hexdigest()
        if pin!=context['endpointIdentitySHA256']:raise ValueError('Agent Card server identity differs')
        conn.request('GET','/.well-known/agent-card.json',headers={'Accept':'application/json'})
        response=conn.getresponse();raw=response.read(65537)
        if response.status!=200 or len(raw)>65536:raise ValueError('Bounded authenticated Agent Card unavailable')
        card=json.loads(raw);metadata=card.get('metadata',{})
        interfaces=card.get('supportedInterfaces',[])
        if not any(i.get('url')==context['endpoint'] and i.get('protocolBinding')=='JSONRPC' for i in interfaces):raise ValueError('Agent Card does not advertise pinned interface')
        if not {'inspect-wsdl','validate-xml'}<={s.get('id') for s in card.get('skills',[])}:raise ValueError('Required specialist skills not advertised')
        return {'endpoint':context['endpoint'],'certificateSHA256':pin,'principal':metadata.get('principal'),
                'capabilitySHA256':metadata.get('capabilitySHA256'),'authenticated':True}
    finally:conn.close()


def inspect_openclaw_config(config,principal):
    """Read only identity-bearing configuration; never emit credentials.

    This installation uses agents.entries. Accept list-form installations only
    when explicitly present, and reject conflicting duplicate representations.
    Configuration presence does not prove the running gateway loaded an agent.
    """
    agents=config.get('agents',{});entries=agents.get('entries');listed=agents.get('list')
    if entries is not None and listed is not None:raise ValueError('Ambiguous agent identity representations')
    if entries is not None:
        if not isinstance(entries,dict):raise ValueError('Invalid named-agent entries')
        names=set(entries);selected=entries.get(principal)
    elif listed is not None:
        if not isinstance(listed,list) or any(not isinstance(a,dict) or not isinstance(a.get('id'),str) for a in listed):raise ValueError('Invalid agent list')
        names={a['id'] for a in listed}
        if len(names)!=len(listed):raise ValueError('Duplicate agent identity')
        selected=next((a for a in listed if a['id']==principal),None)
    else:names=set();selected=None
    if selected is not None and not isinstance(selected,dict):raise ValueError('Invalid principal entry')
    identity=None if selected is None else {'principal':principal,'model':selected.get('model'),
                                             'workspace':selected.get('workspace'),'agentDir':selected.get('agentDir')}
    return {'namedAgentCount':len(names),'principal':principal,'configured':selected is not None,
            'identityConfigurationSHA256':None if identity is None else digest(identity),
            'runtimeAuthenticated':False,'capabilityQualified':False}
