# Save and resume a learner's handoff

## Locate the learner's record

To save or resume progress, identify the project, the participating learner's chosen identity or alias, and the exact scope. Use the Story or Feature ID for a delivery, or `topic:<agreed topic>` for a named capability. A stable repository slug works for the project across clones. Confirm an ambiguous learner before accessing a private record.

Reuse an existing private local learner store when it distinguishes all three identifiers. Otherwise use the bundled [status helper](../scripts/status.py) to locate the record. For example, Robin can locate the LIB-17 record from the plugin checkout.

```sh
python3 skills/knowledge-handoff/scripts/status.py --path library-service robin LIB-17
```

Both hosts use the same path on the same machine and OS account. The command prints a path derived from all three identifiers under the OS user's application data directory. It creates no files. If Python is unavailable, choose a private local location for the same three identifiers with the learner.

Before saving, check that the destination is outside every checkout, shared tracker and synced folder. Use owner-only access for the directory and file (0700 and 0600 on POSIX, or the user's private access controls on Windows). Keep personal paths out of project links. Separate aliases distinguish records within one OS account. Use separate OS accounts for access control between people sharing a machine.

Before resuming or updating a record, match its `project`, `learner` and `scope` to the request. If the record is genuinely absent, [start from current evidence](assessment.md#start-from-current-evidence). If lookup fails, the contents are unreadable or the identity differs, preserve the existing data. Continue from current evidence in the private conversation and identify the limits on saving progress. A new persistent record needs a verified empty destination private to this learner. Use another location only when they designate it.

## Record fields

The shared Story holds delivery evidence and its agreed objective definitions. The private snapshot holds this learner's applicable objectives and attempts. For a topic it also owns the objective definitions and their source locators. This example has one unanswered question and a manually documented due date.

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

For a delivery, start with `walkthrough` set to `open`, empty objectives and attempts, and a null follow-up. Save a short cursor when a walkthrough pauses. Mark it `complete` on the participant's explicit decision. For an opted-in topic, `complete` records the completed refresher. The top-level revision identifies the implementation last checked. Each objective revision identifies the evidence for its current criterion and mechanism.

Save each question before asking it. Keep attempts in order with the applicable objective revision. When the learner answers, fill in the pending row. In `basis` record their reasoning, the grading decision and a source or test locator. Include the concept to revisit for a gap. A new attempt gets a new scenario.

Use the local store's revision history when available. Otherwise append short dated entries to `history` for decisions, corrected grades, invalidations, scheduling changes and final mastery. Preserve the previous value and reason for a correction. Keep only enough detail to resume or audit the outcome. Before replacing a record, re-read it and reconcile concurrent changes. Save a complete update atomically using the store's normal mechanism.

## Read the score

Run the helper with Python 3.10 or later and the private record path. The helper reads the file without modifying it.

```sh
python3 skills/knowledge-handoff/scripts/status.py "/path/to/private/record.json"
```

The latest attempt at each objective's applicable revision determines credit. A `demonstrated` objective earns one point. Pending, missed and untested objectives earn zero. The score is the integer percentage rounded down across **all** agreed objectives. An empty set scores zero. Each critical objective counts in that denominator and appears in `critical_remaining` until demonstrated. Full credit on a nonempty set establishes mastery after a completed walkthrough or from new answers in `unrecorded` practice. An `open` walkthrough keeps the handoff incomplete. The helper tallies recorded judgments. The assessing agent checks their technical basis against the evidence.

Use `mastered`, `remaining` and `pending` to resume. `needs_refresher` lists objectives whose changed evidence still needs to be explained. Follow the [change procedure](assessment.md#reassess-after-a-change) for these objectives. Resolve validation errors against the private history before relying on the score. If Python is unavailable, apply the same count to the local record.

## Arrange a follow-up

Record the agreed timing, time zone and whether the learner requested one assessment or continuing practice in their local history. By default offer the first assessment in 2–3 days. Count from actual delivery acceptance for the designated owner or from the learner’s completed walkthrough or topic refresher. For continuing assessments, aim for about day 7 if needed and adapt later intervals to gaps and availability. A request for one assessment authorizes that session. Offer another if more practice would help and arrange it only if the learner agrees.

Offer the selected objectives in the learner's project session. When they agree to a booking, [create or reuse the project agenda and enroll the requested scope](project-session.md#enroll-an-agreed-follow-up), even for the first or only objective. Naming an objective and date selects what to practice and when. Keep independently manual scopes on their own dates. Book a dedicated scope reminder only when the learner explicitly asks for a separate appointment outside the project session. The agenda owns the verified reminder reference for every enrolled scope, including after a scope reaches mastery.

When scheduling, use a service that can notify this learner privately for the full interval. Before creating a project appointment, look up the exact project, learner and project-session callback. For a separate scoped appointment match its scope ID. A reminder may survive a lost private file. On an authenticated callback or an explicit follow-up request, verify its recipient, identity, due date and scope of consent with the service. Reuse that reference within the learner’s agreement. A missing file supplies no reminder or scheduling consent.

Read back the recipient, identity, callback and date after creating or rescheduling. Save a verified reference privately. Keep answers, grades and gaps out of reminder text. For an uncertain result, reconcile that exact identity before retrying. If creation cannot be confirmed, save the agreed due date with a null reference and explain that notification and execution are unscheduled or unconfirmed. Give a copyable `assessment project` or scope-only request such as “Use Knowledge Handoff in assessment mode for LIB-17 as Robin in library-service.”

For the record owning an appointment, `arrange` means work remains without a due date, `manual` means a due date alone and `scheduled` means a recorded reference. `cancel` calls for closing that verified appointment, including one recovered from the service. A one-time appointment also ends when its agreed session finishes. Verify ownership and confirm closure or consumption before clearing the reference. Clear a manual due date when its agreed session is complete. If cleanup fails, preserve the reference and report the outstanding action privately.
