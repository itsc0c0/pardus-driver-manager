from __future__ import annotations

import unittest
from pathlib import Path

from pardus_driver_manager.hardware import parse_lspci


class LspciParserTests(unittest.TestCase):
    def test_parses_demo_devices_and_kernel_driver(self) -> None:
        fixture = Path(__file__).resolve().parents[1] / "data" / "demo-lspci.txt"
        devices = parse_lspci(fixture.read_text(encoding="utf-8"))

        self.assertEqual(len(devices), 3)
        self.assertEqual(devices[0].pci_id, "10de:1f91")
        self.assertEqual(devices[0].kernel_driver, "nouveau")
        self.assertEqual(devices[1].kernel_modules, ("bcma", "wl"))
        self.assertTrue(devices[1].is_network_device)
        self.assertEqual(devices[2].class_code, "0200")

    def test_ignores_unrelated_lines(self) -> None:
        devices = parse_lspci("not a pci record\n\tKernel driver in use: ignored\n")
        self.assertEqual(devices, ())


if __name__ == "__main__":
    unittest.main()

