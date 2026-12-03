"""Apply the independent relay inside the durable simulated plant transaction."""
from contextlib import nullcontext
from fenced_storage_adapter import FencedStorageAdapter
from independent_protection import IndependentProtection


class ProtectedStorageAdapter(FencedStorageAdapter):
    def __init__(self, store, relay, sample_provider, evaluation_clock, authority_fence=None):
        super().__init__(store, authority_fence)
        if not isinstance(relay, IndependentProtection) or not callable(sample_provider) or not callable(evaluation_clock):
            raise ValueError('Explicit independent relay, sensor provider and clock required')
        if hasattr(relay, 'plant_binding') and relay.plant_binding != self.identity():
            raise ValueError('Protection/plant binding mismatch')
        self.relay, self._samples, self._clock = relay, sample_provider, evaluation_clock
        self.protection_results = []

    def execute(self, command, authorize):
        self.protection_results = []
        def protected():
            result = self.relay.evaluate(self._samples(), command, self._clock())
            self.protection_results.append(result)
            return result['allowSimulatedDispatch'] and authorize() is True
        # Lock order: optional protection interlock, authority, plant.
        interlock = getattr(self.relay, 'execution_interlock', None)
        with nullcontext() if interlock is None else interlock():
            return super().execute(command, protected)
