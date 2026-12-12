# Contributing

Keep portable procedures in their owning skill under `skills/`. Agile Workflow owns work records and delivery. Knowledge Handoff owns the walkthrough and retention assessments. Keep project-specific paths, tracker conventions, and policies in the adopting project. Validate both manifests and verify that each host can install the plugin and find its skills when you change packaging.

When changing Knowledge Handoff, run the relevant [conversational evals](tests/evals/knowledge_handoff/README.md) alongside the Python regression suite. Use the same learner prompts and starting state when comparing two versions of the skill.

## Contribution license

Unless you explicitly state otherwise, contributions you intentionally submit for inclusion are licensed under section 5 of the [Apache License, Version 2.0](LICENSE.md). You retain copyright. Submit only material you have the right to license, and include required notices for third-party material.

Read the [trademark policy](TRADEMARKS.md) before using project branding in a distribution or service.
