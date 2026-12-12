# Assess retained understanding

Confirm delivery acceptance in the work record. Load the participating learner's [private handoff record and current score](record.md). Compare the delivered behavior and current shared objectives with the recorded revisions. [Recheck affected objectives](#reassess-after-a-change) when they change. When a reminder fires, verify its learner and scope and check that an assessment is still due before asking a question.

## Run a short session

1. Resume an unanswered current question from `pending`. Otherwise choose an objective from `remaining`, prioritizing critical gaps. Ask the owner to trace a path, diagnose a failure or predict the effect of a change. Use a materially different scenario from earlier attempts. One scenario can cover related objectives if each gets its own evidence and grade.
2. Save the question as `pending` before presenting it. Wait for the owner's explanation before revealing the answer or any hints. Let them pause or reschedule.
3. Check the reasoning against the objective's criterion and the approved design, source and tests at the applicable revision. Accept technically equivalent explanations. On conflicting evidence, revisit the implementation with the owner and route consequential discrepancies through the engineering workflow.
4. Fill in the pending row. Award `demonstrated` when the answer explains or predicts the required behavior correctly. For `gap`, summarize what the owner understood and the missing reasoning. Show where the implementation enforces the rule and how to investigate it. Reassess that concept later with a fresh scenario.
5. Invite a grading challenge. Open the cited evidence and explain the decision. If it changes, correct the original grade and preserve the old grade and reason in the learner's local history. Recompute coverage after each graded answer. Let the learner choose another question or a later session.

Report strengths and gaps by objective with supporting evidence. Give the cumulative count and percentage across the full agreed scope. If any objective remains open, [arrange the next session](record.md#arrange-a-follow-up) for those gaps.

At full mastery, record a dated **knowledge transfer complete** outcome with the revision, count and evidence in the learner's local history. Stop asking that learner questions for this scope. Close their [outstanding reminder](record.md#arrange-a-follow-up) and report any pending cancellation separately.

## Reassess after a change

At Story or fix delivery, use the delivered diff, change record and tests to compare the behavior with the shared criteria. Update the revision and evidence for each affected objective. Agree material replacements or retirement with the scope owner. An editorial change can keep its objective revision. This shared update requires access only to the project records.

On this learner's next session, match objective IDs and compare their applicable revisions. Carry forward unchanged evidence. Update affected objective revisions so their earlier grades and pending questions become historical. Add new required objectives as untested. Move retired objectives and their attempts to the learner's local history with the reason. Update the implementation revision and recompute coverage. For gaps in a previously completed handoff, record the reopening and arrange a short assessment for the affected objectives. Each other contributor reconciles their own progress when they return. Preserve the delivery decision unless the project's engineering process separately reopens delivery.
