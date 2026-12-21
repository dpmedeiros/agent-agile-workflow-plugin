# Engineering evidence policy guide

Use a policy when your project needs named evidence or human approvals before taking actions such as starting work, presenting a change or merging it. For example, a team might require a passing export test before presenting a candidate and separate human decisions for acceptance and merge.

An **enrolled** project has activated a policy through its authorized administrative process. Check enrollment in the project’s protected settings or ask its administrator. A confirmed unenrolled project uses the [ordinary workflow](USER-GUIDE.md#plan-and-deliver-one-change). If you can't confirm enrollment or obtain the active rules, keep the affected action pending and ask the administrator for the approved source.

## Check a pull request against the active policy

Use **Agile Workflow** to ask about a particular action and candidate. A local check uses the same approved validator as the project’s protected check.

**Example prompt** · Check this revision before merging

> Use Agile Workflow to check whether this pull request is eligible to merge at its current head. Use the active project policy. Show each missing test, review or human decision and who can supply it. Leave the merge to me.

The **coordinator** is the project-selected process that obtains and verifies the facts used for the check. For example, a protected CI job can do this work. In a manual workflow the project can designate a person or a process that person runs. A coordinator verifies the exact revision, its scope, the requested action and destination, and the required evidence and approvals using trusted sources outside the proposed change. Required human decisions come from a channel the agent cannot use to issue them.

### Run an offline check

Obtain a **snapshot**, a JSON file containing the verified inputs for the exact action, from the trusted coordinator. Set `scripts` to the directory containing the approved validator and `snapshot` to that file.

```sh
python3 -I "$scripts/evidence_policy.py" check "$snapshot"
```

Read the JSON status. `eligible` means the supplied facts satisfy the applicable rules for that action. `blocked` identifies missing or failed prerequisites. `unenrolled` means the trusted setup confirmed the ordinary workflow applies. Both `eligible` and `unenrolled` have exit status zero, so check the JSON status before using the result. Rerun the check when its inputs change. The project’s approved approval and enforcement procedures govern the action.

## Draft a policy

Use **Policy Authoring** when you are deciding which tests, reviews or approvals a project should require. In Codex, type `$` and select **Policy Authoring**. In Claude Code, run `/agile-workflow:policy-authoring` with the request.

Start by naming the action you want to protect and the result that should count as evidence. List who can make each human decision and where the project records it. Give the agent any shared policy the project is already required to follow. A project policy can add requirements to shared rules. Ask to see the combined requirements and the source of each before approving a draft.

**Example prompt** · Preview requirements for report exports

> Use Policy Authoring to propose rules for report export changes. Require the acceptance suite to pass before presentation. Require the product owner to accept the exact candidate and a maintainer to authorize the merge to main. Show which existing requirements would still apply and which records would establish each new requirement. Stop at a proposal.

After reviewing the proposal, you can authorize the agent to save a new draft at the project’s designated location.

**Example prompt** · Save a draft for review

> Save the policy we just reviewed as a new revision at engineering/policies/export-v1.json in this example project. Show the path, the revision identifier and any remaining checks. Leave the active policy selection as it is.

A saved draft can be submitted on a review branch when authorized. The maintainers review the exact revision and its dependencies. Activation is a separate decision, even after the draft has merged.

**Example prompt** · Submit the reviewed draft

> Submit the export policy draft through our usual pull request process. Show which policy revision the pull request contains and who can approve it. Stop with the pull request open.

## Prepare the local declaration

The installer records which protected checks your checkout is configured to use. The project administrator configures and verifies the controls in the repository or delivery service. The local declaration gives contributors a matching setup. For example, a team can use a protected repository check for merge and a protected release job for publication.

Before planning the local install, get the administrator’s verified configuration for this checkout and the matching approved package. Use a system with Python 3, POSIX directory descriptors and hard links. The package’s `skills/agile-workflow/scripts/` directory must contain both `install_evidence.py` and the approved `evidence_policy.py`. The administrator’s UTF-8 JSON configuration should be a regular file with one hard link, outside the project directory.

**Example prompt** · Preview the local install

> Use Agile Workflow to preview the local evidence integration for this checkout using the administrator’s approved configuration. Show the proposed file, its destination and any missing prerequisites. Stop after the plan.

For a protected GitHub merge, an administrator’s configuration uses the fields below. Replace the project label, canonical checkout path, validator digest and trusted readback ID with the real values. Use a project label suitable for everyone who can read the declaration. Keep credentials out of both files.

```json
{
  "v": 1,
  "project": "example/export-tool",
  "checkout": "/srv/projects/export-tool",
  "host": "github",
  "validator_sha256": "0000000000000000000000000000000000000000000000000000000000000000",
  "operations": {
    "merge": {
      "mechanism": "repository",
      "capability": {
        "source": "verified-merge-check-id",
        "verified": true
      }
    }
  }
}
```

The digest is the SHA-256 of the exact approved `evidence_policy.py` file. The administrator verifies the actual protection before giving you a configuration that marks it verified. The installer checks the file and its digest. The checkout path and the raw capability source stay in the administrator’s configuration.

The supported hosts are `github`, `gitlab` and `self-hosted`. Use `repository` for a protected `merge`, `release_job` for `publish` or `deployment` for `deploy`. Use `workflow` when a stop in participating clients meets the project’s requirements.

Run the preview from the authorized checkout. Set `scripts` to the absolute path of the approved scripts and `configuration` to the absolute path supplied by the administrator.

```sh
project="$(pwd -P)"
python3 -I "$scripts/install_evidence.py" plan --project-root "$project" --configuration "$configuration"
```

A `ready` result lists changes you can inspect. Review `changes` and `issues` before authorizing the write. Use the same configuration and checkout to apply it and verify the result.

```sh
python3 -I "$scripts/install_evidence.py" apply --project-root "$project" --configuration "$configuration"
python3 -I "$scripts/install_evidence.py" verify --project-root "$project" --configuration "$configuration"
```

Look for `applied` and then `verified`. The local file is `engineering/evidence-integration.json`. A second plan with the same inputs should show no changes. After an interruption, verify the actual file and run the preview again. If a different declaration exists or verification fails, use the reported issue to reconcile the setup with the administrator.

**Example prompt** · Apply the approved local configuration

> Apply the local integration plan I just approved using the same configuration and checkout. Verify engineering/evidence-integration.json and report the result. Leave host changes and policy activation to the administrator.

## Verify protection and activate

1. The existing administrator establishes the project identity, approved validator, trusted evidence sources, approvers and recovery procedure in protected settings.
2. In an authorized test project, exercise each protected action through its real service. Check that it stops when evidence is missing and succeeds with a valid authorization. Exercise alternate routes and verify that a revoked authorization no longer works.
3. Under the project’s existing authority, obtain human approval of the exact selected policy revisions and dependencies. Authorize activation separately through the protected administrative process.
4. Verify the active selection and the first check after activation. Keep the previous selections and decisions so you can review or authorize a replacement later.

Changing the selected policy order, rolling back a revision, or replacing the approved validator requires a fresh administrative decision. Installing the plugin or recording the local declaration leaves the active policy selection in the administrator’s hands.

Before replacing a validator, compare the current and proposed versions using the same read-only inputs in an isolated environment. Include eligible, blocked and pending work in the comparison. Investigate unexpected differences and obtain separate approval for the exact replacement. Verify which version is active after the change.
