# Start, resume, and complete delivery

## Honor the requested endpoint

For each [governed action](approvals.md#check-a-governed-action), check only the requested endpoint and its prerequisites. Draft, merge and publication decisions each have their own scope. Check `deploy` separately for the target environment. Where external protection is required, verify that the [protected executor](evidence-policy.md#record-and-execute) enforces current conditions. Verify what actually happened. On interruption, reconcile the operation and destination before considering a retry.

Carry the authorized endpoint into each helper and handoff. A commit request ends at the local commit. A branch push ends at the named remote ref. Opening a draft PR authorizes its required commit and push and ends at the draft. A CI-monitoring request ends at the requested check result. Select a full publication workflow only when requested. Apply the project’s publication window and approval rules, including any required consent for the exact revision before landing.

## Start or resume a Story or Task

The invoking agent coordinates delivery. Resolve the [current work record](records.md) and inspect the worktree or change set. Select incomplete Tasks with satisfied dependencies and verify the authority and prerequisites for each assignment. Proceed with design or read-only review while implementation approval is pending when the project's rules authorize that work. Check [implementation readiness](approvals.md#check-implementation-readiness) for the current scope before making or assigning implementation changes. Update Task state when authorized. When starting or resuming work changes the Story's state, [record and reconcile the change](records.md#record-and-reconcile-changes).

### Assign work

- Schedule Tasks in dependency order. Run ready design, implementation, or review work in parallel up to the available capacity the work can use. Route required independent reviews through the [project's independent review procedure](#required-independent-review). Give concurrent writers separate worktrees or equivalent isolated checkouts and disjoint write ownership. Sequence overlapping edits and agree on shared contracts before dependent work starts.
- Give each worker the Task, authorized scope and writes, governing sources, starting revision, branch or worktree, required checks, and completion evidence. Verify each assigned checkout against its starting revision before edits. When the worker cannot load the owning skill, supply its relevant instructions from a trusted revision. Agree on who owns integration and where the worker returns results.
- Follow the project's implementation procedure within each assignment. Where configured, Independent Implementation sequences test writing, implementation and fixes and returns revision-bound verification. The delivery coordinator owns workstream readiness, dependencies, and state.

### Resume and integrate

- At handoff, record the branch and worktree when applicable, starting and resulting revisions or digests, changed files, checks and results, blockers, and next action. Read back the actual change set and check that it fits the assignment and the reported evidence refers to it.
- When resuming, reconcile the work record, scope, design, actual checkout and applicable checks. Preserve uncommitted work. If the starting state changed, determine which assumptions and checks still apply before reassigning or integrating.
- Integrate in dependency order under the project's rules. Reconcile shared contracts, rerun checks affected by the combined changes, and obtain required integration reviews on the resulting candidate. Apply the [independent review receipt rule](#required-independent-review) when the project requires independent review. Follow the [approval rules](approvals.md) for implementation authorization, acceptance, and publication.

### Required independent review

Use the project's configured independent review procedure to select and qualify the runner. Close the review prerequisite only after verifying a passing receipt from that runner that meets the procedure and identifies the exact candidate. Keep the prerequisite pending if a qualifying runner or receipt is unavailable.

## Administrative work

Use deterministic tools such as tracker commands or project scripts for routine lookups and updates. Run small tasks directly. When a batch warrants delegation, use a regular subagent and tell it which records to inspect, which evidence to use, and which writes are permitted.

Use the recorded decision and its exact scope when updating a status or approval. If a decision changes a Story’s state, [reconcile its folder and references](records.md#record-and-reconcile-changes) within the permitted writes. The authorized owner makes engineering and approval decisions. The coordinator resolves ambiguous records and verifies the subagent’s result. Return the records inspected, the changes made, their evidence and any unresolved discrepancies.

## Resolve a Story or Epic

For enrolled Stories and standalone fixes, [check the combined candidate](approvals.md#check-a-governed-action) at `present`. Use one delivery conversation. When Knowledge Handoff is selected, reference the owner's verified answer to its delivery question. Keep personal assessment history private. Recheck at `accept` before recording acceptance.

For enrolled work, require separate acceptance and publication confirmations by default. Combine them only when the effective policy explicitly allows the pair and the same authorized human explicitly grants both after presentation. Verify each grant independently and honor mandatory separation. The owner may accept without publishing.

Mark a Task complete after its outcome and checks pass. Compare delivered behavior with the Story's acceptance criteria, including required failure cases, user guidance, and documentation. Present the evidence, tested revision, and remaining gaps to the maintainer. Offer the [Knowledge Handoff walkthrough](../../knowledge-handoff/SKILL.md). Before the designated owner decides, [surface changes to earlier knowledge](../../knowledge-handoff/references/assessment.md#surface-changed-knowledge-at-delivery) and offer focused reassessment where relevant. Use the handoff closeout when the criteria pass and the owner accepts. [Reconcile the Story's folder and references](records.md#record-and-reconcile-changes) when it moves to awaiting acceptance and when it is accepted.

Update parent status using actual delivery evidence. Complete an Epic when every selected required Story is accepted, integration criteria pass, and required blockers are resolved. Record any wider release evidence against its own criteria. Keep deferred extensions visible in their own records and preserve accepted work.

## Deliver a standalone fix

Apply the same [presentation and acceptance checks](#resolve-a-story-or-epic) to an enrolled fix.

Use the bug report or security finding and check [implementation readiness](approvals.md#check-implementation-readiness) before starting, resuming, or assigning implementation. Recheck readiness if the proposed fix widens in scope or impact.

Verify the reported regression, the expected result, and affected legitimate behavior. At handoff, link the report or finding and record the tested revision, relevant checks and results, and any evidence gaps. Before the owner accepts the fix, [surface changes to earlier knowledge](../../knowledge-handoff/references/assessment.md#surface-changed-knowledge-at-delivery). Follow the project's rules for updating the work record and reporting evidence.

## Verify availability before handoff

When a project tracks feature availability, update affected claims and link the implementation and verification evidence. Record the tested revision and results in the linked review or verification record. Describe what users can do at the tested revision. When a feature and its status entry ship together, use wording that stays accurate after merge. Name a separate branch when readers need it to use the feature.

For a claim about the default branch, verify the current remote tip. With stacked changes, trace delivery through the parent change into the default branch and check that the implementation commit is an ancestor of that tip. If a squash replaced the original commit IDs, compare the landed changes with the intended implementation and verify the behavior at the current tip.

## Before a documentation push

Use the project’s configured documentation checks. If none are configured, run the bundled `scripts/doc_checker.py` with Python 3.10 or later from the project worktree. Use `check` for staged edits or `check --base <base> --head <candidate>` for a committed range. Check links from other documents when moving targets. Run the check directly or through the existing hook. Install the bundled hook only when the user opts in and the worktree has no conflicting hook configuration.
