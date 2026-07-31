from __future__ import annotations

import unittest

from pardus_driver_manager.models import DriverCandidate, SecureBootState, SystemReadiness
from pardus_driver_manager.transactions import AptCommandBuilder, PlanError, build_plan


def approved_candidate(**overrides) -> DriverCandidate:
    values = {
        "identifier": "approved-realtek-firmware",
        "label": "Approved firmware",
        "vendor": "Realtek",
        "vendor_id": "10ec",
        "device_ids": (),
        "class_codes": ("0200",),
        "kind": "firmware",
        "packages": ("firmware-realtek",),
        "module_names": (),
        "package_source": "Test catalog",
        "requires_headers": False,
        "requires_reboot": True,
        "secure_boot_impact": "none",
        "installable": True,
        "priority": 1,
        "notes": (),
    }
    values.update(overrides)
    return DriverCandidate(**values)


def ready_system(**overrides) -> SystemReadiness:
    values = {
        "kernel_release": "6.1.0-test",
        "secure_boot": SecureBootState.DISABLED,
        "headers_available": True,
        "dkms_available": True,
        "apt_available": True,
        "packagekit_available": True,
    }
    values.update(overrides)
    return SystemReadiness(**values)


class TransactionTests(unittest.TestCase):
    def test_approved_candidate_builds_argv_only_dry_run(self) -> None:
        plan = build_plan(approved_candidate(), ready_system())

        self.assertTrue(plan.ready_for_apply)
        self.assertEqual(
            plan.command,
            (
                "apt-get",
                "--simulate",
                "--assume-yes",
                "--no-install-recommends",
                "install",
                "--",
                "firmware-realtek",
            ),
        )
        self.assertEqual(plan.rollback_command[-2:], ("--", "firmware-realtek"))

    def test_secure_boot_warning_prevents_apply_until_user_flow_is_complete(self) -> None:
        candidate = approved_candidate(
            requires_headers=True,
            secure_boot_impact="signed-or-mok",
            packages=("broadcom-sta-dkms",),
        )
        plan = build_plan(candidate, ready_system(secure_boot=SecureBootState.ENABLED))

        self.assertFalse(plan.ready_for_apply)
        self.assertTrue(any(check.identifier == "secure-boot" for check in plan.checks))

    def test_malicious_package_name_is_rejected_even_if_constructed_in_memory(self) -> None:
        with self.assertRaises(PlanError):
            AptCommandBuilder.build("install", ("firmware-realtek;rm",), simulate=True)


if __name__ == "__main__":
    unittest.main()

