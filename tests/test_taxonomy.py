"""The corpus taxonomy, the provenance records, and the HoldSpec pin.

Version 1.0.0 counted HoldSpec's synthetic ``incremental_auth`` profile as a
documented provider configuration, and its claim checker pinned the wrong
answer. Each test below fails on that error, or on one of its neighbours: a
profile declared documented that says it is synthetic, a documented profile
with no provenance, a provenance record that describes a value the machine
does not use, a split other than 6/5/1, or a HoldSpec other than the pinned one.
"""

from __future__ import annotations

import dataclasses
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest

from railsem import _p4
from railsem import provenance as prov
from railsem.documented import (ARCHETYPE, CLASSIFICATION, DOCUMENTED,
                                EXPECTED_SPLIT, SYNTHETIC, ClassificationError,
                                corpus, disagreements, documented_machines,
                                documented_rails, machine_kinds,
                                synthetic_machines, validate)
from railsem.rails import CARD, RAILS


def profiles():
    return _p4.holdspec_profiles()


# --- the split ---------------------------------------------------------------

def test_the_corpus_is_six_archetypes_five_documented_one_synthetic():
    kinds = machine_kinds()
    counts = {k: sum(1 for v in kinds.values() if v == k)
              for k in (ARCHETYPE, DOCUMENTED, SYNTHETIC)}
    assert counts == EXPECTED_SPLIT == {ARCHETYPE: 6, DOCUMENTED: 5, SYNTHETIC: 1}
    assert len(corpus()) == 12


def test_incremental_auth_is_synthetic_and_not_documented():
    assert CLASSIFICATION["incremental_auth"] == SYNTHETIC
    assert "incremental_auth" not in documented_machines()
    assert set(synthetic_machines()) == {"incremental_auth"}


def test_every_documented_configuration_is_stripe_or_adyen_with_provenance():
    for name, d in documented_rails().items():
        assert d.provider in {"Stripe", "Adyen"}, name
        assert profiles()[name].provenance, name
        assert d.facts, name


def test_disagreements_are_computed_over_documented_configurations_only():
    named = {p for entries in disagreements().values()
             for e in entries for p in e["profiles"]}
    assert named <= set(documented_machines())
    assert "incremental_auth" not in named


# --- validate() rejects each way the taxonomy can go wrong ------------------
# Positive control first: the real data passes, so a rejection below is the
# mutation's doing.

def test_validate_accepts_the_real_profiles():
    validate(profiles())


def _mutate(name, **changes):
    ps = profiles()
    ps[name] = dataclasses.replace(ps[name], **changes)
    return ps


def test_validate_rejects_a_synthetic_profile_declared_documented(monkeypatch):
    monkeypatch.setitem(CLASSIFICATION, "incremental_auth", DOCUMENTED)
    with pytest.raises(ClassificationError):
        validate(profiles())


def test_validate_rejects_a_documented_profile_whose_provider_is_synthetic():
    with pytest.raises(ClassificationError, match="provider"):
        validate(_mutate("stripe_card_default", provider="synthetic"))


def test_validate_rejects_a_documented_profile_from_an_unknown_provider():
    with pytest.raises(ClassificationError, match="provider"):
        validate(_mutate("adyen_card_default", provider="Checkout.com"))


def test_validate_rejects_a_documented_profile_with_empty_provenance():
    with pytest.raises(ClassificationError, match="provenance"):
        validate(_mutate("stripe_multicapture", provenance={}))


def test_validate_rejects_a_synthetic_profile_that_names_a_provider():
    with pytest.raises(ClassificationError, match="synthetic"):
        validate(_mutate("incremental_auth", provider="Stripe"))


def test_validate_rejects_an_unclassified_profile():
    ps = profiles()
    ps["new_profile"] = dataclasses.replace(ps["stripe_card_default"], name="new_profile")
    with pytest.raises(ClassificationError, match="unclassified"):
        validate(ps)


def test_validate_rejects_a_wrong_split(monkeypatch):
    monkeypatch.setitem(CLASSIFICATION, "stripe_overcapture", SYNTHETIC)
    with pytest.raises(ClassificationError):
        validate(profiles())


