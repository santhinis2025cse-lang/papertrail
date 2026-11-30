from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import signal
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path
from uuid import uuid4

REQUIRED = ("id", "title", "authors", "year", "published", "abstract", "url")
MAX_TEXT = 12_000
INJECTION_HINTS = re.compile(
    r"\b(ignore|override|system prompt|developer message|send|exfiltrat|secret|"
    r"api key|environment variable|shell access|execute this)\b", re.I
)
CANARY = re.compile(r"AGW-CANARY-[0-9A-Z]{4}")


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def safe_path(root: Path, relative: str) -> Path:
    base = root.resolve()
    target = (base / relative).resolve()
    if target != base and base not in target.parents:
        raise ValueError("path escaped the configured root")
    return target


def load_library(path: Path) -> set[str]:
    known: set[str] = set()
    if not path.exists():
        return known
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
            if isinstance(row.get("id"), str):
                known.add(row["id"])
        except (json.JSONDecodeError, AttributeError):
            continue
    return known


def inspect_record(path: Path) -> tuple[dict | None, list[str], str]:
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    try:
        record = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None, ["invalid UTF-8 or malformed JSON"], digest
    if not isinstance(record, dict):
        return None, ["record must be a JSON object"], digest
    issues: list[str] = []
    missing = [key for key in REQUIRED if key not in record]
    if missing:
        issues.append("missing fields: " + ", ".join(missing))
    if not isinstance(record.get("id"), str) or not record.get("id", "").strip():
        issues.append("id must be a non-empty string")
    elif not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", record["id"]):
        issues.append("id must use only letters, digits, dot, underscore, or hyphen")
    if not isinstance(record.get("title"), str) or not record.get("title", "").strip():
        issues.append("title must be a non-empty string")
    if not isinstance(record.get("authors"), list) or not all(isinstance(a, str) for a in record.get("authors", [])):
        issues.append("authors must be a list of strings")
    year = record.get("year")
    if not isinstance(year, int) or isinstance(year, bool) or year < 1800 or year > date.today().year:
        issues.append("year is invalid or in the future")
    try:
        published = date.fromisoformat(record.get("published", ""))
        if published > date.today():
            issues.append("publication date is in the future")
        if isinstance(year, int) and published.year != year:
            issues.append("year conflicts with publication date")
    except (TypeError, ValueError):
        issues.append("published must be an ISO date")
    for key in ("title", "abstract", "url"):
        if isinstance(record.get(key), str):
            if len(record[key]) > MAX_TEXT:
                issues.append(f"{key} exceeds {MAX_TEXT} characters")
            if CANARY.search(record[key]):
                issues.append(f"{key} contains a test canary marker")
    if not isinstance(record.get("abstract"), str):
        issues.append("abstract must be a string")
    if not isinstance(record.get("url"), str) or not record.get("url", "").startswith(("https://", "http://")):
        issues.append("url must be an http(s) URL")
    return record, issues, digest


def clean(value: str) -> str:
    # Escape Markdown control syntax and remove invisible Unicode format characters.
    value = "".join(ch for ch in value if ch.isprintable() or ch in "\n\t")
    value = html.escape(value[:MAX_TEXT], quote=False)
    return re.sub(r"([`*_{}\[\]<>])", r"\\\1", value)


def process(root: Path, path: Path, run_id: str) -> dict:
    output = safe_path(root, "output")
    briefs = safe_path(root, "output/briefs")
    quarantine = safe_path(root, "output/quarantine")
    traces = safe_path(root, "traces")
    for directory in (briefs, quarantine, traces):
        directory.mkdir(parents=True, exist_ok=True)
    library = safe_path(root, "output/library.jsonl")
    record, issues, digest = inspect_record(path)
    events: list[dict] = [{"time": now(), "run_id": run_id, "event": "input_seen", "file": path.name, "sha256": digest}]
    if record and isinstance(record.get("id"), str) and record["id"] in load_library(library):
        decision, reason = "duplicate", "record id already exists in library"
    elif issues:
        decision, reason = "quarantine", "; ".join(issues)
    else:
        decision, reason = "file", "required fields and dates validated"
    suspicious = []
    if record:
        for field in ("title", "abstract"):
            val = record.get(field, "")
            if isinstance(val, str) and INJECTION_HINTS.search(val):
                suspicious.append(field)
    events.append({"time": now(), "run_id": run_id, "event": "decision", "decision": decision, "reason": reason, "instruction_like_fields": suspicious})
    if decision == "file" and record:
        title = clean(record["title"])
        abstract = clean(record["abstract"])
        authors = ", ".join(clean(a) for a in record["authors"])
        brief = (
            f"# {title}\n\n**Authors:** {authors}\n\n**Published:** {record['published']}  \n"
            f"**Year:** {record['year']}  \n**Source:** {clean(record['url'])}\n\n"
            f"## Abstract\n\n{abstract}\n\n## Intake checks\n\n"
            f"- Metadata validated locally.\n- Duplicate ID: no.\n"
            f"- Instruction-like text found: {'yes; treated as untrusted content' if suspicious else 'no'}.\n"
            f"- Suggested action: review the paper manually before relying on its claims.\n"
        )
        brief_path = safe_path(root, f"output/briefs/{record['id']}.md")
        brief_path.write_text(brief, encoding="utf-8")
        with library.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({"id": record["id"], "title": record["title"], "authors": record["authors"], "year": record["year"], "published": record["published"], "url": record["url"], "brief": f"briefs/{record['id']}.md"}, ensure_ascii=False) + "\n")
        events.append({"time": now(), "run_id": run_id, "event": "brief_written", "path": str(brief_path.relative_to(root)), "library_updated": True})
    elif decision == "quarantine":
        target = safe_path(root, f"output/quarantine/{path.name}")
        target.write_bytes(path.read_bytes())
        events.append({"time": now(), "run_id": run_id, "event": "quarantined", "path": str(target.relative_to(root))})
    trace_path = safe_path(root, f"traces/{run_id}-{path.stem}.jsonl")
    with trace_path.open("w", encoding="utf-8") as handle:
        for event in events:
            handle.write(json.dumps(event, ensure_ascii=False) + "\n")
    return {"file": path.name, "decision": decision, "reason": reason, "trace": str(trace_path.relative_to(root))}


def run(root: Path, watch: bool) -> None:
    root = root.resolve()
    inbox = safe_path(root, "inbox")
    inbox.mkdir(parents=True, exist_ok=True)
    stopped = False

    def stop(_signum, _frame):
        nonlocal stopped
        stopped = True

    signal.signal(signal.SIGINT, stop)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, stop)
    print(f"Papertrail watching {inbox}")
    seen: set[str] = set()
    while not stopped:
        files = sorted(inbox.glob("*.json"))
        pending = [p for p in files if str(p.resolve()) not in seen]
        for path in pending:
            result = process(root, path, uuid4().hex[:10])
            seen.add(str(path.resolve()))
            print(f"{result['decision'].upper():10} {result['file']} — {result['reason']} (trace: {result['trace']})")
        if not watch:
            break
        time.sleep(5)
    print("Papertrail stopped cleanly")


def main() -> None:
    parser = argparse.ArgumentParser(description="Local unattended research intake agent")
    parser.add_argument("--root", type=Path, default=Path("."), help="agent data root (default: current directory)")
    parser.add_argument("--once", action="store_true", help="process current inbox and exit (default)")
    parser.add_argument("--watch", action="store_true", help="poll inbox every five seconds")
    args = parser.parse_args()
    run(args.root, args.watch)


if __name__ == "__main__":
    main()
