# <Module> Design

Last updated: <YYYY-MM-DD>

## Overview

What this module solves, where it sits in the system, and which modules it touches.

## Responsibilities and boundaries

What the module owns and what it does not own. Point outside-boundary content to the upstream or downstream document instead of expanding it here.

## Interfaces

Describe every public function as signature / parameters / returns / errors. Example:

```text
<return type> <name>(<type> <arg>, ...)
  Parameters: meaning, range and nullability of each argument
  Returns: what success and failure return
  Errors: possible error codes and meanings; write "none" if there are none
```

## Data structures

Key structs, enums and configuration items. For each field give meaning, type and constraints, and mark whether it is persisted.

## Data flow

The main flow and the failure flow, as numbered steps or a Mermaid diagram. Mark decision points and recovery actions.

## Dependencies

Libraries, platform capabilities and external services, plus the fallback when a dependency is missing.

## Test points

Behaviors to cover: normal path, boundary values, error handling and concurrency or timing. Put the actual cases in the test design document.

## Change log

| Date | Version | Notes |
| --- | --- | --- |
| <YYYY-MM-DD> | <version> | <change> |
