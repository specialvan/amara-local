# Testing Governance

## Test Layers

1. Unit tests  
   Validate each ticket service output and schema compliance.

2. Integration tests  
   Validate chained execution across dependent tickets.

3. UE5 validation tests  
   Validate generated config can be consumed by UE5 pipeline tools.

## Mandatory Gates

- Gate A: Every ticket change has unit tests or a documented exception.
- Gate B: Dependency-bound tickets include integration tests.
- Gate C: T8 and onward require end-to-end preview execution evidence.

## Evidence Format

Each delivery must include:
- command list run
- pass/fail summary
- output artifact location
- known risk notes

## Failure Handling

- Any gate failure blocks merge.
- Re-run with root cause notes.
- If unresolved, roll back to last known stable baseline.

