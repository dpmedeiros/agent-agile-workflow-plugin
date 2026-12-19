# Engineering evidence policy, version 1

An enrolled project checks engineering evidence before taking a governed action. This reference defines how Agile Workflow selects the applicable obligations and evaluates one trusted snapshot. The project keeps decisions and results in their original systems and supplies verifiable references to them.

## Enrollment and trust

A project enrolls on its first authorized policy activation. Installing tools, submitting policy changes or merging a proposal leaves activation pending. The existing administrator binds the project identity, selected policies, approved validator, trusted sources and recovery route in protected settings. Changes to trust require distinct administrative authorization for the exact proposed configuration under prior trust. A new revision, reorder or rollback is a new activation. Preserve the previous selection and decisions. Reusing old content cannot restore spent grants or role assignments.

The **coordinator** is the project-selected process that verifies inputs outside the proposal being evaluated. It obtains the actual action, candidate, scope and target independently of the contributor. It verifies enrollment, policy sources, classifications, records, current authority and complete history through the check time. It runs the approved evaluator with that snapshot. In continuous integration the protected job must obtain these inputs independently of the pull request. A local file or invocation by itself establishes no trust.

Only confirmed `unenrolled` projects continue under ordinary [approval](approvals.md) and [delivery](delivery.md) procedures without formal evidence checks. Unknown enrollment blocks the affected action. An enrolled project with a missing selected source stays enrolled. Standalone design review, implementation and tests keep their own procedures. Projects can supply qualifying equivalent evidence without using a particular plugin.

## Record the local evidence integration

Obtain the administrator's verified configuration for the canonical checkout path. Use a UTF-8 JSON file outside the checkout, with one hard link. It specifies `v: 1`, `project`, `checkout`, `host`, `validator_sha256` and `operations`. Each operation names its `mechanism` and supplies a `capability` object with `source` and `verified: true`. Use the `install_evidence.py` shipped alongside the approved `evidence_policy.py`. The configuration digest must identify those exact validator bytes.

Use Python 3 on a system with POSIX directory descriptors and hard links. Take `scripts` from the approved plugin, `project` from the authorized checkout and `configuration` from the administrator's readback.

```sh
python3 -I "$scripts/install_evidence.py" plan --project-root "$project" --configuration "$configuration"
```

Review the `changes` and `issues` in a `ready` plan. After authorization, run the same command with `apply`, then `verify`, using identical inputs. Expect `applied` and then `verified` for `engineering/evidence-integration.json`. After an interruption or a conflicting declaration, inspect the result and plan again. The administrator configures the host and activates policy through protected procedures. The installer records only the local declaration.

## Resolve the obligations

A policy can come from one shared source, one project source or an ordered combination. Each immutable revision must identify its approved dependencies, including the classification mapping and source of role assignments. Validate source versions and dependencies. Put lower precedence first. The coordinator may normalize a verified policy into the evaluator format below. A difference in syntax changes neither what applies nor what qualifies.

1. Validate each policy and expand its role assignments into explicit actions in their original scope. A role assignment gains no new action on upgrade.
2. Use the highest explicit value only for settings the source contract defines as replaceable. Apply defaults after inheritance. Accumulate activities, evidence, reviewer groups, counts, separation rules and mandatory protections. Omission and empty lists leave inherited obligations in effect. Preserve independent host and plugin restrictions. Reject incompatible requirements.
3. Identify each affected part against actual scope and the approved mapping. Select rules whose kinds and risks both match. A missing selector matches every value. Accumulate obligations for every selected part and source. Keep the policy revision and each source obligation in the result even if multiple obligations name the same activity.
4. Report the effective obligations and their sources before approval of a new selection. Refuse activation without verified mandatory protections. A proposal and its preview supply no authority.

Unresolved impact or classification blocks the affected action. An authorized human can resolve it for the exact revision with the reason and verified authority recorded. A designated blocking classification dispute preserves the original classification until an authorized human disposes of the dispute. Independently verified unrelated work can proceed on its own scope. The project owns control mappings. Reviewed verification plans may identify executable tests while policy names the required activities.

## Check a transition

Use the requested action and all its listed predecessors. Evaluate every applicable obligation in those stages on direct entry and resume. Keep unrelated endpoints independent.

