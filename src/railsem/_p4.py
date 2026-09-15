"""Locate HoldSpec (P4), whose provider profiles ground the card-rail semantics.

The rail profiles in :mod:`rails` are a model, and a model of provider
behaviour written by the person evaluating it is the weakest part of a paper
like this one. HoldSpec's profiles are not that: each capability carries a
provenance record with the documentation URL, the quoted sentence and the date
it was read. Consuming them means the card rail's partial-capture and
authorisation-validity semantics are documented provider behaviour rather than
our reconstruction of it.

Resolution order: an installed package, a sibling checkout, a clone under
``vendor/``. Failing all three we raise with the command to fix it. There is no
stand-in; substituting our own numbers for the documented ones would remove the
only externally-checkable input this paper has.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P4_REPO = "https://github.com/abhisheksharma2411/holdspec.git"
P4_VERSION = "1.0.3"

_CANDIDATES = (
    ROOT.parent / "holdspec" / "src",
    ROOT / "vendor" / "holdspec" / "src",
)


def ensure_p4() -> Path:
    try:
        import holdspec  # noqa: F401

        return Path(holdspec.__file__).resolve().parent.parent
    except ImportError:
        pass
    for candidate in _CANDIDATES:
        if (candidate / "holdspec" / "__init__.py").exists():
            sys.path.insert(0, str(candidate))
            return candidate
    raise ImportError(
        "HoldSpec (P4) not found. The card rail's capture and validity semantics "
        "come from its documented provider profiles and are not reconstructed "
        "here. Fetch it with:\n"
        f"    git clone --branch v{P4_VERSION} {P4_REPO} vendor/holdspec\n"
        "or place a checkout beside this repository."
    )


def clone_p4(dest: Path | None = None) -> Path:
    dest = dest or (ROOT / "vendor" / "holdspec")
    if dest.exists():
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "clone", "--depth", "1", "--branch", f"v{P4_VERSION}",
                    P4_REPO, str(dest)], check=True)
    return dest


def documented_profiles() -> dict:
    """HoldSpec's provider profiles, keyed by name."""
    ensure_p4()
    from holdspec.profiles import BY_NAME

    return dict(BY_NAME)


def p4_provenance() -> dict:
    ensure_p4()
    import holdspec

    root = Path(holdspec.__file__).resolve().parent.parent
    rev = "unknown"
    try:
        rev = subprocess.run(["git", "-C", str(root.parent), "rev-parse", "HEAD"],
                             capture_output=True, text=True, check=True).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
    return {"version": getattr(holdspec, "__version__", "unknown"),
            "source": "../holdspec/src (sibling checkout)", "git": rev}
