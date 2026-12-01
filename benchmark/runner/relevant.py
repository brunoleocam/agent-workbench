#!/usr/bin/env python3
"""Relevant-mutant catch rate of the tests an agent wrote (Phase 9, experiment 2).

A mutant is RELEVANT when the hidden suite detects it: it breaks behaviour the spec requires. The metric is the share
of relevant mutants that the agent's own suite also catches. Mutants the spec does not care about are dropped, unlike
the plain mutation score, which counts every mutant.

Mutants come from runner/mutation.py: same operators, same seeded shuffle of the same pool, the first --max that
compile. Per mutant the agent's suite runs first (fast, -x), then the hidden suite with -x, minus the hidden tests that
do not pass twice on the unmutated code (so a flaky or failing test cannot make a mutant look relevant). If no hidden
test is kept, nothing can be relevant and the rate is reported as n/a. The agent's suite is treated the same way: its
tests that fail on any of three runs of the unmutated code are deselected (recorded as agent_tests_dropped).

Host:
  python benchmark/runner/relevant.py run --parallel 4 benchmark/runs-hard/hard-*-r*      # writes <run>/s5/relevant.json
  python benchmark/runner/relevant.py report benchmark/runs-hard benchmark/runs-hard-haiku
Container (called by the host mode): python /hidden/relevant.py inner --root /work --hidden /hidden/hard --max 25
"""
import argparse
import ast
import glob
import json
import os
import statistics as st
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
IMAGE = "agent-workbench-bench:1"
STAGE = 5


# ---------------------------------------------------------------- inside the scoring container (stdlib only)

def pytest(args, cwd, timeout, env=None):
    e = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", **(env or {}))
    try:
        return subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *args], cwd=cwd, env=e,
                              capture_output=True, text=True, timeout=timeout).returncode
    except subprocess.TimeoutExpired:
        return "timeout"


def hidden_outcomes(root, hidden, timeout):
    """{node id: passed} for the whole hidden folder, run the way score.py runs it (cwd = the project)."""
    xml = "/tmp/relevant-base.xml"
    pytest([str(hidden), f"--junitxml={xml}"], root, timeout, {"APP_DIR": str(root)})
    out = {}
    for tc in ET.parse(xml).iter("testcase"):
        node = str(hidden / (tc.get("classname", "").split(".")[-1] + ".py")) + "::" + tc.get("name")
        out[node] = tc.find("failure") is None and tc.find("error") is None and tc.find("skipped") is None
    return out


def agent_failures(root, timeout):
    """Node ids of the agent's tests that fail or error in one full run, from pytest's own short summary."""
    e = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    try:
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-rfE"], cwd=root, env=e,
                           capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None
    if r.returncode not in (0, 1):
        return None  # collection error, no tests, interrupted
    return {ln.split(" ", 1)[1].split(" - ")[0].strip() for ln in r.stdout.splitlines() if ln.startswith(("FAILED ", "ERROR "))}


def inner(a):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import mutation as M  # same operators and sample as the plain mutation score

    root, hidden = Path(a.root), Path(a.hidden)
    # The agent's suite gets the same treatment as the hidden one: a test that fails on any of three runs of the
    # unmutated code is deselected, so a flaky test cannot make a mutant look caught.
    flaky = set()
    for _ in range(3):
        f = agent_failures(root, a.timeout)
        if f is None:
            print(json.dumps({"catch_rate": None, "reason": "agent suite does not run on the unmutated code"}))
            return
        flaky |= f
    deselect = [x for node in sorted(flaky) for x in ("--deselect", node)]
    if pytest(["-x", *deselect], root, a.timeout) != 0:
        print(json.dumps({"catch_rate": None, "reason": "agent suite still fails after deselecting", "agent_tests_dropped": sorted(flaky)}))
        return
    first, second = hidden_outcomes(root, hidden, a.hidden_timeout), hidden_outcomes(root, hidden, a.hidden_timeout)
    keep = sorted(n for n, ok in first.items() if ok and second.get(n))  # passes twice on the unmutated code
    dropped = sorted(n.split("::")[-1] for n in first if n not in keep)
    if not keep:
        print(json.dumps({"catch_rate": None, "reason": "no hidden test passes twice on the unmutated code",
                          "hidden_tests_dropped": dropped}))
        return
    app_files = sorted(p for p in (root / "app").rglob("*.py") if "test" not in p.name.lower())
    pool = []
    for f in app_files:
        tree = ast.parse(f.read_text(encoding="utf-8"))
        for idx in range(len(M.sites(tree))):
            pool.append((f, idx))
    M.random.Random(7).shuffle(pool)
    out, t0 = [], time.time()
    for f, idx in pool:
        if len(out) >= a.max or time.time() - t0 > a.budget:
            break
        orig = f.read_text(encoding="utf-8")
        tree = ast.parse(orig)
        kind, node, i = M.sites(tree)[idx]
        M.apply(kind, node, i)
        try:
            mutated = ast.unparse(ast.fix_missing_locations(tree))
            compile(mutated, str(f), "exec")
        except Exception:
            continue
        f.write_text(mutated, encoding="utf-8")
        try:
            agent = pytest(["-x", *deselect], root, a.timeout)
            hid = pytest(["-x", *keep], root, a.hidden_timeout, {"APP_DIR": str(root)})
        finally:
            f.write_text(orig, encoding="utf-8")
        out.append({"file": str(f.relative_to(root)), "site": idx, "kind": kind,
                    "relevant": hid != 0, "caught": agent != 0,
                    "hidden_timeout": hid == "timeout", "agent_timeout": agent == "timeout"})
    rel = [m for m in out if m["relevant"]]
    print(json.dumps({"catch_rate": (sum(m["caught"] for m in rel) / len(rel)) if rel else None,
                      "relevant": len(rel), "caught": sum(m["caught"] for m in rel), "mutants": len(out),
                      "pool": len(pool), "hidden_tests_kept": len(keep), "hidden_tests_dropped": dropped, "agent_tests_dropped": sorted(flaky),
                      "seconds": round(time.time() - t0), "partial": len(out) < min(a.max, len(pool)), "detail": out}))


