# Copilot Workspace Instructions

## Purpose
Ensure planning artifacts are reviewed through explicit handovers before implementation starts.
Ensure all code changes are reviewed through explicit architecture, security, and QA handovers before final sign-off.

## Planning Workflow (Mandatory)
When the user asks to create, update, or review a PRD, roadmap, proposal, or implementation plan:

1. Run a PM review first using the `PM Plan Reviewer` agent.
2. Run a UX review second using the `UX Plan Reviewer` agent.
3. Reconcile both reviews into concrete plan updates.
4. Return a final summary with:
- PM decision and top required revisions.
- UX decision and top required revisions.
- What changed in the document after both reviews.
- Any remaining open decisions and proposed owner.

Do not treat planning work as complete until both PM and UX handovers are finished.

## Trigger Hints
Apply the mandatory planning workflow when prompts include terms like:
- `prd`
- `product requirements`
- `implementation plan`
- `roadmap`
- `milestones`
- `scope`
- `go/no-go`
- `ux flow`

Also apply when the edited file is under `docs/` and appears to be a planning artifact.

## Review Quality Bar
For planning tasks, require:
- Explicit decision status from each reviewer.
- Blockers and required revisions listed clearly.
- Traceability between requested outcomes and plan sections.
- A short acceptance checklist before implementation starts.

## Implementation Handoff
After PM and UX sign-off on plan quality:
- Proceed to technical implementation planning or coding tasks.
- Preserve unresolved policy questions in an `Open Decisions` section.
- If review findings conflict, prefer conditional delivery and call out tradeoffs.

## Code Review Workflow (Mandatory)
When the user asks for any code change (new feature, fix, refactor, test update, dependency update, or release change):

1. Run architecture review first using the `Architecture Cost Reviewer` agent.
2. Run security review second using the `Security Runtime Reviewer` agent.
3. Run QA review last using the `QA Outcome Reviewer` agent.
4. Reconcile all findings into concrete code or plan updates.
5. Return a final summary with:
- Architecture recommendation and top required revisions.
- Security recommendation and top required revisions.
- QA recommendation and top required revisions.
- What changed after all three reviews.
- Remaining risks and explicit owner.

Do not treat a coding task as complete until all three handovers are finished in this sequence: Architect -> Security -> QA.

## Code Review Trigger Hints
Apply the mandatory code review workflow when prompts include terms like:
- `implement`
- `fix`
- `refactor`
- `bug`
- `feature`
- `code change`
- `pull request`
- `test`
- `release`

Also apply when edited files are source code, tests, configuration, infrastructure, or runtime policies.

## Code Review Quality Bar
For code-change tasks, require:
- Explicit decision status from each reviewer.
- Blockers and required revisions listed clearly.
- Evidence of mitigations for architecture and security findings.
- QA-visible outcomes and test evidence for critical paths.
- A short sign-off checklist before completion.

## Code Change Completion Gate
Before final response on coding tasks, confirm:
- Architect review complete.
- Security review complete.
- QA sign-off complete.
- Any unresolved findings are documented with risk acceptance owner.
