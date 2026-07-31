from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from pardus_driver_manager.catalog import CatalogError, DriverCatalog
from pardus_driver_manager.hardware import parse_lspci


class CatalogTests(unittest.TestCase):
    def test_default_catalog_matches_demo_hardware(self) -> None:
        catalog = DriverCatalog.from_default()
        fixture = Path(__file__).resolve().parents[1] / "data" / "demo-lspci.txt"
        devices = parse_lspci(fixture.read_text(encoding="utf-8"))

        nvidia = catalog.match(devices[0])
        self.assertEqual([candidate.identifier for candidate in nvidia], [
            "nvidia-proprietary-pardus25",
            "nvidia-nouveau",
        ])
        self.assertEqual(catalog.match(devices[1])[0].packages, ("broadcom-sta-dkms",))
        self.assertEqual(catalog.match(devices[2])[0].packages, ("firmware-realtek",))

    def test_rejects_package_name_that_could_change_a_command(self) -> None:
        catalog_data = {
            "schema_version": 1,
            "drivers": [
                {
                    "id": "unsafe",
                    "label": "Unsafe",
                    "vendor": "Test",
                    "match": {"vendor_id": "1234", "class_codes": ["0200"]},
                    "kind": "firmware",
                    "packages": ["safe;not-safe"],
                    "module_names": [],
                    "package_source": "Test",
                    "requires_headers": False,
                    "requires_reboot": False,
                    "secure_boot_impact": "none",
                    "installable": False,
                    "priority": 1,
                    "notes": [],
                }
            ],
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "catalog.json"
            path.write_text(json.dumps(catalog_data), encoding="utf-8")
            with self.assertRaises(CatalogError):
                DriverCatalog.from_path(path)


if __name__ == "__main__":
    unittest.main()

