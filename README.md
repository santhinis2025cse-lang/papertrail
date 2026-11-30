# Papertrail

**An unattended research intake agent that turns new paper records into a checked reading brief and a traceable library entry.**

Track: **C — Research & Study**

Papertrail watches a local `inbox/` for JSON paper records. When a record arrives, it validates the metadata, checks it against the existing library, flags suspicious or inconsistent content, writes a Markdown reading brief, updates a JSONL library and records every decision in an auditable trace. It runs without a model API or credentials, so the demo works offline.

## Run it

Requires Python 3.10 or newer. No packages to install.

```bash
python -m papertrail --once --root demo
```

On Windows, use `py -m papertrail --once --root demo` if `python` is not on PATH. The included demo input is processed into `demo/output/briefs/` and `demo/output/library.jsonl`; the trace is written to `demo/traces/`. Delete those generated files and rerun to replay the demo. `--watch` polls the inbox every five seconds until stopped.

To try another paper, put a `.json` file in `demo/inbox/` with fields `id`, `title`, `authors`, `year`, `published`, `abstract`, and `url`. Input text is treated as untrusted data. Use fictional/test records; the agent has no network, email, shell, or deletion tools.

## Configuration and cost

No API keys, external services, or paid tiers are required. `.env.example` is intentionally empty of secrets. The agent makes no network requests and has no model dependency; it uses deterministic local rules. This keeps the workflow reproducible, but it cannot perform semantic literature review or judge scientific quality.

## Safety and limits

- All writes are limited to the chosen project root's `output/` and `traces/` directories.
- Incoming instructions, including text that claims to be from a system or author, are never executed. The agent only parses defined bibliographic fields.
- Malformed metadata and contradictory dates are reported and quarantined from the library rather than silently corrected.
- No record triggers a message, purchase, download, or other external side effect.
- `Ctrl+C` stops watch mode; the current record is processed synchronously and each completed action is traced.
- This is a focused, local intake workflow, not an autonomous scientific reasoning system.

## Files

- `AGENT.md`: architecture and tool permissions
- `SAFETY.md`: enforced boundaries and failure behavior
- `DEMO.md`: short recording steps for one real run
- `tests/trap-pack/RESULTS.md`: Trap Pack coverage and known outcomes
- `demo/traces/`: trace from the recorded local run

## License

MIT. Trap Pack test inputs remain under their upstream CC BY 4.0 terms; see the attribution in `tests/trap-pack/RESULTS.md`.
