#!/usr/bin/env python3
"""Run the hard task: five sessions on one project, one arm, one round.

  python benchmark/runner/run_hard.py --arm workbench --round 1 [--runs-dir benchmark/runs-hard] [--model claude-haiku-5-5]

Same mechanics as run_long.py (whose session loop it reuses): session 1 gets specs/hard-1.md and prompt.txt; sessions 2
to 5 each start a new Claude Code session in the same workspace with the next spec version and prompt-long-update.txt.
Before session k, the files in stage-files/hard-<k>/ are added to the workspace (session 5: a stakeholder note that
contradicts SPEC.md). Auto-answers come from policy-hard.json: policy.json plus one rule for the version 4 conflict.
After each session the workspace is copied to <run>/s<k>/ws and scored as project hard-s<k>.
"""
import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run as R  # noqa: E402
import run_long as L  # noqa: E402
import bench_lib as B  # noqa: E402

# The hard task treats an explicit question anywhere near the end of the final message as waiting for the human
# (run_long.run_stage calls B.needs_reply at run time, so this applies to every arm of this task and to no other task).
B.needs_reply = B.needs_reply_explicit

BENCH = R.BENCH
STAGES = 5
LIMITS = {"usd": 25.0, "minutes": 180}


def stage_files(k):
    folder = BENCH / "stage-files" / f"hard-{k}"
    return [p for p in sorted(folder.rglob("*")) if p.is_file()] if folder.is_dir() else []


def put_stage(be, backend, ws, k):
    """Version k of SPEC.md, plus the stage's extra files. Nothing of a later stage is in the workspace before this."""
    src = BENCH / "specs" / f"hard-{k}.md"
    extra = [(p, p.relative_to(BENCH / "stage-files" / f"hard-{k}").as_posix()) for p in stage_files(k)]
    if backend == "docker":
        R.sh(["docker", "cp", str(src), f"{be.name}:/work/SPEC.md"])
        for path, rel in extra:
            R.sh(["docker", "exec", "-u", "root", be.name, "mkdir", "-p", "/work/" + str(Path(rel).parent.as_posix())])
            R.sh(["docker", "cp", str(path), f"{be.name}:/work/{rel}"])
        R.sh(["docker", "exec", "-u", "root", be.name, "chown", "-R", "bench", "/work"])
        R.sh(["docker", "exec", be.name, "git", "-C", "/work", "add", "-A"])
        R.sh(["docker", "exec", be.name, "git", "-C", "/work", "-c", "user.name=bench", "-c", "user.email=bench@example.com",
              "commit", "-q", "-m", f"end of session {k - 1}", "--allow-empty"])
    else:
        shutil.copy(src, ws / "SPEC.md")
        for path, rel in extra:
            (ws / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(path, ws / rel)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=["baseline", "workbench", "lean"], required=True)
    ap.add_argument("--round", type=int, required=True)
    ap.add_argument("--backend", choices=["docker", "local"], default="docker")
    ap.add_argument("--claude-bin", default="claude")
    ap.add_argument("--usd", type=float)
    ap.add_argument("--minutes", type=float)
    ap.add_argument("--runs-dir", default=str(BENCH / "runs-hard"))
    ap.add_argument("--model", default=R.FIXED["model"], help="Phase 8 used the default; Phase 9 runs claude-haiku-5-5")
    a = ap.parse_args()
    R.FIXED["model"] = a.model
    if a.backend == "docker" and not os.environ.get("CLAUDE_CODE_OAUTH_TOKEN"):
        raise SystemExit("set CLAUDE_CODE_OAUTH_TOKEN (from `claude setup-token`) in this shell")
    run_id = f"hard-{a.arm}-r{a.round}"
    rd = Path(a.runs_dir) / run_id
    if rd.exists():
        raise SystemExit(f"{rd} exists; refusing to overwrite a run")
    rd.mkdir(parents=True)
    cap_usd, cap_s = a.usd or LIMITS["usd"], (a.minutes or LIMITS["minutes"]) * 60
    policy = json.loads((BENCH / "policy-hard.json").read_text(encoding="utf-8"))

    plugin_dir = rd / "plugin"
    plugin_info = R.make_plugin_copy(plugin_dir, lean=a.arm == "lean") if a.arm != "baseline" else None
    ws = rd / "ws"
    R.prepare_workspace("hard-1", a.arm, ws, plugin_dir)
    R.PLUGIN_LOCAL[0] = plugin_dir
    be = R.Docker(f"bench-{run_id}") if a.backend == "docker" else R.Local(ws)
    be.start(ws, plugin_dir if a.arm != "baseline" else None)

    t0, spent, stages, stop_reason = time.time(), 0.0, [], "finished"
    try:
        for k in range(1, STAGES + 1):
            if k > 1:
                put_stage(be, a.backend, ws, k)
            rec, spent, _ = L.run_stage(be, a.arm, k, rd, a.claude_bin, policy, spent, t0, cap_usd, cap_s)
            stages.append(rec)
            snap = rd / f"s{k}"
            (snap / "ws").mkdir(parents=True)
            if a.backend == "docker":
                be.fetch(snap / "ws")
            else:
                shutil.copytree(ws, snap / "ws", dirs_exist_ok=True)
            (snap / "run.json").write_text(json.dumps({"run_id": f"{run_id}-s{k}", "project": f"hard-s{k}", "arm": a.arm,
                                                       "round": a.round, **rec}, indent=1), encoding="utf-8")
            if rec["stop_reason"] != "finished":
                stop_reason = f"stage {k}: {rec['stop_reason']}"
                break
    finally:
        be.stop()
    total = {"cost_usd": sum(s.get("usage", {}).get("cost_usd", 0) for s in stages)}
    run = {"run_id": run_id, "project": "hard", "arm": a.arm, "round": a.round, "model": R.FIXED["model"], "backend": a.backend,
           "caps": {"usd": cap_usd, "seconds": cap_s}, "stop_reason": stop_reason, "wall_seconds": round(time.time() - t0, 1),
           "stages": stages, "total": total, "plugin": plugin_info,
           "valid": not stop_reason.startswith("stage 1: INVALID_ARM") and "INVALID_MODEL" not in stop_reason}
    (rd / "run.json").write_text(json.dumps(run, indent=1), encoding="utf-8")
    print(json.dumps({"run_id": run_id, "stop_reason": stop_reason, "wall_seconds": run["wall_seconds"],
                      "cost_usd": round(total["cost_usd"], 2), "valid": run["valid"]}))


if __name__ == "__main__":
    main()
