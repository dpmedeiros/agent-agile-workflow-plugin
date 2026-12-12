# Save and resume a learner's handoff

## Locate the learner's record

Identify the project, the participating learner's chosen identity or alias, and the Story or Feature. A stable repository slug works for the project across clones. Confirm an ambiguous learner with the participant.

Reuse an existing private local learner store when it distinguishes all three identifiers. Otherwise use the bundled [status helper](../scripts/status.py) to locate the record. For example, Robin can locate the LIB-17 record from the plugin checkout.

```sh
python3 skills/knowledge-handoff/scripts/status.py --path library-service robin LIB-17
```

Both hosts use the same path on the same machine and OS account. The command prints a path derived from all three identifiers under the OS user's application data directory. It creates no files. If Python is unavailable, choose a private local location for the same three identifiers with the learner.

Before saving, check that the destination is outside every checkout, shared tracker and synced folder. Use owner-only access for the directory and file (0700 and 0600 on POSIX, or the user's private access controls on Windows). Keep personal paths out of project links. Separate aliases distinguish records within one OS account. Use separate OS accounts for access control between people sharing a machine.

Before resuming or updating an existing record, match its `project`, `learner` and `scope` to the requested handoff. Stop on a mismatch. If the private store is unavailable, tell the learner which progress could not be saved or recovered. Resume on a host with access or use another private local location they designate. Communicate grades in the learner's private session.

## Record fields

The shared Story holds delivery evidence and the agreed objective definitions. Each private snapshot records that learner's applicable objectives and attempts. This example has one unanswered question and a manually documented due date.

```json
{
  "project": "library-service",
  "learner": "robin",
  "scope": "LIB-17",
  "revision": "4d21be8",
  "walkthrough": "complete",
  "objectives": [
    {"id": "retry", "importance": "critical", "criterion": "Explain how a retry finds the original hold.", "revision": "4d21be8"}
  ],
  "attempts": [
    {"objective": "retry", "revision": "4d21be8", "date": "2026-05-05", "scenario": "A member retries after the last copy was reserved. Which hold do they get?", "outcome": "pending", "basis": ""}
  ],
  "follow_up": {"due": "2026-05-05", "reference": null},
  "history": [{"date": "2026-05-02", "note": "Walkthrough completed and retry criterion agreed."}]
}
```

Start with `walkthrough` set to `open`, empty objectives and attempts, and a null follow-up. Save a short cursor when a walkthrough pauses. Mark it `complete` on the participant's explicit decision. The top-level revision identifies the implementation last checked. Each objective revision identifies the last material change to its criterion or behavior.

Save each question before asking it. Keep attempts in order with the applicable objective revision. When the learner answers, fill in the pending row. In `basis` record their reasoning, the grading decision and a source or test locator. Include the concept to revisit for a gap. A new attempt gets a new scenario.

Use the local store's revision history when available. Otherwise append short dated entries to `history` for decisions, corrected grades, invalidations, scheduling changes and final mastery. Preserve the previous value and reason for a correction. Keep only enough detail to resume or audit the outcome. Before replacing a record, re-read it and reconcile concurrent changes. Save a complete update atomically using the store's normal mechanism.

## Read the score

Run the helper with Python 3.10 or later and the private record path. The helper reads the file without modifying it.

```sh
python3 skills/knowledge-handoff/scripts/status.py "/path/to/private/record.json"
```

The latest attempt at each objective's applicable revision determines credit. A `demonstrated` objective earns one point. Pending, missed and untested objectives earn zero. The score is the integer percentage rounded down across **all** agreed objectives. An empty set scores zero. Each critical objective counts in that denominator and appears in `critical_remaining` until demonstrated. Completion requires the learner's completed walkthrough and full credit on a nonempty set. The helper tallies recorded judgments. The assessing agent checks their technical basis against the evidence.

Use `mastered`, `remaining` and `pending` to resume. Resolve validation errors against the private history before relying on the score. If Python is unavailable, apply the same count to the local record.

## Arrange a follow-up

Agree the date and time zone with the learner. For the designated owner, offer 2–3 days after actual delivery acceptance and approximately day 7 if needed. For a later contributor, count from their own completed walkthrough. Adapt later intervals to outstanding gaps and availability.

Use an available reminder that can notify this learner privately at the agreed time. A session timer must cover the full interval. Identify the reminder by the exact project, learner and scope. Include just enough information for the learner to invoke `assessment` for the Story. Keep answers, grades and gaps local.

Look up this learner's matching reminder before creating one. Keep one outstanding assessment at a time. Read back the recipient, identity and date after creating or rescheduling. Save a verified reference privately. For an uncertain result, reconcile that exact identity before retrying. If creation cannot be confirmed, save a due date with a null reference and explain that notification and execution are unscheduled or unconfirmed. Give a copyable request such as “Use Knowledge Handoff in assessment mode for LIB-17 as Robin in library-service.”

The helper reports `arrange` when follow-up is needed, `manual` for a due date alone and `scheduled` for a recorded reference. At mastery, `cancel` means verify ownership of the referenced reminder and close it with its facility. Clear `follow_up` after confirming it was closed or consumed. If cleanup fails, preserve the reference, report the outstanding action privately and stop questioning. A stale callback checks the learner's current record before proceeding.
