"""Local role-failure revocation within an existing same-thread authority fence."""
from authenticated_observation_ingress import WriterGrant
from authority_bootstrap import ScopedIngressAuthority
from writer_authority import WriterAuthority,_EXECUTION_FENCES
from observation_inbox import encode,digest

def revoke_role_scope(grant):
    if type(grant) is not WriterGrant:raise ValueError('Explicit trusted writer grant required')
    handle=grant.authority;scope=grant.scope()
    if type(handle) is ScopedIngressAuthority:
        if handle._identity!=grant.enrollment_id or handle._scope_digest!=digest(scope):raise ValueError('Cross-writer role revocation refused')
        authority=handle._authority()
    elif type(handle) is WriterAuthority:authority=handle
    else:raise ValueError('Explicit local writer authority required')
    held=getattr(_EXECUTION_FENCES,'connections',{}).get((str(authority.path),authority.authority_id))
    if held is None:
        handle.revoke(grant.enrollment_id,'INGRESS_FAILURE');return
    row=held.execute('SELECT scope,digest FROM enrollments WHERE id=?',(grant.enrollment_id,)).fetchone()
    if row!=(encode(scope),digest(scope)):raise ValueError('Held role revocation scope mismatch')
    at=authority.tick(held,True)
    held.execute('INSERT OR IGNORE INTO revocations VALUES(?,?,?)',(grant.enrollment_id,'INGRESS_FAILURE',at))
    # The existing execution-fence owner commits this authority transaction even
    # when the plant transaction rolls back. Never commit it here or open a
    # second writer, queue a SQLITE_BUSY result, or claim cross-database atomicity.
