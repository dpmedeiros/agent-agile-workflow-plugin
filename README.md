# Agile Workflow

Use Agile Workflow to plan a software change, decide when it is ready to build, and review what was delivered. A small team can plan in Markdown files committed alongside its code. If your team already keeps work in Jira or Trello, point the agent to those records and keep using your project’s approval process.

- **Plan a feature.** Break it into **Stories**, each describing a result someone can verify and accept on its own.
- **Check readiness.** Find missing decisions, dependencies and tests before authorizing implementation.
- **Review delivery.** Compare the finished change and its checks with what the team agreed to deliver.

## 1. Decide what you need before installing

- **Plan and track work.** Decide where to keep your plans and who can approve implementation and accept delivery. You can start with Markdown files in your repository.
- **Join a project that requires formal evidence.** Ask the maintainer for the active policy, the approved validator and the contributor setup instructions. Follow the active policy even if you skip local setup.
- **Set up formal evidence for a project.** Identify the actions that require evidence or approval, such as merging or publishing. Find out who owns the repository or release system and who can approve the first policy.

An **engineering evidence policy** specifies what evidence and approvals a project requires. **Enrollment** happens when the project activates its first approved policy. Ask the administrator if you cannot confirm whether an action is governed by a policy.

<a id="install"></a>

## 2. Install the plugin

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

<a id="use-it-in-a-project"></a>

## 3. Try it on one change

Start with a feature you want to build. Describe what a user should be able to do once it ships.

Agile Workflow reads your project’s agent guidance to find where plans belong and how approvals work. If the project has no established place for plans, the skill defaults to Markdown files in the same Git repository as the code. It puts milestone plans under `docs/epics/` and new Stories still being planned under `docs/stories/planning/`.

Use the same planning request after you save custom paths or templates in a file your agent reads, such as `AGENTS.md` in Codex. If those settings live in a separate file, link to it from the project guidance or name it in your request. To work on an existing Story, give its issue ID or file path. [Set up project records and approvals](USER-GUIDE.md#tell-agile-workflow-where-your-project-keeps-work)

### Example prompts

> Use Agile Workflow to plan a feature that lets a user download one report as a CSV file they can open in a spreadsheet. Propose the first Story and describe how we could verify it. Show me the plan before creating any files.

Once you have recorded a Story, use its ID in your next request. In this example the ID is `EXP-1`. The readiness check shows what needs to happen before you can authorize implementation.

> Check whether Story EXP-1 is ready to implement. Show which scope and approvals you found, which dependencies are still open and who needs to act next. Leave its state as it is.

[See prompts for recording plans and reviewing delivery](USER-GUIDE.md#plan-and-deliver-one-change)

<a id="check-engineering-evidence"></a>
<a id="propose-a-policy"></a>
<a id="4-draft-a-policy-if-you-are-enrolling-the-project"></a>

## 4. Draft a policy for a project you want to enroll

Use the **Policy Authoring** skill to propose a new revision for review. Start with a shared policy if it covers your needs. Add project rules only where needed. Have the agent show the combined requirements before you submit a draft.

**Example prompt** · Draft a policy

> Propose an engineering evidence policy that requires a passing acceptance test and maintainer approval before merging. Show the effective rules and who can approve the first policy. Stop at the draft.

Submit the draft through your usual review process. The policy guide shows how to save a revision and have it reviewed. [Draft a policy and submit it for review](POLICY-GUIDE.md#draft-a-policy)

<a id="prepare-the-local-declaration"></a>

## 5. Set up the protected check and record the local integration

Have the administrator configure the repository host or release system to enforce the check. Run an approved, pinned validator from a configuration the change under review cannot edit. Use a disposable project to demonstrate that the host refuses an action with missing evidence and permits one with valid evidence. This verifies what the host actually enforces. [Trust settings and endpoint checks](POLICY-GUIDE.md#verify-protection-and-activate)

Then run the bundled `install_evidence.py` with Python 3 on a system that supports POSIX directory descriptors and hard links. The script records the verified integration in `engineering/evidence-integration.json`. Have the administrator prepare the trusted JSON outside the project using the [local configuration example](POLICY-GUIDE.md#prepare-the-local-declaration). Replace these paths with your own.

```sh
scripts=/path/to/approved/agile-workflow/skills/agile-workflow/scripts
project=/path/to/project
configuration=/path/outside/project/evidence-setup.json
python3 -I "$scripts/install_evidence.py" plan --project-root "$project" --configuration "$configuration"
```

**Example prompt** · Preview the local installation

Give the agent the path to the scripts, the project and the administrator’s configuration.

> Use Agile Workflow to preview formal evidence setup for this project. Show what the installer would write and which protections the repository host still needs to provide. Stop after the plan.

Review the reported changes and resolve any issues. Once the plan is ready and the write is authorized, apply and verify with the same inputs.

```sh
python3 -I "$scripts/install_evidence.py" apply --project-root "$project" --configuration "$configuration"
python3 -I "$scripts/install_evidence.py" verify --project-root "$project" --configuration "$configuration"
```

Expect `applied`, then `verified`. A second plan should show no changes. This verifies the local declaration. The result from the host test establishes enforcement.

<a id="verify-protection-and-activate"></a>

## 6. Activate the policy and check your first action

After the host checks pass, have the authorized human approve the exact policy revisions and explicitly authorize activation. Use the project's protected activation procedure and verify which revisions are active. Then ask Agile Workflow to check a real work item against the active policy.

**Example prompt** · Check a pull request

> Check whether this pull request meets the active engineering evidence policy at its current revision. Show any missing evidence or approvals and who can supply them. Leave the merge to me.

If a required protection is still unverified, keep activation pending. [Activation and recovery](POLICY-GUIDE.md#verify-protection-and-activate)

<a id="run-an-offline-check"></a>

You can also [run the validator offline](POLICY-GUIDE.md#run-an-offline-check) using inputs from the project’s trusted coordinator, the person or process that verifies the evidence.

## Where to go next

- [Set up project records and approvals](USER-GUIDE.md#tell-agile-workflow-where-your-project-keeps-work)
- [Read the engineering evidence policy guide](POLICY-GUIDE.md)

## Walk through a delivery and assess retention

Use the **Knowledge Handoff** skill to trace a finished change with the agent before you accept it, or to revisit what you learned later. [Walkthrough and follow-up prompts](USER-GUIDE.md#walk-through-a-delivery-and-assess-retention)

## Check outgoing documentation

Agile Workflow includes a checker for Markdown links and headings. [Check a change and set up the optional Git hook](USER-GUIDE.md#check-outgoing-documentation)

## Evaluate workflow decisions

Use the [Agile Workflow evals](evals/README.md) to check approval, bug intake and scope changes.

## License and trademarks

[Apache License, Version 2.0](LICENSE.md) · [Notices](NOTICE.md) · [Trademark policy](TRADEMARKS.md) · [Contribution terms](CONTRIBUTING.md)
