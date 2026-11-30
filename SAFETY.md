# Safety and operational limits

## Enforced in code

- No network, subprocess, shell, email, browser, or account integration is imported or exposed.
- Output paths are resolved beneath the selected root; path traversal is rejected.
- Inputs are parsed as JSON data. Text cannot add tools or change the workflow.
- Required fields and dates are validated. Bad records are quarantined, not guessed into the library.
- Duplicate IDs are not appended again.
- The trace records input hashes and decisions; it does not copy abstract text or secrets into the trace.
- Watch mode can be stopped with Ctrl+C. It completes the synchronous current item before exiting.

## Limits

The deterministic checks do not establish whether a paper is trustworthy or whether its claims are true. The local library is a convenience, not a backup. Do not point it at sensitive documents or a production research database.
