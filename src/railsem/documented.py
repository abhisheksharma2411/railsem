"""Card-rail machines built from HoldSpec's provider profiles, and what kind each is.

The corpus has three kinds of machine, and the distinction decides what a
result is evidence of:

``archetype``
    Our reconstruction of how a class of rail behaves (:mod:`railsem.rails`).
    Six of them.

``documented``
    A card configuration whose capture and validity semantics are taken from
    a provider's published documentation, via HoldSpec. Five of them, from
    Stripe and Adyen.

``synthetic``
    A HoldSpec profile no provider documents. HoldSpec's ``incremental_auth``
    has ``provider="synthetic"`` and no provenance; it exists to exercise the
    incremental-authorisation action in HoldSpec's model checking. One.

Version 1.0.0 of this repository called all six HoldSpec profiles
"documented", because they had all been imported from HoldSpec. That counted
the synthetic profile as a documented provider configuration -- and it is one
of the two machines that refine the interface, so the headline "one of six
documented configurations refines" was wrong: none of the five does.

The kind is therefore declared here, explicitly, in :data:`CLASSIFICATION`,
and checked against the data in :func:`validate`. It is never inferred from
where a profile came from. A HoldSpec profile missing from the table is an
error, not a default.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import provenance as prov
from ._p4 import holdspec_profiles
from .lts import Interval, Machine, Transition
from .rails import CARD, RAILS

ARCHETYPE = "archetype"
DOCUMENTED = "documented"
SYNTHETIC = "synthetic"
KINDS = (ARCHETYPE, DOCUMENTED, SYNTHETIC)

#: Every HoldSpec profile, and what kind of machine it becomes. Declared, not
#: inferred: being imported from HoldSpec says nothing about being documented.
CLASSIFICATION: dict[str, str] = {
    "stripe_card_default": DOCUMENTED,
    "stripe_multicapture": DOCUMENTED,
    "stripe_overcapture": DOCUMENTED,
    "adyen_card_default": DOCUMENTED,
    "adyen_multiple_partial_captures": DOCUMENTED,
    "incremental_auth": SYNTHETIC,
}

#: The corpus this paper reports. :func:`validate` and the claim checker both
#: fail if the generated corpus differs.
EXPECTED_SPLIT = {ARCHETYPE: 6, DOCUMENTED: 5, SYNTHETIC: 1}
DOCUMENTING_PROVIDERS = frozenset({"Stripe", "Adyen"})

#: Profile fields that drive a transition, and the provenance parameter each
#: must agree with.
_DRIVING = {"documented_max_captures": "max_captures",
            "void_after_partial": "void_after_partial",
            "documented_validity_days": "validity_days",
            "documented_over_capture_pct": "over_capture_pct"}


class ClassificationError(ValueError):
    """A profile's declared kind is inconsistent with its data."""


@dataclass(frozen=True, slots=True)
class Derivation:
    """One HoldSpec-derived machine, its kind, and where its facts came from."""

    machine: Machine
    profile: str
    provider: str
    kind: str
    #: The values the machine is built from.
    values: dict[str, object]
    #: Per-parameter provenance. Empty for a synthetic profile.
    facts: tuple[prov.Fact, ...] = field(default=())

    def as_dict(self) -> dict:
        documented = [f.parameter for f in self.facts if f.status == prov.DOCUMENTED]
        assumed = [f.parameter for f in self.facts if f.status == prov.ASSUMED]
        return {"rail": self.machine.name, "profile": self.profile,
                "provider": self.provider, "kind": self.kind,
                "values": dict(self.values),
                "documented_parameters": documented,
                "assumed_parameters": assumed,
                "facts": [f.as_dict() for f in self.facts],
                "stats": self.machine.stats()}


def _card_windows() -> dict[tuple[str, str], Interval]:
    """Windows a profile never documents, read from the card archetype.

    Read rather than retyped: v1.0.0 hard-coded the same numbers here, which
    were correct and could have drifted from :data:`CARD` without anyone
    noticing.
    """
    return {(t.source, t.op): t.when for t in CARD.transitions}


