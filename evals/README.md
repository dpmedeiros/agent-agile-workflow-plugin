# Evaluate Agile Workflow

The cases check three workflow decisions in disposable examples. They cover approval after a
scope change, duplicate bug intake, and moving unfinished scope while preserving accepted work.
Knowledge Handoff has its own [multi-turn cases](../tests/evals/knowledge_handoff/README.md).

From the checkout, use an authenticated Claude Code account and set the approved run budget.
Each case needs at least two passes in three completed sessions.

```sh
claude plugin eval . --ablation none --runs 3 --threshold 0.6666666666666666 \
  --no-publish --max-cost-usd "$budget" --output-dir "$report_dir"
```

Keep the cases, model, grader and case count fixed when comparing two revisions. Review the
responses against the recorded criteria. The cases exercise decisions from supplied work
records. They leave real work records and trackers untouched.
