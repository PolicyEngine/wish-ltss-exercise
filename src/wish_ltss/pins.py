"""Pinned versions and the checks that hold them.

The analysis runs on the policyengine-us 2.239.12 wheel. That version's
version-bump commit on upstream ``main`` is ``61671ded``, and
``scripts/verify_pins.py`` checks the installed package tree against that
commit file by file. The population file is checked by the SHA-256 of its
bytes, not by the name of the cache entry that holds it.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

POLICYENGINE_US_VERSION = "2.239.12"
POLICYENGINE_US_COMMIT = "61671dedbb7224cc4e0d4f711a3b0043cd55441b"
POLICYENGINE_CORE_VERSION = "3.49.31"

DATASET_URI = (
    "hf://datasets/policyengine/populace-us/populace_us_2024.h5"
    "@populace-us-2024-spm-20260909"
)
DATASET_SHA256 = "6496cc4393d4d3c6574f76eca231de5898c803b9067645591fd5c4d3e65aee84"

YEAR = 2026


def sha256_of(path: Path, chunk: int = 1 << 20) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while block := handle.read(chunk):
            digest.update(block)
    return digest.hexdigest()


def cached_dataset_path() -> Path:
    """The local Hugging Face cache file for the pinned dataset revision.

    Resolves the revision tag to a snapshot through the cache's own refs, so
    nothing is downloaded. Raises if the revision isn't cached.
    """
    repo = Path.home() / ".cache/huggingface/hub/datasets--policyengine--populace-us"
    revision = DATASET_URI.rsplit("@", 1)[1]
    ref = repo / "refs" / revision
    if not ref.exists():
        raise FileNotFoundError(f"revision {revision} isn't in the local cache")
    snapshot = ref.read_text().strip()
    path = repo / "snapshots" / snapshot / "populace_us_2024.h5"
    if not path.exists():
        raise FileNotFoundError(path)
    return path


def check_dataset() -> Path:
    """Return the cached dataset path after checking its bytes' SHA-256."""
    path = cached_dataset_path()
    actual = sha256_of(path.resolve())
    if actual != DATASET_SHA256:
        raise RuntimeError(
            f"dataset at {path} has SHA-256 {actual}, expected {DATASET_SHA256}"
        )
    return path


def check_versions() -> dict:
    import policyengine_core
    from importlib.metadata import version

    found = {
        "policyengine-us": version("policyengine-us"),
        "policyengine-core": version("policyengine-core"),
    }
    expected = {
        "policyengine-us": POLICYENGINE_US_VERSION,
        "policyengine-core": POLICYENGINE_CORE_VERSION,
    }
    if found != expected:
        raise RuntimeError(f"installed {found}, expected {expected}")
    del policyengine_core
    return found