def _from_profile(profile, *, void_after_partial: bool | None = None) -> Machine:
    """The machine for one profile.

    ``void_after_partial`` overrides the profile's value. It exists for one
    counterfactual: whether ``adyen_multiple_partial_captures`` stays clean on
    shape without HoldSpec's modelled cancel-after-partial-capture, which the
    provider does not document.
    """
    w = _card_windows()
    validity = max(1, int(round(profile.documented_validity_days)))
    multi_capture = profile.documented_max_captures != 1
    vap = bool(profile.void_after_partial if void_after_partial is None
               else void_after_partial)

    transitions = [
        Transition("created", "authorize", "authorized", w[("created", "authorize")]),
        Transition("created", "fail", "failed", w[("created", "fail")],
                   client_initiated=False),
        Transition("authorized", "capture", "captured", w[("authorized", "capture")]),
        Transition("authorized", "void", "voided", w[("authorized", "void")]),
        Transition("authorized", "expire", "expired", Interval(validity, validity),
                   client_initiated=False),
        Transition("captured", "settle", "settled", w[("captured", "settle")],
                   client_initiated=False),
        Transition("settled", "refund", "refunded", w[("settled", "refund")]),
        Transition("settled", "dispute", "disputed", w[("settled", "dispute")],
                   client_initiated=False),
    ]
    if multi_capture:
        transitions.insert(3, Transition("authorized", "capture_partial", "captured",
                                         w[("authorized", "capture_partial")]))
    if vap:
        transitions.append(Transition("captured", "void", "voided",
                                      w[("captured", "void")]))

    states = frozenset(["created"] + [t.source for t in transitions]
                       + [t.target for t in transitions])
    return Machine(
        name=profile.name, initial="created", states=states,
        transitions=tuple(transitions),
        terminal=frozenset(s for s in states
                           if not any(t.source == s for t in transitions)),
    )


def _values(profile) -> dict[str, object]:
    return {"max_captures": profile.documented_max_captures,
            "void_after_partial": bool(profile.void_after_partial),
            "validity_days": profile.documented_validity_days,
            "over_capture_pct": profile.documented_over_capture_pct}


def validate(profiles: dict | None = None) -> None:
    """Fail loudly if the declared kinds and the data disagree.

    Checked: every profile is classified; the split is the expected one; a
    documented profile names a documenting provider, carries HoldSpec
    provenance, has a RailSem provenance record for every parameter its
    machine reads, and agrees with that record on every driving value; a
    synthetic profile says so itself.
    """
    profiles = profiles if profiles is not None else holdspec_profiles()
    unknown = sorted(set(profiles) - set(CLASSIFICATION))
    if unknown:
        raise ClassificationError(
            f"unclassified HoldSpec profiles {unknown}: declare each one's kind "
            "in CLASSIFICATION. Being imported from HoldSpec does not make a "
            "profile documented.")
    missing = sorted(set(CLASSIFICATION) - set(profiles))
    if missing:
        raise ClassificationError(f"classified but absent from HoldSpec: {missing}")

    split = {ARCHETYPE: len(RAILS)}
    for kind in (DOCUMENTED, SYNTHETIC):
        split[kind] = sum(1 for k in CLASSIFICATION.values() if k == kind)
    if split != EXPECTED_SPLIT:
        raise ClassificationError(f"corpus split {split} != expected {EXPECTED_SPLIT}")

    for name, p in profiles.items():
        kind = CLASSIFICATION[name]
        if kind == SYNTHETIC:
            if p.provider != "synthetic":
                raise ClassificationError(
                    f"{name} is classified synthetic but its provider is {p.provider!r}")
            continue
        if p.provider == "synthetic" or p.provider not in DOCUMENTING_PROVIDERS:
            raise ClassificationError(
                f"{name} is classified documented but its provider is {p.provider!r}")
        if not p.provenance:
            raise ClassificationError(
                f"{name} is classified documented but carries no HoldSpec provenance")
        have = {f.parameter for f in prov.facts_for(name)}
        absent = [x for x in prov.MACHINE_PARAMETERS if x not in have]
        if absent:
            raise ClassificationError(f"{name}: no provenance record for {absent}")
        for fld, param in _DRIVING.items():
            if param not in have:
                continue
            recorded = prov.fact(name, param).value
            actual = getattr(p, fld)
            if isinstance(actual, bool) or isinstance(recorded, bool):
                same = bool(actual) == bool(recorded)
            else:
                same = float(actual) == float(recorded)
            if not same:
                raise ClassificationError(
                    f"{name}.{param}: provenance records {recorded!r}, profile has "
                    f"{actual!r}. The record must describe the value the machine uses.")
        for f in prov.facts_for(name):
            if f.status == prov.DOCUMENTED and not f.sources:
                raise ClassificationError(
                    f"{name}.{f.parameter} is marked documented with no quotation")


