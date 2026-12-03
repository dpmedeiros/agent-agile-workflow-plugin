# Agile Workflow

Agile Workflow helps coding agents turn an outcome into reviewable work, check what is ready to implement, and close work against acceptance evidence. It uses your project's tracker, record format, and approval rules.

## Install

Clone the repository once, then use the commands for your agent.

```sh
git clone https://github.com/dpmedeiros/agent-agile-workflow-plugin.git
cd agent-agile-workflow-plugin
```

### Codex

From the plugin checkout, register the marketplace and install the plugin.

```sh
codex plugin marketplace add "$PWD"
codex plugin add agile-workflow@agile-workflow
```

Start a new Codex session in your project. Enter `$` to select **Agile Workflow**, or ask Codex to use the `agile-workflow` skill. The [Codex plugin packaging guide](https://developers.openai.com/plugins/build/plugins) describes local marketplaces.

### Claude Code

From the plugin checkout, register the marketplace and install the plugin.

```sh
claude plugin marketplace add "$PWD"
claude plugin install agile-workflow@agile-workflow
```

Start a new Claude Code session in your project and run `/agile-workflow:agile-workflow` with your request. The [Claude Code marketplace guide](https://code.claude.com/docs/en/plugins/create-marketplace) describes local marketplaces.

## Use it in a project

Point the agent to the authoritative work records and approval rules in the project's agent guidance. For example, specify where to find the issue tracker and templates, who can approve implementation, and how to update release status.

For work stored in the repository without an established layout, use the [default Markdown locations](skills/agile-workflow/references/records.md#default-markdown-locations).

Use the bundled [Epic template](skills/agile-workflow/assets/templates/epic.md) or [Story template](skills/agile-workflow/assets/templates/story.md) when your project has no format for that record. To use your own template, give the agent its path in the request or record the path in your project's agent or contribution guide. For example, write “For Agile Workflow, use `docs/templates/epic.md` for Epics and `docs/templates/story.md` for Stories.” You can override either template independently.

- “Use Agile Workflow to split recurring billing into independently acceptable Stories. Keep the proposals read-only.”
- “Check whether Story BILL-42 is ready to implement. Report the evidence for each prerequisite.”
- “Resume the next unblocked Task for BILL-42 and report what the maintainer needs to accept the Story.”

## License and trademarks

[Apache License, Version 2.0](LICENSE.md) · [Notices](NOTICE.md) · [Trademark policy](TRADEMARKS.md) · [Contribution terms](CONTRIBUTING.md)
