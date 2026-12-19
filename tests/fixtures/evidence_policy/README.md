# Evidence policy acceptance cases

These cases fix the expected eligibility decisions before checker implementation. They use a synthetic project, named immutable policy sources, fixed UTC times and synthetic observations of authenticated events. The checker evaluates one snapshot. Any claim about actual authentication, protected storage or publication requires separate infrastructure evidence.

The scenarios come from the Auditable Engineering Evidence proposal sections “One policy format”, “When to allow an action”, “What expires or changes?” and “Exception and retention rules”. They cover the evaluator portion of plan cases 1, 2, 5–7, 9, 12 and 13. A negative mutation starts from its paired passing case and changes the named input. An “open” or “failed” obligation here describes the substantive outcome. The v1 contract defines its machine representation.

## Enrollment and policy sources

| Case | Passing case or change | Expected result |
| --- | --- | --- |
| Shared policy only | The trusted enrollment selects one immutable shared policy. It contains every applicable obligation. Supply qualifying evidence and omit a local layer. | Eligible under that shared source. Report its obligations and their check results. |
| Enrolled with missing policy | Remove the required policy data from the shared-only case while trusted enrollment still reports enrolled. | Block the requested action and report the policy gap. |
| Confirmed unenrolled | The trusted source confirms no enrollment. There is no policy data. | Formal evaluation imposes no obligation. Ordinary project prerequisites are outside this result. |
| Unknown enrollment | Change the trusted enrollment from confirmed unenrolled to unknown. | Block the dependent action because enrollment is unresolved. |
| Shared, project and corporate obligations | Select three layers. The shared layer requires a test. The project layer adds a code review. The corporate layer adds a security review. Supply valid support for all three. | Eligible with an outcome for each source's obligation. |
| Omitted project or corporate evidence | In separate trials, remove one required review from the submitted evidence. | Block each trial and identify its missing obligation and source. Evidence for the remaining source still qualifies. |
| Empty higher-layer requirement list | Keep a lower-layer obligation unsatisfied. Then add an explicitly empty list for that action to a higher layer. | The lower-layer obligation remains open. |

## Candidate and human decisions

| Case | Passing case or change | Expected result |
| --- | --- | --- |
| Current candidate | Supply a qualifying review for the exact candidate being evaluated. | The review obligation is satisfied. |
| Stale clean review | Bind the clean review to the earlier candidate. Keep the current requested candidate, policy and review criteria intact. | The current candidate lacks a qualifying review. Its predecessor's review retains its original result. |
| Explicit authenticated intention | An approved human decision for the requested action and target comes through the synthetic trusted history. The principal, role and scope qualify. | The decision satisfies the corresponding obligation. |
| Fabricated or insufficient approval | In separate trials replace the authentic approval with an agent assertion, change the event's role, or bind it to a different project. | Block each affected decision. |
| Acceptance with missing publication authority | Supply valid acceptance and all other earlier requirements. Omit the separate publication grant. | Acceptance remains satisfied. Publication is blocked. |

## Exceptions

Use an additional obligation for a specific source and action. Keep its original evidence unavailable. The passing exception names the exact source obligation, candidate and action. The synthetic authorized human grant supplies a reason, risk, compensating evidence and follow-up owner. The grant is active and unrevoked.

| Case | Passing case or change | Expected result |
| --- | --- | --- |
| One applicable exception | An explicit rule and confirmation path allow the valid grant described above. | Eligible for the exception's action when the other obligations pass. The original activity remains unverified and the report identifies the exception. |
| Invalid exception | In separate trials remove the enabling rule or valid confirmation, change the issuer, action, candidate or obligation, remove the compensating evidence, or revoke the grant. | The original obligation remains open in each trial. No exception grants acceptance or publication authority. |
| Exclusive expiry | Evaluate the valid grant just before expiry, exactly at expiry, and just after expiry. | Only the first check can use the grant. |
| Same activity, two sources | Two layers require the same activity. Only one source permits a valid exception. | Block on the other source's obligation. |

## History and public reporting

| Case | Passing case or change | Expected result |
| --- | --- | --- |
| Omitted blocking finding | Remove the submitted adverse review or finding from the candidate's selection. Leave the designated blocking finding unresolved in trusted history. | Block. The verdict does not depend on a contributor's selection of history. |
| Newly recorded blocking finding | After an eligible result, append an applicable blocking finding to trusted history. Keep the candidate, target, policy and favorable results identical. | The new snapshot blocks even though candidate and target are unchanged. |
| Unresolved earlier finding | Add later clean review evidence without a qualifying disposition for an already open finding. | Block and preserve the earlier finding. |
| Incomplete history | Evaluate an otherwise eligible enrolled change without confirmed complete relevant history. | Hold the action while history is unresolved. |
| Restricted failure | Introduce a required restricted finding or unavailable restricted source. Give private identifiers, locations and diagnostics unique synthetic markers. | The public output reports a safe reason for blocking. No private marker escapes through the report or error output. |

The CLI scenarios also inspect the snapshot before and after evaluation. Checking eligibility leaves its bytes intact and produces no retained record or observed delivery result.
