"""Card-rail machines derived from documented provider behaviour.

The archetypes in :mod:`rails` are our reconstruction of how six classes of
rail work. They are reasonable and they are ours, which is the weakest input a
paper like this has. These are not: each one is built from a HoldSpec profile
whose every capability carries the documentation URL and the sentence it was
read from.

What comes out is more interesting than a validation exercise. The six profiles
are all *card* configurations from two providers, and they do not agree with
each other. One documents a single capture per authorisation; another
documents up to fifty-one. One documents a seven-day authorisation validity;
another ten. An interface that offers partial capture and promises a seven-day
hold is already wrong for some of the providers it is meant to abstract, before
any other kind of rail is considered.

Only capabilities the profile actually records are used. A profile says nothing
about settlement timing or refund windows, so those transitions carry the
archetype's values and are marked as such; inventing a documented-looking
number would defeat the purpose of consuming documented profiles at all.
"""

from __future__ import annotations

from dataclasses import dataclass

from ._p4 import documented_profiles
from .lts import Interval, Machine, Transition
from .rails import CARD

I = Interval


@dataclass(frozen=True, slots=True)
class Derivation:
    """One machine, and which of its facts came from documentation."""

    machine: Machine
    profile: str
    provider: str
    documented: dict[str, object]
    #: Facts the profile does not record, taken from the card archetype.
    assumed: tuple[str, ...]
    sources: dict[str, str]

    def as_dict(self) -> dict:
        return {"rail": self.machine.name, "profile": self.profile,
                "provider": self.provider, "documented": dict(self.documented),
                "assumed": list(self.assumed), "sources": dict(self.sources),
                "stats": self.machine.stats()}


def _from_profile(profile) -> Derivation:
    validity = max(1, int(round(profile.documented_validity_days)))
    multi_capture = profile.documented_max_captures != 1
    void_after_partial = bool(profile.void_after_partial)

    transitions = [
        Transition("created", "authorize", "authorized", I(0, 0)),
        Transition("created", "fail", "failed", I(0, 0), client_initiated=False),
        Transition("authorized", "capture", "captured", I(0, 1)),
        Transition("authorized", "void", "voided", I(0, 0)),
        Transition("authorized", "expire", "expired", I(validity, validity),
                   client_initiated=False),
        Transition("captured", "settle", "settled", I(1, 2), client_initiated=False),
        Transition("settled", "refund", "refunded", I(0, 1)),
        Transition("settled", "dispute", "disputed", I(0, 120), client_initiated=False),
    ]
    if multi_capture:
        transitions.insert(3, Transition("authorized", "capture_partial", "captured",
                                         I(0, 1)))
    if void_after_partial:
        transitions.append(Transition("captured", "void", "voided", I(0, 0)))

    states = frozenset(["created"] + [t.source for t in transitions]
                       + [t.target for t in transitions])
    machine = Machine(
        name=profile.name, initial="created", states=states,
        transitions=tuple(transitions),
        terminal=frozenset(s for s in states
                           if not any(t.source == s for t in transitions)),
    )
    sources = {k: v.url for k, v in profile.provenance.items()}
    return Derivation(
        machine=machine, profile=profile.name, provider=profile.provider,
        documented={
            "max_captures": profile.documented_max_captures,
            "validity_days": profile.documented_validity_days,
            "over_capture_pct": profile.documented_over_capture_pct,
            "void_after_partial": void_after_partial,
        },
        assumed=("settlement window", "refund window", "dispute window"),
        sources=sources,
    )


def documented_rails() -> dict[str, Derivation]:
    """A machine per documented provider configuration."""
    return {name: _from_profile(p) for name, p in documented_profiles().items()}


def documented_machines() -> dict[str, Machine]:
    return {name: d.machine for name, d in documented_rails().items()}


def disagreements() -> dict[str, list]:
    """Where the documented configurations differ from one another.

    Reported because it is the first thing to check before accusing an
    interface of over-promising: if the providers it abstracts do not agree,
    no interface can match all of them, and the question becomes which
    promises to drop rather than which provider is wrong.
    """
    rails = documented_rails()
    fields: dict[str, list] = {}
    for field_name in ("max_captures", "validity_days", "void_after_partial"):
        values = {name: d.documented[field_name] for name, d in rails.items()}
        distinct = sorted({str(v) for v in values.values()})
        if len(distinct) > 1:
            fields[field_name] = [{"value": v,
                                   "profiles": sorted(k for k, x in values.items()
                                                      if str(x) == v)}
                                  for v in distinct]
    return fields
