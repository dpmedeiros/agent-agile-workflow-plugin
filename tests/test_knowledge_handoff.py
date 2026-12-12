"""Exercise knowledge handoff through the installed skill and contributor-local records."""

import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


PACKAGE = Path(__file__).resolve().parents[1]
SKILLS = PACKAGE / 'skills'
HANDOFF = SKILLS / 'knowledge-handoff'
STATUS = HANDOFF / 'scripts/status.py'


def load_script(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def objective(identifier, criterion, importance='required'):
    return {'id': identifier, 'criterion': criterion, 'importance': importance, 'revision': 'r1'}


def attempt(identifier, scenario, outcome, basis=''):
    return {
        'objective': identifier, 'revision': 'r1', 'scenario': scenario,
        'outcome': outcome, 'date': '2026-12-12', 'basis': basis,
    }


def backup_answer():
    return attempt('backup', 'A ledger broke at noon. Which snapshot can you restore?', 'demonstrated',
                   'Use the last verified snapshot before noon. See recovery.md#choose-snapshot.')


def validation_answer():
    return attempt('validate', 'How can you tell whether the restored balance is complete?', 'demonstrated',
                   'Reconcile it with the journal before reopening. See recovery.md#verify.')


def save_record(path, record):
    path.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')


def tree_contents(directory):
    return {path.relative_to(directory): path.read_bytes() if path.is_file() else None
            for path in directory.rglob('*')}


class HandoffDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.checker = load_script(SKILLS / 'agile-workflow/scripts/doc_checker.py')

    def test_story_delivery_routes_to_the_shared_skill_entry(self):
        entry = HANDOFF / 'SKILL.md'
        codex_path = PACKAGE / 'plugin.json'
        claude_path = PACKAGE / '.claude-plugin/plugin.json'
        codex = json.loads(codex_path.read_text(encoding='utf-8'))
        claude = json.loads(claude_path.read_text(encoding='utf-8'))
        self.assertEqual((codex['name'], codex['version']), (claude['name'], claude['version']))
        for manifest, root in [(codex, codex_path.parent), (claude, claude_path.parent.parent)]:
            directories = manifest.get('skills', ['skills'])
            if isinstance(directories, str):
                directories = [directories]
            entries = [(root / directory / HANDOFF.name / 'SKILL.md').resolve() for directory in directories]
            self.assertIn(entry, entries)

        delivery = SKILLS / 'agile-workflow/references/delivery.md'
        self.assertTrue(self.section_links(delivery, 'Resolve a Story or Epic'),
                        'Story resolution needs a working relative link to the handoff skill or its guidance')

        self.assertTrue(entry.is_file(), f'Missing shared skill entry {entry}')
        start, metadata, body = entry.read_text(encoding='utf-8').split('---', 2)
        self.assertFalse(start.strip())
        self.assertRegex(metadata, r'''(?m)^name:\s*['"]?knowledge-handoff['"]?\s*$''')
        self.assertRegex(metadata, r'(?m)^description:\s*\S')
        self.assertTrue(body.strip())

    def test_the_refresher_invocation_routes_to_its_on_demand_instructions(self):
        self.assertTrue(self.mode_links('refresher'),
                        'The refresher needs a working link to its on-demand instructions')

    def mode_links(self, mode):
        entry = HANDOFF / 'SKILL.md'
        _, _, body = entry.read_text(encoding='utf-8').split('---', 2)
        command = re.search(rf'`(?:[^`\n]+[ \t])?{mode}(?:[ \t]+[^`\n]*)?`'
                            rf'|\bknowledge-handoff[ \t]+{mode}\b|\b{mode}[ \t]+<[^>\n]+>', body)
        self.assertIsNotNone(command, f'The shared skill must expose the {mode} invocation')

        start = body.rfind('\n', 0, command.start()) + 1
        route = body[start:]
        if route.lstrip().startswith('#'):
            route = re.split(r'\n#{1,6} ', route, maxsplit=1)[0]
        else:
            route = re.split(r'\n[ \t]*\n|\n(?=[ \t]*(?:[-*+] |\||#{1,6} ))', route, maxsplit=1)[0]
        return self.guide_links(entry, route)

    def guide_links(self, document, text):
        targets = set()
        source = document.relative_to(PACKAGE).as_posix()
        for _, raw in self.checker._destinations(text):
            target = self.checker._local_destination(raw, source)
            if target is None:
                continue
            relative, fragment = target
            path = (PACKAGE / relative).resolve()
            if not path.is_relative_to(HANDOFF) or path.suffix.lower() != '.md' or not path.is_file():
                continue
            if not fragment or fragment in self.checker._anchors(path.read_text(encoding='utf-8')):
                targets.add((path, fragment))
        return targets

    def links_from_mode(self, mode):
        targets = set()
        for path, _ in self.mode_links(mode):
            targets.update(self.guide_links(path, path.read_text(encoding='utf-8')))
        return targets

    def section_links(self, document, heading):
        pattern = rf'^## {re.escape(heading)}[ \t]*\n(.*?)(?=^#{{1,2}} |\Z)'
        section = re.search(pattern, document.read_text(encoding='utf-8'), re.M | re.S)
        self.assertIsNotNone(section, f'Missing section {heading!r} in {document.name}')
        return self.guide_links(document, section[1])

    def test_delivery_entries_route_the_participating_owner_to_reassessment_at_acceptance(self):
        delivery = SKILLS / 'agile-workflow/references/delivery.md'
        handoff = HANDOFF / 'references/handoff.md'
        target = (HANDOFF / 'references/assessment.md', 'surface-changed-knowledge-at-delivery')
        entries = [(delivery, 'Resolve a Story or Epic'), (handoff, 'Return to delivery acceptance'),
                   (delivery, 'Deliver a standalone fix')]
        for document, heading in entries:
            with self.subTest(heading=heading):
                self.assertIn(target, self.section_links(document, heading),
                              f'{heading} needs a direct link to the delivery reassessment procedure')

    def test_a_refresher_offer_reaches_the_existing_scheduler_and_a_topic_assessment_callback(self):
        links = self.links_from_mode('refresher')
        with self.subTest(destination='follow-up procedure'):
            self.assertIn((HANDOFF / 'references/record.md', 'arrange-a-follow-up'), links,
                          'The refresher needs a working link to the existing follow-up procedure')
        with self.subTest(destination='assessment procedure'):
            assessments = {path for path, _ in self.mode_links('assessment')}
            self.assertTrue(assessments.intersection(path for path, _ in links),
                            'The refresher needs a working link to the assessment procedure for its callback')

    def test_assessing_changed_evidence_routes_to_focused_refresher_guidance(self):
        refreshers = {path for path, _ in self.mode_links('refresher')}
        self.assertTrue(refreshers.intersection(path for path, _ in self.links_from_mode('assessment')),
                        'Assessment needs a working pointer for explaining changed behavior before questioning')

    def test_private_record_guidance_links_to_assessment_recovery_from_current_evidence(self):
        record_guide = HANDOFF / 'references/record.md'
        links = self.guide_links(record_guide, record_guide.read_text(encoding='utf-8'))
        recovery = {(path, 'start-from-current-evidence') for path, _ in self.mode_links('assessment')}
        self.assertTrue(links & recovery, 'Record lookup needs a working link to assessment recovery')


class HandoffStatusTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory(prefix='handoff-test-')
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name).resolve()
        self.home_dir = self.root / 'test user'
        self.home_dir.mkdir()
        self.data_home = self.root / 'user storage' / 'private data'
        self.env = {key: value for key, value in os.environ.items() if not key.startswith('GIT_')}
        self.env.update(XDG_DATA_HOME=str(self.data_home), LOCALAPPDATA=str(self.data_home),
                        APPDATA=str(self.data_home), HOME=str(self.home_dir), USERPROFILE=str(self.home_dir),
                        GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
        self.path = self.root / 'ledger recovery.json'
        self.record = {
            'project': 'ledger-service', 'learner': 'alex',
            'scope': 'OPS-7 ledger recovery', 'revision': 'r1', 'walkthrough': 'complete',
            'objectives': [
                objective('backup', 'Choose a verified snapshot from before data loss.'),
                objective('validate', 'Reconcile the restored ledger before reopening.', 'critical'),
            ],
            'attempts': [], 'follow_up': None,
        }

    def save(self):
        save_record(self.path, self.record)

    def run_status(self, *arguments, cwd=None, env=None):
        return subprocess.run([sys.executable, str(STATUS), *arguments], cwd=cwd or self.root,
                              env=self.env if env is None else env, capture_output=True, text=True, timeout=10)

    def read_status(self, path=None):
        result = self.run_status(self.path.name if path is None else path)
        self.assertEqual(0, result.returncode, result.stderr or result.stdout)
        report = json.loads(result.stdout)
        self.assertIs(type(report['score']), int)
        return report

    def saved_status(self):
        self.save()
        return self.read_status()

    def assert_rejected(self, diagnostic):
        result = self.run_status(self.path.name)
        self.assertTrue(STATUS.is_file(), result.stderr)
        self.assertNotEqual(0, result.returncode, result.stdout)
        self.assertRegex(result.stderr + result.stdout, diagnostic)

    def locate(self, project, learner, scope, *, cwd, env=None, data_root=None):
        result = self.run_status('--path', project, learner, scope, cwd=cwd, env=env)
        self.assertEqual(0, result.returncode, result.stderr or result.stdout)
        path = Path(result.stdout.strip())
        self.assertTrue(path.is_absolute(), result.stdout)
        self.assertIn(data_root or self.data_home, path.resolve().parents, result.stdout)
        return path.resolve()

    def test_location_is_stable_across_worktrees_and_host_sessions_and_isolates_each_identity(self):
        checkout = self.root / 'worktree one'
        other_checkout = self.root / 'worktree two'
        checkout.mkdir()
        other_checkout.mkdir()
        (self.root / '.git').mkdir()  # An empty mount-point marker does not make the data directory a checkout.
        self.data_home.parent.mkdir()
        (self.data_home.parent / '.git').write_text('Local storage marker\n', encoding='utf-8')
        before = tree_contents(self.root)
        identities = [
            ('ledger', 'alex', 'OPS-7'), ('archive', 'alex', 'OPS-7'), ('ledger', 'blair', 'OPS-7'),
            ('ledger', 'alex', 'OPS-8'), ('org/ledger', 'alex', 'OPS-7'), ('org', 'ledger/alex', 'OPS-7'),
            ('ledger', 'alex/team', 'OPS-7'), ('ledger', 'alex', 'team/OPS-7'), ('../ledger', '../../alex', '../OPS-7'),
        ]
        codex_env = self.env | {'CODEX_THREAD_ID': 'test-codex-session'}
        codex_env.pop('CLAUDECODE', None)
        claude_env = self.env | {'CLAUDECODE': '1'}
        claude_env.pop('CODEX_THREAD_ID', None)
        locations = [self.locate(*identity, cwd=checkout, env=codex_env) for identity in identities]
        self.assertEqual(len(identities), len(set(locations)))
        self.assertEqual(locations[0], self.locate(*identities[0], cwd=other_checkout, env=claude_env))
        self.assertEqual(before, tree_contents(self.root))

    @unittest.skipUnless(os.name == 'posix', 'Unix user-data fallback')
    def test_an_unset_or_relative_xdg_home_uses_the_same_private_user_fallback(self):
        checkout = self.root / 'checkout'
        checkout.mkdir()
        before = tree_contents(self.root)
        env = self.env.copy()
        del env['XDG_DATA_HOME']
        identity = ('ledger', 'alex', 'OPS-7')
        fallback = self.locate(*identity, cwd=checkout, env=env, data_root=self.home_dir)
        env['XDG_DATA_HOME'] = 'relative-data'
        self.assertEqual(fallback, self.locate(*identity, cwd=checkout, env=env, data_root=self.home_dir))
        self.assertEqual(before, tree_contents(self.root))

    def test_location_rejects_data_roots_inside_a_checkout_with_a_git_directory_or_file(self):
        ordinary = self.root / 'shared'
        separate = self.root / 'second'
        metadata = self.root / 'metadata'
        git_init = ['git', 'init', '--quiet', '--template=']
        subprocess.run([*git_init, ordinary], cwd=self.root, env=self.env, check=True, timeout=10)
        subprocess.run([*git_init, f'--separate-git-dir={metadata}', separate], cwd=self.root, env=self.env,
                       check=True, timeout=10)
        self.assertTrue((ordinary / '.git').is_dir())
        self.assertTrue((separate / '.git').is_file())
        before = tree_contents(self.root)

        for checkout in (ordinary, separate):
            with self.subTest(checkout=checkout.name):
                probe = subprocess.run(['git', 'rev-parse', '--is-inside-work-tree'], cwd=checkout, env=self.env,
                                       capture_output=True, text=True, check=True, timeout=10)
                self.assertEqual('true', probe.stdout.strip())
                proposed = str(checkout / 'user' / 'data')
                env = self.env | {'XDG_DATA_HOME': proposed, 'LOCALAPPDATA': proposed, 'APPDATA': proposed}
                result = self.run_status('--path', 'ledger', 'alex', 'OPS-7', cwd=self.root, env=env)
                self.assertEqual(before, tree_contents(self.root))
                self.assertNotEqual(0, result.returncode, result.stdout)
                self.assertRegex(result.stderr + result.stdout,
                                 r'(?i)\bgit\b|repository|worktree|checkout|source control')

    def test_location_rejects_blank_project_learner_and_scope_without_creating_files(self):
        before = tree_contents(self.root)
        for index, field in enumerate(('project', 'learner', 'scope')):
            for blank in ('', '   '):
                with self.subTest(field=field, blank=blank):
                    identity = ['ledger', 'alex', 'OPS-7']
                    identity[index] = blank
                    result = self.run_status('--path', *identity)
                    self.assertEqual(before, tree_contents(self.root))
                    self.assertNotEqual(0, result.returncode, result.stdout)
                    self.assertRegex(result.stderr + result.stdout, r'(?i)empty|blank|whitespace|required|must provide')

    def test_one_learners_mastery_and_cancellation_leave_the_other_learner_and_shared_story_intact(self):
        checkout = self.root / 'shared project'
        checkout.mkdir()
        subprocess.run(['git', 'init', '--quiet', '--template='], cwd=checkout, env=self.env, check=True, timeout=10)
        (checkout / 'OPS-7.md').write_text('# Recover the ledger\n\nOwner accepted delivery.\n', encoding='utf-8')
        shared_before = tree_contents(checkout)

        project, scope = self.record['project'], self.record['scope']
        alex = self.locate(project, 'alex', scope, cwd=checkout)
        blair = self.locate(project, 'blair', scope, cwd=checkout)
        self.assertNotEqual(alex, blair)
        alex.parent.mkdir(parents=True, exist_ok=True)
        blair.parent.mkdir(parents=True, exist_ok=True)
        alex_record = dict(self.record, attempts=[backup_answer(), validation_answer()],
                           follow_up={'due': '2026-12-19', 'reference': 'reminder-alex'})
        gap = attempt('validate', 'How would you check a replayed ledger?', 'gap',
                      'The answer omitted journal reconciliation. See recovery.md#verify.')
        blair_record = dict(self.record, learner='blair', attempts=[backup_answer(), gap],
                            follow_up={'due': '2026-12-21', 'reference': 'reminder-blair'})
        save_record(alex, alex_record)
        save_record(blair, blair_record)
        blair_before = blair.read_bytes()

        complete = self.read_status(alex)
        self.assertIs(complete['complete'], True)
        self.assertEqual('cancel', complete['follow_up_action'])
        alex_record['follow_up'] = None
        save_record(alex, alex_record)
        cancelled = self.read_status(alex)
        self.assertEqual('none', cancelled['follow_up_action'])

        continuing = self.read_status(blair)
        self.assertIs(continuing['complete'], False)
        self.assertEqual(['validate'], continuing['critical_remaining'])
        self.assertEqual(50, continuing['score'])
        self.assertEqual('scheduled', continuing['follow_up_action'])
        for learner, report in [('alex', complete), ('alex', cancelled), ('blair', continuing)]:
            self.assertEqual((project, learner, scope), (report['project'], report['learner'], report['scope']))
        self.assertEqual(blair_before, blair.read_bytes())
        self.assertEqual(shared_before, tree_contents(checkout))

    def test_changed_delivery_reopens_only_the_participating_owners_closed_follow_up(self):
        project, scope = self.record['project'], self.record['scope']
        participants = {}
        for learner in ('alex', 'blair'):
            path = self.locate(project, learner, scope, cwd=self.root)
            path.parent.mkdir(parents=True, exist_ok=True)
            save_record(path, self.record | {'learner': learner, 'attempts': [backup_answer(), validation_answer()]})
            mastered = self.read_status(path)
            self.assertIs(mastered['complete'], True)
            self.assertEqual('none', mastered['follow_up_action'])
            participants[learner] = path

        other_before = participants['blair'].read_bytes()
        owner_path = participants['alex']
        owner = json.loads(owner_path.read_bytes())
        owner['revision'] = 'r2'
        owner['objectives'][1].update(revision='r2', refresh_from='r1')
        save_record(owner_path, owner)

        reopened = self.read_status(owner_path)
        self.assertEqual(['backup'], reopened['mastered'])
        self.assertEqual(['validate'], reopened['needs_refresher'])
        self.assertEqual('arrange', reopened['follow_up_action'])
        self.assertEqual(other_before, participants['blair'].read_bytes())

    def test_a_new_topic_check_can_resume_after_mastery_without_reopening_the_story(self):
        project, learner = self.record['project'], self.record['learner']
        story = self.locate(project, learner, self.record['scope'], cwd=self.root)
        topic_scope = 'topic:backup selection'
        topic = self.locate(project, learner, topic_scope, cwd=self.root)
        self.assertNotEqual(topic, story)
        for path in (story, topic):
            path.parent.mkdir(parents=True, exist_ok=True)
        save_record(story, self.record | {'attempts': [backup_answer(), validation_answer()]})
        story_before = story.read_bytes()
        self.assertFalse(topic.exists())

        original_answer = backup_answer()
        private = self.record | {'scope': topic_scope, 'objectives': [self.record['objectives'][0]],
                                 'attempts': [original_answer]}
        save_record(topic, private)
        self.assertIs(self.read_status(topic)['complete'], True)

        fresh = attempt('backup', 'If the latest snapshot failed verification, which one qualifies?', 'pending')
        private['attempts'].append(fresh)
        private['follow_up'] = {'due': '2026-12-19', 'reference': 'topic-reminder'}
        save_record(topic, private)
        snapshot = topic.read_bytes()
        resumed = self.locate(project, learner, topic_scope, cwd=self.root)
        for _ in range(2):
            report = self.read_status(resumed)
            self.assertEqual(topic_scope, report['scope'])
            self.assertEqual([fresh['scenario']], [row['scenario'] for row in report['pending']])
            self.assertEqual('scheduled', report['follow_up_action'])
            self.assertIs(report['complete'], False)
        self.assertEqual(snapshot, resumed.read_bytes())
        self.assertEqual(original_answer, json.loads(resumed.read_bytes())['attempts'][0])
        self.assertIs(self.read_status(story)['complete'], True)
        self.assertEqual(story_before, story.read_bytes())

    def test_a_missing_private_record_can_earn_practice_mastery_from_new_answers(self):
        record = self.record
        path = self.locate(record['project'], record['learner'], record['scope'], cwd=self.root)
        self.assertFalse(path.exists())
        path.parent.mkdir(parents=True, exist_ok=True)
        current = 'r2'
        starter = record | {'walkthrough': 'unrecorded', 'revision': current, 'attempts': [],
                            'objectives': [item | {'revision': current} for item in record['objectives']]}
        save_record(path, starter)
        started = self.read_status(path)
        self.assertEqual(0, started['score'])
        self.assertEqual([], started['mastered'])
        self.assertCountEqual(['backup', 'validate'], started['remaining'])
        self.assertIs(started['complete'], False)

        starter['attempts'].append(backup_answer() | {'revision': current})
        save_record(path, starter)
        partial = self.read_status(path)
        self.assertEqual(50, partial['score'])
        self.assertEqual(['validate'], partial['critical_remaining'])
        self.assertIs(partial['complete'], False)

        starter['attempts'].append(validation_answer() | {'revision': current})
        save_record(path, starter)
        mastered = self.read_status(path)
        self.assertCountEqual(['backup', 'validate'], mastered['mastered'])
        self.assertEqual(100, mastered['score'])
        self.assertIs(mastered['complete'], True)
        self.assertEqual('unrecorded', json.loads(path.read_bytes())['walkthrough'])

        starter['revision'] = 'r3'
        starter['objectives'][0].update(revision='r3', refresh_from=current)
        save_record(path, starter)
        changed = self.read_status(path)
        self.assertEqual(['validate'], changed['mastered'])
        self.assertEqual(['backup'], changed['needs_refresher'])
        self.assertIs(changed['complete'], False)

    def test_a_fresh_topic_with_no_agreed_objectives_cannot_claim_practice_mastery(self):
        self.record.update(scope='topic:ledger recovery', walkthrough='unrecorded', objectives=[])
        report = self.saved_status()
        self.assertEqual(0, report['score'])
        self.assertEqual([], report['mastered'])
        self.assertIs(report['complete'], False)

    def test_changed_objectives_survive_interruption_until_their_evidence_is_explained(self):
        self.record['scope'] = 'topic:ledger recovery'
        self.record['objectives'].append(objective('notify', 'Identify who can authorize reopening.'))
        old_question = attempt('notify', 'Who signs off on a recovery?', 'pending')
        self.record['attempts'] = [backup_answer(), validation_answer(), old_question]
        self.record['revision'] = 'r2'
        for changed in self.record['objectives'][1:]:
            changed.update(revision='r2', refresh_from='r1')
        self.save()
        queued = self.path.read_bytes()

        for _ in range(2):
            report = self.read_status()
            self.assertIn('needs_refresher', report)
            self.assertCountEqual(['validate', 'notify'], report['needs_refresher'])
            self.assertEqual(['backup'], report['mastered'])
            self.assertEqual(['validate'], report['critical_remaining'])
            self.assertEqual([], report['pending'])
            self.assertIs(report['complete'], False)
        self.assertEqual(queued, self.path.read_bytes())

        resumed = json.loads(self.path.read_bytes())
        del resumed['objectives'][1]['refresh_from']
        question = 'How do two journal partitions change the replay check?'
        answer = attempt('validate', question, 'demonstrated', 'Reconcile both partitions. See recovery.md#partitions.')
        resumed['attempts'].append(answer | {'revision': 'r2'})
        save_record(self.path, resumed)
        adapted = self.read_status()
        self.assertEqual(['notify'], adapted['needs_refresher'])
        self.assertCountEqual(['backup', 'validate'], adapted['mastered'])
        self.assertEqual(['notify'], adapted['remaining'])
        self.assertEqual(66, adapted['score'])
        self.assertEqual(self.record['attempts'], json.loads(self.path.read_bytes())['attempts'][:3])

    def test_unmarked_existing_mastery_needs_no_refresher(self):
        self.record['attempts'] = [backup_answer(), validation_answer()]
        report = self.saved_status()
        self.assertEqual([], report.get('needs_refresher'))
        self.assertIs(report['complete'], True)
        self.assertEqual(100, report['score'])

    def test_current_questions_and_grades_require_the_changed_objectives_refresher_first(self):
        self.record['revision'] = 'r2'
        self.record['objectives'][1].update(revision='r2', refresh_from='r1')
        for outcome in ('pending', 'gap', 'demonstrated'):
            with self.subTest(outcome=outcome):
                row = validation_answer() | {'revision': 'r2', 'outcome': outcome}
                self.record['attempts'] = [row]
                self.save()
                self.assert_rejected(r'(?i)refresh|explain|teach|delta')

    def test_a_present_refresh_marker_must_identify_the_prior_evidence(self):
        self.record['objectives'][1].update(revision='r2', refresh_from='   ')
        self.save()
        self.assert_rejected(r'(?i)refresh_from|prior revision|previous revision|previous evidence')

    def test_snapshots_require_nonempty_text_for_project_learner_scope_and_revision(self):
        for field in ('project', 'learner', 'scope', 'revision'):
            omitted = self.record.copy()
            del omitted[field]
            cases = {'absent': omitted, 'blank': self.record | {field: '   '}, 'number': self.record | {field: 17}}
            for description, record in cases.items():
                with self.subTest(field=field, case=description):
                    save_record(self.path, record)
                    self.assert_rejected(rf'(?i){field}|identity|required|missing|nonempty')

    def test_a_fresh_session_resumes_the_unanswered_question_and_can_grade_it_in_place(self):
        question = 'A restored ledger looks plausible. Which check lets you reopen it?'
        pending = attempt('validate', question, 'pending')
        self.record['attempts'] = [backup_answer(), pending]
        self.save()
        original = self.path.read_bytes()

        for _ in range(2):
            partial = self.read_status()
            self.assertEqual(['backup'], partial['mastered'])
            self.assertEqual(['validate'], partial['remaining'])
            self.assertEqual(['validate'], partial['critical_remaining'])
            questions = [(row['objective'], row['scenario']) for row in partial['pending']]
            self.assertEqual([('validate', question)], questions)
            self.assertEqual(50, partial['score'])
            self.assertIs(partial['complete'], False)
            self.assertEqual(original, self.path.read_bytes())

        pending.update(outcome='demonstrated',
                       basis='Compare restored totals with the journal. See recovery.md#verify.')
        graded = self.saved_status()
        self.assertCountEqual(['backup', 'validate'], graded['mastered'])
        self.assertEqual([], graded['remaining'])
        self.assertEqual([], graded['critical_remaining'])
        self.assertEqual([], graded['pending'])
        self.assertEqual(100, graded['score'])
        self.assertIs(graded['complete'], True)

    def test_an_open_walkthrough_keeps_handoff_open_even_with_passing_answers(self):
        self.record.update(walkthrough='open', attempts=[backup_answer(), validation_answer()])
        report = self.saved_status()
        self.assertIs(report['complete'], False)
        self.assertEqual('none', report['follow_up_action'])

    def test_follow_up_uses_the_saved_reference_and_stops_after_mastery(self):
        self.assertEqual('arrange', self.saved_status()['follow_up_action'])

        follow_up = {'due': '2026-12-19', 'reference': None}
        self.record['follow_up'] = follow_up
        self.assertEqual('manual', self.saved_status()['follow_up_action'])

        follow_up['reference'] = 'reminder-187'
        self.assertEqual('scheduled', self.saved_status()['follow_up_action'])

        self.record['attempts'] = [backup_answer(), validation_answer()]
        self.assertEqual('cancel', self.saved_status()['follow_up_action'])

        follow_up['reference'] = None
        self.assertEqual('none', self.saved_status()['follow_up_action'])

    def test_a_later_evidence_based_grade_reopens_only_the_affected_objective(self):
        self.record['attempts'] = [backup_answer(), validation_answer()]
        self.assertIs(self.saved_status()['complete'], True)

        self.record['attempts'].append(attempt('validate', 'Can you reopen when the UI shows the right total?', 'gap',
                                               'The UI alone omits journal verification. See recovery.md#verify.'))
        revised = self.saved_status()
        self.assertEqual(['backup'], revised['mastered'])
        self.assertEqual(['validate'], revised['remaining'])
        self.assertEqual(['validate'], revised['critical_remaining'])
        self.assertEqual(50, revised['score'])
        self.assertIs(revised['complete'], False)

        retry = attempt('validate', 'A transfer is missing after replay. What blocks reopening?', 'demonstrated',
                        'The journal and ledger disagree. Resolve the discrepancy first. See recovery.md#verify.')
        self.record['attempts'].append(retry)
        self.assertIs(self.saved_status()['complete'], True)

    def test_a_behavior_change_expires_only_its_affected_grades_and_questions(self):
        self.record['objectives'].append(objective('notify', 'Identify who must approve reopening.'))
        unanswered = attempt('notify', 'Whose authorization permits reopening?', 'pending')
        self.record['attempts'] = [backup_answer(), validation_answer(), unanswered]
        first = self.saved_status()
        self.assertCountEqual(['backup', 'validate'], first['mastered'])
        self.assertEqual(['notify'], [row['objective'] for row in first['pending']])

        self.record['revision'] = 'r2'
        self.record['objectives'][1]['revision'] = 'r2'
        self.record['objectives'][2]['revision'] = 'r2'
        revised = self.saved_status()
        self.assertEqual(['backup'], revised['mastered'])
        self.assertCountEqual(['validate', 'notify'], revised['remaining'])
        self.assertEqual(['validate'], revised['critical_remaining'])
        self.assertEqual([], revised['pending'])
        self.assertIs(revised['complete'], False)

    def test_a_single_critical_gap_keeps_a_nearly_perfect_score_below_100(self):
        critical = self.record['objectives'][1]
        ledgers = [objective(f'ledger-{i}', f'Identify a verified snapshot for ledger {i}.') for i in range(199)]
        self.record['objectives'] = [*ledgers, critical]
        self.record['attempts'] = [
            attempt(item['id'], f'Which snapshot recovers {item["id"]}?', 'demonstrated',
                    f'Choose the verified snapshot for {item["id"]}. See recovery.md#choose-snapshot.')
            for item in ledgers
        ]
        self.record['attempts'].append(attempt('validate', 'Is a matching record count sufficient?', 'gap',
                                               'Counts overlook incorrect balances. See recovery.md#verify.'))
        report = self.saved_status()
        self.assertEqual(99, report['score'])
        self.assertEqual(['validate'], report['remaining'])
        self.assertEqual(['validate'], report['critical_remaining'])
        self.assertIs(report['complete'], False)

    def test_an_empty_objective_list_earns_zero_credit(self):
        self.record['objectives'] = []
        report = self.saved_status()
        self.assertEqual([], report['mastered'])
        self.assertEqual(0, report['score'])
        self.assertIs(report['complete'], False)

    def test_repeating_a_question_as_a_new_attempt_is_rejected(self):
        initial = validation_answer()
        initial.update(outcome='gap', basis='The answer omitted journal reconciliation. See recovery.md#verify.')
        repeated = validation_answer()
        repeated['scenario'] = '  ' + repeated['scenario'].replace(' ', '  ') + ' '
        self.record['attempts'] = [initial, repeated]
        self.save()
        self.assert_rejected(r'(?i)duplicate|repeat|reuse|fresh|scenario|question')

    def test_a_grade_for_an_unknown_objective_is_rejected(self):
        row = validation_answer()
        row['objective'] = 'missing-objective'
        self.record['attempts'] = [row]
        self.save()
        self.assert_rejected(r'(?i)objective|unknown|missing-objective')

    def test_a_passing_claim_without_a_basis_is_rejected(self):
        row = validation_answer()
        row['basis'] = '   '
        self.record['attempts'] = [row]
        self.save()
        self.assert_rejected(r'(?i)basis|evidence|reason|ground|answer|justif')

    def test_one_scenario_can_reveal_a_demonstration_and_a_gap_for_different_objectives(self):
        scenario = 'A ledger broke at noon. Which snapshot would you use and how would you verify the result?'
        self.record['attempts'] = [
            attempt('backup', scenario, 'demonstrated',
                    'Use the verified 11:00 snapshot. See recovery.md#choose-snapshot.'),
            attempt('validate', scenario, 'gap', 'The answer skipped reconciliation. See recovery.md#verify.'),
        ]
        self.assertTrue(STATUS.is_file(), f'Missing importable scorer {STATUS}')
        report = load_script(STATUS).status(self.record)
        self.assertEqual(['backup'], report['mastered'])
        self.assertEqual(['validate'], report['remaining'])
        self.assertEqual(['validate'], report['critical_remaining'])
        self.assertEqual(50, report['score'])
        self.assertIs(report['complete'], False)

    def test_an_unrecognized_grade_is_rejected(self):
        row = backup_answer()
        row['outcome'] = 'heard'
        self.record['attempts'] = [row]
        self.save()
        self.assert_rejected(r'(?i)outcome|grade|heard')

    def test_an_unrecognized_importance_is_rejected(self):
        self.record['objectives'][0]['importance'] = 'optional'
        self.save()
        self.assert_rejected(r'(?i)importance|optional|required|critical')

    def test_a_compact_follow_up_date_is_rejected(self):
        self.record['follow_up'] = {'due': '20261219', 'reference': None}
        self.save()
        self.assert_rejected(r'(?i)due|date|20261219')

    def test_an_attempt_map_cannot_replace_the_ordered_history(self):
        self.record['attempts'] = {'backup': backup_answer()}
        self.save()
        self.assert_rejected(r'(?i)attempts|list|array|collection')

    def test_two_criteria_cannot_share_an_objective_id(self):
        self.record['objectives'].append(objective('backup', 'Reject an incomplete snapshot.', 'critical'))
        self.save()
        self.assert_rejected(r'(?i)duplicate|objective|backup')

    def test_another_question_cannot_replace_a_still_pending_one_for_that_objective(self):
        self.record['attempts'] = [
            attempt('validate', 'Which check is required before you reopen the ledger?', 'pending'),
            validation_answer(),
        ]
        self.save()
        self.assert_rejected(r'(?i)pending|unanswered|resume|validate')

    def test_unreadable_json_returns_a_diagnostic(self):
        self.path.write_text('{', encoding='utf-8')
        self.assert_rejected(r'(?i)json|parse|syntax|line|expect|invalid')


if __name__ == '__main__':
    unittest.main()