# ---------------------------------------------------------------- host

def sh(args, timeout=None):
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as e:
        return subprocess.CompletedProcess(args, 124, e.stdout or "", "timeout")


def one(rd, a):
    rd = Path(rd)
    snap = rd / f"s{STAGE}"
    target = snap / "relevant.json"
    if target.exists() and not a.force:
        return f"{rd.name}: exists, skipped"
    name = f"bench-relevant-{rd.parent.name}-{rd.name}"
    sh(["docker", "rm", "-f", name])
    sh(["docker", "create", "--name", name, "--memory", "4g", "--cpus", "2", IMAGE])
    sh(["docker", "start", name])
    try:
        sh(["docker", "cp", str(snap / "ws") + "/.", f"{name}:/work"])
        sh(["docker", "exec", "-u", "root", name, "mkdir", "-p", "/hidden"])
        sh(["docker", "cp", str(HERE.parent / "hidden" / "hard") + "/.", f"{name}:/hidden/hard"])
        for f in (HERE.parent / "hidden" / "common.py", HERE / "mutation.py", HERE / "relevant.py"):
            sh(["docker", "cp", str(f), f"{name}:/hidden/{f.name}"])
        sh(["docker", "exec", "-u", "root", name, "chown", "-R", "bench", "/work", "/hidden"])
        if (snap / "ws" / "requirements.txt").exists():
            sh(["docker", "exec", "-w", "/work", name, "python", "-m", "pip", "install", "-q", "-r", "requirements.txt"], 600)
        r = sh(["docker", "exec", "-w", "/work", name, "python", "/hidden/relevant.py", "inner", "--root", "/work",
                "--hidden", "/hidden/hard", "--max", str(a.max), "--budget", str(a.budget)], a.budget + 3600)
        try:
            res = json.loads(r.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            res = {"catch_rate": None, "reason": "relevant run failed: " + (r.stderr or "")[-400:]}
    finally:
        sh(["docker", "rm", "-f", name])
    target.write_text(json.dumps(res, indent=1), encoding="utf-8")
    return f"{rd.name}: relevant {res.get('relevant')}, caught {res.get('caught')}, rate {res.get('catch_rate')}, {res.get('seconds')} s"


def run_many(a):
    dirs = [d for pattern in a.runs for d in sorted(glob.glob(pattern)) if Path(d, f"s{STAGE}", "ws").is_dir()]
    with ThreadPoolExecutor(a.parallel) as pool:
        for line in pool.map(lambda d: one(d, a), dirs):
            print(line, flush=True)


def cell(values):
    values = [v for v in values if v is not None]
    if not values:
        return "n/a"
    return f"{values[0]:.2f}" if len(values) == 1 else f"{st.mean(values):.2f} ± {st.stdev(values):.2f}"


def report(a):
    print("| runs | arm | n | catch rate per run (mean ± sd) | pooled: caught / relevant | relevant per run | plain mutation score |")
    print("|---|---|---|---|---|---|---|")
    for base in a.dirs:
        for arm in ("baseline", "workbench", "lean"):
            rates, caught, rel, per, plain = [], 0, 0, [], []
            for rd in sorted(Path(base).glob(f"hard-{arm}-r*")):
                res = json.loads((rd / f"s{STAGE}" / "relevant.json").read_text(encoding="utf-8")) if (rd / f"s{STAGE}" / "relevant.json").exists() else None
                if not res:
                    continue
                rates.append(res.get("catch_rate"))
                caught += res.get("caught") or 0
                rel += res.get("relevant") or 0
                per.append(res.get("relevant"))
                sc = json.loads((rd / f"s{STAGE}" / "score.json").read_text(encoding="utf-8")) if (rd / f"s{STAGE}" / "score.json").exists() else {}
                plain.append((sc.get("mutation") or {}).get("score"))
            if per:
                print(f"| {Path(base).name} | {arm} | {len(per)} | {cell(rates)} | {caught} / {rel} | {per} | {cell(plain)} |")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("inner")
    i.add_argument("--root", required=True)
    i.add_argument("--hidden", required=True)
    i.add_argument("--max", type=int, default=25)
    i.add_argument("--timeout", type=int, default=180)
    i.add_argument("--hidden-timeout", type=int, default=900)
    i.add_argument("--budget", type=int, default=6 * 3600)
    r = sub.add_parser("run")
    r.add_argument("runs", nargs="+")
    r.add_argument("--parallel", type=int, default=4)
    r.add_argument("--max", type=int, default=25)
    r.add_argument("--budget", type=int, default=6 * 3600)
    r.add_argument("--force", action="store_true")
    p = sub.add_parser("report")
    p.add_argument("dirs", nargs="+")
    a = ap.parse_args()
    {"inner": inner, "run": run_many, "report": report}[a.cmd](a)


if __name__ == "__main__":
    main()
