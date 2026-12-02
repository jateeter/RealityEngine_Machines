"""Apply the independent relay inside the durable simulated plant transaction."""
from fenced_storage_adapter import FencedStorageAdapter
from independent_protection import IndependentProtection


class ProtectedStorageAdapter(FencedStorageAdapter):
    def __init__(self, store, relay, sample_provider, evaluation_clock, authority_fence=None):
        super().__init__(store, authority_fence)
        if not isinstance(relay, IndependentProtection) or not callable(sample_provider) or not callable(evaluation_clock):
            raise ValueError('Explicit independent relay, sensor provider and clock required')
        self.relay, self._samples, self._clock = relay, sample_provider, evaluation_clock
        self.protection_results = []

    def execute(self, command, authorize):
        self.protection_results = []
        def protected():
            result = self.relay.evaluate(self._samples(), command, self._clock())
            self.protection_results.append(result)
            return result['allowSimulatedDispatch'] and authorize() is True
        return super().execute(command, protected)
