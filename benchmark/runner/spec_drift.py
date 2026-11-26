#!/usr/bin/env python3
"""Spec drift of the long task: after each session, does the Workbench's own spec describe the version the code implements?

  python benchmark/runner/spec_drift.py benchmark/runs-long [benchmark/runs-long-v2 ...]

For each plugin run and stage, checks the feature specs under docs/specs/ for the markers of each version:
stage 2 adds `PATCH` and the waitlist endpoint, stage 3 adds the outbox and the admin cancellation of a checked-in
registration. Also counts the re-entry blocks (`stop blocked: closed feature changed`) in the timeline. Baseline runs
have no docs/specs and are skipped. A marker is a crude, case-insensitive text check: it shows whether the new
behaviour reached the spec at all, not whether the spec is right.
"""
import json
import re
import sys
from pathlib import Path

MARKERS = {2: [r"\bPATCH\b", r"waitlist"], 3: [r"outbox", r"checked.in.{0,80}(admin|administrator)|(admin|administrator).{0,80}checked.in"]}


def spec_text(ws: Path) -> str:
    folder = ws / "docs" / "specs"
    return "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in sorted(folder.glob("*.md"))) if folder.is_dir() else ""


def reentry_blocks(ws: Path) -> int:
    log = ws / ".agent-system" / "timeline" / "events.jsonl"
    if not log.is_file():
        return 0
    count = 0
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("event") == "STOP_GATE_BLOCKED" and "closed feature changed" in str(event.get("summary")):
            count += 1
    return count


def main() -> None:
    print("| runs | run | stage | spec mentions the stage's changes | re-entry blocks so far | cost US$ |")
    print("|---|---|---|---|---|---|")
    for base in sys.argv[1:]:
        for rd in sorted(Path(base).glob("long-*-r*")):
            if "baseline" in rd.name:
                continue
            for k in (2, 3):
                ws = rd / f"s{k}" / "ws"
                if not ws.is_dir():
                    continue
                text = spec_text(ws)
                ok = all(re.search(m, text, re.I | re.S) for m in MARKERS[k])
                run = json.loads((rd / f"s{k}" / "run.json").read_text(encoding="utf-8"))
                cost = run.get("usage", {}).get("cost_usd", 0)
                print(f"| {Path(base).name} | {rd.name} | {k} | {'yes' if ok else 'no'} | {reentry_blocks(ws)} | {cost:.2f} |")


if __name__ == "__main__":
    main()
