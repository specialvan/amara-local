# UE5 Niagara Manga Motion - Governance Spec

Last Updated: 2026-04-24 (Asia/Shanghai)

## 1. Purpose

This project adopts governance-first development so every requirement is:
- classifiable (Baseline / Increment / Experimental / Archive)
- testable (explicit validation gates)
- reversible (rollback path exists before merge)

## 2. Layer Model

### Baseline
Stable and recoverable capability set.  
Allowed work: bug fixes, compatibility fixes, stabilization.

### Increment
Controlled growth path for planned feature delivery.  
Allowed work: scoped features with explicit ticket dependencies.

### Experimental
Isolated exploration that cannot change default pipeline behavior.

### Archive
Historical or superseded documents and artifacts. Not authoritative.

## 3. Authoritative Documents

The following files define current project truth:
- `docs/governance/GOVERNANCE_SPEC.md`
- `docs/governance/START_HERE.md`
- `docs/governance/MAINLINE_INDEX.md`
- `docs/governance/INCREMENT_ROADMAP.md`
- `docs/governance/TESTING_GOVERNANCE.md`
- `docs/governance/EXECUTION_GOVERNANCE.md`
- `docs/increment/phase-1/tasks/T1-T11.md`

## 4. Governance Rules

1. Every new request must be classified into one layer before implementation.
2. Any change affecting Baseline must include rollback guidance.
3. Any Increment work must reference ticket id and dependency chain.
4. Experimental outputs cannot become default without formal promotion review.
5. Status, roadmap, and execution docs must be updated in the same change set.

## 5. Re-scope Triggers

Start a governance re-scope when any condition appears:
- mainline boundary is unclear
- increment starts redefining baseline
- status diverges from roadmap for more than one sprint
- archived docs are used as current truth

## 6. Minimum Control Bundle

This repository must always keep these artifacts available:
- governance spec
- startup path
- short navigation card
- mainline index
- roadmap + phase task index
- requirement intake template
- task launch template
- requirement execution flow
- testing governance
- execution governance
- FAQ
- final document index

