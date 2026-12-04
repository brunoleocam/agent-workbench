"""A finding that can only be closed by changing specified behaviour waits for the user's decision."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from support import SCRIPTS, run, write  # noqa: E402
from test_enforcement import failing_feature, pass_gate, state, stop  # noqa: E402

ROOT = SCRIPTS.parents[1]


def finding(severity: str = "blocker", status: str = "open", decision: str = "", marker: str = "yes") -> str:
    lines = [
        "", "### FIND-002: a request that can never be served blocks sales",
        f"- Severity: {severity}", f"- Status: {status}", f"- Spec change: {marker}",
    ]
    if decision:
        lines.append(f"- Decision: {decision}")
    return "\n".join(lines) + "\n"


def closed_then(root: Path, text: str) -> Path:
    """A feature whose gate passes, with one more finding in the review."""
    failing_feature(root)
    pass_gate(root)
    review = root / "docs" / "reviews" / "feat.md"
    write(root, "docs/reviews/feat.md", review.read_text(encoding="utf-8") + text)
    return root


def gate(root: Path) -> tuple[int, dict]:
    done = run("validate_verification.py", ["--root", str(root), "--feature", "feat", "--json", "--no-record"])
    return done.returncode, {(item["level"], item["code"]) for item in json.loads(done.stdout)["results"]}


def gate_with(tmp: str, text: str) -> tuple[int, set]:
    return gate(closed_then(Path(tmp) / "p", text))


def test_open_spec_change_finding_waits_for_the_user() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        code, items = gate_with(tmp, finding())
        assert code == 1
        assert ("FAIL", "needs-user-decision") in items
        assert ("FAIL", "blocking-finding") not in items


def test_open_minor_spec_change_finding_only_warns() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        code, items = gate_with(tmp, finding(severity="minor"))
        assert code == 0
        assert ("WARN", "needs-user-decision") in items


def test_spec_change_finding_cannot_be_closed_without_the_user_decision() -> None:
    for status in ("resolved", "accepted"):
        with tempfile.TemporaryDirectory() as tmp:
            code, items = gate_with(tmp, finding(status=status))
            assert code == 1, status
            assert ("FAIL", "decision-missing") in items, status


def test_spec_change_finding_closes_with_the_user_decision() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        code, _ = gate_with(tmp, finding(status="resolved", decision="the user chose to refuse the request"))
        assert code == 0


def test_findings_without_the_marker_behave_as_before() -> None:
    for marker in ("no", "none"):
        with tempfile.TemporaryDirectory() as tmp:
            code, items = gate_with(tmp, finding(marker=marker))
            assert code == 1, marker
            assert ("FAIL", "blocking-finding") in items, marker


def test_stop_lets_the_session_end_to_ask_the_user() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = failing_feature(Path(tmp) / "p")
        pass_gate(root)
        review = root / "docs" / "reviews" / "feat.md"
        passing = review.read_text(encoding="utf-8")
        write(root, "docs/reviews/feat.md", passing.replace("status: PASS", "status: FAIL") + finding())
        first = stop(root)
        assert first.get("decision") != "block"
        assert "FIND-002" in first.get("systemMessage", "")
        assert stop(root, active=True) == {}  # told once
        entry = state(root)["stop_gate"]["features"]["feat"]
        assert entry.get("blocks", 0) == 0 and not entry.get("escalated_reasons")
        assert not state(root)["classifications"]["feat"].get("closed")
        write(root, "docs/reviews/feat.md", passing + finding(status="resolved", decision="keep the spec as it is"))
        assert stop(root) == {}
        assert state(root)["classifications"]["feat"].get("closed")


def test_stop_still_blocks_other_failures_and_protects_the_pending_finding() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = failing_feature(Path(tmp) / "p")  # proofs never ran
        review = root / "docs" / "reviews" / "feat.md"
        write(root, "docs/reviews/feat.md", review.read_text(encoding="utf-8") + finding())
        reply = stop(root)
        assert reply.get("decision") == "block"
        assert "FIND-002" in reply["reason"] and "do not change the code" in reply["reason"].lower()


def test_instructions_name_the_marker() -> None:
    for relative in (
        "agents/reviewer.md", "agents/security-reviewer.md", "rules/04-change-management.mdc", "rules/05-code-review.mdc",
        "skills/code-review/SKILL.md", "skills/security-review/SKILL.md", "agent-system/docs/artifacts.md",
        "agent-system/templates/CLAUDE.md",
    ):
        assert "Spec change" in (ROOT / relative).read_text(encoding="utf-8"), relative
