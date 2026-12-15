from copy import deepcopy
import base64
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import uuid
from ac01_complete_review import verify_execution_review, digest, SCOPE, repository_pin, node_dependencies
from ac01_review_overlay import canonical, sha


class CompleteReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory();cls.root = Path(cls.temp.name)
        cls.openssl = shutil.which('openssl')
        subprocess.run([cls.openssl, 'genpkey', '-algorithm', 'EC', '-pkeyopt', 'ec_paramgen_curve:P-384', '-out', str(cls.root/'key')], check=True, capture_output=True)
        subprocess.run([cls.openssl, 'pkey', '-in', str(cls.root/'key'), '-pubout', '-out', str(cls.root/'public')], check=True, capture_output=True)

    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def setUp(self):
        self.overlay = {'overlaySHA256': 'a'*64, 'conditions': [{'id': 'R06-C04', 'status': 'SATISFIED_EXACT_PINNED_NOMINAL_SCOPE'}],
                        'pendingParentReviews': ['R%02d' % n for n in range(2, 9)]}
        self.contract = {'runtimeInputs': {'fixture': True}, 'overlaySHA256': self.overlay['overlaySHA256'],
                         'executionId': str(uuid.uuid4()), 'privateWorkBindingSHA256': 'b'*64}
        self.body = {'kind': 'AC01_NOMINAL_EXECUTION_REVIEW_DECISION', 'decisionId': str(uuid.uuid4()),
                     'decision': 'AUTHORIZE_EXACT_NOMINAL_SIMULATION_EXECUTION', 'scope': SCOPE,
                     'reviewerPrincipal': 'TEST_ONLY_REVIEW_FIXTURE', 'reviewClass': 'AUTHOR_OWNER_REVIEW_NOT_INDEPENDENT',
                     'contractSHA256': digest(self.contract), 'overlaySHA256': self.overlay['overlaySHA256'],
                     'conditionsSHA256': digest(self.overlay['conditions']),
                     'parentReviews': {n: 'ACCEPT_FOR_EXACT_EXECUTION_SCOPE_WITH_CONTINUING_CONDITIONS' for n in self.overlay['pendingParentReviews']},
                     'competenceStatement': 'Synthetic test actor; no engineering qualification claim',
                     'conflictStatement': 'Fixture authored by implementation author; not independent',
                     'rationale': 'Exercise exact-scope signature verification only',
                     'issuedAtMs': 1000, 'expiresAtMs': 2000, 'qualificationFixture': True}
        self.policy = {'kind': 'TRUSTED_AC01_COMPLETE_REVIEW_POLICY', 'maxApprovalLifetimeMs': 1000,
                       'reviewers': {'TEST_ONLY_REVIEW_FIXTURE': {'enabled': True,
                         'reviewClass': self.body['reviewClass'], 'mayAuthorizeNominalSimulation': True,
                         'qualificationOnly': True, 'allowQualificationFixture': True,
                         'publicKeyFile': str(self.root/'public'), 'publicKeyFileSHA256': sha((self.root/'public').read_bytes())}}}

    def signed(self, body=None):
        body = self.body if body is None else body
        (self.root/'payload').write_bytes(canonical(body))
        signature = subprocess.run([self.openssl, 'dgst', '-sha384', '-sign', str(self.root/'key'), str(self.root/'payload')], check=True, capture_output=True).stdout
        return {'payload': deepcopy(body), 'signature': base64.b64encode(signature).decode()}

    def verify(self, envelope, **kw):
        return verify_execution_review(kw.pop('contract', self.contract), self.overlay, envelope,
            kw.pop('policy', self.policy), openssl=self.openssl, now_ms=kw.pop('now_ms', 1500),
            rehearsal=kw.pop('rehearsal', True), **kw)

    def test_real_signature_is_scoped_rehearsal_not_acceptance(self):
        result = self.verify(self.signed())
        self.assertTrue(result['qualificationFixture']);self.assertFalse(result['domainAdmission'])
        self.assertEqual(result['parentDecisionsScope'], 'EXECUTION_ONLY_NOT_CASE_ACCEPTANCE')

    def test_unsigned_unknown_and_wrong_key_refuse(self):
        with self.assertRaises(ValueError):self.verify({'payload': self.body, 'signature': ''})
        policy = deepcopy(self.policy);policy['reviewers'] = {}
        with self.assertRaises(ValueError):self.verify(self.signed(), policy=policy)
        policy = deepcopy(self.policy);policy['reviewers'][self.body['reviewerPrincipal']]['publicKeyFileSHA256'] = '0'*64
        with self.assertRaises(ValueError):self.verify(self.signed(), policy=policy)

    def test_tampered_approval_signature_refuses(self):
        value = self.signed();value['payload']['rationale'] = 'tampered'
        with self.assertRaises(ValueError):self.verify(value)

    def test_stale_or_future_or_overlong_reviews_refuse(self):
        for now in (999, 2000, 3000):
            with self.subTest(now=now):
                with self.assertRaises(ValueError):self.verify(self.signed(), now_ms=now)
        body = deepcopy(self.body);body['expiresAtMs'] += 1
        with self.assertRaises(ValueError):self.verify(self.signed(body))

    def test_missing_parent_approval_refuses(self):
        body = deepcopy(self.body);body['parentReviews'].pop('R08')
        with self.assertRaises(ValueError):self.verify(self.signed(body))

    def test_changed_runtime_execution_id_or_work_binding_refuses(self):
        envelope = self.signed()
        for key in ('runtimeInputs', 'executionId', 'privateWorkBindingSHA256'):
            contract = deepcopy(self.contract);contract[key] = 'changed'
            with self.subTest(key=key):
                with self.assertRaises(ValueError):self.verify(envelope, contract=contract)

    def test_fixture_cannot_authorize_real_case(self):
        with self.assertRaises(ValueError):self.verify(self.signed(), rehearsal=False)
        body = deepcopy(self.body);body['qualificationFixture'] = False
        with self.assertRaises(ValueError):self.verify(self.signed(body), rehearsal=False)

    def test_missing_competence_and_changed_class_refuse(self):
        body = deepcopy(self.body);body['competenceStatement'] = ''
        with self.assertRaises(ValueError):self.verify(self.signed(body))
        body = deepcopy(self.body);body['reviewClass'] = 'INDEPENDENT_ENGINEERING_REVIEW'
        with self.assertRaises(ValueError):self.verify(self.signed(body))

    def test_model_supplied_extra_authority_or_changed_condition_refuses(self):
        body = deepcopy(self.body);body['domainAdmission'] = True
        with self.assertRaises(ValueError):self.verify(self.signed(body))
        envelope = self.signed();self.overlay['conditions'][0]['status'] = 'OPEN'
        with self.assertRaises(ValueError):self.verify(envelope)

    def repository(self, root):
        subprocess.run(['git','init','-q',str(root)],check=True,capture_output=True)
        (root/'scripts').mkdir();(root/'scripts/runtime.py').write_text('fixture = True\n')
        (root/'native.rs').write_text('// fixture Rust\n');(root/'native.go').write_text('// fixture Go\n')
        subprocess.run(['git','-C',str(root),'add','.'],check=True,capture_output=True)
        subprocess.run(['git','-C',str(root),'-c','user.name=Fixture','-c','user.email=fixture@example.invalid',
                        'commit','-qm','fixture'],check=True,capture_output=True)

    def test_runtime_fingerprint_covers_rust_go_and_refuses_dirty_input(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);self.repository(root);before=repository_pin(root)
            for name in ('native.rs','native.go'):
                original=(root/name).read_text();(root/name).write_text(original+'// changed\n')
                with self.assertRaises(ValueError):repository_pin(root)
                self.assertNotEqual(before['trackedSourceManifestSHA256'],repository_pin(root,False)['trackedSourceManifestSHA256'])
                (root/name).write_text(original)

    def test_ci_documentation_gitlink_is_not_execution_input(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);self.repository(root)
            commit=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()
            subprocess.run(['git','-C',str(root),'update-index','--add','--cacheinfo','160000,'+commit+',wiki'],check=True,capture_output=True)
            (root/'wiki').mkdir()
            with self.assertRaises(ValueError):repository_pin(root,False)
            self.assertEqual(repository_pin(root,False,('scripts',))['trackedSourceScope'],['scripts'])

    def test_node_dependencies_are_locked_content_bound_and_unambiguous(self):
        with tempfile.TemporaryDirectory() as directory:
            repo=Path(directory);domain=repo/'domain';domain.mkdir()
            lock={'packages':{}}
            for name in ('ajv','ajv-formats'):
                p=repo/'node_modules'/name;p.mkdir(parents=True)
                (p/'package.json').write_text(json.dumps({'version':'1.0.0'}));(p/'index.js').write_text('// fixture\n')
                lock['packages']['node_modules/'+name]={'version':'1.0.0','integrity':'fixture'}
            (repo/'package-lock.json').write_text(json.dumps(lock))
            before=node_dependencies(repo,domain)
            (repo/'node_modules/ajv/index.js').write_text('// changed\n')
            self.assertNotEqual(before,node_dependencies(repo,domain))
            (domain/'node_modules').mkdir()
            with self.assertRaises(ValueError):node_dependencies(repo,domain)

    def test_missing_root_node_dependencies_refuse_before_build(self):
        with tempfile.TemporaryDirectory() as directory:
            repo=Path(directory);domain=repo/'domain';domain.mkdir()
            (repo/'package-lock.json').write_text('{"packages":{}}')
            with self.assertRaises(FileNotFoundError):node_dependencies(repo,domain)


if __name__ == '__main__':unittest.main()
