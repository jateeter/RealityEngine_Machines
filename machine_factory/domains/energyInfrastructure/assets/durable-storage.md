# Durable local simulation journal

`tools/durable_storage.py` adds a crash-recoverable persistence boundary around the
existing source-bound Node storage simulator. It uses Python's SQLite driver,
FULL synchronous commits, full-fsync settings, DELETE rollback journaling and
`BEGIN IMMEDIATE`. Runtime state must live outside the package in an owner-private
0700 directory with a 0600 regular database file. Creation is explicit and
exclusive. Opening a missing, partial, corrupt, source-drifted or wrong-run store
fails; there is no automatic replacement, source migration or reseeding.

Every operation reconstructs and checks the stored journal with the actual Node
implementation. State-bound steps require `id`, `storagePowerKw` and
`expectedStateSHA256`; the legacy unbound component path is not exposed here.
The current state token is available through `state_token()`. A stale binding
holds the proposal. Concurrent writers fail immediately without a retry; the
caller must explicitly reconcile before deciding what to do next.

State and receipts commit together before a result is returned. If a process
exits after commit but before returning a response, retrying the identical
proposal returns its persisted replay receipt without another journal append or
energy change. Conflicting reuse of an ID is rejected. An uncommitted SQLite
transaction rolls back after process death. Fault latches, evaluation age,
readback counters, package pins and proposal history survive reopening.

```python
# Run with tools/ on PYTHONPATH, using a new private directory outside source.
from durable_storage import DurableStorageStore
s = DurableStorageStore.create('/absolute/path/to/new-private-store', 'example.run')
request = {'id': 'proposal.1', 'storagePowerKw': '2',
           'expectedStateSHA256': s.state_token()['expectedStateSHA256']}
receipt = s.step(request)
# Reopening and retrying this exact request must not repeat the logical step.
s = DurableStorageStore('/absolute/path/to/new-private-store', 'example.run')
assert s.step(request)['replayed']
```

Tests exercise an actual on-disk SQLite database, fresh Node subprocesses,
abrupt process exit before commit and after response loss, a concurrent writer,
forged readback, wrong run, missing history, file permissions, unbound requests,
and fault/age persistence. They verify process-crash behavior, not a physical
power-failure campaign or a storage device's firmware guarantees.

This remains local **simulation** persistence. The filesystem owner is trusted;
hashes and SQLite do not authenticate the source, defeat full-prefix rollback,
protect against a malicious owner, or establish durable delivery to a remote
asset. SQLite journaling protects its local transaction, not the atomicity of a
future external command. No physical or authenticated peer readback is claimed.
There is no RE/PE Source write or agent tool registration. `controlAction` remains
DENY and `behavioralCasesRun` remains zero. EI11 stays open pending the integrated
authorized command, authenticated simulated-peer readback and recovery evidence;
AC19/AC20 are not marked run by these component tests.
