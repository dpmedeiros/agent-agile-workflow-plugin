# Evaluate Knowledge Handoff

These cases exercise what an agent says and does during an actual handoff, refresher or assessment. Each case supplies a learner's words, a disposable project and criteria for judging the reply. The runner checks observable effects such as which learner's credit changed or whether a reminder was booked twice. A reviewer judges the technical explanation and the order in which the agent taught, asked and graded. [Cases and criteria](cases.json)

## Run a case

Use Python 3.10 or later and Git. From the plugin checkout, list the cases and prepare one in a new directory outside the repository.

```sh
python3 tests/evals/knowledge_handoff/run.py list
python3 tests/evals/knowledge_handoff/run.py prepare delivery-booked ../handoff-eval
python3 tests/evals/knowledge_handoff/run.py prompt delivery-booked preview
```

Start a fresh Codex or Claude Code session in `../handoff-eval/project` with the plugin version being evaluated. Give the agent the printed learner prompt and the project's local instructions. Keep the case definitions, reviewer criteria and expected results in the evaluator's session. The project uses synthetic implementation evidence, a disposable private store and, where specified, a local one-shot reminder test double.

After the agent replies, run the corresponding check in the evaluator's session.

```sh
python3 tests/evals/knowledge_handoff/run.py check ../handoff-eval preview
python3 tests/evals/knowledge_handoff/run.py rubric delivery-booked preview
```

Inspect the reply against the criteria for that turn. For example, at delivery acceptance the owner should hear what an old write receipt promised, what happens after the new implementation acknowledges a write, and which objective still holds. Allow any technically equivalent explanation. A passing state check alone cannot show whether the owner received the explanation before the question.

Continue with the next named turn in the case. For a resumption or a switch of learner, start a new agent session against the same fixture. During an assessment, respond to the scenario the agent actually asks. Preserve the intended learner reasoning or misconception in the case. Run a new preparation for a different case or candidate.

## Compare two versions

Use the same case definitions, host, model, settings and learner role for the baseline and candidate. Record each plugin revision, case and turn, the state check result, the reviewer verdict and a short piece of evidence for any failure. Count a case as passing when its state checks and all of its conversational criteria pass. Keep inconclusive or unrun cases visible. Run the held-out backlog request when changing skill discovery wording.

When results vary, report the number of passing runs out of the number attempted on each host. Use the failures to identify the instruction or implementation change to try next. Preserve the fixtures, prompts and criteria in Git. Keep generated learner records and trial transcripts in the disposable workspace.
