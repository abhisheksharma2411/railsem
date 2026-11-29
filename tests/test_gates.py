"""The release gates detect what they claim to.

A gate that never fires looks exactly like a gate with nothing to find. Each
test here hands a gate a known-bad input and checks it fails, and a known-good
one and checks it passes.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


mk = _load("make_arxiv")
vc = _load("verify_claims")


@pytest.mark.parametrize("line,label", [
    (r"Overfull \hbox (21.16pt too wide) in paragraph at lines 1--2", "overfull hbox"),
    (r"Overfull \vbox (1.3pt too high) has occurred while \output is active", "overfull vbox"),
    ("LaTeX Warning: Citation `x' on page 1 undefined on input line 3.", "undefined citation"),
    ("LaTeX Warning: Reference `tab:x' on page 2 undefined on input line 9.", "undefined reference"),
    ("! LaTeX Error: File `fig9.pdf' not found.", "LaTeX error"),
    ("Package balance Warning: You have called \\balance in second column", "balance warning"),
    ("LaTeX Warning: Label(s) may have changed. Rerun to get cross-references right.", "rerun needed"),
])
def test_log_counter_fails_on_each_defect(line, label):
    counts = mk.count("clean line\n" + line + "\n")
    assert counts[label] >= 1
    assert mk.failing(counts), f"{label} counted but not failed"


def test_log_counter_passes_a_clean_log_and_only_reports_underfull():
    counts = mk.count("Underfull \\vbox (badness 2027) has occurred while \\output is active []\n"
                      "Output written on railsem.pdf (8 pages).\n")
    assert counts["underfull vbox"] == 1
    assert mk.failing(counts) == []


@pytest.mark.parametrize("text", [
    "The corpus has twelve machines: six archetypes and six documented configurations.",
    "One of six documented configurations refines the interface.",
    "Half the corpus is derived from documented profiles.",
    "six card configurations derived from documented provider profiles",
    "every capability documented by the provider",
    "the documented incremental-auth configuration",
])
def test_forbidden_phrases_catch_the_v100_wordings(tmp_path, text):
    (tmp_path / "paper").mkdir()
    (tmp_path / "paper" / "railsem.tex").write_text(text + "\n")
    assert vc.forbidden_phrases(tmp_path), text


@pytest.mark.parametrize("text", [
    "The corpus contains six rail archetypes, five configurations derived from "
    "published Stripe and Adyen documentation, and one synthetic configuration.",
    "None of the five documented provider configurations refines it.",
    "Two of the twelve machines refine the interface.",
])
def test_forbidden_phrases_pass_the_corrected_wordings(tmp_path, text):
    (tmp_path / "paper").mkdir()
    (tmp_path / "paper" / "railsem.tex").write_text(text + "\n")
    assert vc.forbidden_phrases(tmp_path) == []


def test_placeholder_gate_fires(tmp_path):
    (tmp_path / "paper").mkdir()
    (tmp_path / "paper" / "arxiv_metadata.txt").write_text("DOI 10.5281/zenodo.PLACEHOLDER\n")
    assert vc.placeholders(tmp_path)
