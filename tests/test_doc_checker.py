"""Exercise documentation checking and native Git integration in temporary repositories."""

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


CHECKER = Path(__file__).resolve().parents[1] / 'skills/agile-workflow/scripts/doc_checker.py'


class DocumentationCheckerTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory(prefix='doc-checker-test-')
        self.addCleanup(workspace.cleanup)
        self.workspace = Path(workspace.name)
        self.root = self.workspace / 'repo'
        self.root.mkdir()
        self.env = {key: value for key, value in os.environ.items() if not key.startswith('GIT_')}
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1', GIT_ALLOW_PROTOCOL='file')
        self.git('init', '--quiet', '--initial-branch=main', '--template=')
        self.git('config', 'user.name', 'Test Contributor')
        self.git('config', 'user.email', 'test@example.invalid')
        self.write('docs/guide.md', '# Guide\n')
        self.git('add', 'docs/guide.md')
        self.git('commit', '--quiet', '-m', 'Add guide')
        self.base = self.git('rev-parse', 'HEAD').stdout.strip()

    def write(self, relative, contents):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents, encoding='utf-8')
        return path

    def run_command(self, argv, *, check=False):
        return subprocess.run(argv, cwd=self.root, env=self.env, capture_output=True, text=True,
                              check=check, timeout=15)

    def git(self, *argv, check=True):
        return self.run_command(['git', *argv], check=check)

    def run_checker(self, *argv):
        return self.run_command([sys.executable, str(CHECKER), *argv])

    def test_given_a_staged_broken_link_when_worktree_is_fixed_then_the_checker_reports_the_candidate_failure(self):
        # Given a broken staged link and an unstaged correction.
        self.write('docs/guide.md', '# Guide\n\n[Setup](missing.md)\n')
        self.git('add', 'docs/guide.md')
        self.write('docs/guide.md', '# Guide\n\n[Setup](#guide)\n')
        staged = self.git('show', ':docs/guide.md').stdout
        unstaged = (self.root / 'docs/guide.md').read_text(encoding='utf-8')

        # When the checker reviews the staged candidate.
        result = self.run_checker('check')

        # Then the worktree correction cannot hide the break or change either input.
        self.assertEqual(1, result.returncode, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual('fail', report['status'])
        self.assertEqual(['docs/guide.md'], report['changed_paths'])
        self.assertIn('missing.md', json.dumps(report['diagnostics']))
        self.assertEqual(staged, self.git('show', ':docs/guide.md').stdout)
        self.assertEqual(unstaged, (self.root / 'docs/guide.md').read_text(encoding='utf-8'))

    def test_given_a_broken_committed_anchor_when_checked_then_the_worktree_fix_does_not_hide_it(self):
        # Given an outgoing commit with a broken anchor and a fix outside the commit.
        self.write('docs/guide.md', '# Guide\n\n[Setup](setup.md#first-step)\n')
        self.write('docs/setup.md', '# Prerequisites\n')
        self.git('add', 'docs')
        self.git('commit', '--quiet', '-m', 'Document setup')
        self.write('docs/setup.md', '# First step\n')

        # When the exact outgoing revision is checked.
        result = self.run_checker('check', '--base', self.base, '--head', 'HEAD')

        # Then the anchor failure belongs to the committed guide and setup document.
        self.assertEqual(1, result.returncode, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual('fail', report['status'])
        self.assertCountEqual(['docs/guide.md', 'docs/setup.md'], report['changed_paths'])
        self.assertIn('first-step', json.dumps(report['diagnostics']))

    def test_staged_deletion_checks_incoming_links_even_if_the_target_exists_in_the_worktree(self):
        self.write('docs/guide.md', '# Guide\n\n[Setup](setup.md)\n')
        self.write('docs/setup.md', '# Setup\n')
        self.git('add', 'docs')
        self.git('commit', '--quiet', '-m', 'Link to setup')

        self.git('rm', 'docs/setup.md')
        self.write('docs/setup.md', '# Setup\n')

        result = self.run_checker('check')

        self.assertEqual(1, result.returncode, result.stderr or result.stdout)
        report = json.loads(result.stdout)
        self.assertEqual('fail', report['status'])
        self.assertEqual(['docs/setup.md'], report['changed_paths'])
        self.assertEqual(
            ["docs/guide.md:3: missing local link target 'setup.md'"],
            report['diagnostics'],
        )

    def test_moved_document_breaks_unchanged_file_and_directory_links_until_repaired(self):
        self.write('docs/guide.md', '# Guide\n\n[Setup](legacy/setup.md#first-step)\n'
                   '[Legacy guides](legacy/)\n[Reference index](reference/)\n')
        self.write('docs/legacy/setup.md', '# First step\n')
        self.write('docs/reference/index.md', '# Reference\n')
        self.git('add', 'docs')
        self.git('commit', '--quiet', '-m', 'Link to setup')
        base = self.git('rev-parse', 'HEAD').stdout.strip()

        self.git('mv', 'docs/legacy/setup.md', 'docs/reference/setup.md')
        self.git('commit', '--quiet', '-m', 'Move setup to reference')
        self.write('docs/guide.md', '# Guide\n\n[Setup](reference/setup.md#first-step)\n'
                   '[Reference index](reference/)\n')
        broken = self.run_checker('check', '--base', base, '--head', 'HEAD')

        self.git('add', 'docs/guide.md')
        self.git('commit', '--quiet', '-m', 'Repair incoming setup links')
        repaired = self.run_checker('check', '--base', base, '--head', 'HEAD')

        self.assertEqual(1, broken.returncode, broken.stderr or broken.stdout)
        report = json.loads(broken.stdout)
        self.assertEqual('fail', report['status'])
        self.assertCountEqual(['docs/legacy/setup.md', 'docs/reference/setup.md'], report['changed_paths'])
        self.assertEqual(
            ["docs/guide.md:3: missing local link target 'legacy/setup.md#first-step'",
             "docs/guide.md:4: missing local link target 'legacy/'"],
            report['diagnostics'],
        )
        self.assertEqual(0, repaired.returncode, repaired.stderr or repaired.stdout)
        self.assertEqual('pass', json.loads(repaired.stdout)['status'])

    def test_deleting_last_non_markdown_asset_breaks_an_unchanged_directory_link(self):
        self.write('docs/guide.md', '# Guide\n\n[Assets](assets/)\n')
        self.write('docs/assets/example.json', '{}\n')
        self.git('add', 'docs')
        self.git('commit', '--quiet', '-m', 'Link to documentation assets')
        base = self.git('rev-parse', 'HEAD').stdout.strip()
        valid = self.run_checker('check', '--head', base)
        self.assertEqual(0, valid.returncode, valid.stderr or valid.stdout)
        self.assertEqual('pass', json.loads(valid.stdout)['status'])

        self.git('rm', 'docs/assets/example.json')
        self.git('commit', '--quiet', '-m', 'Remove the last documentation asset')
        broken = self.run_checker('check', '--base', base, '--head', 'HEAD')

        self.assertEqual(1, broken.returncode, broken.stderr or broken.stdout)
        report = json.loads(broken.stdout)
        self.assertEqual('fail', report['status'])
        self.assertEqual(['docs/assets/example.json'], report['changed_paths'])
        self.assertEqual(["docs/guide.md:3: missing local link target 'assets/'"], report['diagnostics'])

    def test_staged_anchor_change_reports_new_break_without_reporting_existing_link_debt(self):
        self.write('docs/guide.md', '# Guide\n\n[Setup](setup.md#first-step)\n'
                   '[Stable](setup.md#stable)\n[Old gap](setup.md#never-existed)\n'
                   '[Unrelated gap](missing.md)\n')
        self.write('docs/setup.md', '# First step\n\n# Stable\n')
        self.git('add', 'docs')
        self.git('commit', '--quiet', '-m', 'Link to setup headings')

        self.write('docs/setup.md', '# Getting started\n\n# Stable\n')
        self.git('add', 'docs/setup.md')
        self.write('docs/setup.md', '# First step\n\n# Stable\n')
        broken = self.run_checker('check')

        self.write('docs/setup.md', '# First step\n\n# Stable\n\n# Advanced\n')
        self.git('add', 'docs/setup.md')
        repaired = self.run_checker('check')

        self.assertEqual(1, broken.returncode, broken.stderr or broken.stdout)
        report = json.loads(broken.stdout)
        self.assertEqual('fail', report['status'])
        self.assertEqual(['docs/setup.md'], report['changed_paths'])
        self.assertEqual(
            ["docs/guide.md:3: missing Markdown anchor in 'setup.md#first-step'"],
            report['diagnostics'],
        )
        self.assertEqual(0, repaired.returncode, repaired.stderr or repaired.stdout)
        self.assertEqual('pass', json.loads(repaired.stdout)['status'])

    def test_given_live_relative_links_and_fenced_examples_when_checked_then_the_document_passes(self):
        # Given a document with a live anchor and a fenced Markdown example.
        self.write('docs/setup steps.md', '# First step\n')
        self.write('docs/guide.md', '# Guide\n\n[Setup](setup%20steps.md#first-step)\n\n'
                   '```markdown\n[Example](missing.md)\n```\n')
        self.git('add', 'docs')

        # When the staged changes are checked.
        result = self.run_checker('check')

        # Then the live target resolves and the fenced link remains an example.
        self.assertEqual(0, result.returncode, result.stderr or result.stdout)
        self.assertEqual('pass', json.loads(result.stdout)['status'])

    def test_given_only_staged_source_changes_when_checked_then_the_documentation_check_skips(self):
        # Given a staged change to source code outside the documentation.
        self.write('src/main.py', 'print("Hello")\n')
        self.git('add', 'src/main.py')

        # When checking the staged candidate.
        result = self.run_checker('check')

        # Then no documentation is reviewed.
        self.assertEqual(0, result.returncode, result.stderr or result.stdout)
        report = json.loads(result.stdout)
        self.assertEqual('skipped', report['status'])
        self.assertEqual([], report['changed_paths'])

    def load_checker(self):
        environment = mock.patch.dict(os.environ, self.env, clear=True)
        environment.start()
        self.addCleanup(environment.stop)
        spec = importlib.util.spec_from_file_location('bundled_checker_under_test', CHECKER)
        checker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(checker)
        return checker

    def test_new_link_failures_compare_source_resolved_path_and_fragment_without_line_numbers(self):
        checker = self.load_checker()
        self.write('docs/guide.md', '[Old](setup.md#old)\n')
        self.write('docs/setup.md', '# Setup\n')
        self.write('docs/other.md', '# Other\n')
        self.git('add', 'docs')
        self.git('commit', '--quiet', '-m', 'Record an existing anchor failure')

        self.write('docs/guide.md', '# Guide\n[Renamed](./setup.md#%6Fld)\n'
                                   '[New](setup.md#new)\n[Other](other.md#old)\n')
        self.write('docs/copy.md', '[Old](setup.md#old)\n')
        self.git('add', 'docs')
        candidate = checker.capture_candidate(self.root)
        strict = checker.check(self.root)
        self.assertEqual(4, len(strict['diagnostics']))
        self.assertEqual(strict['diagnostics'], checker.check_links(
            self.root, candidate, new_only=False)['diagnostics'])

        result = checker.check_links(self.root, candidate)
        self.assertEqual('fail', result['status'])
        self.assertCountEqual([
            "docs/guide.md:3: missing Markdown anchor in 'setup.md#new'",
            "docs/guide.md:4: missing Markdown anchor in 'other.md#old'",
            "docs/copy.md:1: missing Markdown anchor in 'setup.md#old'",
        ], result['diagnostics'])

    def test_captured_heading_loss_breaks_edited_and_unchanged_sources_even_after_index_repair(self):
        checker = self.load_checker()
        links = '[Guide](guide.md#guide)\n[Old](guide.md#absent)\n'
        self.write('docs/start.md', links)
        self.write('docs/install.md', links)
        self.git('add', 'docs')
        self.git('commit', '--quiet', '-m', 'Link to the guide')
        self.write('docs/start.md', '# Start\n' + links)
        self.write('docs/guide.md', '# Instructions\n')
        self.git('add', 'docs')
        candidate = checker.capture_candidate(self.root)
        self.git('restore', '--staged', 'docs/guide.md')

        result = checker.check_links(self.root, candidate)
        self.assertCountEqual([
            "docs/install.md:1: missing Markdown anchor in 'guide.md#guide'",
            "docs/start.md:2: missing Markdown anchor in 'guide.md#guide'",
        ], result['diagnostics'])
        self.assertEqual('pass', checker.check_links(self.root, checker.capture_candidate(self.root))['status'])

    def test_deleted_targets_break_incoming_links_in_the_outgoing_tree(self):
        checker = self.load_checker()
        self.write('docs/start.md', '[Guide](guide.md)\n![Map](map.svg)\n')
        self.write('docs/map.svg', '<svg/>')
        self.git('add', 'docs')
        self.git('commit', '--quiet', '-m', 'Link a document and an asset')
        self.git('rm', 'docs/guide.md', 'docs/map.svg')
        self.git('commit', '--quiet', '-m', 'Remove both targets')
        candidate = checker.capture_candidate(self.root, base_sha='HEAD^', head_sha='HEAD')
        self.git('restore', '--source=HEAD^', '--staged', '--worktree', 'docs')

        result = checker.check_links(self.root, candidate)
        self.assertCountEqual([
            "docs/start.md:1: missing local link target 'guide.md'",
            "docs/start.md:2: missing local link target 'map.svg'",
        ], result['diagnostics'])

    def test_asset_deletion_outside_documentation_breaks_a_link_without_expanding_review_scope(self):
        checker = self.load_checker()
        self.write('docs/start.md', '![Map](../assets/map.svg)\n')
        self.write('assets/map.svg', '<svg/>')
        self.git('add', 'docs', 'assets')
        self.git('commit', '--quiet', '-m', 'Link a map outside documentation')
        self.git('rm', 'assets/map.svg')
        candidate = checker.capture_candidate(self.root)
        self.assertEqual([], candidate.paths)
        self.assertEqual('skipped', checker.check(self.root)['status'])
        self.assertEqual('skipped', checker.check_links(self.root, candidate, new_only=False)['status'])
        result = checker.check_links(self.root, candidate)
        self.assertEqual('fail', result['status'])
        self.assertEqual(["docs/start.md:1: missing local link target '../assets/map.svg'"], result['diagnostics'])

    def test_replacing_a_symlink_with_markdown_exposes_a_missing_incoming_anchor(self):
        checker = self.load_checker()
        self.write('docs/start.md', '[Guide](guide.md#guide)\n')
        self.git('mv', 'docs/guide.md', 'docs/original.md')
        guide = self.root / 'docs/guide.md'
        guide.symlink_to('original.md')
        self.git('add', 'docs')
        self.git('commit', '--quiet', '-m', 'Link a guide through a symlink')
        guide.unlink()
        self.write('docs/guide.md', '# New instructions\n')
        self.git('add', 'docs')
        result = checker.check_links(self.root, checker.capture_candidate(self.root))
        self.assertEqual(["docs/start.md:1: missing Markdown anchor in 'guide.md#guide'"], result['diagnostics'])

    def test_changed_template_is_rendered_at_its_destination_before_link_validation(self):
        checker = self.load_checker()
        template = 'templates/page.md.in'
        self.write(template, '# {title}\n')
        self.git('add', template)
        self.git('commit', '--quiet', '-m', 'Add a page template')
        self.write(template, '# {title}\n[Guide](../guide.md#guide)\n')
        self.git('add', template)
        self.assertEqual('skipped', checker.check(self.root)['status'])

        # Render the staged template in this fixture, outside the ordinary template source scan.
        rendered = self.git('show', ':' + template).stdout.format(title='Start')
        self.write('docs/topic/start.md', rendered)
        self.git('add', 'docs/topic/start.md')
        self.assertEqual('pass', checker.check_links(self.root, checker.capture_candidate(self.root))['status'])
        self.git('rm', 'docs/guide.md')
        result = checker.check_links(self.root, checker.capture_candidate(self.root))
        self.assertEqual(["docs/topic/start.md:2: missing local link target '../guide.md#guide'"], result['diagnostics'])

    def test_rendered_template_links_follow_the_document_when_it_moves(self):
        checker = self.load_checker()
        template = self.write('docs/template.md', '[Guide](../guide.md#guide)\n')
        self.git('add', 'docs')
        self.git('commit', '--quiet', '-m', 'Store template for nested pages')
        self.write('docs/topic/start.md', template.read_text(encoding='utf-8'))
        self.git('add', 'docs')
        self.assertEqual('pass', checker.check_links(self.root, checker.capture_candidate(self.root))['status'])
        self.git('commit', '--quiet', '-m', 'Render a page')
        self.git('mv', 'docs/topic/start.md', 'docs/start.md')

        result = checker.check_links(self.root, checker.capture_candidate(self.root))
        self.assertEqual(["docs/start.md:1: missing local link target '../guide.md#guide'"], result['diagnostics'])
        self.write('docs/start.md', '[Guide](guide.md#guide)\n')
        self.git('add', 'docs')
        self.assertEqual('pass', checker.check_links(self.root, checker.capture_candidate(self.root))['status'])

    def test_without_a_comparison_base_all_broken_links_are_new(self):
        checker = self.load_checker()
        self.write('docs/guide.md', '[Lost](lost.md)\n')
        self.git('commit', '--quiet', '-am', 'Add broken link')
        result = checker.check_links(self.root, checker.capture_candidate(self.root, head_sha='HEAD'))
        self.assertEqual('fail', result['status'])
        self.assertIn('lost.md', result['diagnostics'][0])

    def test_candidate_evaluator_composes_link_checks_with_one_capture_and_snapshot(self):
        checker = self.load_checker()
        self.write('docs/guide.md', '[Lost](lost.md)\n')
        self.git('add', 'docs')
        self.write('docs/guide.md', '# Unstaged\n')

        def evaluate(snapshot, candidate, identity):
            self.assertEqual(self.base, candidate.base)
            self.assertEqual(checker.index_identity(candidate.entries), identity)
            self.assertEqual(['docs/guide.md'], candidate.paths)
            self.assertIn(b'+[Lost](lost.md)', candidate.delta)
            self.assertEqual('[Lost](lost.md)\n', (snapshot / 'docs/guide.md').read_text(encoding='utf-8'))
            return checker.check_links(self.root, candidate)

        with mock.patch.object(checker, 'capture_candidate', wraps=checker.capture_candidate) as capture, \
                mock.patch.object(checker, 'materialize', wraps=checker.materialize) as materialize:
            report = checker.check(self.root, evaluate_candidate=evaluate)
        capture.assert_called_once()
        materialize.assert_called_once()
        self.assertEqual('fail', report['status'])
        self.assertIn('lost.md', report['diagnostics'][0])

    def test_only_the_candidate_evaluator_can_check_changes_outside_documentation_paths(self):
        checker = self.load_checker()
        guide = self.root / 'docs/guide.md'
        guide.unlink()
        guide.symlink_to('other.md')
        self.git('add', 'docs/guide.md')
        self.git('commit', '--quiet', '-m', 'Keep a guide symlink in the base')
        base = self.git('rev-parse', 'HEAD').stdout.strip()
        self.write('version.py', '2\n')
        self.git('add', 'version.py')
        legacy = mock.Mock()
        self.assertEqual('skipped', checker.check(self.root)['status'])
        self.assertEqual('skipped', checker.check(self.root, evaluate=legacy)['status'])
        legacy.assert_not_called()

        def evaluate(snapshot, candidate, identity):
            self.assertEqual([], candidate.paths)
            self.assertEqual(self.git('diff', '--cached', '--binary', base).stdout.encode(), candidate.delta)
            self.assertFalse((snapshot / 'docs/guide.md').is_symlink())
            self.assertEqual('2\n', (snapshot / 'version.py').read_text(encoding='utf-8'))
            self.assertEqual('skipped', checker.check_links(self.root, candidate)['status'])
            return {'status': 'fail', 'diagnostics': ['unsupported version']}

        report = checker.check(self.root, evaluate_candidate=evaluate)
        self.assertEqual(['unsupported version'], report['diagnostics'])
        self.git('commit', '--quiet', '-m', 'Update version')
        report = checker.check(self.root, base_sha=base, head_sha='HEAD', evaluate_candidate=evaluate)
        self.assertEqual(['unsupported version'], report['diagnostics'])

    def test_legacy_evaluator_skips_binary_diff_for_unrelated_changes(self):
        checker = self.load_checker()
        (self.root / 'asset.bin').write_bytes(b'\x00binary')
        self.git('add', 'asset.bin')
        for head in (None, 'HEAD'):
            with self.subTest(head=head):
                if head:
                    self.git('commit', '--quiet', '-m', 'Add binary')
                legacy = mock.Mock()
                with mock.patch.object(checker, '_diff', wraps=checker._diff) as diff:
                    result = checker.check(self.root, base_sha=self.base, head_sha=head, evaluate=legacy)
                self.assertEqual('skipped', result['status'])
                legacy.assert_not_called()
                for call in diff.call_args_list:
                    self.assertNotIn('--binary', call.args)

    def test_requested_commit_delta_includes_changes_outside_documentation_paths(self):
        checker = self.load_checker()
        self.write('version.py', '2\n')
        self.git('add', 'version.py')
        self.git('commit', '--quiet', '-m', 'Update version')
        candidate = checker.capture_candidate(self.root, base_sha=self.base, head_sha='HEAD', include_delta=True)
        self.assertEqual([], candidate.paths)
        self.assertEqual(self.git('diff', '--binary', self.base, 'HEAD').stdout.encode(), candidate.delta)

    def test_explicit_base_callback_receives_the_original_capture(self):
        checker = self.load_checker()
        capture = checker.capture_candidate
        captured = []

        def record(*args, **kwargs):
            captured.append(capture(*args, **kwargs))
            return captured[-1]

        def evaluate(snapshot, candidate, identity):
            self.assertIs(captured[0], candidate)
            return {'status': 'pass', 'diagnostics': []}

        with mock.patch.object(checker, 'capture_candidate', side_effect=record):
            report = checker.check(self.root, base_sha=self.base, evaluate_candidate=evaluate)
        self.assertEqual('pass', report['status'])
        self.assertEqual(1, len(captured))

    def test_candidate_evaluator_cannot_return_stale_index_evidence(self):
        checker = self.load_checker()
        self.write('docs/guide.md', '# Staged\n')
        self.git('add', 'docs')

        def evaluate(snapshot, candidate, identity):
            self.write('docs/new.md', '# Later\n')
            self.git('add', 'docs/new.md')
            return {'status': 'pass', 'diagnostics': [], 'review': {'approved': True}}

        report = checker.check(self.root, evaluate_candidate=evaluate)
        self.assertEqual('fail', report['status'])
        self.assertIn('Git index changed during review', report['diagnostics'][0])
        self.assertIsNone(report['review'])

    def test_explicit_comparison_still_guards_staged_head_during_candidate_evaluation(self):
        checker = self.load_checker()

        def evaluate(snapshot, candidate, identity):
            self.git('commit', '--quiet', '--allow-empty', '-m', 'Advance HEAD only')
            return {'status': 'pass', 'diagnostics': [], 'review': {'approved': True}}

        report = checker.check(self.root, base_sha=self.base, evaluate_candidate=evaluate)
        self.assertEqual('fail', report['status'])
        self.assertIn('Git HEAD changed during review', report['diagnostics'][0])
        self.assertIsNone(report['review'])

    def test_conflicting_evaluators_fail_before_either_runs(self):
        checker = self.load_checker()
        self.write('docs/guide.md', '# New\n')
        self.git('add', 'docs')
        legacy, candidate = mock.Mock(), mock.Mock()
        report = checker.check(self.root, evaluate=legacy, evaluate_candidate=candidate)
        self.assertEqual('fail', report['status'])
        self.assertIn('evaluate', report['diagnostics'][0])
        legacy.assert_not_called()
        candidate.assert_not_called()

    def test_committed_capture_preserves_tree_identity_and_only_generates_requested_delta(self):
        self.write('docs/committed.md', '# Committed candidate\n')
        self.git('add', 'docs/committed.md')
        self.git('commit', '--quiet', '-m', 'Add committed documentation')
        head = self.git('rev-parse', 'HEAD').stdout.strip()
        committed_object = self.git('rev-parse', f'{head}:docs/committed.md').stdout.strip()
        checker_spec = importlib.util.spec_from_file_location('bundled_checker_under_test', CHECKER)
        checker = importlib.util.module_from_spec(checker_spec)
        checker_spec.loader.exec_module(checker)

        with mock.patch.dict(os.environ, self.env, clear=True):
            with mock.patch.object(checker, '_diff', wraps=checker._diff) as diff:
                metadata = checker.capture_candidate(self.root, base_sha=self.base, head_sha=head)
            self.assertFalse(any('--binary' in call.args for call in diff.call_args_list))

            self.write('docs/committed.md', '# Different staged content\n')
            self.write('docs/staged.md', '# Staged-only document\n')
            self.git('add', 'docs')
            with_delta = checker.capture_candidate(self.root, base_sha=self.base, head_sha=head, include_delta=True)

        self.assertEqual(['docs/committed.md'], metadata.paths)
        self.assertEqual(metadata.paths, with_delta.paths)
        self.assertEqual(metadata.entries, with_delta.entries)
        self.assertEqual(checker.index_identity(metadata.entries), checker.index_identity(with_delta.entries))
        self.assertCountEqual(['docs/committed.md', 'docs/guide.md'], [entry['path'] for entry in metadata.entries])
        self.assertTrue(all(entry['stage'] == 0 for entry in metadata.entries))
        self.assertIn({'path': 'docs/committed.md', 'mode': '100644', 'oid': committed_object, 'stage': 0},
                      metadata.entries)
        self.assertEqual(b'', metadata.delta)
        self.assertIn(b'+# Committed candidate', with_delta.delta)
        self.assertNotIn(b'Different staged content', with_delta.delta)

    def test_given_an_unconfigured_checkout_when_outgoing_docs_are_inspected_then_status_is_read_only(self):
        # Given committed documentation, a clean index and no hook.
        self.write('docs/guide.md', '# Updated guide\n')
        self.git('add', 'docs/guide.md')
        self.git('commit', '--quiet', '-m', 'Update guide')
        git_dir = self.root / '.git'
        files_before = {path.relative_to(git_dir): path.read_bytes() for path in git_dir.rglob('*') if path.is_file()}

        # When inspecting the outgoing candidate.
        result = self.run_checker('status', '--base', self.base, '--head', 'HEAD')

        # Then status discloses the candidate and creates neither a hook nor an offer record.
        self.assertEqual(0, result.returncode, result.stderr or result.stdout)
        status = json.loads(result.stdout)
        self.assertEqual('absent', status['hook'])
        self.assertIs(status['offered'], False)
        self.assertEqual(['docs/guide.md'], status['changed_paths'])
        self.assertEqual(['docs/guide.md'], status['checkable_paths'])
        self.assertIs(status['can_install'], True)
        files_after = {path.relative_to(git_dir): path.read_bytes() for path in git_dir.rglob('*') if path.is_file()}
        self.assertEqual(files_before, files_after)

    def test_given_an_empty_custom_hooks_directory_when_status_runs_then_installation_is_unavailable(self):
        # Given a clean worktree with a custom hooks path and no effective pre-push hook.
        (self.root / 'custom-hooks').mkdir()
        self.git('config', 'core.hooksPath', 'custom-hooks')
        self.write('docs/guide.md', '# Updated guide\n')
        self.git('add', 'docs/guide.md')
        self.git('commit', '--quiet', '-m', 'Update guide')

        # When inspecting checker setup for the outgoing candidate.
        result = self.run_checker('status', '--base', self.base, '--head', 'HEAD')

        # Then the hook is absent, with only the one-off path available.
        self.assertEqual(0, result.returncode, result.stderr or result.stdout)
        status = json.loads(result.stdout)
        self.assertEqual('absent', status['hook'])
        self.assertIs(status['can_install'], False)
        self.assertEqual(['docs/guide.md'], status['checkable_paths'])

    def test_given_only_rst_documentation_changes_when_status_runs_then_no_checkable_markdown_is_reported(self):
        # Given an outgoing change to documentation outside the portable Markdown checker's input.
        self.write('docs/setup.rst', 'Setup\n=====\n')
        self.git('add', 'docs/setup.rst')
        self.git('commit', '--quiet', '-m', 'Document setup in reStructuredText')

        # When inspecting the outgoing candidate.
        result = self.run_checker('status', '--base', self.base, '--head', 'HEAD')

        # Then the documentation edit is visible without qualifying for the Markdown checker offer.
        self.assertEqual(0, result.returncode, result.stderr or result.stdout)
        status = json.loads(result.stdout)
        self.assertEqual(['docs/setup.rst'], status['changed_paths'])
        self.assertEqual([], status['checkable_paths'])

    def test_given_an_offer_when_recorded_twice_then_later_status_remembers_it_without_a_hook(self):
        # Given a fresh checkout where the offer can be recorded.
        status_before = self.run_checker('status')
        self.assertEqual(0, status_before.returncode, status_before.stderr or status_before.stdout)
        self.assertIs(json.loads(status_before.stdout)['offered'], False)

        # When two standalone invocations record the offer.
        first = self.run_checker('mark-offered')
        second = self.run_checker('mark-offered')

        # Then each call succeeds and future status keeps the same remembered offer.
        self.assertEqual(0, first.returncode, first.stderr or first.stdout)
        self.assertEqual(0, second.returncode, second.stderr or second.stdout)
        status = json.loads(self.run_checker('status').stdout)
        self.assertIs(status['offered'], True)
        self.assertEqual('absent', status['hook'])
        self.assertEqual('', self.git('status', '--porcelain').stdout)

    def test_given_default_hooks_when_install_is_requested_then_only_the_checker_hook_is_added(self):
        # Given an ordinary repository with another executable Git hook.
        other_hook = self.write('.git/hooks/pre-commit', '#!/bin/sh\nexit 0\n')
        other_hook.chmod(0o755)
        config = self.root / '.git/config'
        config_before = config.read_bytes()

        # When deliberately enabling the checker.
        result = self.run_checker('install')

        # Then only the new executable pre-push hook is added to native Git setup.
        self.assertEqual(0, result.returncode, result.stderr or result.stdout)
        hook = self.root / '.git/hooks/pre-push'
        self.assertTrue(os.access(hook, os.X_OK))
        self.assertEqual(b'#!/bin/sh\nexit 0\n', other_hook.read_bytes())
        self.assertEqual(config_before, config.read_bytes())
        status = json.loads(self.run_checker('status').stdout)
        self.assertEqual('managed', status['hook'])
        self.assertEqual('', self.git('status', '--porcelain').stdout)

    def test_given_an_existing_hook_when_install_is_requested_then_git_config_and_hook_are_preserved(self):
        # Given a user-owned executable pre-push hook at the configured hooks path.
        hook = self.write('project-hooks/pre-push', '#!/bin/sh\nexit 42\n')
        hook.chmod(0o755)
        self.git('config', 'core.hooksPath', 'project-hooks')
        config = self.root / '.git/config'
        config_before = config.read_bytes()

        # When requesting installation.
        result = self.run_checker('install')

        # Then the checker declines to take over the old hook or change the effective path.
        self.assertEqual(1, result.returncode, result.stderr or result.stdout)
        self.assertIn('hook', (result.stdout + result.stderr).lower())
        self.assertEqual(b'#!/bin/sh\nexit 42\n', hook.read_bytes())
        self.assertEqual(config_before, config.read_bytes())
        self.assertFalse((self.root / '.git/hooks/pre-push').exists())

    def create_local_remote(self, *, seed=True):
        remote = self.workspace / 'remote.git'
        self.git('init', '--bare', '--quiet', '--initial-branch=main', '--template=', str(remote))
        self.git('remote', 'add', 'origin', str(remote))
        if seed:
            self.git('push', '--quiet', 'origin', 'main')
        return remote

    def install_checker(self):
        installed = self.run_checker('install')
        self.assertEqual(0, installed.returncode, installed.stderr or installed.stdout)

    def test_given_an_installed_hook_when_pushing_a_broken_documentation_commit_then_the_remote_is_unchanged(self):
        # Given a seeded local remote and a later commit with a broken link.
        remote = self.create_local_remote()
        self.install_checker()
        self.write('docs/guide.md', '# Guide\n\n[Missing reference](missing.md)\n')
        self.git('add', 'docs/guide.md')
        self.git('commit', '--quiet', '-m', 'Add a bad link')

        # When Git calls the installed pre-push hook for the existing remote branch.
        result = self.git('push', 'origin', 'main', check=False)

        # Then the hook rejects the actual candidate and leaves the remote at its old revision.
        self.assertNotEqual(0, result.returncode, result.stdout)
        self.assertIn('missing.md', result.stdout + result.stderr)
        self.assertEqual(self.base, self.git(f'--git-dir={remote}', 'rev-parse', 'refs/heads/main').stdout.strip())

    def test_given_a_code_only_commit_when_pushed_through_the_hook_then_the_remote_accepts_it(self):
        # Given an installed checker and a later source-only commit.
        remote = self.create_local_remote()
        self.install_checker()
        self.write('src/main.py', 'print("Hello")\n')
        self.git('add', 'src/main.py')
        self.git('commit', '--quiet', '-m', 'Update source')
        head = self.git('rev-parse', 'HEAD').stdout.strip()

        # When pushing the source change to the existing local remote.
        result = self.git('push', 'origin', 'main', check=False)

        # Then Git publishes the source revision without a documentation review failure.
        self.assertEqual(0, result.returncode, result.stderr or result.stdout)
        self.assertEqual(head, self.git(f'--git-dir={remote}', 'rev-parse', 'refs/heads/main').stdout.strip())

    def test_given_no_remote_comparison_when_first_pushing_broken_docs_then_the_hook_checks_the_full_candidate(self):
        # Given an empty local remote and a checkout with a broken committed link.
        remote = self.create_local_remote(seed=False)
        self.install_checker()
        self.write('docs/guide.md', '# Guide\n\n[Missing reference](missing.md)\n')
        self.git('add', 'docs/guide.md')
        self.git('commit', '--quiet', '-m', 'Add a bad link')

        # When Git supplies an all-zero previous object for the first push.
        result = self.git('push', 'origin', 'main', check=False)

        # Then the whole candidate is checked and the remote branch is never created.
        self.assertNotEqual(0, result.returncode, result.stdout)
        self.assertIn('missing.md', result.stdout + result.stderr)
        remote_refs = self.git(f'--git-dir={remote}', 'for-each-ref', 'refs/heads/main').stdout
        self.assertEqual('', remote_refs)

    def test_given_an_existing_remote_feature_when_deleted_then_the_hook_allows_a_deletion_only_push(self):
        # Given a remote feature branch and the installed hook.
        remote = self.create_local_remote()
        self.git('push', '--quiet', 'origin', 'HEAD:refs/heads/feature')
        self.install_checker()

        # When Git requests only deletion of the remote feature.
        result = self.git('push', 'origin', '--delete', 'feature', check=False)

        # Then the feature is removed without trying to inspect a deleted candidate.
        self.assertEqual(0, result.returncode, result.stderr or result.stdout)
        remote_refs = self.git(f'--git-dir={remote}', 'for-each-ref', 'refs/heads/feature').stdout
        self.assertEqual('', remote_refs)

    def test_given_a_failed_evaluation_when_the_staged_index_changes_then_the_stale_verdict_is_discarded(self):
        # Given a staged document and an evaluator whose review spans another actor's index update.
        self.write('docs/guide.md', '# Candidate guide\n')
        self.git('add', 'docs/guide.md')
        checker_spec = importlib.util.spec_from_file_location('bundled_checker_under_test', CHECKER)
        checker = importlib.util.module_from_spec(checker_spec)
        checker_spec.loader.exec_module(checker)

        def evaluate(snapshot, _entries, paths, identity, _delta):
            self.assertEqual('# Candidate guide\n', (snapshot / 'docs/guide.md').read_text(encoding='utf-8'))
            self.write('docs/guide.md', '# Replacement staged by the author\n')
            self.git('add', 'docs/guide.md')
            finding = {'path': 'docs/guide.md', 'line': 1, 'category': 'contradiction',
                       'explanation': 'The old candidate disagrees with its requirements.',
                       'canonical_owner': 'docs/guide.md', 'evidence': 'Title of the reviewed snapshot.'}
            review = {'status': 'fail', 'index_identity': identity, 'reviewed_paths': paths, 'findings': [finding]}
            return {'status': 'fail', 'diagnostics': [finding['explanation']], 'review': review}

        # When the checker completes the staged review.
        with mock.patch.dict(os.environ, self.env, clear=True):
            report = checker.check(self.root, evaluate=evaluate)

        # Then no result or finding from the old candidate is accepted for the new index.
        self.assertEqual('fail', report['status'])
        self.assertIn('Git index changed during review', '\n'.join(report['diagnostics']))
        self.assertIsNone(report['review'])
        self.assertEqual('# Replacement staged by the author\n', self.git('show', ':docs/guide.md').stdout)

    @unittest.skipUnless(os.name == 'posix', 'The fixture requires native Git symlink support')
    def test_given_an_unchanged_tracked_doc_symlink_when_checking_source_only_changes_then_the_check_skips(self):
        # Given a historical Markdown symlink and a new staged source file.
        external = self.workspace / 'legacy-target.md'
        external.write_text('# Legacy target\n', encoding='utf-8')
        (self.root / 'docs/legacy.md').symlink_to(external)
        self.git('add', 'docs/legacy.md')
        self.git('commit', '--quiet', '-m', 'Preserve a historical documentation link')
        self.write('src/main.py', 'print("Hello")\n')
        self.git('add', 'src/main.py')

        # When the checker inspects the source-only candidate.
        result = self.run_checker('check')

        # Then the unrelated historical link cannot turn the documented skip into a failure.
        self.assertEqual(0, result.returncode, result.stderr or result.stdout)
        report = json.loads(result.stdout)
        self.assertEqual('skipped', report['status'])
        self.assertEqual([], report['changed_paths'])
        self.assertTrue((self.root / 'docs/legacy.md').is_symlink())

    def test_given_a_link_in_an_html_comment_when_checked_then_the_inert_example_is_ignored(self):
        # Given a changed guide with a commented-out example and a working visible link.
        self.write('docs/guide.md', '# Guide\n\n<!-- An example\n[Setup](missing.md)\n-->\n\n[Guide](#guide)\n')
        self.git('add', 'docs/guide.md')

        # When the staged document is reviewed.
        result = self.run_checker('check')

        # Then the invisible example does not count as a broken link.
        self.assertEqual(0, result.returncode, result.stderr or result.stdout)
        self.assertEqual('pass', json.loads(result.stdout)['status'])

    def test_given_a_hook_in_the_main_worktree_when_a_new_sibling_pushes_then_the_hook_does_not_gate_it(self):
        # Given a main-worktree opt-in followed by a new linked sibling with a broken documentation commit.
        remote = self.create_local_remote()
        self.git('push', '--quiet', 'origin', 'HEAD:refs/heads/sibling')
        self.install_checker()
        sibling = self.workspace / 'sibling'
        self.git('worktree', 'add', '--quiet', '-b', 'sibling', str(sibling))
        (sibling / 'docs/guide.md').write_text('# Guide\n\n[Missing reference](missing.md)\n', encoding='utf-8')
        self.git('-C', str(sibling), 'add', 'docs/guide.md')
        self.git('-C', str(sibling), 'commit', '--quiet', '-m', 'Add sibling documentation')
        head = self.git('-C', str(sibling), 'rev-parse', 'HEAD').stdout.strip()

        # When the sibling pushes without opting into the documentation hook.
        result = self.git('-C', str(sibling), 'push', 'origin', 'sibling', check=False)

        # Then the main worktree's opt-in does not block the sibling's push.
        self.assertEqual(0, result.returncode, result.stderr or result.stdout)
        remote_head = self.git(f'--git-dir={remote}', 'rev-parse', 'refs/heads/sibling').stdout.strip()
        self.assertEqual(head, remote_head)

    def test_given_an_indented_code_example_when_checked_then_its_literal_markdown_link_is_ignored(self):
        # Given a document with a link-shaped literal in an indented code block.
        self.write('docs/guide.md', '# Guide\n\n    [Example](missing.md)\n\n[Guide](#guide)\n')
        self.git('add', 'docs/guide.md')

        # When checking the staged Markdown change.
        result = self.run_checker('check')

        # Then the indented example is code and the remaining link resolves.
        self.assertEqual(0, result.returncode, result.stderr or result.stdout)
        self.assertEqual('pass', json.loads(result.stdout)['status'])

    def test_given_a_literal_heading_that_collides_with_a_duplicate_slug_when_checked_then_its_anchor_resolves(self):
        # Given the repeated heading already occupies the literal heading's initial slug.
        self.write('docs/guide.md', '# Topic\n\n# Topic\n\n# Topic-1\n\n[Third heading](#topic-1-1)\n')
        self.git('add', 'docs/guide.md')

        # When the checker resolves the rendered slug of the third heading.
        result = self.run_checker('check')

        # Then the repeated and literal headings get distinct anchors.
        self.assertEqual(0, result.returncode, result.stderr or result.stdout)
        self.assertEqual('pass', json.loads(result.stdout)['status'])

    def test_heading_anchors_follow_visible_text_and_preserve_literal_underscores(self):
        self.write('docs/guide.md', '# _Installation_\n\n# Use <code>foo</code>\n\n'
                   '# Use `_name_`\n\n# Copy local_file_name\n\n'
                   '[Install](#installation) [Usage](#use-foo)\n'
                   '[Literal code](#use-_name_) [File name](#copy-local_file_name)\n')
        self.git('add', 'docs/guide.md')

        result = self.run_checker('check')

        self.assertEqual(0, result.returncode, result.stderr or result.stdout)
        self.assertEqual('pass', json.loads(result.stdout)['status'])

    def test_single_dash_setext_heading_retains_its_anchor(self):
        self.write('docs/guide.md', 'Installation\n-\n\n[Install](#installation)\n')
        self.git('add', 'docs/guide.md')

        result = self.run_checker('check')

        self.assertEqual(0, result.returncode, result.stderr or result.stdout)
        self.assertEqual('pass', json.loads(result.stdout)['status'])

    def test_quoted_fences_ignore_examples_and_end_at_their_quote_boundary(self):
        self.write('docs/guide.md', '> > ```markdown\n> > [Closed example](closed.md)\n> > ```\n'
                   '> >\n> > ```markdown\n> > [Unclosed example](unclosed.md)\n>\n> [Live link](live.md)\n')
        self.git('add', 'docs/guide.md')

        result = self.run_checker('check')

        self.assertEqual(1, result.returncode, result.stderr or result.stdout)
        self.assertEqual(["docs/guide.md:8: missing local link target 'live.md'"], json.loads(result.stdout)['diagnostics'])

    def test_list_continuation_indentation_distinguishes_live_links_from_indented_code(self):
        self.write('docs/guide.md', '- Instructions:\n\n    [Live link](live.md)\n\n      [Code example](example.md)\n')
        self.git('add', 'docs/guide.md')

        result = self.run_checker('check')

        self.assertEqual(1, result.returncode, result.stderr or result.stdout)
        self.assertEqual(["docs/guide.md:3: missing local link target 'live.md'"], json.loads(result.stdout)['diagnostics'])

    def test_ordered_marker_starting_at_two_does_not_interrupt_a_paragraph(self):
        self.write('docs/guide.md', 'Paragraph\n2. continued\n\n      [Example](example.md)\n\n[Live](live.md)\n')
        self.git('add', 'docs/guide.md')

        result = self.run_checker('check')

        self.assertEqual(1, result.returncode, result.stderr or result.stdout)
        self.assertEqual(["docs/guide.md:6: missing local link target 'live.md'"], json.loads(result.stdout)['diagnostics'])
