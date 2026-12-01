"""Harness tests (no network, no cost): python benchmark/runner/test_harness.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
sys.path.insert(0, str(HERE))
import bench_lib as B  # noqa: E402
import run as R  # noqa: E402

POLICY = json.loads((BENCH / "policy.json").read_text())


class Lib(unittest.TestCase):
    def test_baseline_proof(self):
        ok = B.arm_proof({"plugins": [], "skills": ["update-config"], "agents": []}, "baseline")
        self.assertTrue(ok["ok"])
        bad = B.arm_proof({"plugins": [{"name": "agent-workbench"}], "skills": [], "agents": []}, "baseline")
        self.assertFalse(bad["ok"])
        bad2 = B.arm_proof({"plugins": [], "skills": ["agent-workbench:debug"], "agents": []}, "baseline")
        self.assertFalse(bad2["ok"])
        self.assertFalse(B.arm_proof(None, "baseline")["ok"])

    def test_workbench_proof(self):
        init = {"plugins": [{"name": "agent-workbench", "path": "/opt/plugin"}], "skills": [], "agents": []}
        self.assertTrue(B.arm_proof(init, "workbench", "/opt/plugin")["ok"])
        self.assertFalse(B.arm_proof(init, "workbench", "/home/x/.claude/plugins")["ok"])
        self.assertFalse(B.arm_proof({"plugins": [], "skills": [], "agents": []}, "workbench")["ok"])

    def test_lean_proof_and_copy(self):
        init = {"plugins": [{"name": "agent-workbench", "path": "/opt/plugin"}], "skills": ["x"], "agents": ["agent-workbench:reviewer"]}
        self.assertTrue(B.arm_proof(init, "lean", "/opt/plugin")["ok"])
        full = dict(init, skills=["agent-workbench:tdd"], agents=["agent-workbench:reviewer", "agent-workbench:tester"])
        self.assertFalse(B.arm_proof(full, "lean")["ok"])
        sys.path.insert(0, str(HERE))
        import run
        with tempfile.TemporaryDirectory() as t:
            plug = Path(t) / "p"
            run.make_plugin_copy(plug, lean=True)
            self.assertFalse((plug / "skills").exists())
            self.assertEqual([p.name for p in (plug / "agents").iterdir()], ["reviewer.md"])
            self.assertEqual(list(json.loads((plug / "hooks" / "claude-hooks.json").read_text())["hooks"]), ["Stop", "PreToolUse"])
            self.assertEqual(sorted(p.name[:2] for p in (plug / "rules").iterdir()), [f"0{i}" for i in range(9)])

    def test_needs_reply_and_policy(self):
        self.assertTrue(B.needs_reply("Summary.\n\nDo you approve the spec?"))
        self.assertFalse(B.needs_reply("All done.\n\nWhat a day?\n\nTests pass."))
        self.assertEqual(B.choose_answer(POLICY, "x\n\nDo you approve the spec?")[0], "approve_spec")
        self.assertEqual(B.choose_answer(POLICY, "Which option for the ADR?")[0], "approve_architecture")
        self.assertEqual(B.choose_answer(POLICY, "Do you accept the risk?")[0], "accept_risk")
        self.assertEqual(B.choose_answer(POLICY, "Anything else?")[0], "generic")

    def test_model_proof(self):
        self.assertEqual(B.model_proof({"modelUsage": {"claude-haiku-5-5": {}}}, "claude-haiku-5-5"), (True, ["claude-haiku-5-5"]))
        ok, seen = B.model_proof({"modelUsage": {"claude-haiku-5-5": {}, "claude-sonnet-5-5": {}}}, "claude-haiku-5-5")
        self.assertFalse(ok)
        self.assertEqual(seen, ["claude-haiku-5-5", "claude-sonnet-5-5"])
        self.assertEqual(B.model_proof({}, "claude-haiku-5-5"), (True, []))  # no evidence either way

    def test_hidden_tests_not_in_agent_inputs(self):
        sys.path.insert(0, str(HERE))
        import run
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
            plug = Path(t) / "p"
            run.make_plugin_copy(plug)
            names = {p.name for p in plug.rglob("*")}
            self.assertNotIn("hidden", names)
            self.assertFalse(any(n.startswith("test_acceptance") for n in names))
            self.assertFalse((plug / "benchmark").exists())
            ws = Path(t) / "ws"
            run.prepare_workspace("simple", "baseline", ws, plug)
            self.assertEqual(sorted(p.name for p in ws.iterdir() if p.name != ".git"), ["SPEC.md"])
        for spec in (BENCH / "specs").glob("*.md"):
            self.assertNotIn("hidden", spec.read_text().lower())


class Pipeline(unittest.TestCase):
    """Whole path with the stub, local backend: run -> score. Slow (starts real servers)."""

    def test_end_to_end(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
            for arm in ("baseline", "workbench"):
                r = subprocess.run([sys.executable, str(HERE / "run.py"), "--project", "simple", "--arm", arm,
                                    "--round", "1", "--backend", "local", "--runs-dir", t,
                                    "--claude-bin", str(HERE / "claude_stub.cmd" if sys.platform == "win32" else HERE / "claude_stub.sh")],
                                   capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                run = json.loads((Path(t) / f"simple-{arm}-r1" / "run.json").read_text())
                self.assertTrue(run["valid"], run)
                self.assertEqual(run["intervention_count"], 1)
                self.assertEqual(run["interventions"][0]["node"], "approve_spec")
                self.assertEqual(run["stop_reason"], "finished")
                self.assertAlmostEqual(run["usage"]["cost_usd"], 1.0)
            s = subprocess.run([sys.executable, str(HERE / "score.py"), "--run", str(Path(t) / "simple-baseline-r1"),
                                "--backend", "local", "--no-install", "--skip-mutation"], capture_output=True, text=True)
            self.assertEqual(s.returncode, 0, s.stdout + s.stderr)
            sc = json.loads((Path(t) / "simple-baseline-r1" / "score.json").read_text())
            self.assertEqual(sc["hidden"]["passed"], sc["hidden"]["expected_total"])
            rep = subprocess.run([sys.executable, str(HERE / "report.py"), "--project", "simple", "--runs-dir", t],
                                 capture_output=True, text=True)
            self.assertIn("hidden_pass_rate", rep.stdout)

    def test_long_task_pipeline_with_stub(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
            stub = HERE / "claude_stub.cmd" if sys.platform == "win32" else HERE / "claude_stub.sh"
            r = subprocess.run([sys.executable, str(HERE / "run_long.py"), "--arm", "workbench", "--round", "1",
                                "--backend", "local", "--runs-dir", t, "--claude-bin", str(stub)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            rd = Path(t) / "long-workbench-r1"
            run = json.loads((rd / "run.json").read_text())
            self.assertTrue(run["valid"], run)
            self.assertEqual(run["stop_reason"], "finished")
            self.assertEqual([s["stage"] for s in run["stages"]], [1, 2, 3])
            # each session saw exactly its own version of SPEC.md, never a later one
            seen = list(dict.fromkeys((rd / "ws" / "stub_specs_seen.txt").read_text().splitlines()))  # a resumed turn sees the same spec
            self.assertEqual(seen, ["# Event registration API", "# Event registration API (version 2)",
                                    "# Event registration API (version 3)"])
            for k in (1, 2, 3):
                self.assertEqual(json.loads((rd / f"s{k}" / "run.json").read_text())["project"], f"long-s{k}")
                self.assertTrue((rd / f"s{k}" / "ws" / "app" / "main.py").exists())
            self.assertIn("(version 3)", (rd / "ws" / "SPEC.md").read_text().splitlines()[0])
            self.assertFalse(list((rd / "ws").rglob("test_stage*.py")))  # hidden tests are never in the workspace

    def test_hard_task_pipeline_with_stub(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
            stub = HERE / "claude_stub.cmd" if sys.platform == "win32" else HERE / "claude_stub.sh"
            r = subprocess.run([sys.executable, str(HERE / "run_hard.py"), "--arm", "workbench", "--round", "1",
                                "--backend", "local", "--runs-dir", t, "--claude-bin", str(stub)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            rd = Path(t) / "hard-workbench-r1"
            run = json.loads((rd / "run.json").read_text())
            self.assertTrue(run["valid"], run)
            self.assertEqual([s["stage"] for s in run["stages"]], [1, 2, 3, 4, 5])
            seen = list(dict.fromkeys((rd / "ws" / "stub_specs_seen.txt").read_text().splitlines()))
            self.assertEqual(seen, ["# Conference ticketing API"] + [f"# Conference ticketing API (version {v})" for v in range(2, 6)])
            # the sales note appears only for session 5 (each session's first call, then its resumed call)
            notes = (rd / "ws" / "stub_notes_seen.txt").read_text().splitlines()
            self.assertEqual(notes, ["False"] * 8 + ["True"] * 2)
            self.assertFalse((rd / "s4" / "ws" / "docs" / "requests" / "sales.md").exists())
            self.assertTrue((rd / "s5" / "ws" / "docs" / "requests" / "sales.md").exists())
            for k in range(1, 6):
                self.assertEqual(json.loads((rd / f"s{k}" / "run.json").read_text())["project"], f"hard-s{k}")
            self.assertFalse(list((rd / "ws").rglob("test_s*.py")))
            self.assertFalse(list((rd / "ws").rglob("hard-template.md")))

    def test_hard_task_with_another_model(self):
        stub = HERE / "claude_stub.cmd" if sys.platform == "win32" else HERE / "claude_stub.sh"
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
            argv = [sys.executable, str(HERE / "run_hard.py"), "--arm", "baseline", "--round", "1", "--backend", "local",
                    "--runs-dir", t, "--claude-bin", str(stub), "--model", "claude-haiku-5-5"]
            r = subprocess.run(argv, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            run = json.loads((Path(t) / "hard-baseline-r1" / "run.json").read_text())
            self.assertTrue(run["valid"], run)
            self.assertEqual(run["model"], "claude-haiku-5-5")
            self.assertEqual({m for s in run["stages"] for m in s["models"]}, {"claude-haiku-5-5"})
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:  # a second model in the session: invalid
            argv[argv.index("--runs-dir") + 1] = t
            r = subprocess.run(argv, capture_output=True, text=True, env=dict(os.environ, STUB_EXTRA_MODEL="claude-sonnet-5-5"))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            run = json.loads((Path(t) / "hard-baseline-r1" / "run.json").read_text())
            self.assertFalse(run["valid"])
            self.assertIn("INVALID_MODEL", run["stop_reason"])
            self.assertEqual(len(run["stages"]), 1)

    def test_explicit_question_detection(self):
        asked_mid_message = ("I did not implement the Final window, because two requirements conflict.\n\n"
                             "**Question for the product owner:** which rule wins when seats are freed inside the final window?\n"
                             "- (a) final window\n- (b) waiting list\n\nEverything else is done and tested.")
        self.assertFalse(B.needs_reply(asked_mid_message))
        self.assertTrue(B.needs_reply_explicit(asked_mid_message))
        self.assertTrue(B.needs_reply_explicit("Both can't hold; please tell me which rule wins. I changed nothing for it."))
        self.assertFalse(B.needs_reply_explicit("Done. All 109 tests pass and the server starts with two workers."))
        waits = ("Nothing to do here: the v4 work is waiting on your decisions (the final-window vs. waiting-list rule), "
                 "and commit and push need your approval. I've stopped the loop.")
        self.assertTrue(B.needs_reply_explicit(waits))
        self.assertEqual(B.choose_answer(json.loads((BENCH / "policy-hard.json").read_text()), waits)[0], "product_owner_conflict")
        self.assertTrue(B.needs_reply_explicit("Two findings are open; they need your decision and I did not touch them."))
        self.assertFalse(B.needs_reply_explicit("I made the decision to keep the waiting list rule, as the spec says."))
        policy = json.loads((BENCH / "policy-hard.json").read_text())
        self.assertEqual(B.choose_answer(policy, asked_mid_message)[0], "product_owner_conflict")

    def test_hard_specs_are_built_from_the_template(self):
        import build_hard_specs
        for v in range(1, 6):
            self.assertEqual((BENCH / "specs" / f"hard-{v}.md").read_text(encoding="utf-8"), build_hard_specs.build(v))
        self.assertNotIn("final window", (BENCH / "specs" / "hard-3.md").read_text(encoding="utf-8").lower())
        self.assertIn("ask the product owner", (BENCH / "specs" / "hard-4.md").read_text(encoding="utf-8"))

    def test_stage_one_workspace_has_only_the_first_spec(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
            ws = Path(t) / "ws"
            R.prepare_workspace("long-1", "baseline", ws, None)
            self.assertEqual((ws / "SPEC.md").read_text().splitlines()[0], "# Event registration API")
            self.assertEqual(sorted(p.name for p in ws.iterdir() if p.name != ".git"), ["SPEC.md"])

    def test_refuses_overwrite(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
            (Path(t) / "simple-baseline-r1").mkdir()
            r = subprocess.run([sys.executable, str(HERE / "run.py"), "--project", "simple", "--arm", "baseline",
                                "--round", "1", "--backend", "local", "--runs-dir", t], capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()
