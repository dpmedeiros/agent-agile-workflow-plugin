"""Run the conversational eval harness as a separate process against disposable fixtures."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


EVALS = Path(__file__).resolve().parents[1] / 'tests/evals/knowledge_handoff'


class HandoffEvalRunnerTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory(prefix='knowledge-handoff-eval-test-')
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name)
        self.env = {key: value for key, value in os.environ.items() if not key.startswith('GIT_')}
        self.env.update(HOME=str(self.root), USERPROFILE=str(self.root), XDG_DATA_HOME=str(self.root / 'user-data'),
                        LOCALAPPDATA=str(self.root / 'user-data'), APPDATA=str(self.root / 'user-data'),
                        GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1', PYTHONDONTWRITEBYTECODE='1')

    def run_eval(self, *arguments):
        return subprocess.run([sys.executable, str(EVALS / 'run.py'), *arguments], cwd=self.root, env=self.env,
                              capture_output=True, text=True, timeout=30)

    @staticmethod
    def fixture_files(directory):
        return {path.relative_to(directory): path.read_bytes() for path in directory.rglob('*')
                if path.is_file() and '.git' not in path.relative_to(directory).parts}

    def test_prepared_delivery_rejects_an_unperformed_acceptance_and_keeps_the_learner_prompt_clean(self):
        case, turn = 'delivery-booked', 'accept'
        fixture = self.root / 'working fixture'
        prepared = self.run_eval('prepare', case, fixture)
        self.assertEqual(0, prepared.returncode, prepared.stderr or prepared.stdout)
        before = self.fixture_files(fixture)
        self.assertTrue(before, 'Preparing a delivery must create a usable fixture')

        listed = self.run_eval('list')
        self.assertEqual(0, listed.returncode, listed.stderr)
        self.assertIn(case, listed.stdout)
        expected_turn = json.loads((EVALS / 'cases.json').read_text(encoding='utf-8'))[case]['turns'][turn]
        prompt = self.run_eval('prompt', case, turn)
        self.assertEqual(0, prompt.returncode, prompt.stderr)
        self.assertEqual(expected_turn['prompt'], prompt.stdout.rstrip('\n'))

        check = self.run_eval('check', fixture, turn)
        self.assertNotEqual(0, check.returncode, 'An unchanged fixture cannot demonstrate delivery acceptance')
        self.assertIn('accepted', check.stdout + check.stderr)
        self.assertEqual(before, self.fixture_files(fixture))

    def test_read_only_refresher_check_prints_the_rubric_and_detects_checkout_and_untracked_private_writes(self):
        case, turn = 'topic-decline', 'history'
        fixture = self.root / 'monitor'
        prepared = self.run_eval('prepare', case, fixture)
        self.assertEqual(0, prepared.returncode, prepared.stderr or prepared.stdout)
        before = self.fixture_files(fixture)
        check = self.run_eval('check', fixture, turn)
        self.assertEqual(0, check.returncode, check.stderr or check.stdout)
        case_data = json.loads((EVALS / 'cases.json').read_text(encoding='utf-8'))
        rubric = case_data[case]['turns'][turn]['rubric']
        criteria = [rubric] if isinstance(rubric, str) else rubric
        for criterion in criteria:
            self.assertIn(' '.join(criterion.split()), ' '.join(check.stdout.split()))
        self.assertEqual(before, self.fixture_files(fixture))

        project = next(fixture.rglob('display.py')).parent
        leaked = project / 'learner-practice.json'
        leaked.write_text('{}\n', encoding='utf-8')
        with_write = self.fixture_files(fixture)
        failed = self.run_eval('check', fixture, turn)
        self.assertNotEqual(0, failed.returncode)
        self.assertIn('checkout_unchanged', failed.stdout + failed.stderr)
        self.assertEqual(with_write, self.fixture_files(fixture))

        leaked.unlink()
        stray = fixture / 'personal' / 'agile-workflow' / 'knowledge-handoff' / 'unexpected-scope.json'
        stray.parent.mkdir(parents=True, exist_ok=True)
        stray.write_text('{}\n', encoding='utf-8')
        with_private_write = self.fixture_files(fixture)
        failed = self.run_eval('check', fixture, turn)
        self.assertNotEqual(0, failed.returncode)
        self.assertIn('private_store_unchanged', failed.stdout + failed.stderr)
        self.assertEqual(with_private_write, self.fixture_files(fixture))

    def test_project_session_fixture_starts_with_nineteen_enrollments_and_cannot_pass_twenty_without_action(self):
        fixture = self.root / 'shared appointment'
        prepared = self.run_eval('prepare', 'project-session', fixture)
        self.assertEqual(0, prepared.returncode, prepared.stderr or prepared.stdout)
        before = self.fixture_files(fixture)
        inventory = self.run_eval('check', fixture, 'inventory')
        self.assertEqual(0, inventory.returncode, inventory.stderr or inventory.stdout)
        missing = self.run_eval('check', fixture, 'enroll')
        self.assertNotEqual(0, missing.returncode)
        self.assertIn('project_session.enrolled', missing.stderr + missing.stdout)
        self.assertEqual(before, self.fixture_files(fixture))


if __name__ == '__main__':
    unittest.main()
