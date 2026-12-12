# Assess retained understanding

For a Story or Feature, check the delivery decision in the work record. For `assessment topic:<agreed topic>`, use the named capability. Resume from the participating learner's [private record](record.md#locate-the-learners-record) when available. If their assessment history is missing, [start from current evidence](#start-from-current-evidence).

For `assessment project` or its reminder, [select this learner's due project work](project-session.md#select-and-checkpoint-due-practice). For a scoped callback, verify its recipient, scope and due date. On every assessment [check for relevant changes](#reassess-after-a-change) before resuming a saved question or relying on a previous perfect score. Then [read the current score](record.md#read-the-score).

## Start from current evidence

For an explicit assessment, inspect the current implementation and tests at an identifiable revision. Use the approved design and accepted Story criteria where available. Select a few observable objectives and mark critical invariants. For a named capability, follow its source and tests directly. If Story acceptance is pending or unverifiable, assess the capability as a private topic and leave its delivery decision with the owner.

Start fresh practice with `walkthrough: unrecorded`, the actual evidence revision, empty attempts and a null follow-up. Prior scores, assessment dates, questions and reminder details are unknown. Use the current revision as the starting point for future comparisons. Explain that this score starts at zero. Invite revisions to the objectives and ask the first open-ended scenario in the same turn. Wait for the learner’s reasoning before sharing an explanation. A requested [refresher](refresher.md) can be given directly from the same sources.

Save new progress only in a verified private location. Otherwise keep the exercise in the conversation and tell the learner that progress is session-only. Use fresh answers to establish mastery. An existing `open` walkthrough keeps its checkpoint and delivery prerequisites. [Arrange follow-up](record.md#arrange-a-follow-up) only within the learner's current agreement.

## Practice a mastered topic again

If the learner explicitly requests another check of a mastered topic, agree which objectives they want to practice. After checking for changes, save a fresh `pending` scenario for each selected mastered objective at its applicable revision. Reuse an existing current question when present. Earlier grades and unrelated credit stay in the same personal topic record. For a scheduled check, leave these questions pending until the agreed session.

## Run a short session

Use at most three short questions or about ten minutes per sitting, whichever comes first. Honor a smaller budget. Ask one question at a time, each with a single decision or reasoning task. Pause sooner when the learner asks, appears tired or needs a longer discussion. Save their place and any partial reasoning with the pending question. Leave unsampled objectives ungraded.

1. Resume an unanswered current question from `pending`. Otherwise choose an objective from `remaining`, prioritizing critical gaps. Ask the learner to trace a path, diagnose a failure or predict the effect of a change. Use a materially different scenario from earlier attempts. One scenario can cover related objectives if each gets its own evidence and grade.
2. Save the question as `pending` before presenting it. Wait for the owner's explanation before revealing the answer or any hints. Let them pause or reschedule.
3. Check the reasoning against the objective's criterion and the approved design, source and tests at the applicable revision. Accept technically equivalent explanations. On conflicting evidence, revisit the implementation with the owner and route consequential discrepancies through the engineering workflow.
4. Fill in the pending row. Award `demonstrated` when the answer explains or predicts the required behavior correctly. For `gap`, summarize what the owner understood and the missing reasoning. Show where the implementation enforces the rule and how to investigate it. Reassess that concept later with a fresh scenario.
5. Invite a grading challenge. Open the cited evidence and explain the decision. If it changes, correct the original grade and preserve the old grade and reason in the learner's local history. Recompute coverage after each graded answer. Let the learner choose another question or a later session.

Report strengths and gaps by objective with supporting evidence. Give the cumulative count and percentage across the full agreed scope. If any objective remains open, use the learner's [agreed follow-up](record.md#arrange-a-follow-up) for those gaps.

At full mastery, record a dated **knowledge transfer complete** outcome with the revision, count and evidence in the learner's local history. For `unrecorded` practice, identify it as mastery demonstrated in this fresh assessment. Stop asking that learner questions for this scope. For an enrolled scope, [reconcile the other project work](project-session.md#select-and-checkpoint-due-practice). For a separately agreed scope-only appointment, [close its reminder](record.md#arrange-a-follow-up) and report any pending cancellation.

## Surface changed knowledge at delivery

Before asking the owner to accept a Story or fix, trace the tested changes to the mechanisms and expectations taught in earlier handoffs. Compare the diff and governing design with the source and tests cited by relevant Story or Feature objectives, including those from other Stories. Check only the participating owner's private records for those scopes and any known related practice topic. Check even when the owner previously reached 100% and every reminder has closed. If the earlier expectations still hold, continue the regular delivery closeout.

Show the owner which earlier expectation the candidate changes, its consequence and the source or test that demonstrates it. Tell them privately which objectives would need reassessment and which would retain credit. If you cannot identify a matching personal record, explain the consequential change and offer [practice from current evidence](#start-from-current-evidence).

Offer a focused refresher and a fresh assessment scenario for the affected objectives at delivery or later. The owner may decline or defer practice independently of their delivery decision. While the candidate awaits acceptance, describe its effect on mastery as a preview. Once the change is accepted or delivered under the project's rules, update the affected shared objective definitions and evidence revisions. Agree replacements or retirement with the scope owner. Apply [selective reassessment](#reassess-after-a-change) in the participating owner's private record. If the walkthrough already explained the change, confirm coverage and readiness with the owner before proceeding to their new scenario. [Arrange a later session](record.md#arrange-a-follow-up) only when agreed.

If the owner defers or rejects a candidate that has yet to ship, retain the delivered baseline and its mastery evidence. Other contributors reconcile shared changes at their next private session.

## Reassess after a change

At assessment, compare the learner’s last assessed evidence with the current delivered source, design and tests. For an initial assessment, use the recorded walkthrough, refresher or fresh practice baseline. For a topic, trace its saved source locators directly through project history. Check for changes to the mechanism the learner maintains as well as changes a user can observe. An unrelated commit or editorial change keeps its existing credit and pending question. If an apparent material change cannot be verified, identify the missing evidence and pause the affected question and mastery decision.

For an affected objective, save the learner’s prior evidence revision in `refresh_from` and the new evidence revision in `revision`. Keep earlier attempts as history. If the target changes again before the learner returns, retain the original `refresh_from` and update the target. Add new required objectives as untested. Move retired objectives and attempts into private history with the reason. Update the implementation revision and record any reopening locally. Preserve the project's delivery decision.

[Explain the changed behavior](refresher.md#explain-a-change-during-assessment) before resuming ordinary recall. The marker persists if the learner is absent or pauses. When they have discussed the change and are ready, record the date and both revisions locally and clear `refresh_from` for the topics covered. Then ask a fresh scenario that exercises the updated mechanism at its current revision. Keep unanswered historical questions at their original revisions.
