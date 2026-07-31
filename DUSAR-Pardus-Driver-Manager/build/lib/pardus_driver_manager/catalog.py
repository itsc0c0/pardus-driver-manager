"""Versioned, locally packaged driver catalog loading and validation."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any

from .models import DriverCandidate, HardwareDevice


SAFE_PACKAGE_NAME = re.compile(r"^[a-z0-9][a-z0-9+.-]*$")
HEX_ID = re.compile(r"^[0-9a-fA-F]{4}$")


class CatalogError(ValueError):
    """Raised when a catalog cannot be trusted as structured input."""


def project_data_path(filename: str) -> Path:
    """Find bundled data in source checkouts, installed packages, or an override.

    The environment override is intentionally useful for read-only demonstrations.
    The privileged helper does not allow an override when applying a transaction.
    """

    override = os.environ.get("PARDUS_DRIVER_MANAGER_DATA_DIR")
    candidates = []
    if override:
        candidates.append(Path(override) / filename)
    candidates.extend(
        [
            Path(__file__).resolve().parents[2] / "data" / filename,
            Path(sys.prefix) / "share" / "pardus-driver-manager" / filename,
            Path("/usr/share/pardus-driver-manager") / filename,
        ]
    )
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(f"Bundled data file not found: {filename}")


class DriverCatalog:
    """Immutable collection of catalog-defined driver candidates."""

    def __init__(self, candidates: tuple[DriverCandidate, ...], source: Path) -> None:
        self._candidates = candidates
        self.source = source

    @property
    def candidates(self) -> tuple[DriverCandidate, ...]:
        return self._candidates

    @classmethod
    def from_default(cls) -> "DriverCatalog":
        return cls.from_path(project_data_path("driver-catalog.json"))

    @classmethod
    def from_path(cls, path: Path | str) -> "DriverCatalog":
        source = Path(path)
        try:
            raw = json.loads(source.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise CatalogError(f"Catalog okunamadı: {source}") from exc

        if raw.get("schema_version") != 1:
            raise CatalogError("Desteklenmeyen katalog şema sürümü")
        drivers = raw.get("drivers")
        if not isinstance(drivers, list):
            raise CatalogError("Katalogdaki drivers alanı liste olmalıdır")

        candidates = tuple(cls._parse_candidate(item) for item in drivers)
        identifiers = [candidate.identifier for candidate in candidates]
        if len(identifiers) != len(set(identifiers)):
            raise CatalogError("Katalogdaki sürücü kimlikleri benzersiz olmalıdır")
        return cls(candidates, source)

    @staticmethod
    def _as_str_list(value: Any, field_name: str) -> tuple[str, ...]:
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            raise CatalogError(f"{field_name} yalnızca metinlerden oluşan liste olmalıdır")
        return tuple(value)

    @classmethod
    def _parse_candidate(cls, raw: Any) -> DriverCandidate:
        if not isinstance(raw, dict):
            raise CatalogError("Her sürücü girdisi nesne olmalıdır")
        required = ("id", "label", "vendor", "kind", "package_source")
        if any(not isinstance(raw.get(key), str) or not raw[key].strip() for key in required):
            raise CatalogError("Bir sürücü girdisinde zorunlu metin alanı eksik")
        match = raw["match"]
        if not isinstance(match, dict) or not isinstance(match.get("vendor_id"), str):
            raise CatalogError("match.vendor_id zorunludur")
        vendor_id = match["vendor_id"]
        device_ids = cls._as_str_list(match.get("device_ids", []), "match.device_ids")
        class_codes = cls._as_str_list(match.get("class_codes", []), "match.class_codes")
        if not HEX_ID.fullmatch(vendor_id) or any(not HEX_ID.fullmatch(item) for item in device_ids):
            raise CatalogError("PCI üretici ve aygıt kimlikleri dört haneli hexadecimal olmalıdır")
        if any(not HEX_ID.fullmatch(item) for item in class_codes):
            raise CatalogError("PCI sınıf kodları dört haneli hexadecimal olmalıdır")

        packages = cls._as_str_list(raw.get("packages", []), "packages")
        if any(not SAFE_PACKAGE_NAME.fullmatch(package) for package in packages):
            raise CatalogError("Geçersiz Debian paket adı")
        module_names = cls._as_str_list(raw.get("module_names", []), "module_names")
        notes = cls._as_str_list(raw.get("notes", []), "notes")

        for key in ("requires_headers", "requires_reboot", "installable"):
            if not isinstance(raw.get(key, False), bool):
                raise CatalogError(f"{key} boolean olmalıdır")
        priority = raw.get("priority", 100)
        if not isinstance(priority, int):
            raise CatalogError("priority tamsayı olmalıdır")
        secure_boot_impact = raw.get("secure_boot_impact", "none")
        if secure_boot_impact not in {"none", "signed-or-mok"}:
            raise CatalogError("Bilinmeyen Secure Boot etkisi")

        return DriverCandidate(
            identifier=raw["id"],
            label=raw["label"],
            vendor=raw["vendor"],
            vendor_id=vendor_id,
            device_ids=device_ids,
            class_codes=class_codes,
            kind=raw["kind"],
            packages=packages,
            module_names=module_names,
            package_source=raw["package_source"],
            requires_headers=raw.get("requires_headers", False),
            requires_reboot=raw.get("requires_reboot", False),
            secure_boot_impact=secure_boot_impact,
            installable=raw.get("installable", False),
            priority=priority,
            notes=notes,
        )

    def match(self, device: HardwareDevice) -> tuple[DriverCandidate, ...]:
        return tuple(
            sorted(
                (candidate for candidate in self._candidates if candidate.matches(device)),
                key=lambda candidate: candidate.priority,
            )
        )

    def get(self, identifier: str) -> DriverCandidate:
        for candidate in self._candidates:
            if candidate.identifier == identifier:
                return candidate
        raise CatalogError(f"Bilinmeyen sürücü kimliği: {identifier}")
