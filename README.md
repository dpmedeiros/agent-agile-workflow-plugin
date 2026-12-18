# Agile Workflow

Use Agile Workflow to plan a change, check when it is ready to implement, and review what was delivered. It works with your project's existing tracker and approval process.

## 1. Decide what you need before installing

- **Plan and track work.** Find the project's tracker, templates, and approval rules. If the project has confirmed that it is unenrolled in formal evidence checks, you can start after installing the plugin.
- **Join a project that already requires formal evidence.** Ask the maintainer where to find the active policy, the approved validator, and the contributor setup instructions. The active rules apply even if you skip local setup.
- **Set up formal evidence for a project.** Decide which actions need protection, such as merging or publishing, and what evidence and approvals each action requires. Identify who can authorize the first policy and who controls the repository or release system. Use a human approval channel the agent cannot use, including when a sole maintainer approves their own change.

If you cannot confirm a project's enrollment or obtain its required inputs, consult its administrator before proceeding with the affected action. We strongly recommend the [Engineering Workflows Guide](https://github.com/dpmedeiros/agent-plugin-marketplace/blob/main/docs/engineering-workflows.md) for seeing how design, implementation, and delivery fit together.

<a id="install"></a>

## 2. Install the plugin

Install from the shared marketplace. If you already use this repository's old marketplace, remove that copy first.

### Codex

```sh
codex plugin marketplace add dpmedeiros/agent-plugin-marketplace --ref main
codex plugin add agile-workflow@agent-plugin-marketplace
```

Start a new Codex session in the project and select **Agile Workflow** from the skills picker.

### Claude Code

```sh
claude plugin marketplace add dpmedeiros/agent-plugin-marketplace
claude plugin install agile-workflow@agent-plugin-marketplace
```

Start a new Claude Code session in the project and run `/agile-workflow:agile-workflow`.

<a id="use-it-in-a-project"></a>

## 3. Try it on one change

Give the agent a work item and point it to the project's tracker and approval rules. Start with a readiness check so you can see which records it found and where it needs a decision from you.

> Use Agile Workflow to check whether this issue is ready to implement. Use our project rules. Show what is approved, what is missing, and who can resolve it. Leave the tracker as it is.

<a id="example-prompts"></a>

Once the work is ready, authorize the agreed scope through the project's normal process. When the change is back for review, ask Agile Workflow to compare the latest tests and review with the exact revision you are deciding whether to accept. [More example prompts](USER-GUIDE.md#example-prompts)

<a id="check-engineering-evidence"></a>
<a id="propose-a-policy"></a>

## 4. Draft a policy if you are enrolling the project

Use the **Policy Authoring** skill to propose a new revision for review. Start with a shared policy if it covers your needs. Add project rules only where needed. Have the agent show the combined requirements before you submit a draft.

> Propose an engineering evidence policy that requires a passing acceptance test and maintainer approval before merging. Show the effective rules and who can approve the first policy. Stop at the draft.

Submit the draft through your usual review process. The first authorized activation of an approved policy enrolls the project. [Policy drafts, required reviewers, and exceptions](USER-GUIDE.md#propose-a-policy)

<a id="prepare-the-local-declaration"></a>

## 5. Set up the protected check and record the local integration

Have the administrator configure the repository host or release system to enforce the check. Run an approved, pinned validator from a configuration the change under review cannot edit. Use a disposable project to demonstrate that the host refuses an action with missing evidence and permits one with valid evidence. This verifies what the host actually enforces. [Trust settings and endpoint checks](USER-GUIDE.md#verify-protection-and-activate)

Then run the bundled `install_evidence.py` with Python 3 on a system that supports POSIX directory descriptors and hard links. The script records the verified integration in `engineering/evidence-integration.json`. Have the administrator prepare the trusted JSON outside the project using the [local configuration example](USER-GUIDE.md#prepare-the-local-declaration). Replace these paths with your own.

```sh
scripts=/path/to/approved/agile-workflow/skills/agile-workflow/scripts
project=/path/to/project
configuration=/path/outside/project/evidence-setup.json
python3 -I "$scripts/install_evidence.py" plan --project-root "$project" --configuration "$configuration"
```

If you want the agent to walk through the preview with you, give it the three paths and ask.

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

> Check whether this pull request meets the active engineering evidence policy at its current revision. Show any missing evidence or approvals and who can supply them. Leave the merge to me.

If a required protection is still unverified, keep activation pending. [Activation and recovery](USER-GUIDE.md#verify-protection-and-activate)

<a id="run-an-offline-check"></a>

You can also [run the validator offline](USER-GUIDE.md#run-an-offline-check) against the inputs supplied by your trusted coordinator.

## Where to go next

- [Use the project tracker and templates](USER-GUIDE.md#use-it-in-a-project)
- <a id="walk-through-a-delivery-and-assess-retention"></a>[Walk through a delivery and revisit what you learned](USER-GUIDE.md#walk-through-a-delivery-and-assess-retention)
- <a id="check-outgoing-documentation"></a>[Check documentation before pushing](USER-GUIDE.md#check-outgoing-documentation)
- <a id="license-and-trademarks"></a>[License and trademarks](USER-GUIDE.md#license-and-trademarks)
- [Read the full Agile Workflow user guide](USER-GUIDE.md)
