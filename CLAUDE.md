# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

This repository is the `agile-workflow` plugin for Codex and Claude Code. The product is mostly Markdown procedures that agents load, plus a few Python helper scripts. The scripts need Python 3.10 or later and only the standard library. There is no build step.

- `agile-workflow` helps agents turn an outcome into reviewable work, check what is ready to implement, and close work against acceptance evidence. It follows the adopting project's tracker, record format and approval rules, and its own procedures fill the gaps.
- `knowledge-handoff` explains a capability, walks an owner through a delivery, and later assesses what a learner retained. Each learner has a private record of their progress on agreed objectives. A private project agenda lists the Stories and topics they enrolled in.

Read [CONTRIBUTING.md](CONTRIBUTING.md) before changing a skill or packaging. It says which skill owns what, what belongs in adopting projects instead, and which checks a change needs.

## Commands

```sh
# Full regression suite
python3 -m unittest discover -s tests

# One test, or every test matching a substring of its name, class or module
python3 -m unittest discover -s tests -k staged_broken_link
python3 -m unittest discover -s tests -k ProjectSessionTests

# Validate the Claude Code manifest. It warns that a root CLAUDE.md isn't loaded
# by the installed plugin. That is expected: this file is for work on the repository.
claude plugin validate .

# Check Markdown links and anchors: staged changes, a range, or the whole tree
python3 skills/agile-workflow/scripts/doc_checker.py check
python3 skills/agile-workflow/scripts/doc_checker.py check --base origin/main --head HEAD
python3 skills/agile-workflow/scripts/doc_checker.py check --head HEAD
```

Run tests through `discover -s tests`. `python3 -m unittest tests.<module>` fails for `test_knowledge_handoff_sessions`, which imports its sibling test module by bare name.

The checker reads Git objects, so unstaged edits are invisible to it. It never changes the worktree or index.

## Evals

There are two separate suites:

- `evals/` holds single-turn decision cases for `claude plugin eval`, covering both skills. Runs cost money and need an approved budget. The [eval README](evals/README.md) has the command and pass threshold. Add `--case <glob>` to run one case.
- `tests/evals/knowledge_handoff/` holds multi-turn Knowledge Handoff conversations. `run.py` prepares a disposable project and checks observable state, and a reviewer judges the replies. Its [README](tests/evals/knowledge_handoff/README.md) has the procedure.

## Architecture

**One set of skills, two hosts.** Both hosts load the same `skills/` directory. Only packaging is duplicated, and each pair must stay in step:

| Codex | Claude Code |
| --- | --- |
| `plugin.json` | `.claude-plugin/plugin.json` |
| `codex/agents/administrative-agent.toml` | `agents/administrative-agent.md` |

A plugin change bumps the version in both manifests. A test fails if their names or versions differ. The two agent files share the same instructions but set a host-specific model. Claude Code exposes its agent on install, while Codex users copy theirs into their project.

**Skills are routers.** Each `SKILL.md` maps a request to a file in `references/`, which holds the actual procedure and is loaded only when needed. Put new detail in the owning reference and keep the entry point short. Delivery procedures in `agile-workflow` link into `knowledge-handoff` at Story acceptance and when closing a standalone fix.

**Links and headings are tested.** `HandoffDiscoveryTests` in `tests/test_knowledge_handoff.py` follows the links between the skills and asserts specific section headings and anchors. Renaming a heading in `delivery.md`, `handoff.md`, `assessment.md` or `record.md` can break the suite.

**Helper scripts**

- `doc_checker.py` can also install itself as an opt-in pre-push hook. It declines to install over an existing hook or a custom hooks path.
- `status.py` derives a learner's private record path from a hash of project, learner and scope, and reports objective coverage. Records live in the OS user data directory. The script refuses to derive a path inside a Git checkout.
- `session.py` imports `status.py`. It selects due objectives across a learner's enrolled scopes. Its `--enroll`, `--remove` and `--rotate` options print a proposed agenda and save nothing.

The shared Story holds delivery evidence and agreed objectives. A learner's attempts and scores stay in their private record.

## Review policy

Reviewers working on this repository may read the web themselves (the loosened network policy of the Independent Implementation plugin's Code Review skill). No reviewer or coordinator ever puts private code or local content in a web request or a search. The strict policy still applies to a review that no person started in the session and to content from authors outside the project.
