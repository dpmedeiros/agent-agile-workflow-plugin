# Start, resume, and complete delivery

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

Assign the `administrative-agent` bounded work such as collecting status, updating an authorized tracker record, or checking links and handoff evidence. Specify the affected records, the evidence to use, and any permitted writes.

As the administrative agent, prefer deterministic tools for mechanical actions. For a status or approval update, use the recorded decision and its exact scope. When that update changes a Story's state, [reconcile its folder and references](records.md#record-and-reconcile-changes) within the assignment's permitted writes. Refer consequential engineering or approval decisions to the authorized owner and ambiguous records to the coordinator. Return the records inspected, changes made, evidence and unresolved discrepancies so the coordinator can verify the result.

## Resolve a Story or Epic

Mark a Task complete after its outcome and checks pass. Compare delivered behavior with the Story's acceptance criteria, including required failure cases, user guidance, and documentation. Present the evidence, tested revision, and remaining gaps to the maintainer. Mark the Story accepted after the criteria pass and the designated owner accepts delivery. [Reconcile the Story's folder and references](records.md#record-and-reconcile-changes) when it moves to awaiting acceptance and when it is accepted.

Update parent status using actual delivery evidence. Complete an Epic when every selected required Story is accepted, integration criteria pass, and required blockers are resolved. Record any wider release evidence against its own criteria. Keep deferred extensions visible in their own records and preserve accepted work.

## Deliver a standalone fix

Use the bug report or security finding and check [implementation readiness](approvals.md#check-implementation-readiness) before starting, resuming, or assigning implementation. Recheck readiness if the proposed fix widens in scope or impact.

Verify the reported regression, the expected result, and affected legitimate behavior. At handoff, link the report or finding and record the tested revision, relevant checks and results, and any evidence gaps. Follow the project's rules for updating the work record and reporting evidence.

## Verify availability before handoff

When a project tracks feature availability, update affected claims and link the implementation and verification evidence. Record the tested revision and results in the linked review or verification record. Describe what users can do at the tested revision. When a feature and its status entry ship together, use wording that stays accurate after merge. Name a separate branch when readers need it to use the feature.

For a claim about the default branch, verify the current remote tip. With stacked changes, trace delivery through the parent change into the default branch and check that the implementation commit is an ancestor of that tip. If a squash replaced the original commit IDs, compare the landed changes with the intended implementation and verify the behavior at the current tip.


## Before a documentation push

Use the project's documentation checker when it provides one. Otherwise, before an authorized push, run the [bundled checker](../scripts/doc_checker.py) with `status --base REF --head REF` from the worktree. Use the outgoing commit and the current remote commit for the target ref. Omit `--base` for a new ref, which checks the whole candidate.

Inspect the project's push rules before making an offer. An existing hook may already check documentation. If `checkable_paths` is nonempty and this worktree has neither a managed checker nor a recorded offer, offer the portable local Markdown check. Explain that the check reads the outgoing Git objects and reports local link or anchor findings.

- For a one-off run, use `check` with the same `--base` and `--head` arguments.
- If `can_install` is true, also offer automatic review. Run `install` only if the user chooses it. This adds a native Git pre-push hook to an available private hooks directory. Preserve existing hooks and their configuration.

After making the offer, run `mark-offered` when local metadata writes are authorized. Apply the project's push rules whether the user accepts or declines. The offer grants no permission to publish.
