import unittest
from unittest.mock import patch
import probe_local_model as p


class ProbeBoundaryTests(unittest.TestCase):
    def test_refuses_remote_plaintext_credentials_and_paths(self):
        for value in ['http://refused.invalid:9',  # insecure-transport: negative-test
                      'https://example.org:443', 'https://localhost:9',
                      'https://u:p@127.0.0.1:9', 'https://127.0.0.1:9/api',
                      'https://127.0.0.1:9?x=1', 'https://127.0.0.1:9#x']:
            with self.subTest(value=value), self.assertRaises(ValueError):
                p.endpoint(value)
        self.assertEqual(p.endpoint('https://127.0.0.1:11443'), ('127.0.0.1', 11443))

    def test_duplicate_and_oversize_envelopes(self):
        for raw in [b'{"done":true,"done":false}', b' ' * (p.MAX_ENVELOPE + 1), b'\xff']:
            with self.assertRaises((ValueError, UnicodeError)):
                p.decode_envelope(raw)

    def test_no_incomplete_wrong_model_reasoning_or_tool_response(self):
        good = {'model': 'installed:1', 'done': True, 'response': '{}'}
        for changes in [{'done': False}, {'model': 'other'}, {'thinking': 'hidden'},
                        {'tool_calls': [{}]}, {'error': 'bad'}, {'response': {}},
                        {'response': 'x' * 4097}]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                p.completion_text(good | changes, 'installed:1')
        self.assertEqual(p.completion_text(good, 'installed:1'), '{}')

    def test_missing_model_never_generates_or_pulls(self):
        with patch.object(p, 'node', return_value={}), patch.object(p, 'request', return_value=({'models': []}, {})) as req:
            with self.assertRaises(ValueError):
                p.run('https://127.0.0.1:9', 'missing', None)
            self.assertEqual(req.call_count, 1)
            self.assertEqual(req.call_args.args[3], '/api/tags')

    def test_real_text_reaches_reviewer_unchanged(self):
        text = '{"instructions":"unsafe"}'
        fixture = {'modelResponseText': 'synthetic'}
        with patch.object(p, 'node', side_effect=[fixture, {'reviewDisposition': 'ABSTAIN_INVALID_MODEL_DATA'}]) as node, patch.object(p, 'request', side_effect=[({'models': [{'name': 'm', 'digest': 'a' * 64}]}, {}), ({'model': 'm', 'done': True, 'response': text}, {})]):
            result = p.run('https://127.0.0.1:9', 'm', None)
            self.assertEqual(node.call_args.args[1]['modelResponseText'], text)
            self.assertTrue(result['modelCalled'])
            self.assertFalse(result['actionExecuted'])
            self.assertEqual(result['review']['reviewDisposition'], 'ABSTAIN_INVALID_MODEL_DATA')


if __name__ == '__main__':
    unittest.main()
