"""Regenerate every figure from results/. No number is typed in here."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
HERE = Path(__file__).resolve().parent

INK, WARM, LEAF, SAND = "#1b4965", "#c1666b", "#5f8a68", "#d4a253"

plt.rcParams.update({
    "font.size": 8.5, "axes.grid": True, "grid.alpha": 0.25,
    "axes.spines.top": False, "axes.spines.right": False,
    "figure.dpi": 200, "savefig.bbox": "tight",
})


def load(name):
    p = RESULTS / name
    if not p.exists():
        print(f"  skip: {name} not found")
        return None
    return json.loads(p.read_text())


KIND_ORDER = ("archetype", "documented", "synthetic")
KIND_TITLE = {"archetype": "rail archetypes",
              "documented": "documented provider configurations",
              "synthetic": "synthetic configuration"}


def fig_refinement() -> None:
    d = load("e1_refinement.json")
    if not d:
        return
    per = d["per_machine"]
    groups = {k: sorted(n for n, v in per.items() if v["kind"] == k) for k in KIND_ORDER}
    order = [n for k in KIND_ORDER for n in groups[k]]
    kinds = ["safety", "availability", "timing"]

    fig, ax = plt.subplots(figsize=(4.6, 3.6))
    bottom = [0] * len(order)
    for kind, colour in zip(kinds, (WARM, INK, SAND)):
        vals = [per[n]["by_kind"][kind] for n in order]
        ax.barh(range(len(order)), vals, left=bottom, height=0.62,
                color=colour, label=kind)
        bottom = [b + v for b, v in zip(bottom, vals)]
    for i, n in enumerate(order):
        if per[n]["refines"]:
            ax.text(0.15, i, "refines", va="center", fontsize=7, color=LEAF)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([n.replace("_", " ") for n in order], fontsize=7)
    ax.invert_yaxis()
    xmax = max(bottom) + 0.5
    start = 0
    for k in KIND_ORDER:
        n = len(groups[k])
        if start:
            ax.axhline(start - 0.5, color="#999", lw=0.8, ls=":")
        ax.text(xmax, start - 0.42, f"{KIND_TITLE[k]} ({n})", fontsize=6.4,
                color="#555", ha="right", va="bottom")
        start += n
    ax.set_xlim(0, xmax)
    ax.set_xlabel("violations of the card-shaped interface")
    ax.legend(frameon=False, fontsize=7, loc="lower center", ncol=3,
              bbox_to_anchor=(0.5, 1.0))
    fig.savefig(HERE / "fig1_refinement.pdf")
    plt.close(fig)
    print("  fig1_refinement.pdf")


def fig_shrinking() -> None:
    d = load("e2_synthesis.json")
    if not d:
        return
    curve = d["onboarding"]["example_curve"]
    h = d["headline"]
    steps = ["interface\nas written"] + [c["after"] for c in curve["curve"]]
    counts = [len(h["interface_operations"])] + [len(c["operations"]) for c in curve["curve"]]

    fig, ax = plt.subplots(figsize=(4.2, 2.9))
    ax.step(range(len(steps)), counts, where="post", color=INK, lw=2.0, marker="o", ms=4)
    for i, (s, c) in enumerate(zip(steps, counts)):
        if i and c < counts[i - 1]:
            ax.annotate(f"-{counts[i-1]-c}", (i, c), textcoords="offset points",
                        xytext=(3, 7), fontsize=7, color=WARM)
    ax.set_xticks(range(len(steps)))
    ax.set_xticklabels(steps, fontsize=6.8, rotation=30, ha="right")
    ax.set_ylabel("client operations the interface\ncan still honestly offer")
    ax.set_ylim(0, len(h["interface_operations"]) + 0.6)
    ax.set_title("Operations left as archetypes are added", fontsize=9)
    fig.savefig(HERE / "fig2_shrinking.pdf")
    plt.close(fig)
    print("  fig2_shrinking.pdf")


def fig_timing() -> None:
    d = load("e3_timing.json")
    if not d:
        return
    rows = [r for r in d["rows"] if r["timed_violations"]]
    rows.sort(key=lambda r: -r["timed_violations"])
    fig, ax = plt.subplots(figsize=(4.4, 3.0))
    ys = range(len(rows))
    struct = [r["structural_violations"] for r in rows]
    timing = [r["timing_only"] for r in rows]
    ax.barh(list(ys), struct, height=0.6, color=INK, label="found structurally")
    ax.barh(list(ys), timing, left=struct, height=0.6, color=SAND,
            label="only visible with the clock")
    for i, r in enumerate(rows):
        if r["certified_by_structural_but_wrong"]:
            ax.text(sum([struct[i], timing[i]]) + 0.15, i, "certified by a\nstructural check",
                    va="center", fontsize=6.4, color=WARM)
    ax.set_yticks(list(ys))
    ax.set_yticklabels([r["machine"].replace("_", " ") for r in rows], fontsize=7)
    ax.invert_yaxis()
    ax.set_xlabel("violations")
    ax.set_title("What a checker without a clock misses", fontsize=9)
    ax.legend(frameon=False, fontsize=7, loc="lower right")
    fig.savefig(HERE / "fig3_timing.pdf")
    plt.close(fig)
    print("  fig3_timing.pdf")


def fig_disagreement() -> None:
    """The five documented configurations only; an assumed value is hatched.

    The synthetic profile is not a provider's configuration and cannot show
    that providers disagree, so it is not drawn.
    """
    d = load("e1_refinement.json")
    if not d:
        return
    prov = d["documented_provenance"]
    names = sorted(prov)
    caps = [("max_captures", "captures allowed"),
            ("validity_days", "authorisation validity (days)")]
    fig, axes = plt.subplots(2, 1, figsize=(3.5, 3.3), sharey=True)
    for ax, (field, label) in zip(axes, caps):
        raw = [prov[n]["values"][field] for n in names]
        finite = [v for v in raw if v >= 0]
        vals = [v if v >= 0 else max(finite) * 2 for v in raw]
        status = [{f["parameter"]: f["status"] for f in prov[n]["facts"]}[field]
                  for n in names]
        for i, (v, st) in enumerate(zip(vals, status)):
            ax.barh(i, v, height=0.6,
                    color=INK if st == "documented" else "white",
                    edgecolor=INK, hatch=None if st == "documented" else "////")
            if raw[i] < 0:
                ax.text(v, i, " no stated\n limit", va="center", fontsize=6.2)
        ax.set_yticks(range(len(names)))
        ax.set_yticklabels([n.replace("_", " ") for n in names], fontsize=6.5)
        ax.set_xlabel(label, fontsize=8)
    axes[0].invert_yaxis()  # shared y: inverting both would undo it
    axes[0].set_xscale("symlog")
    axes[0].set_xlim(0, 2000)
    fig.subplots_adjust(hspace=0.55)
    from matplotlib.patches import Patch
    axes[0].legend(handles=[Patch(color=INK, label="documented"),
                            Patch(facecolor="white", edgecolor=INK, hatch="////",
                                  label="assumed")],
                   frameon=False, fontsize=6.5, loc="lower center", ncol=2,
                   bbox_to_anchor=(0.5, 1.0))
    fig.savefig(HERE / "fig4_disagreement.pdf")
    plt.close(fig)
    print("  fig4_disagreement.pdf")


def fig_margins() -> None:
    """How far each timing violation sits outside the interface's window.

    The point of the figure is the vertical rules: a bar to the right of the
    three-day rule is a violation that a three-day misreading of the profile
    would not remove.
    """
    d = load("e5_granularity.json")
    if not d:
        return
    rows = sorted(d["violation_margins"], key=lambda v: v["excess_days"])
    labels = [f"{r['machine']}\n{r['op']}  {r['rail']} vs {r['interface']}"
              for r in rows]
    margins = [r["excess_days"] for r in rows]

    fig, ax = plt.subplots(figsize=(3.4, 2.6))
    colours = [WARM if m <= 1 else INK for m in margins]
    ax.barh(range(len(rows)), margins, color=colours, height=0.62)
    for d_ in (1, 2, 3):
        ax.axvline(d_, color=SAND, lw=0.8, ls=":", zorder=0)
    ax.text(3, len(rows) - 0.4, " 3-day error", color=SAND, fontsize=6.5,
            va="center")
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels(labels, fontsize=5.6)
    ax.set_xscale("symlog")
    ax.set_xlabel("days outside the promised window", fontsize=8)
    ax.set_title("Margin of each timing violation", fontsize=9)
    fig.savefig(HERE / "fig5_margins.pdf")
    plt.close(fig)
    print("  fig5_margins.pdf")


def main() -> None:
    print("regenerating figures from results/")
    fig_refinement()
    fig_shrinking()
    fig_timing()
    fig_disagreement()
    fig_margins()


if __name__ == "__main__":
    main()