| Action | Predecessors | Checks at this stage |
| --- | --- | --- |
| `design` | None | Reconcile reviewed clauses, required critique, scenarios and material decisions. Resolve blocking questions and retain unresolved verification tasks. |
| `start` | `design` | Verify design approval and implementation authority where required. Implementation authority includes testing within its authorized scope. |
| `production` | `design`, `start` | Verify independent expectations, protection and available baseline outcomes before production work where required. Track deferred executions. |
| `present` | `design`, `start`, `production` | Reconcile the final combined candidate with required tests, manual checks, reviews, corrections and evidence. Disclose gaps and exceptions. |
| `accept` | All stages through `present` | Require at least one applicable human decision at this stage. Verify acceptance of the exact candidate and presented results for every part requiring acceptance. |
| `merge`, `publish`, `deploy` | All stages through `accept` | An enrolled project must have an applicable human `decision` obligation at the requested stage. Verify each required grant and protection for that exact operation and target. A merge or publication grant cannot authorize deployment. |
| `open_draft` | None | Verify the explicit draft scope and prerequisites. A draft carries no acceptance or release authority. |

Policy approval, activation, classification and administrative recovery use separate procedures. The table defines dependency order even when some stages have no applicable project obligations. Existing requirements for independent implementation and host protections still apply.

Recheck whenever candidate, scope, requirements, design, suite, dependencies, criteria, risk, policy, evidence, history or authority changes. Preserve previous records and their original outcomes. Reuse prior facts only when verified for current use. Carry approvals for an unchanged part only when current policy and the original grant allow it and an independent comparison verifies it. Review verdicts and acceptance bind to the exact candidate. Reassess affected coverage and rerun checks after integration.

## Use native evidence

A formal reference identifies `v: 1`, project, work, record kind, record ID, event time in UTC and an immutable source version or digest. Shared fields may come from the containing record. Bind each reference to its actual source. Declare exactly which bytes a digest covers. Resolve stable IDs under the trusted source. Reject duplicate or ambiguous IDs, cycles, incompatible versions and contradictory bindings. A branch name, mutable review page or paraphrase alone leaves the claim open.

Resolve native facts with the owning procedure. For design, preserve reviewed scenarios, material decisions, remaining gaps and required critique. For technical reviews, verify the assigned role, qualified reviewer, criteria, observed session, actual scope, candidate, result and findings. For tests, verify independent expectations and selected cases, frozen baseline and protection, the actual candidate and tested inputs, observed outcomes and effectiveness. For human decisions, verify explicit intent and authority at decision time and current use. Preserve accountable person, executor, observed account and Git author separately. An agent acting on an authorized account does not furnish an independent human decision.

The coordinator verifies event order using the authoritative source before normalizing. A freeze made after production began cannot establish readiness. A missing interface can defer execution but cannot establish a behavioral failure. Retain an immutable presentation source with the exact results, limitations and exceptions shown to the owner. Acceptance cites that presentation. Verify the cited prerequisites at presentation, at the decision and at the requested action's execution time. When any cited proof ceases to qualify, present the current results and obtain fresh acceptance. A fresh technical review can cover a corrected candidate only with verified scope and required corrective checks. Preserve the earlier failed result and finding. Compare the selected references with authoritative history including attempts, superseding decisions and revocations. Leave the affected action blocked when completeness, order, identity or applicability is uncertain.

## Offline evaluator interface

**Input.** Run `python3 skills/agile-workflow/scripts/evidence_policy.py check SNAPSHOT.json` from the plugin root or invoke the script by its installed path. The input is one UTF-8 JSON object from the trusted coordinator. The evaluator checks the normalized data mechanically. Authentication and native source resolution belong to the coordinator. For example, verify authorized human intent outside the evaluator before emitting an observation of kind `decision`.

**Output.** The evaluator returns one JSON object for the requested action. Status is `eligible`, `blocked` or `unenrolled`. Exit status is `0` for `eligible` or `unenrolled`, `1` for a valid input with a blocking result and `2` for unreadable, malformed or unsupported input. An invalid input returns a blocked result.

**Side effects.** The evaluator has none beyond its output. The coordinator records the check when authorized. An eligibility result does not execute the action or record its outcome.

### Snapshot fields

All identifiers are nonempty strings compared exactly. Times are UTC RFC 3339 strings ending in `Z` with up to six fractional digits. Versions and counts are integers. Optional fields are absent when unused. Reject duplicate keys, unknown fields, unknown enum values and invalid types. The nested objects below use the same version as the snapshot.

