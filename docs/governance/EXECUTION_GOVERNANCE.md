# Execution Governance

## Branch and Scope Control

- Work should be scoped per ticket or tightly coupled ticket bundle.
- Do not mix baseline fixes with experimental work in one change set.
- Every change must link to ticket id and layer classification.

## Change Set Requirements

Each change set must include:
- code changes (if applicable)
- test changes/evidence
- document updates (`STATUS`, task file, roadmap if impact exists)

## Rollback Policy

- Define rollback before merge for any baseline-impacting change.
- Keep generated config artifacts versioned and recoverable.

## Promotion Policy

- Experimental output requires explicit promotion review.
- Promotion criteria: stable behavior, passing tests, rollback confirmed.

