# Agile Workflow

Agile Workflow helps coding agents turn an outcome into reviewable work, check what is ready to implement, and close work against acceptance evidence. It uses your project's tracker, record format, and approval rules.

**We strongly recommend reading the [engineering workflows guide](https://github.com/dpmedeiros/agent-plugin-marketplace/blob/main/docs/engineering-workflows.md).** See how a design decision becomes authorized work and what to check before release.

Start with [your existing project workflow](#use-it-in-a-project). Projects that opt into [formal evidence checks](#check-engineering-evidence) can also evaluate one action against an approved policy.

## Install

Install Agile Workflow from the shared marketplace. If you installed it from this repository's old marketplace, remove that copy before installing from the shared catalog. [Agent Plugin Marketplace](https://github.com/dpmedeiros/agent-plugin-marketplace)

### Codex

```sh
codex plugin marketplace add dpmedeiros/agent-plugin-marketplace --ref main
codex plugin add agile-workflow@agent-plugin-marketplace
```

Start a new Codex session in your project. Enter `$` to select **Agile Workflow**, or ask Codex to use the `agile-workflow` skill. The [Codex plugin packaging guide](https://developers.openai.com/plugins/build/plugins) describes local marketplaces.

### Claude Code

```sh
claude plugin marketplace add dpmedeiros/agent-plugin-marketplace
claude plugin install agile-workflow@agent-plugin-marketplace
```

Start a new Claude Code session in your project and run `/agile-workflow:agile-workflow` with your request. The [Claude Code marketplace guide](https://code.claude.com/docs/en/plugins/create-marketplace) describes local marketplaces.

## Use the administrative agent

Ask the coordinating agent to assign `administrative-agent` a bounded task, such as reconciling an approved status update against the tracker. The [delivery reference](skills/agile-workflow/references/delivery.md#administrative-work) defines the handoff and evidence to return.

- **Codex.** To opt in, inspect [the role file](codex/agents/administrative-agent.toml) in a trusted plugin checkout. Copy it to your project's `.codex/agents/` after checking for filename and role-name conflicts with existing agents. Keep existing definitions and resolve any collision before copying. In a new session in the trusted project, ask Codex to use `administrative-agent`. See the [Codex custom agent guide](https://learn.chatgpt.com/docs/agent-configuration/subagents#custom-agents).
- **Claude Code.** The installed plugin exposes `agile-workflow:administrative-agent`. Select it by its scoped name in a new session. Its [role file](agents/administrative-agent.md) requests Haiku 5.5, which requires Claude Code 2.1.293 or later. Check the model and effort under `/tasks` for the running agent. [Plugin subagents](https://code.claude.com/docs/en/sub-agents#choose-the-subagent-scope) · [Model requirements](https://code.claude.com/docs/en/model-config#available-models)

For coordination in the main session, GPT-6.2 Sol at `xhigh` or Claude Opus 5.5 at `xhigh` are suggested where available. If the requested admin model or effort is unavailable, use deterministic tools or choose an alternative allowed by the project and runtime. Set an approved override in the project's Codex role file or a separately named project-local Claude agent. Check the effective setting and report substitutions. Keep managed settings and use the existing authorization for the provider and billing.

## Use it in a project

Point the agent to the authoritative work records and approval rules in the project's agent guidance. For example, specify where to find the issue tracker and templates, who can approve implementation, and how to update release status.

Browse Markdown Stories under `docs/stories/<state>/` when using the default layout. Agile Workflow moves the entire Story directory when it records a state change. To use your own state folders, document their names and when to move a Story in your project's agent guidance. [Default Markdown locations](skills/agile-workflow/references/records.md#default-markdown-locations) · [Story folders by state](skills/agile-workflow/references/records.md#story-folders-by-state)

Use the bundled [Epic template](skills/agile-workflow/assets/templates/epic.md) or [Story template](skills/agile-workflow/assets/templates/story.md) when your project has no format for that record. To use your own template, give the agent its path in the request or record the path in your project's agent or contribution guide. For example, write “For Agile Workflow, use `docs/templates/epic.md` for Epics and `docs/templates/story.md` for Stories.” You can override either template independently.

### Example prompts

- “Use Agile Workflow to split recurring billing into Stories I can accept separately. Show the proposed split before editing the tracker.”
- “Check whether Story BILL-42 is ready to implement. Report the evidence for each prerequisite.”
- “Check whether the tests and review for BILL-42 cover the current pull request head. Tell me what I still need before deciding whether to accept it.”

## Check engineering evidence

**The first authorized policy activation enrolls a project.** Installing this plugin or merging a proposal leaves enrollment unchanged. Check the project's protected settings to determine which rules apply.

| Project state | How to proceed |
| --- | --- |
| Confirmed unenrolled | Use the existing workflow. You need no evidence policy, installer or extra records. |
| Enrolled | Use the active rules even if you skipped local setup. Follow the contributor guide to obtain the approved validator and verified inputs. |
| Unknown enrollment or missing required source | Hold the affected action. Continue permitted investigation and ask the administrator to restore access through the established recovery procedure. |

For example, a design may still cover a retry fix while the latest test run covers only the previous revision. Ask Agile Workflow to check whether you can present the fix. The [action check](skills/agile-workflow/references/approvals.md#check-a-governed-action) identifies the missing result and who can supply it. Design Walkthrough and Independent Implementation can supply native records. Projects can also use their own qualifying procedures.

### Run an offline check

The **coordinator** is the project's trusted process for verifying scope, evidence and authority outside the change under review. It supplies a [versioned snapshot](skills/agile-workflow/references/evidence-policy.md#snapshot-fields) for one action. Use the same approved validator locally and in protected continuous integration. Set `scripts` to the absolute path of `skills/agile-workflow/scripts` in that trusted revision. Set `snapshot` to the file supplied by the coordinator.

```sh
python3 -I "$scripts/evidence_policy.py" check "$snapshot"
```

Inspect the [JSON result](skills/agile-workflow/references/evidence-policy.md#results). An enrolled action requires `eligible` for the exact request. Exit zero also covers `unenrolled`. A `blocked` result identifies missing or failed prerequisites. The command compares the supplied facts offline. It cannot authenticate their source, issue a human decision or execute a release.

### Propose a policy

Invoke [Policy Authoring](skills/policy-authoring/SKILL.md) directly or ask Agile Workflow to help. A Story is optional. In Codex, try the following request.

```text
$agile-workflow:policy-authoring Propose independent recovery tests for changes to persistent data. Show which checks would change. Make no edits.
```

In Claude Code, use `/agile-workflow:policy-authoring` with the same request. To save a draft, specify a location for a new revision. To submit it, request a review branch and the usual review process. Submission stops at review.

Select a shared policy alone or add project rules. Review the [effective requirements](skills/agile-workflow/references/evidence-policy.md#resolve-the-obligations) and their sources. For example, adding a corporate security reviewer preserves the required project reviewer. [Exceptions](skills/agile-workflow/references/evidence-policy.md#exceptions) are disabled by default. A verified exception covers only the named additional obligation and authorized actions.

### Prepare the local declaration

The [installer](skills/agile-workflow/scripts/install_evidence.py) records selected capabilities locally. It leaves hooks, host settings and active policy untouched. The project administrator must configure the host separately and verify the actual controls. Keep the approved validator digest and human decision sources outside the proposed change's control. If either script is missing, keep setup pending and have the administrator restore the approved package.

Use Python 3 on a system supporting POSIX directory descriptors and hard links. Set `scripts` as above and `project` to the project root. Set `configuration` to the administrator's trusted UTF-8 JSON file outside the project. Use a regular file with a single link. The administrator sets `checkout` to the canonical absolute path of the authorized checkout. Every command compares that directory with the opened project root before planning or writing changes.

**Use a project label approved for everyone who can read the manifest.** The installer copies `project`, the format version, the host and the validator digest. For each operation it includes the mechanism and `capability.verified`. The checkout path and each `capability.source` stay in the external readback. Keep credentials out of both files.

The following example illustrates the input for a protected merge. Replace the sample digest with the approved SHA-256 of the exact sibling `evidence_policy.py` bytes. Supply the actual capability reference from a trusted readback of the host settings. The installer checks the declaration and digest. It cannot establish that a `verified` claim is true.

```json
{
  "v": 1,
  "project": "example/library",
  "checkout": "/srv/projects/library",
  "host": "github",
  "validator_sha256": "0000000000000000000000000000000000000000000000000000000000000000",
  "operations": {
    "merge": {
      "mechanism": "repository",
      "capability": {"source": "merge-control-17", "verified": true}
    }
  }
}
```

Choose `github`, `gitlab` or `self-hosted`. Select `repository` for `merge`, `release_job` for `publish` or `deployment` for `deploy`. Each operation can instead declare `workflow` where a stop for cooperating clients suffices. Check [deployment eligibility](skills/agile-workflow/references/evidence-policy.md#check-a-transition) separately for the exact environment. Only the deployment system can demonstrate that it refuses an ineligible change.

Preview the change first.

```sh
python3 -I "$scripts/install_evidence.py" plan --project-root "$project" --configuration "$configuration"
```

Review `changes` and `issues`. When the result is `ready` and the write is authorized, apply the unchanged inputs and verify the result.

```sh
python3 -I "$scripts/install_evidence.py" apply --project-root "$project" --configuration "$configuration"
python3 -I "$scripts/install_evidence.py" verify --project-root "$project" --configuration "$configuration"
```

Expect `applied` and then `verified`. Only `apply` can create `engineering/evidence-integration.json`. A repeated plan should show no changes. Refreshing only a capability source leaves the manifest unchanged. After an interruption, verify the actual file and preview again. A conflicting declaration stays in place. Follow the reported remedy with the named owner before retrying.

### Verify protection and activate

1. **Establish authority.** The existing administrator sets the project identity, first approvers and recovery route in [protected settings](skills/agile-workflow/references/evidence-policy.md#enrollment-and-trust). A sole maintainer may confirm their own change where allowed. Record author approval through a human channel the agent cannot use. Delegating work on the same account preserves this requirement.
2. **Test each endpoint.** In an authorized isolated project, demonstrate a refusal for missing evidence and a successful authorized operation. Verify the destination and test revocation after an earlier pass. Check alternate write paths. A local `verified` result proves only the declaration matches. Withhold activation if required protections remain unverified.
3. **Approve the selection.** Verify human approval of the exact ordered revisions and dependencies under existing authority before protected merge. Authorize activation separately. A reorder or rollback requires fresh authorization. Keep prior decisions and versions.
4. **Verify execution.** Confirm acceptance and publication separately unless policy expressly allows one authorized person to grant both and they explicitly do so. Honor required separation. For protected operations, require the [executor](skills/agile-workflow/references/evidence-policy.md#record-and-execute) to enforce current conditions. Verify what actually landed.

When replacing or restoring a validator, compare both versions in isolation on the same read-only inputs without credentials. Include permitted and blocked examples plus pending work. Investigate unexpected changes in either direction before activation. Use prior trust for a separate human administrative decision on the exact replacement. Verify the active revision afterward. Updating the plugin alone cannot change the trusted selection.

## Walk through a delivery and assess retention

When a Story reaches owner acceptance, Agile Workflow offers [Knowledge Handoff](skills/knowledge-handoff/SKILL.md). To start explicitly in Codex, use `$agile-workflow:knowledge-handoff handoff EXP-3`. In Claude Code, use `/agile-workflow:knowledge-handoff handoff EXP-3`. On either host, use `assessment project` with the same skill to practice what is due across your enrolled Stories and topics, or `assessment EXP-3` to focus on that Story.

If you opt into follow-up on twenty Stories, one private project reminder covers them. A sitting starts with due critical objectives across those Stories and stops at three short questions or about ten minutes, whichever comes first. You can choose a smaller limit or stop earlier. The agent saves your place and carries unfinished work into your next agreed sitting. [Project assessments](skills/knowledge-handoff/references/project-session.md)

For an on-demand refresher, give the agent the name of a capability. In Codex, try `$agile-workflow:knowledge-handoff refresher retry safety`. In Claude Code, try `/agile-workflow:knowledge-handoff refresher how retry safety evolved`. The first request traces current behavior in source and tests. The second follows the changes that produced it. Both work in a project that tracks its changes only in Git.

After the explanation the agent offers an optional follow-up. Say “Check my understanding of retry safety in three days” to agree on what to practice and arrange a private reminder. You can start the same assessment manually on either host with `assessment topic:retry safety`. If the retry mechanism has changed since your last session, the agent shows you the old and new paths before asking you to reason through a new case.

The Story records delivery acceptance and its agreed objectives. A topic you choose can have its own private objectives without any Story. Each contributor keeps a private local assessment record across both hosts. If yours goes missing, you can ask for an explanation of the current implementation or take a fresh assessment immediately. The new score counts only the answers you give in that practice. When private storage is unavailable, you can practice in the current conversation.

Suppose EXP-3 delivers retryable report exports.

1. On May 2 the export tests pass. The agent shows where an export is saved and how the caller receives its identifier. The owner asks, “What if the reply is lost after the file is written?” They inspect the lookup and its retry test together.
2. The owner finishes the walkthrough. They agree to trace a normal export and explain the critical rule that a retry returns the original file. The owner accepts delivery. Their private reminder service confirms a May 5 assessment. The Story records the objectives and that follow-up was arranged.
3. On May 5 the owner traces the normal export correctly. They predict that retrying a lost reply creates a second file. The agent opens the retry test and shows how the stable request key finds the first file. The score is **1/2 (50%)**. The owner chooses May 9 for another attempt.
4. On May 9 the agent asks how to investigate a retry after the worker restarted. The owner traces the saved request key to the original file and identifies the test that verifies lookup after restart. The score reaches **2/2 (100%)**. The agent records mastery locally. With all enrolled work complete, it confirms the owner's project reminder has closed. A teammate can learn the same Story on their own schedule.
5. On June 9 a new Story introduces a 30-day expiry for saved exports. Before the owner accepts, the agent shows the test where a late retry returns an expiry error. The normal export objective still applies. The agent offers to revisit just the retry guarantee and assess it with a late-retry scenario. The owner can choose when to practice while deciding on delivery separately.

The status helper uses Python 3.10 or later. If a private reminder is unavailable, the agent saves the due date locally and gives the learner the manual assessment invocation. [Private records and scoring](skills/knowledge-handoff/references/record.md)

## Check outgoing documentation

For projects without a configured documentation checker, the bundled checker supports a one-off check or an opt-in pre-push hook. Inspect existing hooks first. Install the hook only when the user chooses it.

Run the [checker](skills/agile-workflow/scripts/doc_checker.py) with Python 3.10 or later from your project worktree. Set `checker` to its absolute path in the installed plugin or your plugin checkout.

```sh
# Review the staged candidate.
python3 "$checker" check

# Inspect the candidate range for an existing remote ref.
python3 "$checker" status --base origin/main --head HEAD
python3 "$checker" check --base origin/main --head HEAD

# Opt in to a native pre-push hook.
python3 "$checker" install
```

Use an explicit `--head` for a committed candidate. Omit `--base` to check that commit's whole tree. After opt-in, a terminal Git push from that worktree checks each updated ref. For an existing ref, Git supplies the exact old and new object IDs, including during force updates. A new ref is checked in full.

The portable check covers relative inline Markdown links, reference definitions and anchors in changed Markdown files. It recognizes standard headings and explicit anchors. It ignores fenced code, indented code and HTML comments. It reads the candidate instead of following symlinks or entering submodules. This is a local static check, so unchanged documents pointing at a moved target need their own check when you change the layout.

Installation preserves existing hooks and Git configuration. If the worktree uses an active pre-push hook, a custom hooks path or shared worktree hooks, call the checker from the repository's existing hook or use it directly. The installed hook runs in the worktree selected at setup. It uses a POSIX shell, plus the Python executable and checker path selected at setup. Keep that installation available for future pushes.

## License and trademarks

[Apache License, Version 2.0](LICENSE.md) · [Notices](NOTICE.md) · [Trademark policy](TRADEMARKS.md) · [Contribution terms](CONTRIBUTING.md)
