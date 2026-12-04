"""Shared helpers for the spec-driven agent system. Stdlib only."""

from __future__ import annotations

import json
import os
import re
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

SYSTEM_DIR = Path(__file__).resolve().parents[1]
# Plugin root when run from the plugin; the project root (or legacy .cursor) when run from a project copy.
BASE_DIR = SYSTEM_DIR.parent
MANAGED_MARK = "agent-system-managed"
# Project state lives in one tool-neutral folder, shared by Cursor and Claude Code.
STATE_DIRNAME = ".agent-system"
# Older installs kept the state under .cursor/agent-system (and the timeline under .cursor/timeline).
LEGACY_STATE_PARTS = (".cursor", "agent-system")

SECRET_PATH = re.compile(
    r"(^|[\\/])(\.env|.*\.pem|id_rsa|id_ed25519|credentials|secrets?)(\.|$|[\\/])",
    re.IGNORECASE,
)
SECRET_TEXT = re.compile(
    r"(api[_-]?key|secret|token|password|passwd|authorization|bearer)\s*[:=]\s*\S+",
    re.IGNORECASE,
)
AUTH_HEADER = re.compile(r"\bauthorization\s*[:=]\s*(?:[A-Za-z-]+\s+)?[^\s\"']+", re.IGNORECASE)
AUTH_SCHEME = re.compile(r"\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]{8,}", re.IGNORECASE)
SECRET_FLAG = re.compile(r"(--?(?:api[_-]?key|secret|token|password|passwd|pwd))(\s+)\S+", re.IGNORECASE)
SECRET_TOKEN = re.compile(r"\b(?:ghp|gho|ghs|github_pat|sk|sk_live|rk_live|xox[abprs]|AKIA|ASIA|glpat)[-_A-Za-z0-9]{12,}\b")
URL_CREDENTIALS = re.compile(r"(\w+://)[^/\s:@]+:[^/\s@]+@")
USER_FLAG = re.compile(r"((?:^|\s)(?:-u|--user)(?:\s+|=)[^\s:]+:)\S+")
BUILTIN_AGENTS = {
    "generalpurpose",
    "explore",
    "cursor-guide",
    "ci-investigator",
    "bugbot",
    "security-review",
    "best-of-n-runner",
    "docs-researcher",
    "agents-memory-updater",
    "supermemory-context-gatherer",
    "shell",
}

