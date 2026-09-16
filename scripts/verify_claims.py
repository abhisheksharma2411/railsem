"""Check every number in the paper against the results files."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
PAPER = ROOT / "paper" / "railsem.tex"


def load(name: str) -> dict | None:
    p = RESULTS / name
    return json.loads(p.read_text()) if p.exists() else None


def build_claims() -> list[tuple[str, object, object]]:
    e1, e2 = load("e1_refinement.json"), load("e2_synthesis.json")
    e3, e4 = load("e3_timing.json"), load("e4_renaming.json")
    e5 = load("e5_granularity.json")
    c: list[tuple[str, object, object]] = []

    if e1:
        h = e1["headline"]
        c.append(("machines", 12, h["machines"]))
        c.append(("machines that refine", 2, h["n_refining"]))
        c.append(("which refine", ["card", "incremental_auth"], sorted(h["refining"])))
        c.append(("archetypes refining", 1, h["archetypes_refining"]))
        c.append(("archetypes", 6, h["archetypes"]))
        c.append(("documented refining", 1, h["documented_refining"]))
        c.append(("documented configurations", 6, h["documented"]))
        c.append(("availability violations", 20, h["totals"]["availability"]))
        c.append(("timing violations", 8, h["totals"]["timing"]))
        c.append(("safety violations", 0, h["totals"]["safety"]))
        c.append(("total violations", 28,
                  sum(h["totals"].values())))
        prov = e1["documented_provenance"]
        c.append(("adyen default validity days", 10.0,
                  prov["adyen_card_default"]["documented"]["validity_days"]))
        c.append(("stripe default max captures", 1,
                  prov["stripe_card_default"]["documented"]["max_captures"]))
        c.append(("stripe multicapture max captures", 51,
                  prov["stripe_multicapture"]["documented"]["max_captures"]))
        c.append(("documented fields that disagree", 3,
                  len(e1["documented_disagreements"])))

    if e2:
        h = e2["headline"]
        c.append(("interface operations", 5, len(h["interface_operations"])))
        c.append(("surviving over archetypes", ["authorize", "capture"],
                  h["surviving_over_archetypes"]))
        c.append(("surviving over documented",
                  ["authorize", "capture", "refund", "void"],
                  h["surviving_over_documented"]))
        c.append(("surviving over everything", ["authorize", "capture"],
                  h["surviving_over_everything"]))
        c.append(("all syntheses verified", True, h["all_verified"]))
        c.append(("onboarding orders tried", 24, e2["config"]["orders_tried"]))
        sole = e2["onboarding"]["sole_cause"]
        c.append(("refund lost to", "instant", sole.get("refund")))
        c.append(("capture_partial lost to", "ach", sole.get("capture_partial")))
        c.append(("void lost to", "ach", sole.get("void")))
        widened = {w["op"]: w["now"] for w in e2["over_archetypes"]["widened"]}
        c.append(("settlement widens to", "[0,7]d", widened.get("settle")))
        c.append(("dispute window widens to", "[0,180]d", widened.get("dispute")))

    if e3:
        h = e3["headline"]
        c.append(("structurally clean machines", 3, h["structurally_clean"]))
        c.append(("clean structurally but wrong on the clock",
                  ["adyen_multiple_partial_captures"],
                  h["clean_structurally_but_wrong_on_the_clock"]))
        c.append(("timing share of violations %", 28.6,
                  round(100 * h["share_of_violations_that_are_timing"], 1)))

    if e4:
        h = e4["headline"]
        c.append(("safety violations before renaming", 2, h["safety_violations_before"]))
        c.append(("safety violations after renaming", 0, h["safety_violations_after"]))
        c.append(("renames that fire nothing", ["sepa"], h["renames_that_fire_nothing"]))
        by = {r["rail"]: r for r in e4["rows"]}
        c.append(("ach unused window days", 60, by["ach"]["unused_window_days"]))
        c.append(("sepa unused window days", 64, by["sepa"]["unused_window_days"]))
        c.append(("ach return window", "[0,60]d", by["ach"]["native_window"]))
        c.append(("sepa reversal window", "[0,56]d", by["sepa"]["native_window"]))
    if e5:
        h = e5["headline"]
        c.append(("timing violations surveyed", 8, h["base_timing_violations"]))
        c.append(("violations with margin above one day", 7,
                  h["violations_surviving_n_day_error"]["1"]))
        c.append(("violations with margin above three days", 5,
                  h["violations_surviving_n_day_error"]["3"]))
        c.append(("smallest margin, days", 1, h["smallest_violation_margin_days"]))
        c.append(("satisfied timing checks", 87, h["timing_checks_satisfied"]))
        c.append(("satisfied checks with zero slack", 86,
                  h["satisfied_checks_with_zero_slack"]))
        by = {(r["how"], r["days"]): r for r in e5["sweep"]}
        c.append(("new timing violations from widening one day", 77,
                  by[("widen", 1)]["delta_vs_base"]))
        c.append(("machines refining after widening one day", 0,
                  by[("widen", 1)]["machines_refining"]))
        c.append(("violations removed by narrowing three days", 1,
                  -by[("narrow", 3)]["delta_vs_base"]))
        c.append(("verdicts changed by narrowing three days", [],
                  by[("narrow", 3)]["verdict_changed_for"]))
        adyen = [v for v in e5["violation_margins"]
                 if v["machine"] == "adyen_multiple_partial_captures"]
        c.append(("adyen multiple-partial-captures margin, days", 3,
                  adyen[0]["excess_days"] if adyen else None))
        ach = [v for v in e5["violation_margins"]
               if v["machine"] == "ach" and v["op"] == "settle"]
        c.append(("ach settle margin, days", 1,
                  ach[0]["excess_days"] if ach else None))

    if e1:
        prov = e1["documented_provenance"]
        fields = (("capture bound", ("capture_bound", "max_captures",
                                     "over_capture", "over_capture_limit",
                                     "remainder")),
                  ("validity", ("validity", "expiry")))
        documented = sum(
            1 for p in prov.values() for _f, keys in fields
            if any(k in p.get("sources", {}) for k in keys))
        c.append(("documented timing parameters", 8, documented))
        c.append(("timing parameters in total", 30, len(prov) * 5))
        c.append(("profiles documenting a window", 0, sum(
            1 for p in prov.values()
            if {"settlement window", "refund window", "dispute window"}
            - set(p.get("assumed", [])))))

    return c


def main() -> int:
    claims = build_claims()
    if not claims:
        print("no results files found; run the experiments first")
        return 1
    bad = []
    for desc, stated, computed in claims:
        if isinstance(stated, float) and isinstance(computed, (int, float)):
            ok = abs(float(stated) - float(computed)) <= 0.051
        else:
            ok = stated == computed
        if not ok:
            bad.append((desc, stated, computed))

    print(f"checked {len(claims)} numeric claims against results/")
    for desc, stated, computed in bad:
        print(f"  MISMATCH  {desc}: paper says {stated!r}, results give {computed!r}")

    text = PAPER.read_text() if PAPER.exists() else ""
    leftovers = [m for m in re.findall(r"[A-Z\\_]*PLACEHOLDER[A-Z\\_]*", text)
                 if m.replace("\\", "") != "ZENODO_DOI_PLACEHOLDER"]
    if leftovers:
        print(f"  LEFTOVER placeholders: {sorted(set(leftovers))}")
    if not bad and not leftovers:
        print("all claims verified")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
