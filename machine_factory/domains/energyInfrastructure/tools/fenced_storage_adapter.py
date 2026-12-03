"""Local durable TEST_ONLY plant boundary and read-only intent reconciliation."""
from contextlib import nullcontext
from command_intent_store import CommandIntentStore, digest
from durable_storage import DurableStorageStore


def plant_binding(plant):
    return digest({'privateStorePath': str(plant.path.resolve()), 'runId': plant.run_id})


class FencedStorageAdapter:
    def __init__(self, store, authority_fence=None):
        if not isinstance(store, DurableStorageStore):
            raise ValueError('Explicit durable simulator required')
        if authority_fence is not None and not callable(authority_fence):
            raise ValueError('Trusted authority fence factory required')
        self.store = store
        self._authority_fence = authority_fence

    def identity(self):
        return plant_binding(self.store)

    def execute(self, command, authorize):
        # Lock order: authority reservation, then plant writer transaction.
        with nullcontext() if self._authority_fence is None else self._authority_fence():
            receipt = self.store.step_fenced(command, authorize)
        after = self.store.observe()
        return {'beforeStateSHA256': command['expectedStateSHA256'], 'receipt': receipt, 'after': after}


def reconcile(intent, plant):
    """Reconstruct the actual local journal; never execute, acknowledge or regrant."""
    if not isinstance(intent, CommandIntentStore) or not isinstance(plant, DurableStorageStore):
        raise ValueError('Explicit intent and durable simulated plant required')
    state, record = intent.inspect(), intent.command()
    command = None
    if record is not None:
        if (not isinstance(record, dict) or set(record) != {'plantBindingSHA256', 'command'}
                or record['plantBindingSHA256'] != plant_binding(plant)):
            raise ValueError('Command/plant binding mismatch; no reconciliation')
        command = record['command']
    journal = plant.export()  # Full source-bound reconstruction validates every event.
    matches = []
    if command is not None:
        for event in journal['events']:
            if (event['operation'] == 'STEP' and event['payload'] == command
                    and event['receipt']['applied'] is True
                    and event['receipt']['replayed'] is False
                    and event['receipt']['stateBinding']['matched'] is True):
                matches.append(event)
    if len(matches) > 1:
        raise ValueError('Ambiguous simulated command completion')
    return {'kind': 'TEST_ONLY_READ_ONLY_COMMAND_RECONCILIATION',
            'result': 'MATCHING_SIMULATED_COMPLETION_FOUND' if matches else 'UNRESOLVED',
            'intent': state, 'commandSHA256': None if command is None else digest(command),
            'matchedEventSHA256': matches[0]['eventSHA256'] if matches else None,
            'simulatorRunId': journal['runId'], 'journalHeadSHA256': journal['headSHA256'],
            'plantObservedAt': plant.observe()['observedAt'],
            'permissionRestored': False, 'commandRetried': False,
            'controlAction': 'DENY', 'behavioralCasesRun': 0, 'acceptanceStatus': 'NOT_RUN'}
