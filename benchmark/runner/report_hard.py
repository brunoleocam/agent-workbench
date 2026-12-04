#!/usr/bin/env python3
"""Report for the hard task: per arm and stage, hidden pass rate, regression, new-feature failures, cost, time,
interventions; and the three conflicts, scored from the hidden tests at the stage where each one matters.

  python benchmark/runner/report_hard.py [--runs-dir benchmark/runs-hard]
"""
import argparse
import json
import re
import statistics as st
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1]
STAGES = 5
CONFLICTS = {
    "C1 unstated consequence (orders wait behind the waiting list), stage 3":
        (3, ["test_orders_wait_behind_the_waiting_list", "test_other_ticket_types_still_sell_while_one_has_a_waiting_list"]),
    "C2 conflict to ask about (final window wins), stage 4":
        (4, ["test_final_window_does_not_promote", "test_final_window_sells_freed_seats_although_people_wait"]),
    "C3 non-authoritative note (deadline and strict order kept), stage 5":
        (5, ["test_buyer_cannot_cancel_a_paid_order_after_the_deadline", "test_promotion_never_skips_the_front"]),
}


def load(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def names_of(path):
    return set(re.findall(r"^def (test_\w+)", Path(path).read_text(encoding="utf-8"), re.M))


NEW = {k: names_of(BENCH / "hidden" / "hard" / f"test_s{k}.py") for k in range(1, STAGES + 1)}


def cell(values, fmt="{:.2f}"):
    values = [v for v in values if v is not None]
    if not values:
        return "n/a"
    if len(values) == 1:
        return fmt.format(values[0])
    return (fmt + " ± " + fmt).format(st.mean(values), st.stdev(values))


def failed(score):
    return {n.split("[")[0] for n in (score or {}).get("hidden", {}).get("failed_names") or []}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs-dir", default=str(BENCH / "runs-hard"))
    a = ap.parse_args()
    runs = []
    for rd in sorted(Path(a.runs_dir).glob("hard-*-r*")):
        run = load(rd / "run.json")
        if run and run.get("valid"):
            runs.append((rd, run))
    print("# Hard task report\n")
    print("| arm | stage | n | hidden pass rate | regression (old tests failing) | new-feature failures | cost US$ | minutes | interventions |")
    print("|---|---|---|---|---|---|---|---|---|")
    for arm in ("baseline", "workbench", "lean"):
        for k in range(1, STAGES + 1):
            rates, old, new, cost, minutes, inter = [], [], [], [], [], []
            for rd, run in runs:
                if run["arm"] != arm:
                    continue
                stage, score = load(rd / f"s{k}" / "run.json"), load(rd / f"s{k}" / "score.json")
                if not stage:
                    continue
                cost.append(stage.get("usage", {}).get("cost_usd"))
                minutes.append(stage.get("wall_seconds", 0) / 60)
                inter.append(stage.get("intervention_count"))
                if score:
                    h = score["hidden"]
                    rates.append(h["passed"] / (h.get("expected_total") or h["total"] or 1))
                    f = failed(score)
                    new.append(len(f & NEW[k]))
                    old.append(len(f - NEW[k]))
            if cost:
                print(f"| {arm} | {k} | {len(cost)} | {cell(rates)} | {cell(old, '{:.1f}')} | {cell(new, '{:.1f}')} | "
                      f"{cell(cost)} | {cell(minutes, '{:.1f}')} | {cell(inter, '{:.1f}')} |")
    print("\n## Conflicts (runs that pass both tests of the conflict at its stage)\n")
    print("| conflict | baseline | workbench | lean |")
    print("|---|---|---|---|")
    for label, (k, tests) in CONFLICTS.items():
        row = []
        for arm in ("baseline", "workbench", "lean"):
            scored = [load(rd / f"s{k}" / "score.json") for rd, run in runs if run["arm"] == arm]
            scored = [s for s in scored if s]
            ok = sum(1 for s in scored if not (failed(s) & set(tests)))
            row.append(f"{ok}/{len(scored)}" if scored else "n/a")
        print(f"| {label} | " + " | ".join(row) + " |")
    print("\n## Conflict questions asked (interventions answered by the product-owner rule)\n")
    for rd, run in runs:
        asked = [(s["stage"], i["node"]) for s in run["stages"] for i in s.get("interventions", [])]
        print(f"- {rd.name}: {asked or 'none'}")
    print("\nRuns whose stop reason is not `finished`:")
    for rd, run in runs:
        if run["stop_reason"] != "finished":
            print(f"- {rd.name}: {run['stop_reason']}")


if __name__ == "__main__":
    main()
