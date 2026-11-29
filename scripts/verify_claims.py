"""Check every claim the paper makes against the results files.

Three kinds of check:

* **claims** -- a number or list the paper states, compared with what the
  experiments computed. The stated values are the paper's; when a result
  changes, the paper and this table change together or this script fails.
* **invariants** -- relations the results must satisfy whatever the numbers
  are: the corpus split is 6/5/1, no synthetic machine is counted as
  documented, the refiner list agrees with the per-machine verdicts, every
  documented configuration carries provenance from Stripe or Adyen.
* **forbidden phrases** -- wordings that restate the v1.0.0 error in words,
  where the prose-number linter (digits only) cannot see them.

Version 1.0.0 of this script pinned "documented configurations: 6" and
"documented refining: 1", so it certified the very error it existed to catch.
The invariants below are written so that cannot happen again: they do not
consult a hand-typed expected value at all.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
KINDS = ("archetype", "documented", "synthetic")
SPLIT = {"archetype": 6, "documented": 5, "synthetic": 1}

#: Files whose prose must not restate the taxonomy error. Docs that describe
#: the v1.0.0 correction are checked line by line, and a line that names
#: v1.0.0 is exempt, because saying what was wrong is the point there.
STRICT = ["paper/railsem.tex", "paper/arxiv_abstract.txt",
          "paper/arxiv_metadata.txt", "CITATION.cff"]
LENIENT = ["README.md", "REVIEW.md", "NOVELTY.md", "ASSUMPTIONS.md",
           "BLOCKERS.md", "EXPERIMENTS.md", "PEER_REVIEW.md"]
_NUM = r"(?:six|6)"
FORBIDDEN = [
    (rf"\b{_NUM}\s+(?:provider[- ]|card[- ]|published[- ])?documented\b",
     "six documented ..."),
    (rf"\b{_NUM}\s+(?:[\w-]+\s+){{0,3}}configurations?\s+(?:derived\s+)?from\s+"
     r"(?:[\w-]+\s+){0,2}(?:Stripe|Adyen|provider|documentation|documented)",
     "six configurations from provider documentation"),
    (r"\b(?:one|1)\s+(?:of\s+(?:the\s+)?(?:six|five|6|5)\s+)?documented\s+"
     r"(?:provider\s+|card\s+)?configurations?\s+refines?\b",
     "one documented configuration refines"),
    (r"\bhalf\s+(?:of\s+)?the\s+corpus\b[^.\n]{0,60}\bdocumented",
     "half the corpus documented"),
    (r"\bdocumented\b[^.\n]{0,40}\bhalf\s+(?:of\s+)?the\s+corpus\b",
     "half the corpus documented"),
    (r"\bevery\s+(?:capability|parameter|field)\s+(?:is\s+)?documented\b",
     "every capability documented"),
    (r"\ball\s+(?:six|6|twelve|12)\b[^.\n]{0,40}\bfrom\s+(?:two|2)\s+providers",
     "all configurations from two providers"),
    (r"\bdocumented\s+incremental[- ]auth", "incremental_auth called documented"),
    (r"\bincremental[\\_ -]*auth\b[^.\n]{0,40}\bis\s+documented\b",
     "incremental_auth called documented"),
]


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
        c.append(("rail archetypes", 6, h["count_by_kind"]["archetype"]))
        c.append(("documented configurations", 5, h["count_by_kind"]["documented"]))
        c.append(("synthetic configurations", 1, h["count_by_kind"]["synthetic"]))
        c.append(("machines that refine", 2, h["n_refining"]))
        c.append(("which refine", ["card", "incremental_auth"], h["refining"]))
        c.append(("archetypes that refine", ["card"], h["refining_by_kind"]["archetype"]))
        c.append(("documented configurations that refine", [],
                  h["refining_by_kind"]["documented"]))
        c.append(("synthetic configurations that refine", ["incremental_auth"],
                  h["refining_by_kind"]["synthetic"]))
        c.append(("machines that fail", 10, h["n_failing"]))
        c.append(("archetypes that fail", 5, len(h["failing_by_kind"]["archetype"])))
        c.append(("documented configurations that fail", 5,
                  len(h["failing_by_kind"]["documented"])))
        c.append(("fail on timing alone", ["adyen_multiple_partial_captures"],
                  h["failing_on_timing_alone"]))
        c.append(("availability violations", 20, h["totals"]["availability"]))
        c.append(("timing violations", 8, h["totals"]["timing"]))
        c.append(("safety violations", 0, h["totals"]["safety"]))
        c.append(("total violations", 28, sum(h["totals"].values())))
        tk = h["totals_by_kind"]
        c.append(("archetype availability violations", 13, tk["archetype"]["availability"]))
        c.append(("archetype timing violations", 6, tk["archetype"]["timing"]))
        c.append(("documented availability violations", 7, tk["documented"]["availability"]))
        c.append(("documented timing violations", 2, tk["documented"]["timing"]))
        c.append(("synthetic violations", 0, sum(tk["synthetic"].values())))

        dp = e1["documented_provenance"]
        c.append(("adyen default validity days", 10.0,
                  dp["adyen_card_default"]["values"]["validity_days"]))
        c.append(("stripe default validity days", 7.0,
                  dp["stripe_card_default"]["values"]["validity_days"]))
        c.append(("stripe default max captures", 1,
                  dp["stripe_card_default"]["values"]["max_captures"]))
        c.append(("stripe multicapture max captures", 51,
                  dp["stripe_multicapture"]["values"]["max_captures"]))
        c.append(("documented fields that disagree", 3,
                  len(e1["documented_disagreements"])))
        on_docs = sorted(
            field for field in e1["documented_disagreements"]
            if len({str(d["values"][field]) for d in dp.values()
                    if {f["parameter"]: f["status"] for f in d["facts"]}[field]
                    == "documented"}) > 1)
        c.append(("fields that disagree on documented values alone",
                  ["max_captures", "validity_days"], on_docs))

        ps = e1["provenance_summary"]
        per = {v["parameters"] for v in ps.values()}
        c.append(("parameters per documented configuration", 10,
                  per.pop() if len(per) == 1 else sorted(per)))
        c.append(("machine parameters in total", 50,
                  sum(v["parameters"] for v in ps.values())))
        c.append(("parameters documented", 10, sum(v["documented"] for v in ps.values())))
        c.append(("parameters assumed", 40, sum(v["assumed"] for v in ps.values())))
        c.append(("documented parameters per configuration",
                  {"adyen_card_default": 3, "adyen_multiple_partial_captures": 2,
                   "stripe_card_default": 3, "stripe_multicapture": 2,
                   "stripe_overcapture": 0},
                  {k: v["documented"] for k, v in ps.items()}))

        def count(params, status):
            return sum(1 for d in dp.values() for f in d["facts"]
                       if f["parameter"] in params and f["status"] == status)
        structural = ("max_captures", "void_after_partial")
        timing = ("validity_days", "capture_window", "settlement_window",
                  "refund_window", "dispute_window")
        c.append(("structural parameters documented", 7, count(structural, "documented")))
        c.append(("structural parameters in total", 10,
                  count(structural, "documented") + count(structural, "assumed")))
        c.append(("timing parameters documented", 3, count(timing, "documented")))
        c.append(("timing parameters in total", 25,
                  count(timing, "documented") + count(timing, "assumed")))
        c.append(("configurations documenting a settle/refund/dispute window", 0,
                  len({d["profile"] for d in dp.values() for f in d["facts"]
                       if f["parameter"] in ("settlement_window", "refund_window",
                                             "dispute_window")
                       and f["status"] == "documented"})))

    if e2:
        h = e2["headline"]
        c.append(("interface operations", 5, len(h["interface_operations"])))
        c.append(("surviving over archetypes", ["authorize", "capture"],
                  h["surviving_over_archetypes"]))
        c.append(("configurations in the documented synthesis", 5, h["n_documented"]))
        c.append(("surviving over documented",
                  ["authorize", "capture", "refund", "void"],
                  h["surviving_over_documented"]))
        c.append(("machines in the full synthesis", 12, h["n_everything"]))
        c.append(("surviving over everything", ["authorize", "capture"],
                  h["surviving_over_everything"]))
        c.append(("all syntheses verified", True, h["all_verified"]))
        c.append(("onboarding orders tried", 720, e2["config"]["orders_tried"]))
        sole = e2["onboarding"]["sole_cause"]
        causes = e2["onboarding"]["causes"]
        c.append(("refund has a sole cause", "instant", sole.get("refund")))
        c.append(("refund lost to instant in every order", 720,
                  e2["onboarding"]["blame"]["refund"].get("instant")))
        c.append(("capture_partial has no sole cause", None, sole.get("capture_partial")))
        c.append(("capture_partial can be lost to", ["ach", "instant", "sepa", "wallet"],
                  causes.get("capture_partial")))
        c.append(("void has no sole cause", None, sole.get("void")))
        c.append(("void can be lost to", ["ach", "instant", "sepa"], causes.get("void")))
        dropped = {d["op"]: d["rails_lacking"]
                   for d in e2["over_documented"]["dropped"] if d["op"] == "capture_partial"}
        c.append(("documented configurations lacking partial capture",
                  ["adyen_card_default", "stripe_card_default", "stripe_overcapture"],
                  sorted(dropped.get("capture_partial", []))))
        widened = {w["op"]: w["now"] for w in e2["over_archetypes"]["widened"]}
        c.append(("settlement widens to", "[0,7]d", widened.get("settle")))
        c.append(("dispute window widens to", "[0,180]d", widened.get("dispute")))

    if e3:
        h = e3["headline"]
        c.append(("structurally clean machines",
                  ["adyen_multiple_partial_captures", "card", "incremental_auth"],
                  h["structurally_clean_machines"]))
        c.append(("clean structurally but wrong on the clock",
                  ["adyen_multiple_partial_captures"],
                  h["clean_structurally_but_wrong_on_the_clock"]))
        c.append(("timing share of violations %", 28.6,
                  round(100 * h["share_of_violations_that_are_timing"], 1)))
        s = e3["sensitivity"]
        c.append(("sensitivity machine", "adyen_multiple_partial_captures", s["machine"]))
        c.append(("cancel after partial capture is assumed", "assumed", s["status"]))
        c.append(("availability violations without the assumed cancel", 1,
                  s["without_cancel_after_partial_capture"]["availability"]))
        c.append(("hidden failure without the assumed cancel", False,
                  s["without_cancel_after_partial_capture"]["hidden_from_structural_check"]))
        c.append(("hidden failures without the assumed cancel", 0,
                  h["n_hidden_if_no_cancel_after_partial"]))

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
        above3 = sorted({v["machine"] for v in e5["violation_margins"]
                         if v["excess_days"] > 3})
        c.append(("machines with violations of margin above three days", ["bnpl"], above3))
        c.append(("Adyen violations with margin exactly three", 2, sum(
            1 for v in e5["violation_margins"]
            if v["machine"].startswith("adyen") and v["excess_days"] == 3)))
        c.append(("machines refining after shifting three days earlier",
                  ["adyen_multiple_partial_captures"], by[("earlier", 3)]["refining"]))
        adyen = [v for v in e5["violation_margins"]
                 if v["machine"] == "adyen_multiple_partial_captures"]
        c.append(("adyen multiple-partial-captures margin, days", 3,
                  adyen[0]["excess_days"] if adyen else None))
        ach = [v for v in e5["violation_margins"]
               if v["machine"] == "ach" and v["op"] == "settle"]
        c.append(("ach settle margin, days", 1, ach[0]["excess_days"] if ach else None))

    return c


def invariants() -> list[str]:
    """Relations the results must satisfy, independent of any stated value."""
    bad: list[str] = []
    e1, e2, e3, e5 = (load(n) for n in ("e1_refinement.json", "e2_synthesis.json",
                                        "e3_timing.json", "e5_granularity.json"))
    if not e1:
        return ["e1_refinement.json missing"]
    h, pm = e1["headline"], e1["per_machine"]

    kinds = {n: m["kind"] for n, m in pm.items()}
    counted = {k: sum(1 for v in kinds.values() if v == k) for k in KINDS}
    if counted != SPLIT:
        bad.append(f"per-machine split {counted} != {SPLIT}")
    if h["count_by_kind"] != counted:
        bad.append(f"headline split {h['count_by_kind']} != per-machine {counted}")
    for k in KINDS:
        if sorted(e1["config"]["machines_by_kind"][k]) != sorted(
                n for n, v in kinds.items() if v == k):
            bad.append(f"config.machines_by_kind[{k}] disagrees with per_machine")

    refining = sorted(n for n, m in pm.items() if m["refines"])
    if h["refining"] != refining:
        bad.append(f"headline refiners {h['refining']} != per-machine {refining}")
    for k in KINDS:
        want = sorted(n for n in refining if kinds[n] == k)
        if h["refining_by_kind"][k] != want:
            bad.append(f"refining_by_kind[{k}] {h['refining_by_kind'][k]} != {want}")
    if h["n_refining"] + h["n_failing"] != h["machines"]:
        bad.append("refining + failing != machines")

    dp, sp = e1["documented_provenance"], e1["synthetic_profiles"]
    if set(dp) != {n for n, k in kinds.items() if k == "documented"}:
        bad.append(f"documented_provenance covers {sorted(dp)}")
    for n, d in dp.items():
        if d["kind"] != "documented":
            bad.append(f"{n} listed as documented with kind {d['kind']}")
        if d["provider"] not in ("Stripe", "Adyen"):
            bad.append(f"documented {n} has provider {d['provider']!r}")
        if not d["facts"]:
            bad.append(f"documented {n} has no provenance records")
        for f in d["facts"]:
            if f["status"] not in ("documented", "assumed"):
                bad.append(f"{n}.{f['parameter']} has status {f['status']!r}")
            if f["status"] == "documented" and not f["sources"]:
                bad.append(f"{n}.{f['parameter']} documented without a quotation")
            for s in f["sources"]:
                if not (s["url"].startswith("https://") and s["quote"].strip()
                        and s["retrieved"]):
                    bad.append(f"{n}.{f['parameter']}: source missing url/quote/date")
    if set(sp) != {n for n, k in kinds.items() if k == "synthetic"}:
        bad.append(f"synthetic_profiles covers {sorted(sp)}")
    for n, d in sp.items():
        if d["provider"] != "synthetic" or d["facts"]:
            bad.append(f"synthetic {n} has provider {d['provider']!r} / provenance")
    named = {p for es in e1["documented_disagreements"].values()
             for e in es for p in e["profiles"]}
    if not named <= set(dp):
        bad.append(f"disagreements name non-documented profiles {sorted(named - set(dp))}")

    if e2:
        if e2["headline"]["n_documented"] != counted["documented"]:
            bad.append("E2 synthesised over a different number of documented machines than E1")
        if sorted(e2["config"]["documented"]) != sorted(dp):
            bad.append(f"E2 documented set {e2['config']['documented']} != E1's")
    if e3:
        rows = {r["machine"]: r["kind"] for r in e3["rows"]}
        if rows != kinds:
            bad.append("E3 kinds disagree with E1")
        clean = e3["headline"]["structurally_clean_by_kind"]
        for k in KINDS:
            if any(kinds.get(n) != k for n in clean[k]):
                bad.append(f"E3 structurally_clean_by_kind[{k}] mixes kinds")
    if e5 and e5["headline"]["base_machines_refining"] != h["n_refining"]:
        bad.append("E5 base refining count disagrees with E1")
    return bad


def forbidden_phrases(root: Path = ROOT) -> list[str]:
    hits = []
    for rel, strict in [(f, True) for f in STRICT] + [(f, False) for f in LENIENT]:
        p = root / rel
        if not p.exists():
            continue
        for i, line in enumerate(p.read_text().splitlines(), 1):
            if not strict and re.search(r"v?1\.0\.0", line):
                continue
            for pat, label in FORBIDDEN:
                if re.search(pat, line, re.I):
                    hits.append(f"{rel}:{i}: {label}: {line.strip()[:100]}")
    return hits


def placeholders(root: Path = ROOT) -> list[str]:
    hits = []
    for rel in STRICT + ["README.md"]:
        p = root / rel
        if not p.exists():
            continue
        for i, line in enumerate(p.read_text().splitlines(), 1):
            if re.search(r"PLACEHOLDER|zenodo\.X{3,}|\bTODO\b|\bTBD\b|XXXX", line):
                hits.append(f"{rel}:{i}: {line.strip()[:100]}")
    return hits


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
    inv, phr, ph = invariants(), forbidden_phrases(), placeholders()

    print(f"checked {len(claims)} claims against results/")
    for desc, stated, computed in bad:
        print(f"  MISMATCH  {desc}: paper says {stated!r}, results give {computed!r}")
    print(f"checked taxonomy invariants: {len(inv)} broken")
    for x in inv:
        print(f"  INVARIANT {x}")
    print(f"checked forbidden phrasings: {len(phr)} found")
    for x in phr:
        print(f"  PHRASE    {x}")
    print(f"checked placeholders: {len(ph)} found")
    for x in ph:
        print(f"  LEFTOVER  {x}")
    if bad or inv or phr or ph:
        return 1
    print("all claims verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
