# Review Story documents and check readiness

Use the project's review and approval rules for the work item.

## Find governing sources

Read the work item's current scope, dependencies, and recorded approvals. Follow its allocated requirements, acceptance criteria, and exact design sections. Trace shared rules and interface contracts that the proposed behavior consumes, including required failure, recovery, and user guidance. Prepare any missing governing material within the authorized review scope. Use only applicable requirements and prerequisites to define what needs review.

## Review current scope

Use the maintainer's chosen review format and complete the project's required review steps. For a required independent review, follow the [independent review procedure](delivery.md#required-independent-review). Identify the behavior awaiting review in the [governing sources](#find-governing-sources) and [check acceptance coverage](records.md#check-acceptance-coverage). Resolve details that the governing requirements already settle. Cite the source, verify the effects, and apply the normal review and verification steps.

Ask the maintainer to decide open choices affecting scope, policy, ownership, security, data effects, compatibility, cost, complexity, or acceptance. Include your recommendation and its consequences. Resolve material findings and bring the governing documents up to date at the project's authorized checkpoints before requesting approval.

## Check existing approval

Before relying on approval or changing a governing requirement or design, compare the current work item and its supporting sources with the scope the approver actually reviewed. If the reviewed scope cannot be established, review that scope again before relying on approval.

When a substantive change affects reviewed behavior or acceptance, trace the consumers of each changed rule. Apply the project's invalidation procedure to affected approvals as soon as the scope changes. If the project has no invalidation procedure, [mark each affected approval pending](#record-approval) until that scope is explicitly approved again. Preserve approval and authorization for independently unchanged scope. Use the project's rules for editorial changes and unrelated additions. When invalidation changes the Story's state, [record and reconcile the change](records.md#record-and-reconcile-changes). For a read-only check, report affected scope and the required approval updates.

## Record approval

Keep approval pending until the required review and closeout are complete and the designated approver explicitly approves the current scope. Use the project's designated record, approval fields and evidence rules. Preserve [existing Story and tracker formats](records.md#select-a-template).

The [bundled Markdown Story template](../assets/templates/story.md) records approval of the current scope and design in the `review_status` YAML frontmatter field. A new Story starts at `pending`. Set it to `approved` on explicit approval. Return it to `pending` when a [substantive change invalidates the reviewed scope](#check-existing-approval).

When the project leaves the evidence format open, cite or summarize the approver’s decision and identify the scope or revision reviewed. Use the work item's review section or tracker discussion. In the bundled template, put this evidence under **Review and delivery**, alongside the separate entries for implementation authorization and delivery acceptance.

After recording approval or implementation authorization, [reconcile the Story's state](records.md#record-and-reconcile-changes). Apply [implementation readiness](#check-implementation-readiness) before starting implementation or dispatching someone to write it.

## Check implementation readiness

Before making or assigning implementation changes, identify the governing work record. For a standalone bug or security fix, use the report or finding as the work record and confirm the expected behavior. Apply the project's review process to the actual change. Verify the required [current-scope approvals](#check-existing-approval), satisfied prerequisites, a feasible implementation and verification approach, and authorization for the proposed action.

When the project allows provisional work, require explicit authorization for a bounded scope. Record the permitted changes, any environment and data limits, the planned checks, and where to pause for another review or authorization. Keep formal approval pending and reconcile the provisional result with the reviewed scope before presenting it for acceptance. For example, if a maintainer authorizes testing an isolated fix against disposable data and it turns out to require a migration, pause before expanding the work. Reassess its review requirements and check readiness for the expanded scope before proceeding.

Apply the project's review requirements to consequential design or implementation decisions. Track design approval, implementation authorization, delivery acceptance, and publication or merge authority separately. One message can grant design approval and implementation authorization when it explicitly grants each. Follow any project rule requiring separate sign-offs. If readiness is incomplete, report the specific prerequisite or decision needed.
