# Agile Workflow

Use Agile Workflow to plan a software change, decide when it is ready to build, and review what was delivered. A small team can plan in Markdown files committed alongside its code. If your team already keeps work in Jira or Trello, point the agent to those records and keep using your project’s approval process.

- **Plan a feature.** Break it into **Stories**, each describing a result someone can verify and accept on its own.
- **Check readiness.** Find missing decisions, dependencies and tests before authorizing implementation.
- **Review delivery.** Compare the finished change and its checks with what the team agreed to deliver.

## Install

Install from the shared marketplace. If you installed from this repository’s old marketplace, remove that copy first. [Agent Plugin Marketplace](https://github.com/dpmedeiros/agent-plugin-marketplace#readme)

### Codex

```sh
codex plugin marketplace add dpmedeiros/agent-plugin-marketplace --ref main
codex plugin add agile-workflow@agent-plugin-marketplace
```

Start a new session in your project. Type `$` and select **Agile Workflow**.

### Claude Code

```sh
claude plugin marketplace add dpmedeiros/agent-plugin-marketplace
claude plugin install agile-workflow@agent-plugin-marketplace
```

Start a new session in your project and run `/agile-workflow:agile-workflow` with your request.

## Use it in a project

Start with a feature you want to build. Describe what a user should be able to do once it ships.

Agile Workflow reads your project’s agent guidance to find where plans belong and how approvals work. If the project has no established place for plans, the skill defaults to Markdown files in the same Git repository as the code. It puts milestone plans under `docs/epics/` and new Stories still being planned under `docs/stories/planning/`.

Use the same planning request after you save custom paths or templates in a file your agent reads, such as `AGENTS.md` in Codex. If those settings live in a separate file, link to it from the project guidance or name it in your request. To work on an existing Story, give its issue ID or file path. [Set up project records and approvals](USER-GUIDE.md#tell-agile-workflow-where-your-project-keeps-work)

### Example prompts

> Use Agile Workflow to plan a feature that lets a user download one report as a CSV file they can open in a spreadsheet. Propose the first Story and describe how we could verify it. Show me the plan before creating any files.

Once you have recorded a Story, use its ID in your next request. In this example the ID is `EXP-1`. The readiness check shows what needs to happen before you can authorize implementation.

> Check whether Story EXP-1 is ready to implement. Show which scope and approvals you found, which dependencies are still open and who needs to act next. Leave its state as it is.

[See prompts for recording plans and reviewing delivery](USER-GUIDE.md#plan-and-deliver-one-change)

## Check engineering evidence

Some projects require proof such as test results, a technical review or explicit approval before merging. An **engineering evidence policy** specifies when checks like these apply and who can authorize the action. The policy guide explains **enrollment**, the process of activating an approved policy for a project.

<a id="propose-a-policy"></a>
<a id="prepare-the-local-declaration"></a>
<a id="verify-protection-and-activate"></a>
<a id="run-an-offline-check"></a>

[Draft a policy, set up local checks and activate the policy](POLICY-GUIDE.md)

## Walk through a delivery and assess retention

Use the **Knowledge Handoff** skill to trace a finished change with the agent before you accept it, or to revisit what you learned later. [Walkthrough and follow-up prompts](USER-GUIDE.md#walk-through-a-delivery-and-assess-retention)

## Check outgoing documentation

Agile Workflow includes a checker for Markdown links and headings. [Check a change and set up the optional Git hook](USER-GUIDE.md#check-outgoing-documentation)

## Evaluate workflow decisions

Use the [Agile Workflow evals](evals/README.md) to check approval, bug intake and scope changes.

## License and trademarks

[Apache License, Version 2.0](LICENSE.md) · [Notices](NOTICE.md) · [Trademark policy](TRADEMARKS.md) · [Contribution terms](CONTRIBUTING.md)