| Required field | Meaning |
| --- | --- |
| `v` | Integer `1`. |
| `enrollment` | `enrolled`, `unenrolled` or `unknown` as verified by the coordinator. |
| `project`, `work` | Project and work identities. |
| `action`, `candidate`, `scope`, `target` | One table action, exact candidate, immutable scope and operation target. The target identifies the intended destination and its expected state when the operation can change it. The scope identifies governing versions and approved selections. |
| `checked_at` | Trusted evaluation time. |
| `changes` | Array of parts with unique `id` values. Each part requires `kind` and `risk` from verified mappings. An unresolved field is `null`. Enrolled work requires at least one classified part. The optional `acceptance_not_applicable` field applies only to its own part. |
| `policies` | Ordered array of selected policy revisions. Enrolled work requires at least one. |
| `history` | `{id, complete, events}` with an optional `submitted` list of event IDs. `id` identifies this exact history through `checked_at`. The coordinator supplies `complete: true` only when it can establish completeness. If supplied, `submitted` must contain each authoritative event ID once. Check authoritative `events` in every case. |

For an unenrolled or unknown project, `changes` and `policies` may be empty and `history` may contain no events. Confirmed unenrollment is a positive fact from trusted setup. The validator never infers it from empty data.

For acceptance and delivery, each affected part requires an applicable `decision` obligation at `accept` by default. Only the trusted coordinator may supply `acceptance_not_applicable`. Its value is a nonblank reference to the immutable approved policy basis for that part's exact classification and scope. For example, a routine documentation fix could cite `governance/releases@3#DOC-1`. The coordinator verifies this basis independently of the candidate. The evaluator checks the reference format and still applies every declared obligation. A reference cannot resolve unknown classification or waive an inherited decision.

If acceptance is inapplicable to every part and no acceptance decision applies, check the requested delivery action directly. An `accept` request still needs an actual decision. Delivery requires its own authority even when acceptance is inapplicable.

Each policy contains `id`, `revision`, `digest` and `rules`, with optional `settings`. Each `id` is unique in the selection. `digest` is `sha256:` followed by 64 lowercase hexadecimal digits. It identifies the approved policy bytes. The normalized object can differ from those bytes. Use `rules: null` when the coordinator cannot resolve a selected revision. The evaluator reports `missing_policy` and still reports the obligations from available revisions. Within `settings`, `allow_combined` is an empty list or a list containing the unordered pair `["accept", "publish"]`. The pair names actual action stages. The last available policy to specify that setting supplies the effective value, which defaults to an empty list. Host protections, retention and other setup settings are resolved by the coordinator. Express any mandatory protection or retention proof in the normalized requirements at the applicable stage.

Each rule has `require`, an object mapping table actions to arrays of obligations. Its optional `kinds` and `risks` arrays contain distinct names. Omission matches all values. An empty selector matches none. An obligation has `id`, `activity`, `owner` and `kind`. Its `id` is unique within the policy. `owner` identifies the role responsible for the next step. `kind` is `evidence`, `review`, `decision` or `protection`.

A review or decision obligation specifies `role`. Optional `count` is a positive integer and defaults to one. Count distinct principals and distinct native sources. An optional `distinct_from` array references roles declared on review or decision obligations in the selected policy layers. The selected principals must differ between the referenced obligations and the obligation declaring the rule. Apply separation across layers and across applicable stages. One confirmation can satisfy multiple obligations for the same action when its observations qualify for each obligation. Combining acceptance and publication requires effective `allow_combined` permission and independent verification of each decision's authority, scope and target. Required separation still applies. A single actor, session or event copied into additional observations cannot increase a required count.

An obligation can specify `disposition_role`, the authorized human role for resolving a classification dispute on that obligation. It can also specify `correction_review`, the unique ID of the applicable review obligation in the same policy revision designated to recheck its technical findings. With the field omitted, use the affected obligation itself when its kind is `review`. Other obligation kinds require an explicit review reference for technical closure.

### Example policy layer

This normalized layer requires a link check before presenting a routine documentation change. Existing requirements from earlier layers still apply. The digest here is a synthetic value.

```json
{
  "id": "project-docs",
  "revision": "3",
  "digest": "sha256:0000000000000000000000000000000000000000000000000000000000000000",
  "rules": [
    {
      "kinds": ["docs"],
      "risks": ["routine"],
      "require": {
        "present": [
          {"id": "docs-links", "activity": "links", "owner": "maintainer", "kind": "evidence"}
        ]
      }
    }
  ]
}
```

For routine documentation the command checks `docs-links` at presentation and acceptance. It rechecks the obligation for each merge, publication or deployment. It looks for a matching observation under policy `project-docs` revision `3` for that part. If an earlier layer also requires a technical reviewer, the link check leaves the review obligation in force.

### History events

