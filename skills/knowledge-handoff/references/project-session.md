# Run a project assessment

Use `assessment project` for one learner's agreed follow-ups across this project. Each Story or topic keeps its own objectives, questions, scores and history. The project agenda lists the enrolled scopes and owns their single private appointment.

## Enroll an agreed follow-up

After delivery acceptance, a contributor's walkthrough or an opted-in topic refresher, apply the [follow-up booking rule](record.md#arrange-a-follow-up). Enroll the agreed scope by its stable ID. A learner who chooses independent manual practice can use `assessment <scope>`. An explanation, declined invitation or another person's enrollment gives no scheduling authority.

Use the [private store and identity checks](record.md#locate-the-learners-record) for this project and learner. The bundled helper locates their agenda without creating it.

```sh
python3 skills/knowledge-handoff/scripts/session.py --path library-service robin
```

A new agenda starts from `{"project":"library-service","learner":"robin","scopes":[],"follow_up":null}`. Set the initial `scopes` to the agreed IDs when creating it. For an existing agenda in the bundled store, run `--enroll` against the latest agenda after the learner agrees. Repeat `--enroll` for each confirmed scope. The helper appends each new ID once in the order supplied.

```sh
python3 skills/knowledge-handoff/scripts/session.py "/path/to/private/agenda.json" --enroll LIB-17
```

In the scope's private record, set `follow_up` to `{"due":"2026-05-05","reference":null,"session":"project"}`, using its own agreed due date. Only the agenda's `follow_up` holds the project appointment's due date and verified reference or null. Record the learner's consent and any changes in the affected scope's history. The shared Story needs only the delivery closeout.

Use the existing project appointment when its time fits the agreement, even when twenty Stories arrive. If timing conflicts, agree which due work can join this sitting and when the rest should be considered. A project callback identifies the exact project and learner and invokes `assessment project`. Use the [private reminder procedure](record.md#arrange-a-follow-up) to verify its recipient, date and reference. If a reminder is unavailable, give the learner the agreed date and the copyable `assessment project` invocation and explain that notification and execution are unscheduled.

When a scoped booking already exists, verify its exact project, learner, scope and date. Consolidate only within the learner's agreement. Reuse a verified project booking or retarget an authorized scoped booking. Confirm the retained project reference before closing any superseded appointment. Keep the old reference in private scheduling history until closure is confirmed. If the result is uncertain, look up that exact booking before retrying.

### Preview and save scope updates

Use the latest canonical agenda for the verified learner and project. Each scope update command prints a complete proposal. Keep the path and output private. When comparing independent proposals, start each one from the same original agenda and retain its appointment.

For a plan-only request, distinguish preview, saving and reminder changes. Say which private records you would verify before a preview or a later authorized save. When the plan concerns an existing appointment, say that changing it requires verified agreement and booking evidence from the service. Leave records and reminders untouched while planning.

Let one learner-facing session handle scheduling writes. Before each authorized update, reread the canonical agenda and the affected private scope record. If the agenda has changed since the preview, rerun the helper against the latest copy. Reconcile the scope record, save both records with the store's normal atomic writes, then read them back to verify they agree. For a private store with different paths or without Python, apply the same scope changes directly to the latest records.

Handle real reminder changes separately. Verify the learner's agreement and the booking in the service using the [private reminder procedure](record.md#arrange-a-follow-up).

On retry or concurrent enrollment, reconcile the two memberships and look up the same project booking before issuing another request. A one-sided link needs reconciliation before practice or closure.

## Select and checkpoint due practice

Verify the project and participating learner on every invocation. On a reminder callback, confirm the retained appointment is still due and authorized. Use the actual local date and the learner's current budget. From the plugin checkout, this read-only command selects up to two objectives for Robin's May 5 session. Supply the agenda path returned by `--path`.

```sh
python3 skills/knowledge-handoff/scripts/session.py "/path/to/private/agenda.json" --on 2026-05-05 --limit 2
```

Within the agreed scope, the helper selects due critical objectives first and takes one from each eligible scope in a tier before returning for another. It skips already mastered and future work. A private store with different locations can apply the same selection directly to those enrolled records. Check [current implementation evidence](assessment.md#reassess-after-a-change) for each due scope before trusting prior credit or a saved question, then select again if anything changed. Explain a marked change before asking a new scenario. Resume an existing current question when selected. If a record is missing, unreadable, mismatched or ambiguously enrolled, report it privately as unavailable. Preserve its enrollment and offer [fresh practice](assessment.md#start-from-current-evidence).

Follow the [short-session limits and grading procedure](assessment.md#run-a-short-session). Save an unanswered question or a partial explanation in its originating scope. Leave unselected objectives available for the next sitting. Once the practice checkpoint identifies the scopes actually practiced, pass those still enrolled to `--rotate` so others of equal importance can lead next time. The helper moves those scopes to the end, preserving their relative order and the order of the other scopes.

```sh
python3 skills/knowledge-handoff/scripts/session.py "/path/to/private/agenda.json" --rotate LIB-17 --rotate LIB-22
```

“Stop for today” ends the current sitting. Save the learner's place and keep any agreed future appointment. After the sitting, record mastery locally. Use `--remove` for confirmed withdrawals, completed scopes and one-time enrollments confirmed to have ended under the learner's agreement. Clear their project follow-ups as part of the same two-record reconciliation. Establish removal from the learner's decision or verified outcome. A date or selection result alone supplies no removal or rotation decision.

```sh
python3 skills/knowledge-handoff/scripts/session.py "/path/to/private/agenda.json" --remove LIB-17
```

Reconcile the remaining due dates with the learner before setting one next appointment. An unavailable record still counts as outstanding. Close the verified project reminder when no enrollments remain or the learner explicitly cancels future project assessments. Confirm closure before clearing its reference.
