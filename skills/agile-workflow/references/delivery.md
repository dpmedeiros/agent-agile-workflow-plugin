# Start, resume, and complete delivery

## Start or resume a Story or Task

Resolve the [current work record](records.md), inspect the current worktree or change set, then confirm [readiness](approvals.md). Select the next incomplete Task with satisfied dependencies. Update its current state when authorized and follow the project's implementation and verification roles. When resuming, reconcile scope, design, code, and applicable verification evidence before making changes. Record current blockers and the next action in the project's handoff channel.

## Resolve a Story or Epic

Mark a Task complete after its outcome and checks pass. Compare delivered behavior with the Story's acceptance criteria, including required failure cases, user guidance, and documentation. Present the evidence, tested revision, and remaining gaps to the maintainer. Mark the Story accepted after the criteria pass and the designated owner accepts delivery.

Update parent status using actual delivery evidence. Complete an Epic when every selected required Story is accepted, integration criteria pass, and required blockers are resolved. Keep deferred extensions visible in their own records and preserve accepted work.

## Verify availability before handoff

When a project tracks feature availability, update affected claims and link the implementation and verification evidence. For a claim about a proposed change, describe behavior available at the tested revision and identify the branch where users need it. For a claim about the default branch, verify its current tip. With stacked changes, trace delivery through the parent change into the default branch. If a squash replaced the original commit IDs, compare the landed behavior with the intended change and verify it at the current tip.
