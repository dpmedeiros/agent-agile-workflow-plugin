"""Exercise the private project assessment agenda and the scope records it selects."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from textwrap import dedent
import unittest
from unittest.mock import patch

from test_knowledge_handoff import HANDOFF, STATUS, attempt, load_script, objective, save_record, tree_contents


SESSION = HANDOFF / 'scripts/session.py'
ON = '2026-12-15'
BOOKING = {'due': ON, 'reference': 'private-appointment'}


class ProjectSessionTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory(prefix='handoff-agenda-test-')
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name).resolve()
        self.user_data = self.root / 'private data'
        self.env = dict(os.environ, HOME=str(self.root), USERPROFILE=str(self.root),
                        XDG_DATA_HOME=str(self.user_data), LOCALAPPDATA=str(self.user_data),
                        APPDATA=str(self.user_data), PYTHONDONTWRITEBYTECODE='1')

    def command(self, script, *arguments, cwd=None):
        return subprocess.run([sys.executable, str(script), *arguments], cwd=cwd or self.root, env=self.env,
                              capture_output=True, text=True, timeout=15)

    def private_path(self, script, *identity, cwd=None):
        result = self.command(script, '--path', *identity, cwd=cwd)
        self.assertEqual(0, result.returncode, result.stderr or result.stdout)
        location = Path(result.stdout.strip())
        self.assertTrue(location.is_absolute())
        self.assertIn(self.user_data, location.resolve().parents)
        return location.resolve()

    def report(self, script, *arguments):
        result = self.command(script, *arguments)
        self.assertEqual(0, result.returncode, result.stderr or result.stdout)
        return json.loads(result.stdout)

    def assert_rejected(self, script, *arguments, diagnostic):
        result = self.command(script, *arguments)
        self.assertNotEqual(0, result.returncode, result.stdout)
        self.assertRegex(result.stderr.lower(), diagnostic)
        self.assertNotIn('Traceback', result.stderr)
        return result

    def save_scope(self, scope, objectives, *, due=ON, mastered=(), attempts=(), project='little-store', learner='ari'):
        path = self.private_path(STATUS, project, learner, scope)
        path.parent.mkdir(parents=True, exist_ok=True)
        answers = [attempt(key, f'What happens to {key} after a restart?', 'demonstrated',
                           f'The durable event is replayed. See {scope}.md#{key}.') for key in mastered]
        save_record(path, {'project': project, 'learner': learner, 'scope': scope, 'revision': 'r1',
                           'walkthrough': 'complete', 'objectives': objectives, 'attempts': [*answers, *attempts],
                           'follow_up': {'due': due, 'reference': None, 'session': 'project'}})
        return path

    def save_agenda(self, scopes, follow_up):
        path = self.private_path(SESSION, 'little-store', 'ari')
        path.parent.mkdir(parents=True, exist_ok=True)
        save_record(path, {'project': 'little-store', 'learner': 'ari', 'scopes': scopes, 'follow_up': follow_up})
        return path

    def test_agenda_path_is_private_stable_and_distinct_from_learner_scope_paths(self):
        checkout = self.root / 'another checkout'
        checkout.mkdir()
        agenda = self.private_path(SESSION, 'little-store', 'ari')
        self.assertEqual(agenda, self.private_path(SESSION, 'little-store', 'ari', cwd=checkout))
        self.assertNotEqual(agenda, self.private_path(SESSION, 'little-store', 'sam'))
        self.assertNotEqual(agenda, self.private_path(SESSION, 'other-store', 'ari'))
        for scope in ('STOR-1', 'project', 'topic:project assessment'):
            self.assertNotEqual(agenda, self.private_path(STATUS, 'little-store', 'ari', scope))
        self.assertFalse(self.user_data.exists(), 'Locating an agenda must not enroll anyone or create private files')

    def test_enrollment_appends_new_scopes_in_argument_order_and_is_idempotent(self):
        self.save_scope('STOR-2', [objective('lookup', 'Explain lookup after restart.')])
        agenda = self.save_agenda(['STOR-2', 'topic:cache lookup'], BOOKING)
        original = json.loads(agenda.read_text(encoding='utf-8'))
        original['notes'] = {'preferred_topics': ['lookup', 'durability']}
        save_record(agenda, original)
        before = tree_contents(self.user_data)
        original_stat = agenda.stat()
        arguments = ('--enroll', 'STOR-4', '--enroll', 'STOR-2', '--enroll', 'STOR-3', '--enroll', 'STOR-4')

        proposed = self.report(SESSION, agenda, *arguments)
        self.assertEqual({**original, 'scopes': ['STOR-2', 'topic:cache lookup', 'STOR-4', 'STOR-3']}, proposed)
        self.assertEqual(before, tree_contents(self.user_data))
        current_stat = agenda.stat()
        self.assertEqual(original_stat.st_ino, current_stat.st_ino)
        self.assertEqual(original_stat.st_mtime_ns, current_stat.st_mtime_ns)

        save_record(agenda, proposed)
        before_retry = tree_contents(self.user_data)
        self.assertEqual(proposed, self.report(SESSION, agenda, *arguments))
        self.assertEqual(before_retry, tree_contents(self.user_data))

    def test_removal_drops_only_requested_enrollments_and_ignores_missing_scopes(self):
        self.save_scope('STOR-1', [objective('lookup', 'Explain lookup after restart.')])
        agenda = self.save_agenda(['STOR-1', 'STOR-2', 'topic:cache lookup', 'STOR-3'], BOOKING)
        original = json.loads(agenda.read_text(encoding='utf-8'))
        before = tree_contents(self.user_data)

        proposed = self.report(SESSION, agenda, '--remove', 'STOR-3', '--remove', 'missing', '--remove', 'STOR-1')
        self.assertEqual({**original, 'scopes': ['STOR-2', 'topic:cache lookup']}, proposed)
        self.assertEqual(original, self.report(SESSION, agenda, '--remove', 'missing'))
        self.assertEqual(before, tree_contents(self.user_data))

    def test_removing_the_last_scope_proposes_an_empty_agenda_with_its_booking(self):
        agenda = self.save_agenda(['STOR-1'], BOOKING)
        original = json.loads(agenda.read_text(encoding='utf-8'))
        before = tree_contents(self.user_data)

        self.assertEqual({**original, 'scopes': []}, self.report(SESSION, agenda, '--remove', 'STOR-1'))
        self.assertEqual(before, tree_contents(self.user_data))

    def test_rotation_preserves_order_within_both_groups_and_rejects_unknown_scopes(self):
        agenda = self.save_agenda(['STOR-9', 'STOR-8', 'STOR-2', 'STOR-1', 'topic:cache lookup'], BOOKING)
        original = json.loads(agenda.read_text(encoding='utf-8'))
        before = tree_contents(self.user_data)

        proposed = self.report(SESSION, agenda, '--rotate', 'STOR-2', '--rotate', 'STOR-9', '--rotate', 'STOR-2')
        self.assertEqual({**original, 'scopes': ['STOR-8', 'STOR-1', 'topic:cache lookup', 'STOR-9', 'STOR-2']},
                         proposed)
        result = self.assert_rejected(SESSION, agenda, '--rotate', 'STOR-9', '--rotate', 'missing',
                                      diagnostic='missing')
        self.assertEqual('', result.stdout)
        self.assertEqual(before, tree_contents(self.user_data))

    def test_agenda_edits_reject_other_edit_modes_and_explicit_selection_arguments(self):
        agenda = self.save_agenda(['STOR-1'], BOOKING)
        before = tree_contents(self.user_data)
        for arguments in [
            ('--enroll', 'STOR-2', '--remove', 'STOR-1'),
            ('--enroll', 'STOR-2', '--rotate', 'STOR-1'),
            ('--remove', 'STOR-1', '--rotate', 'STOR-1'),
            ('--enroll', 'STOR-2', '--on', ON),
            ('--rotate', 'STOR-1', '--limit', '3'),
        ]:
            with self.subTest(arguments=arguments):
                result = self.assert_rejected(
                    SESSION, agenda, *arguments,
                    diagnostic='cannot|incompatible|mutually exclusive|not allowed with argument|only|selection',
                )
                self.assertEqual('', result.stdout)
        self.assertEqual(before, tree_contents(self.user_data))

    def test_agenda_edit_rejects_path_discovery(self):
        result = self.assert_rejected(SESSION, '--path', 'little-store', 'ari', '--enroll', 'STOR-1',
                                      diagnostic='cannot|incompatible|mutually exclusive|not allowed')
        self.assertEqual('', result.stdout)
        self.assertFalse(self.user_data.exists())

    def test_each_agenda_edit_accepts_an_alias_and_rejects_other_private_owner_paths(self):
        agenda = self.save_agenda(['STOR-1', 'STOR-2'], None)
        original = json.loads(agenda.read_text(encoding='utf-8'))
        alias = agenda.with_name('agenda-alias.json')
        alias.symlink_to(agenda)
        wrong_project = self.private_path(SESSION, 'little-stores', 'ari')
        wrong_learner = self.private_path(SESSION, 'little-store', 'aris')
        for path in (wrong_project, wrong_learner):
            save_record(path, original)
        before = tree_contents(self.user_data)

        for option, scope, expected in [
            ('--enroll', 'STOR-3', ['STOR-1', 'STOR-2', 'STOR-3']),
            ('--remove', 'STOR-1', ['STOR-2']),
            ('--rotate', 'STOR-1', ['STOR-2', 'STOR-1']),
        ]:
            with self.subTest(option=option):
                self.assertEqual({**original, 'scopes': expected}, self.report(SESSION, alias, option, scope))
                for path in (wrong_project, wrong_learner):
                    result = self.assert_rejected(SESSION, path, option, scope, diagnostic='path|identity|owner')
                    self.assertEqual('', result.stdout)
        self.assertEqual(before, tree_contents(self.user_data))

    def test_agenda_edit_rejects_a_hard_link_at_a_different_path(self):
        agenda = self.save_agenda(['STOR-1'], BOOKING)
        alternate = agenda.with_name('hard-link-agenda.json')
        try:
            os.link(agenda, alternate)
        except (AttributeError, OSError) as error:
            self.skipTest(f'Hard links unavailable in the fixture directory: {error}')
        self.assertTrue(agenda.samefile(alternate))
        self.assertNotEqual(agenda, alternate.resolve())
        before = tree_contents(self.user_data)
        original = agenda.stat()

        for option, scope in [('--enroll', 'STOR-2'), ('--remove', 'STOR-1'), ('--rotate', 'STOR-1')]:
            with self.subTest(option=option):
                result = self.assert_rejected(SESSION, alternate, option, scope, diagnostic='path|identity|owner')
                self.assertEqual('', result.stdout)
                self.assertEqual(before, tree_contents(self.user_data))
                for path in (agenda, alternate):
                    current = path.stat()
                    self.assertTrue(os.path.samestat(original, current), path)
                    self.assertEqual(original.st_mtime_ns, current.st_mtime_ns, path)
                    self.assertEqual(original.st_nlink, current.st_nlink, path)

    def test_agenda_edit_checks_the_identity_of_the_path_it_reads(self):
        agenda = self.save_agenda(['STOR-1'], BOOKING)
        original = json.loads(agenda.read_text(encoding='utf-8'))
        copy = agenda.with_name('other-agenda.json')
        save_record(copy, {**original, 'scopes': ['STOR-2']})
        alias = agenda.with_name('mock-agenda-alias.json')
        before = tree_contents(self.user_data)
        original_open = Path.open
        original_resolve = Path.resolve
        alias_opened = False

        def open_fixture(path, *args, **kwargs):
            nonlocal alias_opened
            if path == alias:
                alias_opened = True
                path = copy
            return original_open(path, *args, **kwargs)

        def resolve_fixture(path, *args, **kwargs):
            if path == alias:
                return agenda if alias_opened else copy
            return original_resolve(path, *args, **kwargs)

        stdout = StringIO()
        stderr = StringIO()
        with (
            patch.dict(os.environ, self.env),
            patch.object(sys, 'path', [str(SESSION.parent), *sys.path]),
            patch.object(sys, 'dont_write_bytecode', True),
            patch.object(sys, 'argv', [str(SESSION), str(alias), '--enroll', 'STOR-3']),
            patch.object(Path, 'open', open_fixture),
            patch.object(Path, 'resolve', resolve_fixture),
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            session = load_script(SESSION)
            with self.assertRaises(SystemExit) as exit_status:
                session.main()
        self.assertNotEqual(0, exit_status.exception.code)
        self.assertEqual('', stdout.getvalue())
        self.assertRegex(stderr.getvalue().lower(), 'path|identity|owner')
        self.assertEqual(before, tree_contents(self.user_data))

    def test_agenda_edit_rejects_a_canonical_entry_replaced_after_opening(self):
        agenda = self.save_agenda(['STOR-1'], BOOKING)
        original = json.loads(agenda.read_text(encoding='utf-8'))
        replacement = agenda.with_name('replacement-agenda.json')
        save_record(replacement, {**original, 'scopes': ['STOR-2']})
        replaced_contents = tree_contents(self.user_data)
        replaced_contents[agenda.relative_to(self.user_data)] = replaced_contents.pop(
            replacement.relative_to(self.user_data),
        )
        self.assertFalse(agenda.samefile(replacement))
        original_open = Path.open

        def open_fixture(path, *args, **kwargs):
            source = original_open(path, *args, **kwargs)
            if path == agenda and replacement.exists():
                try:
                    replacement.replace(agenda)
                except OSError as error:
                    source.close()
                    self.skipTest(f'Cannot replace an open file in the fixture directory: {error}')
            return source

        stdout = StringIO()
        stderr = StringIO()
        with (
            patch.dict(os.environ, self.env),
            patch.object(sys, 'path', [str(SESSION.parent), *sys.path]),
            patch.object(sys, 'dont_write_bytecode', True),
            patch.object(sys, 'argv', [str(SESSION), str(agenda), '--enroll', 'STOR-3']),
            patch.object(Path, 'open', open_fixture),
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            session = load_script(SESSION)
            with self.assertRaises(SystemExit) as exit_status:
                session.main()
        self.assertNotEqual(0, exit_status.exception.code)
        self.assertEqual('', stdout.getvalue())
        self.assertRegex(stderr.getvalue().lower(), 'identity|changed')
        self.assertEqual(replaced_contents, tree_contents(self.user_data))

    def test_twenty_enrolled_scopes_select_due_critical_work_across_scopes_within_the_requested_limit(self):
        scopes = [f'STOR-{number:02}' for number in range(1, 21)]
        routine = objective('lookup', 'Explain a lookup after restart.')
        critical = objective('receipt', 'Predict when a receipt becomes durable.', 'critical')
        checkpoint = objective('recovery', 'Explain recovery from a failed checkpoint.', 'critical')
        for scope in scopes[:15]:
            self.save_scope(scope, [routine])
        self.save_scope('STOR-16', [critical, checkpoint])
        self.save_scope('STOR-17', [critical, routine], mastered=['lookup'])
        self.save_scope('STOR-18', [critical], due='2026-12-18')
        self.save_scope('STOR-19', [critical], mastered=['receipt'])
        self.save_scope('STOR-20', [critical])
        agenda = self.save_agenda(scopes, BOOKING)
        before = tree_contents(self.user_data)
        allowed = {('STOR-16', 'receipt'), ('STOR-16', 'recovery'), ('STOR-17', 'receipt'), ('STOR-20', 'receipt')}

        for arguments, count in [((), 3), (('--limit', '2'), 2), (('--limit', '1'), 1)]:
            with self.subTest(limit=count):
                report = self.report(SESSION, agenda, '--on', ON, *arguments)
                selected = [(row['scope'], row['objective']) for row in report['selected']]
                self.assertEqual(count, len(selected))
                self.assertTrue(set(selected).issubset(allowed), selected)
                self.assertEqual(count, len({scope for scope, _ in selected}), selected)
                self.assertNotIn('STOR-19', report['outstanding'])
                self.assertIn('STOR-18', report['outstanding'])
                self.assertEqual(ON, report['next_due'])
                self.assertEqual('scheduled', report['follow_up_action'])
        self.assertEqual(before, tree_contents(self.user_data))

    def test_changed_evidence_precedes_resuming_a_saved_question_then_asking_a_fresh_critical_question(self):
        stale = 'Does the acknowledgement guarantee durability under the old in-memory checkpoint?'
        saved = 'A receipt arrives at 12:05.  The writer exits immediately.\nWhat can the reader see?'
        receipt = objective('receipt', 'Describe durability after acknowledgement.', 'critical')
        changed = dict(receipt, revision='r2', refresh_from='r1')
        self.save_scope('STOR-1', [receipt])
        self.save_scope('STOR-2', [receipt], attempts=[attempt('receipt', saved, 'pending')])
        self.save_scope('STOR-3', [changed], attempts=[attempt('receipt', stale, 'pending')])
        agenda = self.save_agenda(['STOR-1', 'STOR-2', 'STOR-3'], BOOKING)
        before = tree_contents(self.user_data)

        selected = self.report(SESSION, agenda, '--on', ON)['selected']
        self.assertEqual([('STOR-3', 'receipt', 'refresh'), ('STOR-2', 'receipt', 'resume'),
                          ('STOR-1', 'receipt', 'ask')],
                         [(row['scope'], row['objective'], row['action']) for row in selected])
        self.assertNotEqual(stale, selected[0].get('scenario'))
        self.assertEqual(saved, selected[1]['scenario'])
        self.assertEqual(before, tree_contents(self.user_data))

    def test_equal_priority_scopes_each_get_a_turn_before_a_second_objective_in_one_scope(self):
        first = objective('lookup', 'Explain the first lookup after a restart.')
        second = objective('miss', 'Explain a missing key after a restart.')
        self.save_scope('STOR-1', [first])
        self.save_scope('STOR-2', [first, second])
        agenda = self.save_agenda(['STOR-1', 'STOR-2'], BOOKING)
        before = tree_contents(self.user_data)
        with (
            patch.dict(os.environ, self.env),
            patch.object(sys, 'path', [str(SESSION.parent), *sys.path]),
            patch.object(sys, 'dont_write_bytecode', True),
        ):
            session = load_script(SESSION)
            report = session.project_session(json.loads(agenda.read_text(encoding='utf-8')), ON, 3)

        selected = [(row['scope'], row['objective']) for row in report['selected']]
        self.assertCountEqual([('STOR-1', 'lookup'), ('STOR-2', 'lookup'), ('STOR-2', 'miss')], selected)
        self.assertEqual({'STOR-1', 'STOR-2'}, {scope for scope, _ in selected[:2]})
        self.assertEqual(before, tree_contents(self.user_data))

    def test_even_a_mastered_linked_scope_defers_reminder_cleanup_to_the_project(self):
        criterion = objective('receipt', 'Predict when a receipt is durable.', 'critical')
        for name, answers in [('STOR-1', ['receipt']), ('STOR-2', [])]:
            with self.subTest(scope=name):
                path = self.save_scope(name, [criterion], mastered=answers)
                report = self.report(STATUS, path)
                self.assertIs(bool(answers), report['complete'])
                self.assertEqual('project', report['follow_up_action'])

    def test_one_completed_story_keeps_the_project_reminder_until_the_last_outstanding_scope_finishes(self):
        criterion = objective('receipt', 'Predict when a receipt is durable.', 'critical')
        self.save_scope('STOR-1', [criterion], mastered=['receipt'])
        self.save_scope('STOR-2', [criterion], due='2026-12-18')
        scopes = ['STOR-1', 'STOR-2']
        arrangements = [(BOOKING, 'scheduled'), ({'due': ON, 'reference': None}, 'manual'), (None, 'arrange')]
        for follow_up, action in arrangements:
            with self.subTest(action=action):
                agenda = self.save_agenda(scopes, follow_up)
                state = self.report(SESSION, agenda, '--on', ON)
                self.assertEqual([], state['selected'])
                self.assertEqual(['STOR-2'], state['outstanding'])
                self.assertEqual('2026-12-18', state['next_due'])
                self.assertEqual(action, state['follow_up_action'])

        self.save_scope('STOR-2', [criterion], due='2026-12-18', mastered=['receipt'])
        agenda = self.save_agenda(scopes, BOOKING)
        done = self.report(SESSION, agenda, '--on', '2026-12-18')
        self.assertEqual([], done['outstanding'])
        self.assertIsNone(done['next_due'])
        self.assertEqual('cancel', done['follow_up_action'])
        cleared = self.save_agenda(scopes, None)
        self.assertEqual('none', self.report(SESSION, cleared, '--on', '2026-12-18')['follow_up_action'])

    def test_missing_corrupt_and_mismatched_enrollments_cannot_claim_mastery_or_cancel_the_reminder(self):
        criterion = objective('receipt', 'Predict when a receipt is durable.')
        self.save_scope('missing', [criterion], learner='sam', mastered=['receipt'])
        self.save_scope('missing', [criterion], project='other-store', mastered=['receipt'])
        corrupt = self.save_scope('corrupt', [criterion])
        corrupt.write_text('{', encoding='utf-8')
        scopes = ['missing', 'corrupt']
        for field in ('learner', 'project', 'scope'):
            scope = f'mismatch-{field}'
            path = self.save_scope(scope, [criterion], mastered=['receipt'])
            record = json.loads(path.read_text(encoding='utf-8'))
            record[field] = 'someone-or-somewhere-else'
            save_record(path, record)
            scopes.append(scope)
        for scope, updates in [('open', {'walkthrough': 'open'}), ('unlinked', {'follow_up': None})]:
            path = self.save_scope(scope, [criterion], mastered=['receipt'])
            record = json.loads(path.read_text(encoding='utf-8'))
            save_record(path, {**record, **updates})
            scopes.append(scope)
        agenda = self.save_agenda(scopes, BOOKING)
        before = tree_contents(self.user_data)

        state = self.report(SESSION, agenda, '--on', ON)
        self.assertCountEqual(scopes, state['unavailable'])
        self.assertCountEqual(scopes, state['outstanding'])
        self.assertEqual([], state['selected'])
        self.assertEqual('scheduled', state['follow_up_action'])
        self.assertEqual(before, tree_contents(self.user_data))

    def test_linked_scope_cannot_hold_a_second_reminder_and_an_agenda_must_own_its_booking(self):
        scope = self.save_scope('STOR-1', [objective('receipt', 'Explain a receipt after a restart.')])
        record = json.loads(scope.read_text(encoding='utf-8'))
        record['follow_up']['reference'] = 'duplicate-scope-appointment'
        save_record(scope, record)
        agenda = self.save_agenda(['STOR-1'], BOOKING)
        before = tree_contents(self.user_data)

        self.assert_rejected(STATUS, scope, diagnostic='reference|agenda|reminder')
        report = self.report(SESSION, agenda, '--on', ON)
        self.assertEqual(['STOR-1'], report['unavailable'])
        self.assertEqual('scheduled', report['follow_up_action'])
        self.assertEqual(before, tree_contents(self.user_data))

        delegated = self.save_agenda([], {'due': ON, 'reference': None, 'session': 'project'})
        self.assert_rejected(SESSION, delegated, '--on', ON, diagnostic='agenda|follow.up|reference')

    def test_wrong_learner_in_a_private_agenda_is_rejected_before_their_scope_is_read(self):
        sam_scope = self.save_scope('STOR-1', [objective('lookup', 'Explain lookup after restart.')], learner='sam')
        ari_agenda = self.save_agenda(['STOR-1'], BOOKING)
        agenda = json.loads(ari_agenda.read_text(encoding='utf-8'))
        save_record(ari_agenda, {**agenda, 'learner': 'sam'})
        before = tree_contents(self.user_data)

        # Observe Python file opens in the CLI process to catch a read even if its result is discarded.
        guard = dedent('''\
            import os
            import runpy
            import sys

            private_scope, script = sys.argv[1:3]
            def check_read(event, arguments):
                if event == 'open' and arguments[0] == private_scope:
                    raise AssertionError('accessed another learner record')

            sys.addaudithook(check_read)
            sys.argv = sys.argv[2:]
            sys.path.insert(0, os.path.dirname(script))
            runpy.run_path(script, run_name='__main__')
        ''')
        result = self.assert_rejected('-c', guard, str(sam_scope), str(SESSION), str(ari_agenda), '--on', ON,
                                      diagnostic='path|identity|owner|learner')
        self.assertNotIn('accessed another learner record', result.stderr)
        self.assertEqual(before, tree_contents(self.user_data))

    def test_duplicate_scope_enrollment_reports_the_problem_without_selecting_twice(self):
        self.save_scope('STOR-1', [objective('receipt', 'Explain a receipt after restart.')])
        agenda = self.save_agenda(['STOR-1', 'STOR-1'], BOOKING)
        before = tree_contents(self.user_data)
        self.assert_rejected(SESSION, agenda, '--on', ON, diagnostic='duplicat|repeat|once')
        self.assertEqual(before, tree_contents(self.user_data))

    def test_empty_agenda_has_no_session_and_invalid_limits_are_explained_without_writes(self):
        agenda = self.save_agenda([], None)
        before = tree_contents(self.user_data)
        empty = self.report(SESSION, agenda, '--on', ON)
        self.assertEqual([], empty['selected'])
        self.assertEqual([], empty['outstanding'])
        self.assertEqual([], empty['unavailable'])
        self.assertIsNone(empty['next_due'])
        self.assertEqual('none', empty['follow_up_action'])
        self.assert_rejected(SESSION, agenda, diagnostic='--on|date')
        for value in ('0', '4', '', 'many'):
            with self.subTest(limit=value):
                self.assert_rejected(SESSION, agenda, '--on', ON, '--limit', value, diagnostic='limit')
        self.assertEqual(before, tree_contents(self.user_data))


if __name__ == '__main__':
    unittest.main()