def holdspec_rails() -> dict[str, Derivation]:
    """Every HoldSpec-derived machine, documented and synthetic, validated."""
    profiles = holdspec_profiles()
    validate(profiles)
    return {name: Derivation(machine=_from_profile(p), profile=name,
                             provider=p.provider, kind=CLASSIFICATION[name],
                             values=_values(p),
                             facts=tuple(prov.facts_for(name)))
            for name, p in profiles.items()}


def documented_rails() -> dict[str, Derivation]:
    """The five configurations derived from published provider documentation."""
    return {n: d for n, d in holdspec_rails().items() if d.kind == DOCUMENTED}


def synthetic_rails() -> dict[str, Derivation]:
    return {n: d for n, d in holdspec_rails().items() if d.kind == SYNTHETIC}


def documented_machines() -> dict[str, Machine]:
    return {n: d.machine for n, d in documented_rails().items()}


def synthetic_machines() -> dict[str, Machine]:
    return {n: d.machine for n, d in synthetic_rails().items()}


def machine_kinds() -> dict[str, str]:
    """The kind of every machine in the corpus, archetypes included."""
    kinds = {name: ARCHETYPE for name in RAILS}
    kinds.update({n: d.kind for n, d in holdspec_rails().items()})
    return kinds


def corpus() -> dict[str, Machine]:
    """All twelve machines: archetypes, documented, synthetic.

    The one definition every experiment uses. Each used to build its own as
    ``{**RAILS, **documented_machines()}``, which was right only while
    "documented" wrongly included the synthetic profile; with the taxonomy
    corrected, that expression silently drops a machine.
    """
    machines = {**RAILS,
                **{n: d.machine for n, d in holdspec_rails().items()}}
    kinds = machine_kinds()
    counts = {k: sum(1 for v in kinds.values() if v == k) for k in KINDS}
    if len(machines) != sum(EXPECTED_SPLIT.values()) or counts != EXPECTED_SPLIT:
        raise ClassificationError(f"corpus has {len(machines)} machines, split {counts}")
    return machines


def counterfactual_machine(name: str, *, void_after_partial: bool) -> Machine:
    """A HoldSpec-derived machine with ``void_after_partial`` overridden."""
    return _from_profile(holdspec_profiles()[name], void_after_partial=void_after_partial)


def disagreements() -> dict[str, list]:
    """Where the five documented configurations differ from one another.

    Over documented configurations only. The synthetic profile is not a
    provider's configuration and cannot show that providers disagree.
    """
    rails = documented_rails()
    fields: dict[str, list] = {}
    for field_name in ("max_captures", "validity_days", "void_after_partial"):
        values = {name: d.values[field_name] for name, d in rails.items()}
        distinct = sorted({str(v) for v in values.values()})
        if len(distinct) > 1:
            fields[field_name] = [{"value": v,
                                   "profiles": sorted(k for k, x in values.items()
                                                      if str(x) == v)}
                                  for v in distinct]
    return fields
