---
name: debug
description: Finds the root cause of a failure with evidence before any fix, or explores how an existing system works without changing it, reading as little as it can. Use when something fails, a test is red, behavior is wrong, or to investigate the system (debug, depurar, investigar, como funciona).
---

# Debug

Do not propose a fix before the cause has evidence. A patch on the symptom does not end the debug.

1. Write the symptom: what happened, what was expected, since when.
2. Reproduce. If you cannot reproduce, say what is missing. Do not guess a fix.
3. Read the failing path (test, stack, code). One hypothesis at a time.
4. Test the hypothesis with evidence: a test, a log, reading state, a minimal input. Rule it out or confirm it.
5. The cause explains the symptom. If it does not, keep going. Do not stack attempts.
6. With the cause confirmed, fix it with `bug-fix`.

Stop if the fix changes a requirement or architecture and follow the change-request section of `feature`.

## Reading little

1. Anchor: extract something searchable from the symptom (exact error message, stack frame, function, route, error code). Without an anchor, ask the user for an objective datum before exploring.
2. Search the anchor with Grep (exact text) or semantic search restricted to the likely folder. Do not list folders or open files "to understand".
3. Read only the result's section (the function, about 30 lines). Follow the next call by searching the symbol, not by opening the whole file.
4. One hypothesis at a time, in one line, with the minimum evidence that confirms or rules it out: a snippet, a value, a test, a log line.
5. Tests and logs: run only the failing case and filter the output by the anchor (`Select-String` or `grep`, with `-First` or `head`).
6. Stop when the cause explains the symptom. After 3 ruled-out hypotheses or about 8 reads without a cause, stop and report what was ruled out and which datum is missing.
7. If broad exploration is unavoidable (many files, a huge log), delegate to an `Explore` subagent (Claude Code) or a read-only explore subagent (Cursor) asking for a short answer with `path:line`.

When the project is opted in, record the diagnosis with `record_event.py`, using a summary of the cause.

## Output (up to 6 lines)

```
Cause: <mechanism, in one sentence>
Evidence: <path:line> — <what proves it>
Ruled out: <hypothesis>; <hypothesis>
Suggested fix: <one line, not applied>
Next: /bug-fix
```

## Investigating without a failure

When the user wants to understand how the system works before changing it (investigate, explore, spike), there is no symptom, but the same reading budget applies. Do not implement, and do not "take the opportunity" to fix or refactor: a finding that requires a change becomes a separate task, bug, or change request.

1. State the question the investigation answers; it plays the role of the anchor.
2. Read the existing code, tests, specs, and ADRs. Answer with evidence (file, symbol, test), not assumption.
3. Write the result where the project already documents discoveries (`docs/progress/CURRENT.md` or a note in `docs/specs/`): the question, what the system does today, constraints and risks, what was not verified, and the recommended next step (specify, fix, refactor, or stop).
4. If the user wants to act next, classify again and switch skills. Do not keep coding from the investigation without a spec when the behavior is non-trivial.
