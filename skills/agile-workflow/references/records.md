# Find and maintain work records

## Resolve work

Search the authoritative tracker, plans, and relevant branches for the existing outcome. Look in the parent milestone or investigation for candidates that lack a separate work record. Confirm the owning project, stable identifier, parent, and current scope. Reuse equivalent work and resolve ambiguous ownership before changing any record. Preserve unrelated edits and the destination's visibility.

Allocate identifiers using the project's convention. Check current records and available history for prior assignments, including deleted records and removed Task entries. Keep existing identifiers stable through moves and splits and reserve retired identifiers.

### Default Markdown locations

Use the tracker or location the project designates for each kind of work record. If the project has no established location for a record type, use these Markdown paths relative to the owning repository's root.

| Record | Default location |
| --- | --- |
| Epic | `docs/epics/<epic-id>.md` |
| Story | `docs/stories/<state>/<story-id>/<story-id>.md` |
| Feature | A grouping in the parent Epic, when useful |
| Task | The Tasks section of its owning Story |

Link each Story from its Epic.

## Story folders by state

Use the project's folder names and transition rules where it groups Markdown Stories by state. Use the default below when starting without an established Story layout or when the project adopts it. If the project uses fixed Story paths or an issue tracker, record the state through that workflow.

Choose the folder using the recorded decisions and evidence for the current scope. An explicit withdrawal or deferral takes precedence over earlier progress. When a Story reopens, place it according to the current work and preserve its earlier acceptance evidence.

| Folder | When to use it |
| --- | --- |
| `planning` | The Story is being scoped or reviewed, or has yet to meet the conditions to start. Return it here if approval is invalidated and work must pause for renewed approval. |
| `backlog` | The scope owner has deferred the Story. |
| `ready` | The Story is selected for delivery, meets [implementation readiness](approvals.md#check-implementation-readiness), and work is waiting to start. |
| `in-progress` | Authorized work has started, including bounded provisional work. Record a Task blocker in the Story and keep it here while the work remains active. |
| `awaiting-acceptance` | The acceptance checks passed and the evidence has been presented to the designated owner. Return to `in-progress` when authorized fixes are underway. |
| `accepted` | The designated owner accepted delivery against the Story's criteria. |
| `withdrawn` | The scope owner withdrew the Story and the project retains its record. |

### Move a Story

1. Before editing the Story, find its current record by ID and determine the destination from the authorized state change. If you find duplicate records or an occupied destination, report the paths and resolve the conflict before moving.
2. Move the entire Story directory, including its review material and supporting files, as part of recording the state change. In a project adopting the default layout, move a legacy standalone Story file into its Story directory on its next state change. Keep the Story ID and recorded evidence. If the Story is already at the correct path, update its record there.
3. Find references to the old path and update them. Fix links from moved files to targets outside the Story directory and verify they still reach the intended files and anchors. Keep revision-pinned evidence links. Report any references you could not update.

## Find or record a bug

Search the authoritative bug tracker. Compare suspected duplicates by what triggers the failure and what should happen. Reuse a matching report and add new reproduction evidence there when authorized. For a new report, record expected and actual outcomes, reproduction steps, and the affected version and environment. Follow the project's rules for reproduction data. Use the report to [assess the fix's readiness](approvals.md), then link it from the handoff.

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

When establishing or changing scope across work items, check delivery ownership across the requirements document. Reuse verified clause allocations on a status-only edit while their governing revisions and assignments still match. Identify the delivering work item or explicit deferral for each requirement clause, including clauses outside the current Story and parts of split requirements. Flag gaps and recheck the affected assignments when the sources, work items, or deferrals change.

## Record and reconcile changes

Before advancing a record through a [governed action](approvals.md#check-a-governed-action), verify that transition. For enrolled work, link the [verified sources](evidence-policy.md#use-native-evidence) and decision in the existing record where authorized. Follow the [retention and disclosure rules](evidence-policy.md#record-and-execute) for each audience. Preserve earlier outcomes when recording a correction or reopening work. Keep private evidence locations out of public records and board summaries.

Keep proposed membership provisional until the scope owner selects it. For an authorized change that creates a Story or changes its state, use the [Story folder rules](#story-folders-by-state) to check the destination before writing. Update the owning record, preserving requirements identifiers and completed work evidence.

Reconcile the parent Epic, dependencies, indexes, and configured board summaries. Run any project inventory check. When a Story moves, verify its references point to the new path and run any project link check. Check [readiness](approvals.md#check-implementation-readiness) before treating selected work as implementation-ready.
