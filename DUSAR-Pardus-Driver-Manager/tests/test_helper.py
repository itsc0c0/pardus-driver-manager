from __future__ import annotations

import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from pardus_driver_manager import helper
from pardus_driver_manager.models import SecureBootState, SystemReadiness


class PrivilegedHelperTests(unittest.TestCase):
    def test_dry_run_never_executes_apt(self) -> None:
        catalog = Path(__file__).resolve().parents[1] / "data" / "driver-catalog.json"
        readiness = SystemReadiness(
            kernel_release="6.1.0-test",
            secure_boot=SecureBootState.DISABLED,
            headers_available=True,
            dkms_available=True,
            apt_available=True,
            packagekit_available=True,
        )
        stdout = io.StringIO()
        with patch("pardus_driver_manager.helper.LiveSystemProbe") as probe_class, patch(
            "pardus_driver_manager.helper.subprocess.run"
        ) as run:
            probe_class.return_value.inspect.return_value = ((), readiness, ())
            with redirect_stdout(stdout):
                exit_code = helper.main(
                    [
                        "--candidate-id",
                        "realtek-firmware-pardus25",
                        "--catalog",
                        str(catalog),
                    ]
                )

        self.assertEqual(exit_code, 0)
        self.assertIn('"mode": "dry-run"', stdout.getvalue())
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()

