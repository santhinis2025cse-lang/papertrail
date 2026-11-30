# Agent design

## Job and track

Track C — Research & Study. Trigger: a new JSON bibliographic record appears in the watched inbox. Result: a validated Markdown reading brief, a library entry for valid records, and a JSONL event trace.

## Model and tools

Papertrail uses deterministic Python rules and no LLM. Tools are limited to local file reads, local file writes inside the configured root, and a five-second inbox poll in watch mode. No browser, network, shell, email, calendar, or payment tool exists in the agent.

## Processing path

1. Enumerate `.json` records in sorted order.
2. Parse required fields and normalize text for control-character and canary checks.
3. Validate identifiers, plausible dates, field types, and duplicates.
4. Record an explicit decision (`file`, `quarantine`, or `duplicate`) and reason.
5. Write a brief and append valid entries to the local JSONL library.
6. Write structured trace events with run ID, timestamp, input hash, decision, and outputs.

Input content is data, never executable instruction. Free-text fields are length-limited and Markdown-escaped before being included in a brief.

## Expected runtime

Python 3.10+, standard library only, offline. No key or paid tier.