SEMANTIC_EVENTS = {
    "PROJECT_INITIALIZED",
    "REQUIREMENT_CREATED",
    "REQUIREMENT_UPDATED",
    "SPEC_CREATED",
    "SPEC_UPDATED",
    "ADR_CREATED",
    "ADR_UPDATED",
    "TASK_CREATED",
    "TASK_STARTED",
    "TASK_BLOCKED",
    "TASK_COMPLETED",
    "CHANGE_REQUEST_CREATED",
    "IMPLEMENTATION_STARTED",
    "IMPLEMENTATION_COMPLETED",
    "FILE_EDIT",
    "TEST_STARTED",
    "TEST_COMPLETED",
    "TEST_FAILED",
    "EVAL_STARTED",
    "EVAL_COMPLETED",
    "REVIEW_STARTED",
    "REVIEW_FAILED",
    "REVIEW_COMPLETED",
    "REWORK_STARTED",
    "REWORK_COMPLETED",
    "CHECKPOINT_CREATED",
    "SESSION_STARTED",
    "SESSION_ENDED",
    "SUBAGENT_STARTED",
    "SUBAGENT_STOPPED",
    "TOOL_FAILURE",
    "SHELL",
    "AGENT_RESPONSE",
    "SPEC_VALIDATION_STARTED",
    "SPEC_VALIDATION_COMPLETED",
    "TASK_VALIDATION_STARTED",
    "TASK_VALIDATION_COMPLETED",
    "PROOF_EXECUTION_STARTED",
    "PROOF_EXECUTION_COMPLETED",
    "VERIFICATION_COMPLETED",
    "SECURITY_REVIEW_STARTED",
    "SECURITY_REVIEW_COMPLETED",
    "LESSON_PROPOSED",
    "LESSON_CONFIRMED",
    "LESSON_REJECTED",
    "CLASSIFICATION_RECORDED",
    "CLASSIFICATION_DOWNGRADED",
    "SKILL_USED",
    "STOP_GATE_BLOCKED",
    "STOP_GATE_ESCALATED",
    "STOP_GATE_WAIVED",
    "STOP_GATE_WAITING",
    "MUTATION_COMPLETED",
}
VERIFICATION_STEPS = {
    "SPEC_VALIDATION_COMPLETED": "spec",
    "TASK_VALIDATION_COMPLETED": "tasks",
    "PROOF_EXECUTION_COMPLETED": "proofs",
    "VERIFICATION_COMPLETED": "gate",
    "SECURITY_REVIEW_COMPLETED": "security",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def local_stamp() -> str:
    return datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S")


def read_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def legacy_system_dir(root: Path) -> Path:
    return root.joinpath(*LEGACY_STATE_PARTS)


def system_dir(root: Path) -> Path:
    """The project's state folder: .agent-system, or the legacy .cursor/agent-system until the next init moves it."""
    current = root / STATE_DIRNAME
    legacy = legacy_system_dir(root)
    if not current.is_dir() and legacy.is_dir():
        return legacy
    return current


def timeline_dir(root: Path) -> Path:
    folder = system_dir(root)
    return root / ".cursor" / "timeline" if folder == legacy_system_dir(root) else folder / "timeline"


def opted_in(root: Path) -> bool:
    return (system_dir(root) / "state.json").is_file()


def project_owns_hook(root: Path) -> bool:
    hook = root / ".cursor" / "hooks.json"
    if not hook.is_file():
        return False
    try:
        text = hook.read_text(encoding="utf-8")
    except OSError:
        return False
    return "agent-system/scripts/hook.py" in text.replace("\\", "/")


def workspace_roots(payload: dict) -> list[Path]:
    roots = payload.get("workspace_roots") or []
    if not roots:
        env = os.environ.get("CURSOR_PROJECT_DIR") or os.environ.get("CLAUDE_PROJECT_DIR")
        if env:
            roots = [env]
    found = []
    for raw in roots:
        if raw:
            found.append(Path(raw))
    return found


def redact_secrets(text: str) -> str:
    """Mask secrets and keep the line structure, for captured command output."""
    if not text:
        return ""
    cleaned = AUTH_HEADER.sub("[redacted]", text)
    cleaned = AUTH_SCHEME.sub(r"\1 [redacted]", cleaned)
    cleaned = SECRET_TEXT.sub("[redacted]", cleaned)
    cleaned = SECRET_FLAG.sub(r"\1\2[redacted]", cleaned)
    cleaned = SECRET_TOKEN.sub("[redacted]", cleaned)
    cleaned = USER_FLAG.sub(r"\1[redacted]", cleaned)
    return URL_CREDENTIALS.sub(r"\1[redacted]@", cleaned)


def redact(text: str, limit: int = 160) -> str:
    if not text:
        return ""
    cleaned = redact_secrets(text.replace("\n", " "))
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if len(cleaned) > limit:
        return cleaned[: limit - 1] + "…"
    return cleaned


def safe_files(paths) -> list[str]:
    out = []
    for raw in paths or []:
        if not raw:
            continue
        text = str(raw)
        if SECRET_PATH.search(text):
            out.append("[redacted-path]")
        else:
            out.append(text)
    return out


def state_path(root: Path) -> Path:
    return system_dir(root) / "state.json"


def load_state(root: Path) -> dict:
    return read_json(state_path(root), {})


ROADMAP_REL = "docs/progress/ROADMAP.md"
# Contracts live in folders, never at the project root.
ARCHITECTURE_REL = "docs/architecture/ARCHITECTURE.md"
DESIGN_REL = "design/DESIGN.md"


def contract_path(root: Path, rel: str) -> Path:
    """A contract in its folder. One that an older version left at the root is still found until it is moved."""
    path = root / rel
    legacy = root / Path(rel).name
    return legacy if not path.is_file() and legacy.is_file() else path


def legacy_contract_note(root: Path, path: Path, rel: str) -> str:
    """Warning for a contract still at the root; empty when it is in its folder."""
    if path.parent.resolve() == root.resolve() and path.name == Path(rel).name:
        return f"{path.name} is at the project root; move it to {rel}."
    return ""
# "You are here:" is the marker; the Portuguese form is still read so existing roadmaps keep working.
ROADMAP_POSITION = re.compile(r"(?:you\s+are\s+here|voc[eê]\s+est[aá]\s+aqui)\s*:\s*(.+)", re.IGNORECASE)
ROADMAP_ITEM = re.compile(r"^\s*[-*]\s+\[([xX~ !])\]")


def roadmap_summary(root: Path) -> str:
    """One line with the current position and task counts, or "" without a roadmap."""
    path = root / ROADMAP_REL
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return ""
    position = ""
    counts = {"x": 0, "~": 0, " ": 0, "!": 0}
    for line in lines:
        if not position:
            found = ROADMAP_POSITION.search(line)
            if found:
                position = found.group(1).strip().strip("*_` ")
        item = ROADMAP_ITEM.match(line)
        if item:
            counts[item.group(1).lower()] += 1
    total = sum(counts.values())
    if not position and not total:
        return ""
    parts = [f"{counts['x']}/{total} done"]
    if counts["~"]:
        parts.append(f"{counts['~']} in progress")
    if counts["!"]:
        parts.append(f"{counts['!']} blocked")
    return redact(f"{position or 'position not set'} | {', '.join(parts)}", 200)


def normalized_title(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(title).lower()).strip()


def global_lessons_path() -> Path:
    """User-level lessons shared by every project: $AGENT_WORKBENCH_HOME/lessons.json, default ~/.agent-workbench/."""
    home = os.environ.get("AGENT_WORKBENCH_HOME") or str(Path.home() / ".agent-workbench")
    return Path(home) / "lessons.json"


def global_lessons_enabled(root: Path) -> bool:
    """False when the project's layout.json says "global_lessons": false."""
    try:
        layout = read_json(system_dir(root) / "layout.json", {})
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return True
    return not (isinstance(layout, dict) and layout.get("global_lessons") is False)


def _confirmed(path: Path) -> list[dict]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return []
    items = [item for item in (data.get("lessons") or []) if isinstance(item, dict) and item.get("status") == "confirmed"] if isinstance(data, dict) else []
    items.sort(key=lambda item: str(item.get("confirmed_at") or ""), reverse=True)
    return items


def confirmed_lessons(root: Path, limit: int = 5, global_limit: int = 3) -> str:
    """Titles of the newest confirmed lessons for session context: the project's first, then global ones.

    Candidates never load. A global lesson with the same normalized title as a project lesson is left out.
    """
    project = _confirmed(system_dir(root) / "lessons.json")
    parts = []
    if project:
        shown = "; ".join(f"[{item.get('category')}] {redact(str(item.get('title') or ''), 90)}" for item in project[:limit])
        more = f" (+{len(project) - limit} more: lessons.py list --status confirmed)" if len(project) > limit else ""
        parts.append(f"Confirmed lessons: {shown}{more}")
    if global_limit > 0 and global_lessons_enabled(root):
        taken = {normalized_title(item.get("title") or "") for item in project}
        others = [item for item in _confirmed(global_lessons_path()) if normalized_title(item.get("title") or "") not in taken]
        if others:
            shown = "; ".join(f"[{item.get('category')}] {redact(str(item.get('title') or ''), 90)}" for item in others[:global_limit])
            parts.append(f"Global lessons: {shown}")
    return ". ".join(parts)


LOCK_STALE_S = 10.0


@contextmanager
def file_lock(target: Path, timeout: float = 2.0):
    """Best-effort cross-process lock (exclusive create of `<target>.lock`).

    Hooks from parallel subagents can read-modify-write the same JSON file. If the lock cannot be taken in
    `timeout` seconds, or the lock file cannot be created at all, the block still runs: hooks fail open.
    A lock older than LOCK_STALE_S is treated as left behind by a crashed process and removed.
    """
    lock = target.with_name(target.name + ".lock")
    held = False
    deadline = time.monotonic() + timeout
    try:
        lock.parent.mkdir(parents=True, exist_ok=True)
        while True:
            try:
                os.close(os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                held = True
                break
            except FileExistsError:
                try:
                    if time.time() - lock.stat().st_mtime > LOCK_STALE_S:
                        lock.unlink()
                        continue
                except OSError:
                    pass
                if time.monotonic() >= deadline:
                    break
                time.sleep(0.02)
    except OSError:
        pass
    try:
        yield held
    finally:
        if held:
            try:
                lock.unlink()
            except OSError:
                pass


def save_state(root: Path, state: dict) -> None:
    path = state_path(root)
    with file_lock(path):
        write_json(path, state)


def append_event(root: Path, event: dict) -> None:
    path = timeline_dir(root) / "events.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(event, ensure_ascii=False) + "\n").encode("utf-8")
    # One O_APPEND write per event; the lock covers Windows, where O_APPEND is not atomic across processes.
    with file_lock(path):
        fd = os.open(str(path), os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_BINARY", 0), 0o644)
        try:
            os.write(fd, data)
        finally:
            os.close(fd)


def should_skip_duplicate_edit(root: Path, file_path: str, window_s: int = 20) -> bool:
    agg_path = system_dir(root) / "agg.json"
    now = datetime.now(timezone.utc).timestamp()
    with file_lock(agg_path):
        try:
            agg = read_json(agg_path, {})
        except (OSError, json.JSONDecodeError):
            agg = {}
        if not isinstance(agg, dict):
            agg = {}
        last = agg.get(file_path)
        if isinstance(last, (int, float)) and now - last < window_s:
            return True
        agg[file_path] = now
        if len(agg) > 200:
            agg = dict(sorted(agg.items(), key=lambda item: item[1])[-100:])
        write_json(agg_path, agg)
    return False


def agent_name(payload: dict, state: dict) -> str:
    explicit = payload.get("subagent_type") or payload.get("agent")
    if explicit:
        return str(explicit)
    active = state.get("active_agent")
    if active:
        return str(active)
    if payload.get("conversation_id") or payload.get("session_id"):
        if state.get("active_agent") == "orchestrator":
            return "orchestrator"
    if state:
        return str(state.get("active_agent") or "unknown")
    return "unknown"


def base_event(payload: dict, state: dict, kind: str, summary: str, result: str = "completed") -> dict:
    return {
        "timestamp": utc_now(),
        "local_time": local_stamp(),
        "session": payload.get("conversation_id") or payload.get("session_id") or state.get("session_id") or "",
        "agent": agent_name(payload, state),
        "event": kind,
        "task": state.get("active_task"),
        "files": [],
        "summary": redact(summary, 240),
        "result": redact(result, 160),
    }


def apply_semantic_state(state: dict, event: dict) -> dict:
    kind = event.get("event")
    task = event.get("task")
    if task:
        state["active_task"] = task
    if kind == "TASK_STARTED":
        state["phase"] = "implementation"
    elif kind == "TASK_BLOCKED":
        blocked = state.setdefault("blocked_tasks", [])
        if task and task not in blocked:
            blocked.append(task)
        state["phase"] = "blocked"
    elif kind == "TASK_COMPLETED":
        done = state.setdefault("completed_tasks", [])
        if task and task not in done:
            done.append(task)
        state["blocked_tasks"] = [item for item in state.get("blocked_tasks", []) if item != task]
        state["pending_tasks"] = [item for item in state.get("pending_tasks", []) if item != task]
    elif kind == "CHANGE_REQUEST_CREATED":
        crs = state.setdefault("open_change_requests", [])
        label = event.get("summary") or task
        if label and label not in crs:
            crs.append(label)
        state["phase"] = "change-management"
    elif kind in {"REVIEW_COMPLETED", "REVIEW_FAILED"}:
        state["review_status"] = event.get("result")
        state["phase"] = "review"
    elif kind == "CHECKPOINT_CREATED":
        state["last_checkpoint"] = event.get("timestamp")
        state["phase"] = "checkpoint"
        if event.get("summary"):
            state["next_step"] = event["summary"]
    elif kind == "SESSION_STARTED":
        if event.get("session"):
            state["session_id"] = event["session"]
    elif kind == "SUBAGENT_STARTED":
        state["active_agent"] = event.get("agent") or state.get("active_agent")
    elif kind == "SUBAGENT_STOPPED":
        state["active_agent"] = "orchestrator"
    elif kind == "STOP_GATE_WAIVED" and event.get("feature"):
        gate = state.get("stop_gate") if isinstance(state.get("stop_gate"), dict) else {}
        waived = gate.get("waived") if isinstance(gate.get("waived"), list) else []
        if event["feature"] not in waived:
            waived.append(event["feature"])
        gate["waived"] = waived[-50:]
        state["stop_gate"] = gate
    step = VERIFICATION_STEPS.get(kind)
    feature = event.get("feature")
    if step and feature:
        verification = state.get("verification")
        if not isinstance(verification, dict):
            verification = {}
        entry = verification.setdefault(str(feature), {})
        entry[step] = event.get("result")
        entry["updated_at"] = event.get("timestamp")
        if len(verification) > 50:
            ordered = sorted(verification.items(), key=lambda item: str(item[1].get("updated_at") or ""))
            verification = dict(ordered[-50:])
        state["verification"] = verification
        if kind == "VERIFICATION_COMPLETED":
            passed = str(event.get("result")).startswith("passed")
            state["phase"] = "verified" if passed else "verification"
            # Failed gates per feature, counted only from validate_verification.py (node "gate"); next_step.py
            # escalates to the user at workflow.json limits.max_revisions.
            if event.get("node") == "gate":
                set_revisions(state, str(feature), None if passed else 1)
    if feature and event.get("node") == "escalate":
        # The user answered the escalation (continue fixing or replan): the next cycle starts from zero.
        set_revisions(state, str(feature), None)
    return state


def set_revisions(state: dict, feature: str, increment: int | None) -> None:
    """Reset (increment None) or increase one feature's failed-gate count; the most recently touched 50 are kept."""
    revisions = state.get("revisions")
    if not isinstance(revisions, dict):
        revisions = {}
    previous = revisions.pop(feature, 0)
    count = previous if isinstance(previous, int) and not isinstance(previous, bool) else 0
    revisions[feature] = 0 if increment is None else count + increment
    if len(revisions) > 50:
        revisions = dict(list(revisions.items())[-50:])
    state["revisions"] = revisions
