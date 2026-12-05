# Find and maintain work records

## Resolve work

Search the authoritative tracker, plans, and relevant branches for the existing outcome. Look in the parent milestone or investigation for candidates that lack a separate work record. Confirm the owning project, stable identifier, parent, and current scope. Reuse equivalent work and resolve ambiguous ownership before changing any record. Preserve unrelated edits and the destination's visibility.

Allocate identifiers using the project's convention. Check current records and available history for prior assignments, including deleted records and removed Task entries. Keep existing identifiers stable through moves and splits and reserve retired identifiers.

### Default Markdown locations

Use the tracker or location the project designates for each kind of work record. If the project has no established location for a record type, use these Markdown paths relative to the owning repository's root.

| Record | Default location |
| --- | --- |
| Epic | `docs/epics/<epic-id>.md` |
| Story | `docs/stories/<story-id>.md` |
| Feature | A grouping in the parent Epic, when useful |
| Task | The Tasks section of its owning Story |

Link each Story from its Epic. Keep existing records at their established locations unless the user asks to move them.

## Find or record a bug

Search the project's bug tracker for an existing report. For an authorized new report, include expected and actual behavior, reproduction steps, and the affected version and environment. Follow the project's rules for reproduction data. Link the report from the fix when handing it off. Use the report to [assess readiness](approvals.md) for the proposed fix.

## Select a template

When creating an Epic or Story, use the template the user specifies for this request. Otherwise follow the template named in the project's agent or contribution guidance. Choose separately for each record type. If neither specifies a template for that type, use the bundled [Epic template](../assets/templates/epic.md) or [Story template](../assets/templates/story.md).

Read the selected template before drafting. Fill its required sections and replace placeholders. Use the project's field names and approval format for new and existing records. For example, a project that uses a prose approval log keeps that log in place of the bundled template's approval field, even if it has no named Story template. In an issue tracker, map the template to the tracker's fields. Keep an existing record's format unless the user requests a change.

## Define the outcome

| Record | What it owns |
| --- | --- |
| Epic | A finite product or contributor milestone with a selected set of Stories and a finish line. Record their combined acceptance and integration conditions. |
| Feature | An optional grouping for Stories that build a capability. Use the project's hierarchy if it gives Features a separate owner or acceptance rule. |
| Story | One outcome a user or contributor can verify and accept independently once its prerequisites are met. Record observable acceptance criteria, scope boundaries, and links to governing requirements and design. |
| Task | A bounded implementation or verification activity that contributes to a Story. Record its outcome, dependencies, current state, and checks. |

Keep work that jointly delivers one outcome together as Tasks. Keep necessary failure handling, recovery, compatibility, and user guidance in the same outcome. Follow the project's design and checklist conventions for substantive design choices and execution detail.

### Check acceptance coverage

Reuse applicable requirements. Link the exact governing sections and use stable requirement and acceptance IDs where available. Map each in-scope requirement to observable acceptance criteria that cover its full behavior, including required failure and recovery. Resolve coverage gaps before approval and link the planned checks from the project's Task checklist or equivalent.

When a requirements document covers multiple work items or includes deferred scope, also check delivery ownership across the document. Identify the delivering work item or explicit deferral for each requirement clause, including clauses outside the current Story and parts of split requirements. Flag gaps and recheck the affected assignments when the sources, work items, or deferrals change.

## Record and reconcile changes

Keep proposed membership provisional until the scope owner selects it. For an authorized change, update the owning record, parent membership, dependencies, and required indexes. Synchronize configured board summaries and run any project inventory check. Preserve requirements identifiers and completed work evidence across moves. Check [readiness](approvals.md) before treating selected work as implementation-ready.