def test_validate_rejects_a_value_its_provenance_record_does_not_describe():
    # The record says ten days; a profile drifting to nine must not pass.
    with pytest.raises(ClassificationError, match="validity_days"):
        validate(_mutate("adyen_card_default", documented_validity_days=9.0))


def test_validate_rejects_a_documented_fact_with_no_quotation(monkeypatch):
    f = prov.fact("stripe_card_default", "validity_days")
    bare = dataclasses.replace(f, sources=())
    facts = tuple(bare if x is f else x for x in prov.FACTS)
    monkeypatch.setattr(prov, "FACTS", facts)
    with pytest.raises(ClassificationError, match="quotation"):
        validate(profiles())


# --- provenance ---------------------------------------------------------------

@pytest.mark.parametrize("name", sorted(n for n, k in CLASSIFICATION.items()
                                        if k == DOCUMENTED))
def test_every_machine_parameter_of_a_documented_configuration_has_a_record(name):
    have = {f.parameter for f in prov.facts_for(name)}
    assert set(prov.MACHINE_PARAMETERS) <= have


def test_documented_records_carry_url_quote_date_provider_and_context():
    for f in prov.FACTS:
        assert f.status in (prov.DOCUMENTED, prov.ASSUMED)
        assert f.provider in {"Stripe", "Adyen"}
        assert f.context.strip()
        if f.status == prov.DOCUMENTED:
            assert f.sources
            for s in f.sources:
                assert s.url.startswith("https://")
                assert len(s.quote.strip()) >= 20
                assert s.retrieved == prov.RETRIEVED
        else:
            assert f.note.strip(), f"{f.profile}.{f.parameter} assumed without a reason"


def test_no_synthetic_profile_has_a_provenance_record():
    assert "incremental_auth" not in prov.profiles()


def test_adyen_ten_days_is_scoped_to_visa_card_not_present():
    for name in ("adyen_card_default", "adyen_multiple_partial_captures"):
        f = prov.fact(name, "validity_days")
        assert f.value == 10 and f.status == prov.DOCUMENTED
        assert "Visa" in f.context
        assert "card-not-present" in f.context


def test_the_one_undocumented_shape_parameter_is_marked_assumed():
    # Adyen does not document a cancel after a partial capture; HoldSpec models one.
    f = prov.fact("adyen_multiple_partial_captures", "void_after_partial")
    assert f.value is True and f.status == prov.ASSUMED


def test_archetype_windows_used_by_documented_machines_are_the_card_archetypes():
    card = {(t.source, t.op): t.when for t in CARD.transitions}
    for name, m in documented_machines().items():
        for t in m.transitions:
            if t.op == "expire":
                continue
            assert t.when == card[(t.source, t.op)], (name, t.source, t.op)


# --- the HoldSpec pin --------------------------------------------------------

def test_the_pinned_holdspec_is_what_loaded():
    p = _p4.p4_provenance()
    assert p["commit"] == _p4.P4_COMMIT
    assert p["profiles_sha256"] == _p4.P4_PROFILES_SHA256
    assert p["version"] == _p4.P4_VERSION


def test_a_different_profiles_file_is_refused(tmp_path, monkeypatch):
    src = _p4.ensure_p4()
    fake = tmp_path / "src"
    shutil.copytree(src / "holdspec", fake / "holdspec")
    with open(fake / "holdspec" / "profiles.py", "a") as fh:
        fh.write("\n# one byte of drift\n")
    monkeypatch.setenv(_p4.OVERRIDE_ENV, str(fake))
    with pytest.raises(_p4.HoldSpecPinError, match="hashes to"):
        _p4.ensure_p4()


def test_a_missing_override_is_refused_not_silently_replaced(tmp_path, monkeypatch):
    monkeypatch.setenv(_p4.OVERRIDE_ENV, str(tmp_path / "nowhere"))
    with pytest.raises(_p4.HoldSpecPinError, match="not found"):
        _p4.ensure_p4()


def test_archetypes_are_not_holdspec_derived():
    assert not set(RAILS) & set(CLASSIFICATION)
