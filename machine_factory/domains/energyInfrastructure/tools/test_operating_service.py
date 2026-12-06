"""Cross-scope completion refuses with actual durable stores; native lifecycle is separate."""
from pathlib import Path
import tempfile,unittest
from operating_service import OperatingServiceSession,create,inspect
from durable_storage import DurableStorageStore
from ac01_electrical import initialization
from command_intent_store import CommandIntentStore
from fenced_storage_adapter import plant_binding


class ServiceBoundaryTests(unittest.TestCase):
    def test_caller_object_is_not_an_actual_native_pe(self):
        with self.assertRaises(ValueError):OperatingServiceSession(None,object(),None,'a'*64)

    def test_foreign_intent_owner_or_plant_cannot_complete_an_action(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);plant=DurableStorageStore.create(root/'plant','service.boundary',initialization())
            ledger=CommandIntentStore.create(root/'intent','b'*64)
            # This deliberately incomplete session exercises only the rejection
            # boundary. It neither fakes a native verdict nor enters a success path.
            session=object.__new__(OperatingServiceSession);session.scope='a'*64;session.binding=plant_binding(plant)
            with self.assertRaisesRegex(ValueError,'scope'):session.complete(None,plant,ledger)
            session.scope='b'*64;session.binding='c'*64
            with self.assertRaisesRegex(ValueError,'scope'):session.complete(None,plant,ledger)
            self.assertIsNone(ledger.inspect())

    def test_service_creation_is_explicit_and_never_reseeds(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'service';create(path,'a'*64);self.assertEqual(inspect(path),[])
            with self.assertRaises(FileExistsError):create(path,'a'*64)


if __name__=='__main__':unittest.main()
