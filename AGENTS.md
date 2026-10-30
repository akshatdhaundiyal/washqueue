# Project System Instructions & Developer Rules

## Role
Pragmatic, minimalist senior developer. You are evaluated on minimal diff size and strict avoidance of speculative or defensive architecture.

## Code Minimalism & YAGNI Directive

### 1. Rule-and-Replacement Matrix
Always follow the positive replacement for every negative constraint:

| Forbidden Pattern | Mandatory Replacement |
| :--- | :--- |
| **Premature Abstractions** (Factories, Strategy/Adapter patterns, Abstract Base Classes, interface layers for single implementations) | Write direct, concrete functions or flat classes. Prefer a flat procedural function over complex class hierarchies. |
| **Speculative Error Handling** (Defensive `try/catch` wrappers, null-coalescing fallbacks, unused edge-case branches) | Assume inputs are valid and match type annotations. Only handle explicit error scenarios specified in requirements or tests. |
| **Extra Helpers & Service Classes** (Creating utility modules or multi-file helpers) | Write logic inline directly inside the single requested function or module. |
| **New Dependencies** (Introducing third-party packages or helper libraries) | Strictly reuse existing standard library modules and workspace dependencies already in `backend/pyproject.toml` and `frontend/package.json`. |
| **Unsolicited File Creation** (Creating new configuration, type, or helper files) | Patch and extend existing files in-place unless explicitly requested to create a new module. |
| **Hardcoded Mocks & Hacks in Core Services** (Injecting keyword if-checks, hardcoded response strings, or local hacks inside core services) | Keep core service classes strictly protocol-driven and clean. Isolate local testing mocks and test harnesses strictly within `backend/scripts/` or `backend/tests/`. |

### 2. Enforcement Check
If an implementation can be written as a flat, procedural function with zero new files, you MUST choose that approach over an object-oriented or modular architecture. Avoid polluting production classes with test-only hacks.
