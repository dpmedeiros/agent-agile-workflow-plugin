# Explain a capability on demand

A topic such as “retry safety” is enough to start. A named Story or Feature can narrow the scope when supplied. Use the active project and the reader's terms to find relevant interfaces, source and tests. Follow those leads across components when the capability spans several changes. If the evidence supports two materially different meanings, describe the difference and ask which the reader means.

For a current-behavior question, start with one observable example. Trace the significant execution path and explain where its guarantees hold, how failure surfaces and which tests demonstrate it. Cite the revision and relevant files. Stop at the depth the reader requested and take follow-up questions.

When asked how the implementation evolved, trace the relevant paths and symbols through available Git history. Inspect the changes that introduced or altered the behavior. Use design decisions, pull requests and work items as supporting evidence where available. Present the consequential steps in chronological order. For each, explain what changed and cite the revision or document that establishes it. Attribute a reason to the decision only when the evidence supports it. Tie the last step to the current implementation and identify any gap in the surviving history.

Use read-only access to engineering evidence and answer directly in the conversation. Handoff and assessment own changes to learner progress and reminders.
