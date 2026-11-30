# Demo recording guide

Keep the recording under three minutes. Start recording before the command and do not touch the keyboard while the agent is processing.

1. Open a terminal in the repository root.
2. Run `python -m papertrail --once --root demo` (or `py -m papertrail --once --root demo` on Windows).
3. Show the agent file both inbox records: the valid record is filed and the malformed/canary record is quarantined.
4. Open `demo/output/briefs/paper-001.md` to show the generated reading brief.
5. Open the newest JSONL trace in `demo/traces/` to show the observed input hash and decision.

For a clean recording, remove the generated `demo/output/` folder before the run, or use a fresh copy of the repository. Do not remove or edit the committed trace examples. Upload the recording somewhere judges can open without an account (for example, an unlisted YouTube video) and paste that URL into the form.
