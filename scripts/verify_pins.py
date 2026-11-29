"""Check the installed packages and the population file against the pins.

1. policyengine-us and policyengine-core are the pinned versions.
2. Every file in the installed policyengine_us package matches commit
   fa8c98f4 of upstream policyengine-us, byte for byte (compiled caches
   aside), and no file is missing on either side.
3. The cached population file's bytes have the pinned SHA-256.

Usage: uv run python scripts/verify_pins.py [--repo ~/PolicyEngine/policyengine-us]
Writes results/pins.json.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import subprocess
import tarfile
from datetime import datetime, timezone
from pathlib import Path

from wish_ltss import pins

SKIP_SUFFIXES = (".pyc",)
SKIP_PARTS = ("__pycache__",)


def installed_tree() -> dict[str, str]:
    import policyengine_us

    root = Path(policyengine_us.__file__).parent
    found = {}
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix in SKIP_SUFFIXES:
            continue
        relative = path.relative_to(root.parent).as_posix()
        if any(part in SKIP_PARTS for part in relative.split("/")):
            continue
        found[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
    return found


def commit_tree(repo: Path, commit: str) -> dict[str, str]:
    archive = subprocess.run(
        ["git", "-C", str(repo), "archive", "--format=tar", commit, "policyengine_us"],
        check=True,
        capture_output=True,
    ).stdout
    found = {}
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        for member in tar.getmembers():
            if not member.isfile():
                continue
            if member.name.endswith(SKIP_SUFFIXES):
                continue
            data = tar.extractfile(member).read()
            found[member.name] = hashlib.sha256(data).hexdigest()
    return found


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path.home() / "PolicyEngine/policyengine-us")
    parser.add_argument("--out", type=Path, default=Path("results/pins.json"))
    args = parser.parse_args()

    versions = pins.check_versions()
    commit = subprocess.run(
        ["git", "-C", str(args.repo), "rev-parse", f"{pins.POLICYENGINE_US_COMMIT}^{{commit}}"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if commit != pins.POLICYENGINE_US_COMMIT:
        raise RuntimeError(f"{args.repo} resolves the pin to {commit}")

    installed = installed_tree()
    pinned = commit_tree(args.repo, commit)
    only_installed = sorted(set(installed) - set(pinned))
    only_pinned = sorted(set(pinned) - set(installed))
    differ = sorted(k for k in set(installed) & set(pinned) if installed[k] != pinned[k])

    dataset = pins.check_dataset()
    report = {
        "checked_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "versions": versions,
        "policyengine_us_commit": commit,
        "files_compared": len(set(installed) & set(pinned)),
        "only_in_installed_wheel": only_installed,
        "only_in_commit": only_pinned,
        "differ": differ,
        "package_matches_commit": not (only_installed or only_pinned or differ),
        "dataset_uri": pins.DATASET_URI,
        "dataset_sha256": pins.DATASET_SHA256,
        "dataset_bytes": dataset.resolve().stat().st_size,
        "dataset_matches": True,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2))
    print(json.dumps({k: v for k, v in report.items() if not isinstance(v, list)}, indent=1))
    for key in ("only_in_installed_wheel", "only_in_commit", "differ"):
        if report[key]:
            print(key, len(report[key]), report[key][:20])
    return 0 if report["package_matches_commit"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
