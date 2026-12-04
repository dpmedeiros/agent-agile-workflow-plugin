# Start, resume, and complete delivery

## Start or resume a Story or Task

Resolve the [current work record](records.md), inspect the current worktree or change set, then confirm [readiness](approvals.md). Select the next incomplete Task with satisfied dependencies. Update its current state when authorized and follow the project's implementation and verification roles. When resuming, reconcile scope, design, code, and applicable verification evidence before making changes. At handoff, record the branch and worktree when applicable, changed files, blockers, and next action in the project's handoff channel.

## Resolve a Story or Epic

Mark a Task complete after its outcome and checks pass. Compare delivered behavior with the Story's acceptance criteria, including required failure cases, user guidance, and documentation. Present the evidence, tested revision, and remaining gaps to the maintainer. Mark the Story accepted after the criteria pass and the designated owner accepts delivery.

Update parent status using actual delivery evidence. Complete an Epic when every selected required Story is accepted, integration criteria pass, and required blockers are resolved. Record any wider release evidence against its own criteria. Keep deferred extensions visible in their own records and preserve accepted work.

## Deliver a standalone fix

Use the bug report or security finding and check [implementation readiness](approvals.md#check-implementation-readiness) when starting or resuming work. Recheck readiness if the proposed fix widens in scope or impact.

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
