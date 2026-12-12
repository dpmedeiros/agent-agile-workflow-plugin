# Walk through the delivery

Offer the walkthrough to the designated owner when the delivery evidence is ready. Reuse current acceptance evidence and topics this learner has already covered. Start another contributor from their own checkpoint. The project’s implementation, test and review results supply the evidence.

Start with the user’s goal and one observable outcome. Trace it through the delivered code. For a small UI change, the event handler and a regression test may explain the entire change. For concurrent storage, follow a competing write through the coordination mechanism and its failure path.

Follow the owner's questions. Open a file or test on request. Invite them to challenge an implementation choice or try a different scenario. Spend the most time on the mechanisms they will need to maintain.

- Trace the request across components and subsystem interfaces. Explain the algorithms and data structures it uses.
- Explain the tradeoffs settled by the approved design and the consequential choices the implementer made. Identify assumptions and the evidence for each.
- Show how the implementation handles failures and how an operator would diagnose them. Describe its limitations and the risks of changing the behavior. Cite the tests supporting each important guarantee and identify behavior that still needs verification.

Pause between topics. On interruption save the next topic and links to open concerns in the [learner's private record](record.md). Resume from that checkpoint at the verified revision.

Route a defect through [bug intake](../../agile-workflow/references/records.md#find-or-record-a-bug). Take an unresolved architectural question or undocumented consequential decision to the design owner. Update the authoritative design at the authorized checkpoint and apply the project's [review and approval procedure](../../agile-workflow/references/approvals.md#check-existing-approval). Record the outcome or link the tracked concern. A finding that breaks an acceptance criterion still needs resolution before delivery acceptance.

## Agree on ownership objectives

Let the owner explicitly say when the walkthrough is complete. Save that decision. Then ask what they would need to reason through during an incident or a change. Propose a small set of observable criteria grounded in the delivery. For example, “Trace how a retry finds the prior result and explain what prevents a second write.” Mark a must-preserve invariant `critical` and other necessary understanding `required`. Keep incidental names and readily discoverable constants out of the criteria.

Invite revisions or consolidation. In the shared Story record each agreed objective's stable ID, criterion, importance, evidence locator and applicable revision. If related Stories share a mechanism, link to an existing objective whose scope and evidence still apply. Keep a contributor's personal practice goals in their own record.

## Return to delivery acceptance

Present the walkthrough completion, objectives and linked engineering concerns alongside the delivery evidence. Before asking for the owner's decision, [surface changed knowledge from earlier deliveries](assessment.md#surface-changed-knowledge-at-delivery) and present any offer of focused reassessment. Discuss timing and ask the designated owner for their explicit delivery decision. If they defer or decline delivery, save the private checkpoint and wait. Once they accept, [arrange the first assessment](record.md#arrange-a-follow-up) from the actual acceptance date. Include the Story in the owner's [project session](project-session.md#enroll-an-agreed-follow-up) when follow-up is agreed. Record the walkthrough completion and whether follow-up was arranged or documented as unscheduled at the [existing Story transition](../../agile-workflow/references/delivery.md#resolve-a-story-or-epic). The accepted Story can close while the owner practices.

For a later contributor, use the accepted Story's objectives and evidence. Have the learner explicitly finish their walkthrough and agree on the objectives that apply. Arrange their first assessment from that walkthrough date. Preserve the existing delivery decision.
