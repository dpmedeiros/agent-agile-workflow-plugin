# Agile Workflow

Agile Workflow helps coding agents turn an outcome into reviewable work, check what is ready to implement, and close work against acceptance evidence. It uses your project's tracker, record format, and approval rules.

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

- “Use Agile Workflow to split recurring billing into independently acceptable Stories. Keep the proposals read-only.”
- “Check whether Story BILL-42 is ready to implement. Report the evidence for each prerequisite.”
- “Resume the next unblocked Task for BILL-42 and report what the maintainer needs to accept the Story.”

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

The portable check covers relative inline Markdown links, reference definitions and anchors in changed Markdown files. In comparisons that include a documentation or agent-guidance change, it also checks unchanged Markdown for newly broken links to removed directories, moved or deleted Markdown files, and removed anchors. The trigger covers paths under `docs/` or `.agents/` and files with `.md`, `.markdown`, `.rst`, `.txt` or `.adoc` extensions. Asset-only comparisons trigger the check when they include a path in that scope.

The checker recognizes standard headings and explicit anchors. It ignores fenced code, indented code and HTML comments. It reads the candidate instead of following symlinks or entering submodules.

To combine project checks with portable checks, call `check(root, evaluate_candidate=callback)` from Python. The callback receives `(snapshot, candidate, identity)` even when no documentation paths changed. It returns a dictionary with `status` (`pass`, `fail` or `skipped`), a list of `diagnostics` and an optional `review`. The checker verifies the staged index and HEAD again before returning the result.

Inside the callback, call `check_links(root, candidate)` with the original repository root to check the captured Git objects without a second snapshot. It also accepts the result of `capture_candidate` directly. It reports new breakage, including links to deleted assets outside the documentation directories. It ignores failures already present in the same source at the comparison base, even if the line number changed. A moved source is checked at its new location. With no base, all failures count. Use `new_only=False` for the standalone check's scope. A skipped link check says nothing about other project checks.

Installation preserves existing hooks and Git configuration. If the worktree uses an active pre-push hook, a custom hooks path or shared worktree hooks, call the checker from the repository's existing hook or use it directly. The installed hook runs in the worktree selected at setup. It uses a POSIX shell, plus the Python executable and checker path selected at setup. Keep that installation available for future pushes.

## Evaluate workflow decisions

Use the [Agile Workflow evals](evals/README.md) to check approval, bug intake and scope changes.

## License and trademarks

[Apache License, Version 2.0](LICENSE.md) · [Notices](NOTICE.md) · [Trademark policy](TRADEMARKS.md) · [Contribution terms](CONTRIBUTING.md)
