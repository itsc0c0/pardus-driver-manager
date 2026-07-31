"""Narrow privileged helper for a future packaged Pardus integration.

The GTK process must stay unprivileged. This helper accepts only a catalog ID and
an operation; it never accepts package names, shell fragments, repository URLs,
or arbitrary paths from the GUI. By default it only prints a dry-run plan.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Sequence

from .catalog import CatalogError, DriverCatalog
from .hardware import LiveSystemProbe
from .transactions import AptCommandBuilder, PlanError, build_plan


PACKAGED_CATALOG = Path("/usr/share/pardus-driver-manager/driver-catalog.json")


def _is_root() -> bool:
    return bool(hasattr(os, "geteuid") and os.geteuid() == 0)


def _is_packaged_catalog(path: Path) -> bool:
    """Real apply is limited to the system package's immutable data location."""

    try:
        return path.resolve() == PACKAGED_CATALOG.resolve()
    except OSError:
        return False


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Pardus Driver Manager ayrıcalıklı yardımcısı")
    parser.add_argument("--candidate-id", required=True, help="Paketlenmiş katalog kimliği")
    parser.add_argument("--operation", choices=("install", "remove"), default="install")
    parser.add_argument("--catalog", type=Path, default=PACKAGED_CATALOG)
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Yalnız root ve paketlenmiş katalog ile gerçek APT işlemi uygular.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        catalog = DriverCatalog.from_path(args.catalog)
        candidate = catalog.get(args.candidate_id)
        _, readiness, warnings = LiveSystemProbe().inspect()
        plan = build_plan(candidate, readiness, args.operation)
    except (CatalogError, PlanError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2

    payload = {"plan": plan.to_dict(), "probe_warnings": list(warnings)}
    if not args.apply:
        payload["mode"] = "dry-run"
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    if not _is_root():
        print("Gerçek işlem için helper root yetkisiyle pkexec üzerinden çalışmalıdır.", file=sys.stderr)
        return 3
    if not _is_packaged_catalog(args.catalog):
        print("Gerçek işlem yalnız paketlenmiş katalogla çalışabilir.", file=sys.stderr)
        return 3
    if not plan.ready_for_apply:
        print("Ön koşullar geçmediği için gerçek işlem engellendi.", file=sys.stderr)
        return 3

    command = AptCommandBuilder.build(args.operation, candidate.packages, simulate=False)
    completed = subprocess.run(list(command), shell=False, check=False)
    return completed.returncode


if __name__ == "__main__":  # pragma: no cover - module entry point
    raise SystemExit(main())

