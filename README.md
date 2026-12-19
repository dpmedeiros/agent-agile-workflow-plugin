# Agile Workflow

Use Agile Workflow to plan a software change, decide when it is ready to build, and review what was delivered. A small team can plan in Markdown files committed alongside its code. If your team already keeps work in Jira or Trello, point the agent to those records and keep using your project’s approval process.

- **Plan a feature.** Split an outcome into Stories, each of which someone can verify and accept on its own.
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

Start with one feature you already want to deliver. If you're starting with Markdown, give Agile Workflow the outcome and tell it to use its default layout. If you already have work records, give it the issue IDs or file paths and point it to the project’s approval rules. [Set up project records and approvals](USER-GUIDE.md#tell-agile-workflow-where-your-project-keeps-work)

### Example prompts

**Example prompt** · Plan a feature in Markdown

> Use Agile Workflow to plan report exports in this repository. Use the default Markdown layout. Propose the first Story where a user can export a report and verify the file. Show me the plan before creating any files.

Once you have a work item, name it in your next request. A readiness check gives you a list of decisions and prerequisites to settle before authorizing work.

**Example prompt** · Check readiness

> Check whether Story EXP-1 is ready to implement. Show which scope and approvals you found, which dependencies are still open and who needs to act next. Leave its state as it is.

[See prompts for recording plans and reviewing delivery](USER-GUIDE.md#plan-and-deliver-one-change)

## Check engineering evidence

Some projects require proof such as test results, a technical review or explicit approval before merging. An **engineering evidence policy** specifies when checks like these apply and who can authorize the action. For projects confirmed to be unenrolled, the ordinary workflow above applies.

<a id="propose-a-policy"></a>
<a id="prepare-the-local-declaration"></a>
<a id="verify-protection-and-activate"></a>
<a id="run-an-offline-check"></a>

[Author, install and check a policy](POLICY-GUIDE.md)

## Walk through a delivery and assess retention

Use **Knowledge Handoff** when you want the agent to trace a finished change with you before you accept it, or help you revisit what you learned later. [Walkthrough and follow-up prompts](USER-GUIDE.md#walk-through-a-delivery-and-assess-retention)

## Check outgoing documentation

Agile Workflow includes a checker for Markdown links and headings. [Check a change and set up the optional Git hook](USER-GUIDE.md#check-outgoing-documentation)

## License and trademarks

[Apache License, Version 2.0](LICENSE.md) · [Notices](NOTICE.md) · [Trademark policy](TRADEMARKS.md) · [Contribution terms](CONTRIBUTING.md)
