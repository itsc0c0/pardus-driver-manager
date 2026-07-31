"""Small, serialisable domain models used by the driver-manager PoC."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class SecureBootState(str, Enum):
    """Secure Boot state as observed from the running operating system."""

    ENABLED = "enabled"
    DISABLED = "disabled"
    UNKNOWN = "unknown"


class RecommendationStatus(str, Enum):
    """The current safety/readiness state of a proposed driver option."""

    READY = "ready"
    ATTENTION = "attention"
    BLOCKED = "blocked"
    INSTALLED = "installed"
    INFORMATION = "information"


class CheckStatus(str, Enum):
    """Status of one pre-flight validation item."""

    PASS = "pass"
    WARNING = "warning"
    BLOCKED = "blocked"


@dataclass(frozen=True, slots=True)
class HardwareDevice:
    """A PCI device discovered from ``lspci -Dnnk`` and, when available, sysfs."""

    slot: str
    class_code: str
    class_name: str
    description: str
    vendor_id: str
    device_id: str
    kernel_driver: str | None = None
    kernel_modules: tuple[str, ...] = ()
    modalias: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "vendor_id", self.vendor_id.lower())
        object.__setattr__(self, "device_id", self.device_id.lower())
        object.__setattr__(self, "class_code", self.class_code.lower())
        object.__setattr__(self, "kernel_modules", tuple(self.kernel_modules))

    @property
    def pci_id(self) -> str:
        return f"{self.vendor_id}:{self.device_id}"

    @property
    def is_network_device(self) -> bool:
        return self.class_code in {"0200", "0280"}

    def to_dict(self) -> dict[str, object]:
        return {
            "slot": self.slot,
            "class_code": self.class_code,
            "class_name": self.class_name,
            "description": self.description,
            "vendor_id": self.vendor_id,
            "device_id": self.device_id,
            "pci_id": self.pci_id,
            "kernel_driver": self.kernel_driver,
            "kernel_modules": list(self.kernel_modules),
            "modalias": self.modalias,
        }


@dataclass(frozen=True, slots=True)
class DriverCandidate:
    """One catalog-defined driver or firmware option.

    ``installable`` is intentionally separate from a match. A visible catalog
    candidate must not become an APT action until Pardus maintainers have approved
    the exact hardware/package mapping for the target release.
    """

    identifier: str
    label: str
    vendor: str
    vendor_id: str
    device_ids: tuple[str, ...]
    class_codes: tuple[str, ...]
    kind: str
    packages: tuple[str, ...]
    module_names: tuple[str, ...]
    package_source: str
    requires_headers: bool
    requires_reboot: bool
    secure_boot_impact: str
    installable: bool
    priority: int
    notes: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "vendor_id", self.vendor_id.lower())
        object.__setattr__(self, "device_ids", tuple(item.lower() for item in self.device_ids))
        object.__setattr__(self, "class_codes", tuple(item.lower() for item in self.class_codes))
        object.__setattr__(self, "module_names", tuple(item.lower() for item in self.module_names))
        object.__setattr__(self, "packages", tuple(self.packages))
        object.__setattr__(self, "notes", tuple(self.notes))

    def matches(self, device: HardwareDevice) -> bool:
        if device.vendor_id != self.vendor_id:
            return False
        if self.device_ids and device.device_id not in self.device_ids:
            return False
        return not self.class_codes or device.class_code in self.class_codes

    def is_active_for(self, device: HardwareDevice) -> bool:
        return bool(device.kernel_driver and device.kernel_driver.lower() in self.module_names)

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.identifier,
            "label": self.label,
            "vendor": self.vendor,
            "kind": self.kind,
            "packages": list(self.packages),
            "module_names": list(self.module_names),
            "package_source": self.package_source,
            "requires_headers": self.requires_headers,
            "requires_reboot": self.requires_reboot,
            "secure_boot_impact": self.secure_boot_impact,
            "installable": self.installable,
            "priority": self.priority,
            "notes": list(self.notes),
        }


@dataclass(frozen=True, slots=True)
class SystemReadiness:
    """Read-only prerequisites observed on the current machine."""

    kernel_release: str
    secure_boot: SecureBootState
    headers_available: bool | None
    dkms_available: bool | None
    apt_available: bool | None
    packagekit_available: bool | None

    def to_dict(self) -> dict[str, object]:
        return {
            "kernel_release": self.kernel_release,
            "secure_boot": self.secure_boot.value,
            "headers_available": self.headers_available,
            "dkms_available": self.dkms_available,
            "apt_available": self.apt_available,
            "packagekit_available": self.packagekit_available,
        }


@dataclass(frozen=True, slots=True)
class Recommendation:
    """A device/candidate pair plus its safety rationale."""

    device: HardwareDevice
    candidate: DriverCandidate
    status: RecommendationStatus
    reasons: tuple[str, ...]
    action_allowed: bool

    def to_dict(self) -> dict[str, object]:
        return {
            "device": self.device.to_dict(),
            "candidate": self.candidate.to_dict(),
            "status": self.status.value,
            "reasons": list(self.reasons),
            "action_allowed": self.action_allowed,
        }


@dataclass(frozen=True, slots=True)
class Assessment:
    """Complete read-only assessment rendered by CLI or GTK."""

    devices: tuple[HardwareDevice, ...]
    readiness: SystemReadiness
    recommendations: tuple[Recommendation, ...]
    warnings: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, object]:
        return {
            "devices": [device.to_dict() for device in self.devices],
            "readiness": self.readiness.to_dict(),
            "recommendations": [item.to_dict() for item in self.recommendations],
            "warnings": list(self.warnings),
        }


@dataclass(frozen=True, slots=True)
class PreflightCheck:
    """One deterministic condition of an install/remove transaction plan."""

    identifier: str
    label: str
    status: CheckStatus
    detail: str

    def to_dict(self) -> dict[str, str]:
        return {
            "id": self.identifier,
            "label": self.label,
            "status": self.status.value,
            "detail": self.detail,
        }


@dataclass(frozen=True, slots=True)
class TransactionPlan:
    """A no-side-effect package transaction plan."""

    candidate_id: str
    operation: str
    command: tuple[str, ...]
    rollback_command: tuple[str, ...] | None
    checks: tuple[PreflightCheck, ...]
    ready_for_apply: bool

    def to_dict(self) -> dict[str, object]:
        return {
            "candidate_id": self.candidate_id,
            "operation": self.operation,
            "command": list(self.command),
            "rollback_command": list(self.rollback_command) if self.rollback_command else None,
            "checks": [check.to_dict() for check in self.checks],
            "ready_for_apply": self.ready_for_apply,
        }

