---
name: policy-authoring
description: Propose an engineering evidence policy, draft a new revision or submit it for review. Use for requested changes to evidence requirements or their enforcement, even without a Story.
---

# Author an engineering evidence policy

Stop at the requested step. A blocked delivery alone gives no reason to revise policy. For a check of existing work, use [Agile Workflow's action check](../agile-workflow/references/approvals.md#check-a-governed-action).

## Propose

Read the project's contribution rules and [protected selection](../agile-workflow/references/evidence-policy.md#enrollment-and-trust). Identify the exact sources and their order. For initial adoption, use the existing administrator's trust settings. Reuse a complete shared policy without adding a local file. Identify missing inputs and keep any assumptions explicit.

Apply the [policy rules](../agile-workflow/references/evidence-policy.md#resolve-the-obligations) to the proposed change. When the coordinator supplies comparison snapshots, run the approved validator's [check command](../agile-workflow/references/evidence-policy.md#offline-evaluator-interface) on each snapshot for the same operation. Report the status and reasons for each usable result. Identify the evidence that qualified the action or the requirements that blocked it. Compare the effective requirements and name their sources, conflicts and remaining decisions. Distinguish adverse evidence from an open requirement. Label results unverified when a trusted snapshot or a usable report is missing. A preview makes no edits. Eligibility under a snapshot grants no authority to activate the policy or carry out the operation.

## Write a revision

With write authorization, save a new immutable revision at the project-designated location. Preserve active and historical revisions. Check its identity and governing dependencies against the proposal. Report its location, digest and outstanding checks. Leave the active selection unchanged.

## Submit for review

With submission authorization, follow the project's review process and [requested endpoint](../agile-workflow/references/delivery.md#honor-the-requested-endpoint). Use a review branch and verify the submitted revision. Report the review reference and who must decide under the current rules. Stop at review. Never approve, merge or activate the proposal.
