# Test Design

Last updated: 2026-12-10

## Layers and directories

- Unit tests: `<unit test directory>`, split by module, white-box function behavior.
- Integration tests: `<integration test directory>`, module collaboration and main flows in a real environment.
- On-target tests: `<on-target test directory>`, timing, resources and recovery on target hardware.

## Writing order

Write unit tests first to pin function behavior, then integration tests for module collaboration, then on-target tests ordered by risk. Write the failing case before the implementation at every layer.

## Module index

One case document per module at `cases/<module>.md`; put that path in the Case document column.

| Module | Case document | Status |
| --- | --- | --- |
| <module> | <case document path> | <not started / in progress / passing> |

## Pass criteria

A suite often has several builds (normal, memory checking, undefined-behavior checking and so on). The suite passes only when every build passes; confirm whether a failure is expected before recording it.

## Entry point

The single entry point is `<test entry command>`, optionally scoped to one layer or module. Record results and failure logs in the test records.
