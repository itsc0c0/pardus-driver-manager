from __future__ import annotations

import unittest

from pardus_driver_manager.catalog import DriverCatalog
from pardus_driver_manager.hardware import DemoSystemProbe
from pardus_driver_manager.models import (
    HardwareDevice,
    RecommendationStatus,
    SecureBootState,
    SystemReadiness,
)
from pardus_driver_manager.recommendations import RecommendationEngine


class RecommendationTests(unittest.TestCase):
    def test_demo_reports_open_driver_and_secure_boot_attention(self) -> None:
        catalog = DriverCatalog.from_default()
        devices, readiness, warnings = DemoSystemProbe().inspect()
        assessment = RecommendationEngine().evaluate(devices, readiness, catalog, warnings)
        status_by_id = {
            item.candidate.identifier: item.status for item in assessment.recommendations
        }

        self.assertEqual(
            status_by_id["nvidia-proprietary-pardus25"], RecommendationStatus.ATTENTION
        )
        self.assertEqual(status_by_id["nvidia-nouveau"], RecommendationStatus.INSTALLED)
        self.assertEqual(status_by_id["realtek-firmware-pardus25"], RecommendationStatus.INFORMATION)

    def test_missing_headers_blocks_dkms_candidate(self) -> None:
        catalog = DriverCatalog.from_default()
        candidate = catalog.get("broadcom-wl-pardus25")
        device = HardwareDevice(
            slot="0000:02:00.0",
            class_code="0280",
            class_name="Network controller",
            description="Broadcom test device",
            vendor_id="14e4",
            device_id="43a0",
        )
        readiness = SystemReadiness(
            kernel_release="6.1.0-test",
            secure_boot=SecureBootState.DISABLED,
            headers_available=False,
            dkms_available=True,
            apt_available=True,
            packagekit_available=True,
        )
        assessment = RecommendationEngine().evaluate((device,), readiness, catalog)
        result = next(item for item in assessment.recommendations if item.candidate == candidate)

        self.assertEqual(result.status, RecommendationStatus.BLOCKED)
        self.assertFalse(result.action_allowed)
        self.assertTrue(any("başlıkları" in reason for reason in result.reasons))


if __name__ == "__main__":
    unittest.main()

