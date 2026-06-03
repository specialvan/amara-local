# Requirement Execution Flow

## Flow

1. Intake request using `REQUIREMENT_INTAKE_TEMPLATE.md`.
2. Classify layer (Baseline / Increment / Experimental).
3. Confirm dependency chain and scope boundaries.
4. Launch task with `TASK_LAUNCH_TEMPLATE.md`.
5. Implement with tests first and schema validation.
6. Run verification gates.
7. Update status + roadmap + task docs in same change.
8. Prepare review package with `REVIEW_AUDIT_TEMPLATE.md`.
9. Merge only after approval and passing gates.

## Stop Conditions

Stop and escalate when:
- layer cannot be determined
- baseline boundary is violated
- required tests cannot be produced
- rollback path is unavailable

