"""Command-line entry point shared by local tests and the GTK launcher."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from . import __version__
from .catalog import CatalogError, DriverCatalog
from .gui import GuiUnavailable, run_gui
from .hardware import DemoSystemProbe, LiveSystemProbe
from .recommendations import RecommendationEngine
from .transactions import PlanError, build_plan


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Pardus Sürücü Yöneticisi PoC")
    parser.add_argument("--demo", action="store_true", help="Ekran görüntüsü için sabit demo donanımı kullan")
    parser.add_argument("--cli", action="store_true", help="GTK yerine metin çıktısı kullan")
    parser.add_argument("--json", action="store_true", help="Değerlendirmeyi JSON olarak yazdır")
    parser.add_argument("--catalog", type=Path, help="Salt-okunur özel katalog yolu")
    parser.add_argument("--plan", metavar="CANDIDATE_ID", help="Bir aday için APT dry-run planını göster")
    parser.add_argument("--remove-plan", metavar="CANDIDATE_ID", help="Geri alma/kaldırma dry-run planını göster")
    parser.add_argument("--version", action="version", version=__version__)
    return parser


def build_assessment(probe: object, catalog: DriverCatalog):
    devices, readiness, warnings = probe.inspect()
    return RecommendationEngine().evaluate(devices, readiness, catalog, warnings)


def render_human(assessment) -> str:
    lines = ["Pardus Sürücü Yöneticisi — PoC", ""]
    readiness = assessment.readiness
    lines.append(
        "Ön denetim: "
        f"kernel={readiness.kernel_release}, secure_boot={readiness.secure_boot.value}, "
        f"headers={readiness.headers_available}, dkms={readiness.dkms_available}, apt={readiness.apt_available}"
    )
    if assessment.warnings:
        lines.append("Uyarılar:")
        lines.extend(f"  - {warning}" for warning in assessment.warnings)
    if not assessment.recommendations:
        lines.append("Katalogla eşleşen aygıt bulunamadı.")
    for item in assessment.recommendations:
        lines.extend(
            [
                "",
                f"{item.device.description} ({item.device.pci_id})",
                f"  Seçenek: {item.candidate.label}",
                f"  Durum: {item.status.value}",
                *[f"  - {reason}" for reason in item.reasons],
            ]
        )
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        catalog = DriverCatalog.from_path(args.catalog) if args.catalog else DriverCatalog.from_default()
    except CatalogError as exc:
        print(f"Katalog hatası: {exc}", file=sys.stderr)
        return 2
    probe = DemoSystemProbe() if args.demo else LiveSystemProbe()
    assessment = build_assessment(probe, catalog)

    candidate_id = args.plan or args.remove_plan
    if candidate_id:
        try:
            plan = build_plan(
                catalog.get(candidate_id),
                assessment.readiness,
                "remove" if args.remove_plan else "install",
            )
        except (CatalogError, PlanError) as exc:
            print(f"Plan hatası: {exc}", file=sys.stderr)
            return 2
        print(json.dumps(plan.to_dict(), ensure_ascii=False, indent=2))
        return 0

    if args.json:
        print(json.dumps(assessment.to_dict(), ensure_ascii=False, indent=2))
        return 0
    if args.cli:
        print(render_human(assessment))
        return 0
    try:
        run_gui(probe, catalog)
        return 0
    except GuiUnavailable as exc:
        print(f"{exc}; metin moduna geçiliyor. (--cli ile bu mesajı gizleyebilirsiniz.)", file=sys.stderr)
        print(render_human(assessment))
        return 0

