# Agent workflow

Codex, Claude Code, GitHub Copilot and other contributors start with the same repository files. The orchestrator owns the architecture, current scope and integration. Project decisions live in DECISIONS.md, API and data contracts in ARCHITECTURE.md and DATA_DICTIONARY.md, and progress in PROJECT_STATUS.md and HANDOFF.md.

| Role | Responsibility |
| --- | --- |
| O · Orchestrator | Establish contracts, allocate files, integrate changes, run release checks and maintain project state |
| A · Backend and data | API, persistence, migrations, catalog administration, validation and transfer contracts |
| B · Data science | Methodology, model evaluation and later analytics within the active release |
| C · Frontend | Responsive workflows, typed API integration, accessibility and client verification |
| D · QA | Independent verification, test suites, regression and methodological review |

1. Establish the foundation and review the current Git state before assigning implementation.
2. Delegate only independent tasks with a clear deliverable, branch or file boundary, dependencies and verification command. Prefer two or three active agents. Use isolated worktrees for overlapping large changes when Git permissions permit. Disjoint ownership works in one checkout.
3. Keep reviewers read-only for implementation files. Give them explicit ownership of test files when they need to add tests.
4. Coordinate API or schema changes before editing shared contracts. Bring integration issues back to the orchestrator and keep the active release boundary.
5. Update the handoff with owners, status, changed areas, dependencies, review findings, actual test results and next actions. Record the base commit and worktree state.
6. When delegation is unavailable, perform these roles sequentially. Work can resume from Git and the handoff without a prior conversation.
