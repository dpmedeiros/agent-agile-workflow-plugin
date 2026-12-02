# Find and maintain work records

## Resolve work

Search the authoritative tracker, plans, and relevant branches for the existing outcome. Confirm the owning project, stable identifier, parent, and current scope. Reuse equivalent work and resolve ambiguous ownership before changing any record. Preserve unrelated edits and the destination's visibility.

If the project lacks an established layout, use the tracker or repository location the maintainer designates. For a project without a tracker, repository Markdown can hold one Epic or Story per record and Tasks on their owning Story. Allocate identifiers using the project's convention. Check current records and available history for prior assignments and keep existing identifiers stable through moves and splits.

## Define the outcome

| Record | What it owns |
| --- | --- |
| Epic | A finite product or contributor milestone with a selected set of Stories and a finish line. Record their combined acceptance and integration conditions. |
| Feature | An optional grouping for Stories that build a capability. Use the project's hierarchy if it gives Features a separate owner or acceptance rule. |
| Story | One outcome a user or contributor can verify and accept independently once its prerequisites are met. Record observable acceptance criteria, scope boundaries, and links to governing requirements and design. |
| Task | A bounded implementation or verification activity that contributes to a Story. Record its outcome, dependencies, current state, and checks. |

Keep work that jointly delivers one outcome together as Tasks. Keep necessary failure handling, recovery, compatibility, and user guidance in the same outcome. Follow the project's design and checklist conventions for substantive design choices and execution detail.

## Record and reconcile changes

Keep proposed membership provisional until the scope owner selects it. For an authorized change, update the owning record, parent membership, dependencies, and required indexes. Synchronize configured board summaries and run any project inventory check. Preserve requirements identifiers and completed work evidence across moves. Check [readiness](approvals.md) before treating selected work as implementation-ready.
