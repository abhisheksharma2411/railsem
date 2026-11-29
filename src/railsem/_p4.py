"""Resolve HoldSpec (P4), pinned to one commit and one file hash.

RailSem's five documented card configurations are built from HoldSpec's
provider profiles, so which HoldSpec is loaded decides which numbers the
paper reports. This module used to try an installed package, then a sibling
checkout at ``../holdspec``, then a clone under ``vendor/``, and take the
first one it found. That made the declared version advisory: the results of
v1.0.0 were produced against whatever commit happened to be checked out
beside this repository (``27f4ede``, between two tags), and recorded
``version: unknown`` because HoldSpec does not export one.

Now there is one source, and it is checked:

* ``vendor/holdspec``, cloned at :data:`P4_COMMIT` by ``make setup``; or
* a path named explicitly in ``RAILSEM_HOLDSPEC_SRC``, for working on both
  repositories at once.

Either way the loaded ``holdspec/profiles.py`` -- the only HoldSpec file whose
content RailSem consumes -- must hash to :data:`P4_PROFILES_SHA256`, and the
imported module must come from the resolved path. A mismatch raises; nothing
falls back. A sibling checkout is never consulted unless it is named.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P4_REPO = "https://github.com/abhisheksharma2411/holdspec.git"
P4_VERSION = "1.0.4"
#: The commit tag v1.0.4 points at.
P4_COMMIT = "2e864e157099a42e1acd0843625ae6f18e5dfcf4"
#: Zenodo version DOI for HoldSpec v1.0.4 (the concept DOI is 10.5281/zenodo.22244465).
P4_VERSION_DOI = "10.5281/zenodo.23226338"
#: sha256 of ``src/holdspec/profiles.py`` at :data:`P4_COMMIT`.
P4_PROFILES_SHA256 = "8ba2c33c32aae512086e498888a2e1e827877c9d86bfa870ac8e25fa1edc36c6"

VENDOR = ROOT / "vendor" / "holdspec"
OVERRIDE_ENV = "RAILSEM_HOLDSPEC_SRC"


class HoldSpecPinError(ImportError):
    """The HoldSpec on disk is not the one this repository is pinned to."""


def _src_root() -> tuple[Path, str]:
    override = os.environ.get(OVERRIDE_ENV)
    if override:
        return Path(override).expanduser().resolve(), f"override:{OVERRIDE_ENV}"
    return VENDOR / "src", "vendor"


def profiles_sha256(src_root: Path) -> str:
    return hashlib.sha256((src_root / "holdspec" / "profiles.py").read_bytes()).hexdigest()


def _git_head(src_root: Path) -> str | None:
    try:
        return subprocess.run(["git", "-C", str(src_root.parent), "rev-parse", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def ensure_p4() -> Path:
    """Put the pinned HoldSpec first on ``sys.path`` and verify it."""
    src_root, kind = _src_root()
    if not (src_root / "holdspec" / "profiles.py").exists():
        raise HoldSpecPinError(
            f"HoldSpec not found at {src_root} ({kind}). The documented card "
            "configurations come from its provider profiles and are not "
            "reconstructed here. Fetch the pinned commit with `make setup`, or "
            f"point {OVERRIDE_ENV} at a checkout of commit {P4_COMMIT}.")

    digest = profiles_sha256(src_root)
    if digest != P4_PROFILES_SHA256:
        raise HoldSpecPinError(
            f"holdspec/profiles.py at {src_root} ({kind}) hashes to {digest}, "
            f"not the pinned {P4_PROFILES_SHA256} (HoldSpec v{P4_VERSION}, "
            f"{P4_COMMIT[:12]}). Refusing to run against different provider "
            "profiles: every documented result would silently change.")

    head = _git_head(src_root)
    if kind == "vendor" and head is not None and head != P4_COMMIT:
        raise HoldSpecPinError(
            f"vendor/holdspec is at {head}, not the pinned {P4_COMMIT}. "
            "Delete vendor/holdspec and run `make setup`.")

    path = str(src_root)
    if path not in sys.path:
        sys.path.insert(0, path)
    import holdspec  # noqa: E402

    loaded = Path(holdspec.__file__).resolve().parent.parent
    if loaded != src_root:
        raise HoldSpecPinError(
            f"`import holdspec` resolved to {loaded}, not the pinned {src_root}. "
            "Another holdspec is installed or already imported; uninstall it or "
            "run in a fresh interpreter.")
    return src_root


def clone_p4(dest: Path | None = None) -> Path:
    """Fetch exactly :data:`P4_COMMIT` into ``vendor/holdspec``.

    By commit rather than by tag: a tag can be moved and a commit cannot.
    """
    dest = dest or VENDOR
    if (dest / "src" / "holdspec" / "profiles.py").exists():
        return dest
    dest.mkdir(parents=True, exist_ok=True)
    for cmd in (["git", "init", "-q"],
                ["git", "remote", "add", "origin", P4_REPO],
                ["git", "fetch", "-q", "--depth", "1", "origin", P4_COMMIT],
                ["git", "checkout", "-q", "FETCH_HEAD"]):
        subprocess.run(cmd, cwd=dest, check=True)
    return dest


def holdspec_profiles() -> dict:
    """Every HoldSpec provider profile, keyed by name.

    *All* of them -- including the synthetic one. Which of them count as
    documented is decided in :mod:`railsem.documented`, explicitly, never by
    having been imported from here.
    """
    ensure_p4()
    from holdspec.profiles import BY_NAME

    return dict(BY_NAME)


def p4_provenance() -> dict:
    src_root = ensure_p4()
    _, kind = _src_root()
    return {"version": P4_VERSION, "commit": P4_COMMIT,
            "profiles_sha256": profiles_sha256(src_root),
            "version_doi": P4_VERSION_DOI, "source": kind,
            "git_head": _git_head(src_root)}
