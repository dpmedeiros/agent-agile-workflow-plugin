# Agile Workflow user guide

Use this guide after [installing Agile Workflow](README.md#install). It follows an example team from planning its first report export to deciding whether to accept it. Substitute your own outcome and work item IDs.

## Tell Agile Workflow where your project keeps work

A team starting out can keep its plans in the same Git repository as the code. In the default layout, an **Epic** groups Stories around a milestone, a **Story** records an outcome someone can verify and accept, and **Tasks** are the steps needed to deliver that Story.

| What you’re recording | Default location | Example |
| --- | --- | --- |
| Epic | `docs/epics/<epic-id>.md` | `docs/epics/EXP.md` |
| Story | `docs/stories/<state>/<story-id>/<story-id>.md` | `docs/stories/planning/EXP-1/EXP-1.md` |
| Tasks | The Tasks section of the Story | Add the export command and verify its output |

If you already use an issue system, tell Agile Workflow which project, issues and status rules to use. Give it access through your usual tools and name the records the agent should read or edit.

**Example prompt** · Use an existing project

> Use Agile Workflow to review report exports in our Jira project. Start with EXP-1 and the linked milestone. Use CONTRIBUTING.md for our approval rules. Tell me what is ready and leave the issues as they are.

### Save project conventions for future sessions

Put recurring instructions in the project’s agent guidance, such as `AGENTS.md` if your agent reads it. You can point that file to the contribution guide that already owns the rules. Specify where each type of work record lives, who can approve scope or authorize implementation, and who accepts delivery. When an issue system tracks release status, name where and when to record it.

For example, a team that keeps Markdown Stories under a custom folder can add these instructions to its project guidance. Replace the file paths and people with your team’s choices.

```markdown
Use docs/plan/epics/<epic-id>.md for Epics.
Use docs/plan/stories/<state>/<story-id>/<story-id>.md for Stories.
Link each Story from its Epic and keep Tasks in the Story.
Keep the default Agile Workflow state names except use queued for
ready and shipped for accepted. Move the whole Story directory.
Move to queued once the maintainer approves the scope, explicitly
authorizes implementation, and the other start prerequisites are met.
Move to shipped only when the product owner accepts the delivery.
Use docs/templates/epic.md and docs/templates/story.md as our templates.
```

The default Story template can fill in for a template you haven’t chosen. You can override the Epic and Story templates independently. Put the paths in your project guidance for repeated use or give them in a single request.

**Example prompt** · Try a custom layout for one plan

> Read the planning conventions in AGENTS.md. Show where you would put Epic EXP and its first two Stories, and which templates you would use. Check for existing records before proposing IDs. Leave files untouched.

### See where a Markdown Story belongs

| State folder | When the Story belongs there |
| --- | --- |
| `planning` | The team is defining or reviewing the scope, or a required decision to start is missing. |
| `backlog` | The scope owner has deferred the work. |
| `ready` | The team has selected the Story and met the prerequisites to start. |
| `in-progress` | Authorized work has started. |
| `awaiting-acceptance` | The checks passed and the designated owner has seen the results. |
| `accepted` | The designated owner accepted the delivery against the agreed criteria. |
| `withdrawn` | The scope owner withdrew the Story and wants to retain its record. |

When you authorize a move, Agile Workflow moves the whole directory, including review notes and supporting material. It keeps the Story ID and recorded evidence and checks links that used the old location. A project with fixed paths can record the state in the Story itself.

## Plan and deliver one change

### Turn the outcome into a plan

Start with the smallest result a user can verify. In this example, the first Story covers a single report that an authorized user can export and open. Scheduling exports can be considered as a separate outcome.

**Example prompt** · Record an agreed plan

> Use Agile Workflow to create Epic EXP and Story EXP-1 from the single-report export plan we agreed. Use the default Markdown layout, link the Story from the Epic and write acceptance criteria that cover opening the exported file and handling a user who cannot export it. Leave implementation pending.

### Check whether work can start

Ask the agent to read the work record, the project’s approval rules and the linked requirements. A readiness check should tell you what has been decided and name the prerequisites still open.

**Example prompt** · Check what’s missing

> Check whether EXP-1 is ready to implement. Identify the approved scope, the person who can authorize implementation and the checks we plan to run. Tell me what is missing before anyone starts.

### Decide whether to accept delivery

Give the agent the work item, exact revision under review and available test results. You can decide whether to accept delivery once you can see the behavior and any remaining gaps. Authorize implementation, delivery acceptance and release according to your project’s rules.

**Example prompt** · Review the exact candidate

> Compare EXP-1 with this pull request at its current head. Show which acceptance criteria the test results cover and which need a manual check. Keep the decision to accept or merge with me.

## Walk through a delivery and assess retention

Select **Knowledge Handoff** in Codex with `$` or use `/agile-workflow:knowledge-handoff` in Claude Code. Give it the Story or capability you want to understand and a place to start, such as a pull request or the source that implements it.

**Example prompt** · Walk through the delivery

> Use Knowledge Handoff to walk me through EXP-1 before I decide whether to accept it. Start with the export action, show where the file is written, and point to the test that checks which users can export.

For a refresher, use `refresher <topic>` with the same skill. Use `assessment EXP-1` to practice what you agreed to learn from a Story or `assessment project` to work through due items across the project. For a free-standing topic, use `assessment topic:<topic>`. Use the exact Story ID or topic name when resuming.

**Example prompt** · Revisit how exports work

> Use Knowledge Handoff to refresh my understanding of who can export reports. Show the current check in the source and walk me through an example where the request is refused.

Follow-up practice is optional. Project reminders cover due topics together when the learner opts in. Assessment records are private to each learner. When reminders or private storage are unavailable, you can still request a manual assessment and practice in the conversation.

## Check outgoing documentation

Use the bundled checker where your project has no configured documentation checker. It checks relative Markdown links and headings in the candidate. Run it with Python 3.10 or later from your project worktree. Set `checker` to the absolute path of `skills/agile-workflow/scripts/doc_checker.py` in the installed plugin or your plugin checkout.

```sh
# Inspect the staged changes.
python3 "$checker" check

# Inspect the changes from an existing remote ref to the current commit.
python3 "$checker" check --base origin/main --head HEAD
```

Use `--head HEAD` without a base to check the entire committed tree. For moved documents, also check links from documents outside the changed set. If you want a native Git pre-push hook, inspect your existing hooks first. Run `python3 "$checker" install` to opt in. If your project uses an active pre-push hook, a custom hooks path or shared worktree hooks, call the checker from the existing hook or run it directly.

## Set up formal evidence checks

If the project uses an approved policy or needs to adopt one, follow the [engineering evidence policy guide](POLICY-GUIDE.md). It covers checking one pull request, drafting requirements, and installing the local integration.
