# Review Story documents and check readiness

Use the project's review and approval rules for the work item.

## Check a governed action

Establish enrollment through the project's trusted source. For confirmed unenrolled projects, follow the ordinary procedures without invoking evidence tools or adding records. If enrollment is missing or uncertain, hold the affected action and refer it to the project administrator. Local files cannot establish enrollment.

For an enrolled project, apply these checks in addition to the project's normal requirements.

1. Identify the [transition and its prerequisites](evidence-policy.md#check-a-transition). Obtain a fresh snapshot from the [trusted coordinator](evidence-policy.md#enrollment-and-trust) for that action. Use verified design and implementation records or approved equivalents. For required human decisions, verify explicit intent through a channel the agent cannot use to issue them.
2. Run the [offline check](evidence-policy.md#offline-evaluator-interface) on that snapshot with the same protected validator revision used by the project. Require a valid `eligible` result matching the request and current history. Check the status even on exit zero. Never substitute a proposed validator or a contributor's snapshot.
3. On failure or missing inputs, keep the affected action pending. Report the action, unmet obligation and next owner from the [results](evidence-policy.md#results). Apply only [verified exceptions](evidence-policy.md#exceptions). Continue permitted investigation.
4. Before acting, enforce the project's current permissions and [recording and execution rules](evidence-policy.md#record-and-execute). An offline result grants no authority. Recheck on resume or when relevant inputs change.

## Find governing sources

Identify the work item's scope and dependencies, then read the requirements, design sections, acceptance criteria and approval records that govern it. Follow shared contracts through the affected consumers, including required failure behavior, recovery and user guidance. Fill gaps within the authorized review scope.

## Review current scope

Use the maintainer's review format, the [acceptance criteria](records.md#check-acceptance-coverage) and any required [independent review](delivery.md#required-independent-review). Answer questions already settled by the governing sources and verify their effects. Ask the maintainer to decide open choices that affect the work. Give a recommendation and its consequences. Resolve material findings and reconcile the governing documents at authorized checkpoints before requesting approval.

## Check existing approval

Before relying on approval or changing governing requirements or design, compare the current scope and evidence with what the approver reviewed. If you cannot establish the approved scope, review it again before relying on the approval.

Trace each material change to its affected consumers. Reopen approval for affected behavior immediately under the project's procedure. If the project has no invalidation procedure, [mark it pending](#record-approval) until that scope is explicitly approved again.

Preserve approval and authorization for independently unchanged scope. For enrolled work, apply the [carry-forward conditions](evidence-policy.md#check-a-transition) before reusing either. Use the project's rules for editorial changes and unrelated additions. If invalidation changes a Story's state, [reconcile its work record](records.md#record-and-reconcile-changes). For read-only work, report what needs updating.

## Record approval

For enrolled work, check [design closeout](#check-a-governed-action) before requesting approval. Verify the decision against the exact reviewed scope before recording it.

Keep approval pending until the required review and closeout are complete and the designated approver explicitly approves the current scope. Use the project's designated record, approval fields and evidence rules. Preserve [existing Story and tracker formats](records.md#select-a-template).

The [bundled Markdown Story template](../assets/templates/story.md) records approval of the current scope and design in the `review_status` YAML frontmatter field. A new Story starts at `pending`. Set it to `approved` on explicit approval. Return it to `pending` when a [substantive change invalidates the reviewed scope](#check-existing-approval).

When the project leaves the evidence format open, cite or summarize the approver’s decision and identify the scope or revision reviewed. Use the work item's review section or tracker discussion. In the bundled template, put this evidence under **Review and delivery**, alongside the separate entries for implementation authorization and delivery acceptance.

After recording approval or implementation authorization, [reconcile the Story's state](records.md#record-and-reconcile-changes). Apply [implementation readiness](#check-implementation-readiness) before starting implementation or dispatching someone to write it.

## Check implementation readiness

Apply the [governed action check](#check-a-governed-action) at `start` and again at `production` before production edits. One implementation authorization covers testing within its scope.

Before making or assigning implementation changes, identify the governing work record. For a standalone bug or security fix, use the report or finding as the work record and confirm the expected behavior. Apply the project's review process to the actual change. Verify the required [current-scope approvals](#check-existing-approval), satisfied prerequisites, a feasible implementation and verification approach, and authorization for the proposed action.

When the project allows provisional work, record its explicit authorization, scope, environment and data limits, checks and stopping point. Pause and reassess review and authorization before expanding that scope. Keep formal approval pending and reconcile the provisional result with reviewed scope before presenting it for acceptance.

Apply the project's review requirements to consequential design or implementation decisions. Track design approval, implementation authorization, delivery acceptance, and publication or merge authority separately. One message can grant design approval and implementation authorization when it explicitly grants each. Follow any project rule requiring separate sign-offs. If readiness is incomplete, report the specific prerequisite or decision needed.
