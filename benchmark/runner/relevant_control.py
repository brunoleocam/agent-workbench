#!/usr/bin/env python3
"""Validity control for relevant.py (added after seeing its results): how often does the agent's suite fail with NO mutant?

Two conditions per run, --times each: "original" (the code as the agent left it) and "unparsed" (every app file
rewritten with ast.unparse, which every mutant also goes through). Same deselected tests and same -x as relevant.py.
Any failure here would have been counted as a caught mutant.

Host:  python benchmark/runner/relevant_control.py run --parallel 2 benchmark/runs-hard/hard-*-r* ...
"""
import argparse
import ast
import glob
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from relevant import IMAGE, STAGE, sh  # noqa: E402


def suite(root, deselect, timeout):
    """None if the suite passes, else the first failure line."""
    e = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    try:
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-x", "-rfE", *deselect],
                           cwd=root, env=e, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return "timeout"
    if r.returncode == 0:
        return None
    lines = [ln for ln in r.stdout.splitlines() if ln.startswith(("FAILED ", "ERROR "))]
    return (lines[0] if lines else "exit %s" % r.returncode)[:200]


def inner(a):
    root = Path(a.root)
    deselect = [x for node in json.loads(a.dropped) for x in ("--deselect", node)]
    files = sorted(p for p in (root / "app").rglob("*.py") if "test" not in p.name.lower())
    originals = {f: f.read_text(encoding="utf-8") for f in files}
    out = {"original": [], "unparsed": []}
    for _ in range(a.times):
        for condition in out:  # interleaved, so machine load hits both alike
            for f, text in originals.items():
                f.write_text(ast.unparse(ast.parse(text)) if condition == "unparsed" else text, encoding="utf-8")
            out[condition].append(suite(root, deselect, a.timeout))
    for f, text in originals.items():
        f.write_text(text, encoding="utf-8")
    print(json.dumps(out))


def one(rd, a):
    rd = Path(rd)
    snap = rd / f"s{STAGE}"
    target = snap / "relevant-control.json"
    measured = snap / "relevant.json"
    if target.exists() or not measured.exists():
        return f"{rd.name}: skipped"
    dropped = json.loads(measured.read_text(encoding="utf-8")).get("agent_tests_dropped") or []
    name = f"bench-control-{rd.parent.name}-{rd.name}"
    sh(["docker", "rm", "-f", name])
    sh(["docker", "create", "--name", name, "--memory", "4g", "--cpus", "2", IMAGE])
    sh(["docker", "start", name])
    try:
        sh(["docker", "cp", str(snap / "ws") + "/.", f"{name}:/work"])
        sh(["docker", "exec", "-u", "root", name, "mkdir", "-p", "/hidden"])
        for f in (HERE / "relevant.py", HERE / "relevant_control.py"):
            sh(["docker", "cp", str(f), f"{name}:/hidden/{f.name}"])
        sh(["docker", "exec", "-u", "root", name, "chown", "-R", "bench", "/work", "/hidden"])
        if (snap / "ws" / "requirements.txt").exists():
            sh(["docker", "exec", "-w", "/work", name, "python", "-m", "pip", "install", "-q", "-r", "requirements.txt"], 600)
        r = sh(["docker", "exec", "-w", "/work", name, "python", "/hidden/relevant_control.py", "inner", "--root", "/work",
                "--times", str(a.times), "--dropped", json.dumps(dropped)], a.times * 2 * 200 + 600)
        try:
            res = json.loads(r.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            return f"{rd.parent.name}/{rd.name}: control failed: {(r.stderr or '')[-300:]}"
    finally:
        sh(["docker", "rm", "-f", name])
    target.write_text(json.dumps(res, indent=1), encoding="utf-8")
    return f"{rd.parent.name}/{rd.name}: " + ", ".join(f"{k} {sum(x is not None for x in v)}/{len(v)} failed" for k, v in res.items())


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("inner")
    i.add_argument("--root", required=True)
    i.add_argument("--dropped", default="[]")
    i.add_argument("--times", type=int, default=8)
    i.add_argument("--timeout", type=int, default=180)
    r = sub.add_parser("run")
    r.add_argument("runs", nargs="+")
    r.add_argument("--parallel", type=int, default=2)
    r.add_argument("--times", type=int, default=8)
    a = ap.parse_args()
    if a.cmd == "inner":
        return inner(a)
    dirs = [d for p in a.runs for d in sorted(glob.glob(p))]
    with ThreadPoolExecutor(a.parallel) as pool:
        for line in pool.map(lambda d: one(d, a), dirs):
            print(line, flush=True)


if __name__ == "__main__":
    main()