Every event has `id`, `source`, `policy`, `revision`, `obligation`, `part`, `project`, `work`, `scope`, `candidate`, `target`, `kind`, `status` and `at`. The coordinator verifies `source` is the immutable native record. Event IDs are unique within the history. `part` names a classified change. The policy ID, revision and obligation ID bind a fact to its governing obligation. For a fact to satisfy a current obligation, its project, work, scope, candidate and target must match the snapshot. A carry-forward observation must record the verified current binding and keep the original source and event available. Historical events from earlier revisions or candidates stay in the history.

Order events by authoritative sequence, with nondecreasing times through `checked_at`. Optional `links` refer only to earlier event IDs. Optional `supersedes` refers to an earlier observation of the same kind and binding when an authoritative source explicitly replaces its use. Both the original and successor stay in history. A correction or later passing observation alone cannot close an outstanding finding.

| Event kind | Fields and effect |
| --- | --- |
| `evidence`, `protection` | Record `satisfied`, `open` or `failed` for that type of obligation. A gap in a trusted check remains open. |
| `review` | Require `principal`, `role` and `session` from the verified review request and observation. Record `satisfied`, `open` or `failed`. Keep one session tied to its observed reviewer, candidate and scope. A reused session ID with contradictory bindings blocks the dependent check. |
| `presentation` | Use `status: "satisfied"` and the binding of the acceptance obligation, including its part. In `links`, list the distinct event IDs reported as evidence for all applicable predecessors of acceptance. Include any failed observations, the selected exceptions and the exact compensating observations those exceptions use. Use an empty list when there are no predecessor obligations. |
| `decision` | Require `principal`, `role`, `actor_kind: "human"`, `decision_action` and `decision_target`. The action must be the obligation's stage. The target equals the scope for `design`, `start` and `production`. Use the candidate for `present` and `accept`. Use the exact operation target for `open_draft`, `merge`, `publish` and `deploy`. Record `satisfied`, `open` or `failed`. An affirmative acceptance links one earlier presentation under the same full binding. A combined confirmation has the same `source` for each independently verified grant. |
| `finding` | Use `status: "failed"` for a verified blocking finding. `finding_type` is `technical` or `classification`. The coordinator identifies the affected obligation and current scope after checking the designated assignment and blocking rule. Advisory findings stay in native history. |
| `disposition` | Use `status: "satisfied"` and `links` to the blocking finding. Match the affected obligation and part. For a classification dispute supply `principal`, `role` and `actor_kind: "human"` from a fresh disposition made under the obligation's `disposition_role`. For a technical finding also link a current, satisfied independent review that directly cites this finding. The review must follow the finding, qualify for the designated review obligation and role under the same policy revision, and match the part and current project, work, scope, candidate and target. |
| `revocation` | Use `status: "satisfied"` and `links` to one earlier decision or exception. A verified revocation closes reliance on the linked grant. Keep the original decision in history. |
| `exception` | Use `status: "satisfied"` and the fields under [Exceptions](#exceptions). It covers a source obligation without changing the observed evidence status. |

Expiry is optional as `expires_at` on ordinary observations and required on exceptions. Use `actor_kind` values `human` and `agent` when supplied. A grant ceases to qualify at its expiry. Exclude revoked, expired, superseded or mismatched records when counting satisfied observations. The coordinator preserves the source of each adverse record. Unresolved findings block even when another record passes. A failed observation blocks unless a valid exception covers the obligation. A newly observed failure requires a fresh presentation and acceptance even when the same exception remains valid. A satisfied disposition closes only the finding it links. A revoked grant supplies no authority even if it qualified at presentation.

### Results

Return `{v, status, rules, errors}`. For a valid request include `project`, `work`, `action`, `candidate`, `scope`, `target`, `checked_at` and the `history` ID. Each rule result contains `policy`, `revision`, `obligation`, `part`, `status`, `code`, `owner` and an `evidence` array of relevant event IDs.

| Rule status | Meaning | Code |
| --- | --- | --- |
| `satisfied` | Required observations qualify for this binding and meet required counts and separation. | `satisfied` |
| `open` | Evidence is missing, inaccessible, stale or otherwise unverified. Unresolved applicability also stays open. | `missing_evidence` or `invalid_evidence` |
| `failed` | Authoritative evidence is adverse or a blocking finding remains open. | `failed_evidence` |
| `excepted` | A valid exception covers the obligation and action. Preserve the underlying evidence and its disposition. | `valid_exception` |
| `inapplicable` | A known kind, risk or action excludes the obligation. The evaluator may omit these rows. | `inapplicable` |

The evaluator reports `missing_acceptance_authority` if a required part lacks an acceptance decision obligation or an `accept` request has none. For an enrolled delivery action, `missing_action_authority` means the resolved policy has no applicable decision obligation for that action. The policy administrator must correct the selection. If the obligation exists but lacks its grant, the evaluator reports the rule as `open`.

Each error contains `code` and `owner`. Use `invalid_snapshot` for unreadable or structurally invalid input, `unknown_version` for unsupported contract versions, `unknown_enrollment` for unverified enrollment, `missing_policy` for unavailable selected policy, `unresolved_classification` for uncertain impact and `incomplete_history` for history gaps. Global errors and unmet mandatory rules prevent eligibility. Enrolled eligibility requires all applicable rules to be satisfied or excepted and current authority to hold.

Use display identifiers approved for this output audience. Keep native locators and raw values from failed parses out of evaluator output, diagnostics and logs. The coordinator supplies only identifiers that can appear in the intended audience's result. Use a restricted evaluation record and a separately authorized public projection when detailed proof cannot be shown publicly.

## Exceptions

The `excepted` row cites the exact compensating observation used by its exception. The compensating activity can independently select another qualifying observation. Include both IDs in the presentation when they differ. A different passing result cannot replace the proof linked by the exception.

To close a technical finding, the corrective review must meet the designated review obligation's separation rules alongside the other evidence the evaluator selects. The affected row cites the selected corrective review and disposition. When that row is a prerequisite for acceptance, include both IDs in the presentation the owner accepts.

An exception covers only an explicitly waivable additional `evidence` or `review` obligation. Verification minima, authority, authentication and mandatory protections remain in force. The obligation's optional `exception` object has `role`, `actions`, `max_hours` and `compensation`. The actions list specifies which requested table actions can use it. `max_hours` is a positive integer. `compensation` names an activity that resolves to exactly one other obligation of kind `evidence` or `protection` in the same policy revision. Unknown or ambiguous references make the snapshot invalid. The default for obligations without the object is no exception.

The exception event identifies the exact source obligation, part, scope, candidate and target. It requires `principal`, `role`, `actor_kind: "human"`, `actions`, `expires_at`, `risk`, `reason`, `follow_up` and `links`. The event's `at` is its effective time. Verify the authorized human event and current authority upstream. The rule and event must both cover the requested action. Check the exact risk, expiry after effective time, the maximum duration and any revocation. The exception links a current satisfied evidence or protection observation for the named compensating activity in the same policy and part. The compensating obligation must qualify without an exception. Record the reason and responsible follow-up owner in the restricted source. Apply exceptions per obligation and source. A qualifying exception can be selected when using an ordinary observation would violate required separation. Other applicable obligations and independently qualifying results retain their own status.

## Record and execute

Retain the sources needed to reconstruct a check, including earlier failures and the effective policy. A compact reference can suffice when it preserves review scope, revision, reviewer, findings and dispositions, including independent correction checks. Keep the original when only it supports a material fact or policy requires it. A working log or document update carries no approval. Use authorized storage destinations and preserve access restrictions, holds and original identities. Apply new retention periods to new records unless an authorized rule explicitly includes existing records. A shorter term grants no authority to delete or lift a hold.

Use complementary public and restricted records when both apply. A restricted record can reference the public revision. A public record carries only permitted facts and references. When a public claim depends on restricted proof, check proof first and use an authorized minimal confirmation bound to the exact candidate and action. After a partial write, reconcile the successful write before retrying the missing one. A retention duty creates a transition prerequisite where the policy requires proof at that action.

The protected executor binds an operation ID to the candidate, policy, evidence selection, expected target state and history identity. Enforce those conditions with current authority, time and one-use grant consumption at the endpoint. Recheck after changes including a late blocking finding or revocation. Hold the action if required recording or protection is unavailable. Report observed publication or failure separately from eligibility.

After interruption, reconcile the operation with authoritative execution history and the actual target. Recover a confirmed result without another write. A pending or unknown outcome requires investigation. Retry the same operation only when authoritative evidence proves nonexecution with no possibility of later completion and the original grant is unused and still valid. Repeat all current checks. A changed target requires a new operation. An exact grant cannot expand. A delegation that expressly covers integration may apply only after current scope and requirements are checked on the combined candidate.

Keep original policy revisions, native receipts and existing work formats. Unknown reference or policy versions block formal use. A trusted adapter may interpret a legacy native record where it can establish all required facts and current bindings. Downstream tools should treat unrecognized outcomes or rule statuses as blocked. An upgrade or rollback must pass comparison in isolation under the current trust rules before it can evaluate protected work.
