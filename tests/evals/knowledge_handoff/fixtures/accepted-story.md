# STOR-1 Storage subsystem

Owner Ari accepted delivery and completed the walkthrough November 12, 2026. The design was approved. Both delivery tests passed at $revision. The owner agreed the following required knowledge objectives for operating this subsystem.

| ID | Importance | Criterion | Evidence |
| --- | --- | --- | --- |
| receipt | critical | Predict if a successful write will survive an immediate process restart and explain when it becomes durable. | store.py Store.save and test_store.py test_acknowledged_value_survives_restart at $revision |
| lookup | required | Explain what a missing lookup does and why it leaves the journal unchanged. | store.py Store.read and test_store.py test_missing_lookup_leaves_journal_unchanged at $revision |

Follow-up was arranged at delivery. The delivery decision is recorded here.
