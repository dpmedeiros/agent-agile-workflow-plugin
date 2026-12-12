# Explain a capability on demand

A topic such as “retry safety” is enough to start, even when the reader's assessment record is missing. A named Story or Feature can narrow the scope. Use the active project and the reader's terms to find relevant interfaces, source and tests. Follow those leads across components when the capability spans several changes. If the evidence supports two materially different meanings, describe the difference and ask which the reader means.

For a current-behavior question, start with one observable example. Trace the significant execution path and explain where its guarantees hold, how failure surfaces and which tests demonstrate it. Cite the revision and relevant files. Stop at the depth the reader requested and take follow-up questions.

When asked how the implementation evolved, trace the relevant paths and symbols through available Git history. Inspect the changes that introduced or altered the behavior. Use design decisions, pull requests and work items as supporting evidence where available. Present the consequential steps in chronological order. For each, explain what changed and cite the revision or document that establishes it. Attribute a reason to the decision only when the evidence supports it. Tie the last step to the current implementation and identify any gap in the surviving history.

## Explain a change during assessment

Use the learner's prior and current evidence to show what their old explanation would predict and what happens now. Trace the changed path in source or tests and explain its operational or maintenance consequence. Invite questions about the change. When the learner is ready, return to the assessment already in progress.

## Offer a later assessment

Answer the standalone refresher first using read-only engineering evidence. Offer one optional follow-up, for example “Would you like to practice a retry in a project session in a few days?” If the learner declines or moves on, end the refresher there. A request for the explanation alone needs no learner identity and creates no progress record or reminder.

When the learner opts in, honor timing or consent already given in their request. Agree on a short topic name and a few source-backed criteria worth retaining. Locate the learner’s [private record](record.md#locate-the-learners-record) under `topic:<agreed topic>` even when a Story supplied evidence. For a new topic, record the completed refresher as the learning baseline with its date, agreed objectives, source locators and actual evidence revision.

For an existing topic, [compare the learner’s evidence](assessment.md#reassess-after-a-change) before updating their baseline. A refresher just completed may already cover an identified change. Confirm that coverage with the learner. For objectives they want to [practice again](assessment.md#practice-a-mastered-topic-again), prepare the new attempt in the same private record.

[Arrange the agreed follow-up](record.md#arrange-a-follow-up) with the learner's other enrolled work in their [project session](project-session.md#enroll-an-agreed-follow-up). Give them `assessment project` for that session. They can also practice the topic directly with `assessment topic:retry safety`.

For a manual date with no booking, confirm both the notification and session status in the reply. Use the learner's date and invocation. For example, “I saved December 15 for manual practice. No notification or automatic session is scheduled. To start that day, ask ‘Use Knowledge Handoff, assessment topic:retry safety.’”
