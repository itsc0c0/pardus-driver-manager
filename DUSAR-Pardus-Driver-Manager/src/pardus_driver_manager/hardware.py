"""Read-only hardware and boot-state discovery for Pardus-like systems."""

from __future__ import annotations

import platform
import re
import shutil
import subprocess
from dataclasses import replace
from pathlib import Path
from typing import Callable, Sequence

from .catalog import project_data_path
from .models import HardwareDevice, SecureBootState, SystemReadiness


PCI_HEADER = re.compile(
    r"^(?P<slot>[0-9A-Fa-f]{4}:[0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}\.[0-7])\s+"
    r"(?P<class_name>.*?)\s+\[(?P<class_code>[0-9A-Fa-f]{4})\]:\s+"
    r"(?P<description>.*?)\s+\[(?P<vendor>[0-9A-Fa-f]{4}):(?P<device>[0-9A-Fa-f]{4})\]"
)


def parse_lspci(output: str) -> tuple[HardwareDevice, ...]:
    """Parse the stable, human-readable parts of ``lspci -Dnnk`` output.

    The parser intentionally ignores unknown continuation lines so PCI database
    wording can change without changing an install decision.
    """

    devices: list[HardwareDevice] = []
    current: dict[str, object] | None = None

    def finish() -> None:
        nonlocal current
        if current is None:
            return
        devices.append(
            HardwareDevice(
                slot=str(current["slot"]),
                class_code=str(current["class_code"]),
                class_name=str(current["class_name"]),
                description=str(current["description"]),
                vendor_id=str(current["vendor_id"]),
                device_id=str(current["device_id"]),
                kernel_driver=current.get("kernel_driver") or None,
                kernel_modules=tuple(current.get("kernel_modules", ())),
            )
        )
        current = None

    for line in output.splitlines():
        match = PCI_HEADER.match(line)
        if match:
            finish()
            current = {
                "slot": match.group("slot"),
                "class_code": match.group("class_code"),
                "class_name": match.group("class_name"),
                "description": match.group("description"),
                "vendor_id": match.group("vendor"),
                "device_id": match.group("device"),
                "kernel_modules": (),
            }
            continue
        if current is None:
            continue
        stripped = line.strip()
        if stripped.startswith("Kernel driver in use:"):
            current["kernel_driver"] = stripped.partition(":")[2].strip()
        elif stripped.startswith("Kernel modules:"):
            modules = stripped.partition(":")[2].strip()
            current["kernel_modules"] = tuple(
                module.strip() for module in modules.split(",") if module.strip()
            )
    finish()
    return tuple(devices)


CommandRunner = Callable[[Sequence[str]], str]


def subprocess_runner(command: Sequence[str]) -> str:
    """Run a bounded read-only command without a shell."""

    completed = subprocess.run(
        list(command),
        check=True,
        shell=False,
        capture_output=True,
        text=True,
        timeout=10,
    )
    return completed.stdout


class LiveSystemProbe:
    """Gather only the information needed to formulate a safe plan."""

    def __init__(
        self,
        runner: CommandRunner = subprocess_runner,
        filesystem_root: Path | str = "/",
    ) -> None:
        self._runner = runner
        self._root = Path(filesystem_root)

    def _run(self, command: Sequence[str], warnings: list[str]) -> str | None:
        try:
            return self._runner(command)
        except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
            warnings.append(f"{' '.join(command)} çalıştırılamadı: {exc}")
            return None

    def _modalias_for(self, device: HardwareDevice) -> str | None:
        modalias_file = self._root / "sys" / "bus" / "pci" / "devices" / device.slot / "modalias"
        try:
            return modalias_file.read_text(encoding="utf-8").strip() or None
        except OSError:
            return None

    def _secure_boot_state(self, warnings: list[str]) -> SecureBootState:
        output = self._run(("mokutil", "--sb-state"), warnings)
        if output is None:
            return SecureBootState.UNKNOWN
        normalized = output.lower()
        if "enabled" in normalized:
            return SecureBootState.ENABLED
        if "disabled" in normalized:
            return SecureBootState.DISABLED
        return SecureBootState.UNKNOWN

    def inspect(self) -> tuple[tuple[HardwareDevice, ...], SystemReadiness, tuple[str, ...]]:
        warnings: list[str] = []
        lspci = self._run(("lspci", "-Dnnk"), warnings)
        devices = parse_lspci(lspci or "")
        devices = tuple(replace(device, modalias=self._modalias_for(device)) for device in devices)
        kernel_release = platform.release()
        headers_path = self._root / "lib" / "modules" / kernel_release / "build"
        readiness = SystemReadiness(
            kernel_release=kernel_release,
            secure_boot=self._secure_boot_state(warnings),
            headers_available=headers_path.is_dir() if self._root.exists() else None,
            dkms_available=bool(shutil.which("dkms")),
            apt_available=bool(shutil.which("apt-get")),
            packagekit_available=bool(shutil.which("pkcon") or shutil.which("packagekitd")),
        )
        return devices, readiness, tuple(warnings)


class DemoSystemProbe:
    """Deterministic fixture-backed probe used in screenshots and automated tests."""

    def __init__(self, lspci_path: Path | str | None = None) -> None:
        self._lspci_path = Path(lspci_path) if lspci_path else project_data_path("demo-lspci.txt")

    def inspect(self) -> tuple[tuple[HardwareDevice, ...], SystemReadiness, tuple[str, ...]]:
        devices = parse_lspci(self._lspci_path.read_text(encoding="utf-8"))
        readiness = SystemReadiness(
            kernel_release="6.1.0-pardus-amd64",
            secure_boot=SecureBootState.ENABLED,
            headers_available=True,
            dkms_available=True,
            apt_available=True,
            packagekit_available=True,
        )
        return devices, readiness, ("Demo verisi kullanılıyor; bu sonuç fiziksel donanım testi değildir.",)

