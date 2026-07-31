"""Safe, inspectable APT transaction planning.

This module never changes a system. It builds an argv-only dry-run plan which
the narrow privileged helper can revalidate later against a packaged catalog.
"""

from __future__ import annotations

from .catalog import SAFE_PACKAGE_NAME
from .models import (
    CheckStatus,
    DriverCandidate,
    PreflightCheck,
    SecureBootState,
    SystemReadiness,
    TransactionPlan,
)


class PlanError(ValueError):
    """Raised for a plan that is unsafe or insufficiently specified."""


class AptCommandBuilder:
    """Build a fixed APT argv list from catalog-owned Debian package names."""

    @staticmethod
    def build(
        operation: str,
        packages: tuple[str, ...],
        *,
        simulate: bool,
    ) -> tuple[str, ...]:
        if operation not in {"install", "remove"}:
            raise PlanError("Desteklenmeyen paket işlemi")
        if not packages:
            raise PlanError("Paket içermeyen bir işlem planlanamaz")
        if any(not SAFE_PACKAGE_NAME.fullmatch(package) for package in packages):
            raise PlanError("Geçersiz paket adı güvenlik nedeniyle reddedildi")
        command: list[str] = ["apt-get"]
        if simulate:
            command.append("--simulate")
        command.extend(("--assume-yes", "--no-install-recommends", operation, "--"))
        command.extend(packages)
        return tuple(command)


def _check(
    identifier: str,
    label: str,
    status: CheckStatus,
    detail: str,
) -> PreflightCheck:
    return PreflightCheck(identifier=identifier, label=label, status=status, detail=detail)


def build_plan(
    candidate: DriverCandidate,
    readiness: SystemReadiness,
    operation: str = "install",
) -> TransactionPlan:
    """Make a non-destructive plan for a catalog option.

    A warning, including a Secure Boot enrolment prerequisite, prevents `apply`.
    This avoids treating a planned action as a promise that the kernel module will
    load after reboot.
    """

    if operation not in {"install", "remove"}:
        raise PlanError("İşlem install veya remove olmalıdır")
    if not candidate.packages:
        raise PlanError("Bu seçenek bir Debian paketi tanımlamıyor")

    checks: list[PreflightCheck] = []
    if candidate.installable:
        checks.append(
            _check(
                "catalog-approval",
                "Katalog onayı",
                CheckStatus.PASS,
                "Bu donanım/paket eşlemesi dağıtım kataloğunda uygulanabilir olarak işaretlendi.",
            )
        )
    else:
        checks.append(
            _check(
                "catalog-approval",
                "Katalog onayı",
                CheckStatus.BLOCKED,
                "PoC aday kaydı, bakımcı tarafından uygulanabilir olarak onaylanmadı.",
            )
        )

    if readiness.apt_available is True:
        checks.append(
            _check("apt", "APT kullanılabilirliği", CheckStatus.PASS, "apt-get bulundu.")
        )
    elif readiness.apt_available is False:
        checks.append(
            _check("apt", "APT kullanılabilirliği", CheckStatus.BLOCKED, "apt-get bulunamadı.")
        )
    else:
        checks.append(
            _check("apt", "APT kullanılabilirliği", CheckStatus.WARNING, "apt-get doğrulanamadı.")
        )

    if candidate.requires_headers:
        if readiness.headers_available is True:
            checks.append(
                _check(
                    "kernel-headers",
                    "Çekirdek başlıkları",
                    CheckStatus.PASS,
                    f"{readiness.kernel_release} için build dizini bulundu.",
                )
            )
        elif readiness.headers_available is False:
            checks.append(
                _check(
                    "kernel-headers",
                    "Çekirdek başlıkları",
                    CheckStatus.BLOCKED,
                    f"{readiness.kernel_release} için build dizini bulunamadı.",
                )
            )
        else:
            checks.append(
                _check(
                    "kernel-headers",
                    "Çekirdek başlıkları",
                    CheckStatus.WARNING,
                    "Çekirdek başlığı durumu doğrulanamadı.",
                )
            )

        if readiness.dkms_available is True:
            checks.append(_check("dkms", "DKMS", CheckStatus.PASS, "DKMS komutu bulundu."))
        elif readiness.dkms_available is False:
            checks.append(_check("dkms", "DKMS", CheckStatus.BLOCKED, "DKMS komutu bulunamadı."))
        else:
            checks.append(_check("dkms", "DKMS", CheckStatus.WARNING, "DKMS durumu doğrulanamadı."))

    if candidate.secure_boot_impact == "signed-or-mok":
        if readiness.secure_boot is SecureBootState.DISABLED:
            checks.append(
                _check(
                    "secure-boot",
                    "Secure Boot",
                    CheckStatus.PASS,
                    "Secure Boot kapalı; MOK kaydı gerekmez.",
                )
            )
        elif readiness.secure_boot is SecureBootState.ENABLED:
            checks.append(
                _check(
                    "secure-boot",
                    "Secure Boot",
                    CheckStatus.WARNING,
                    "MOK kaydı gerekiyorsa kullanıcı yeniden başlatma sırasında MokManager ile fiziksel onay vermelidir.",
                )
            )
        else:
            checks.append(
                _check(
                    "secure-boot",
                    "Secure Boot",
                    CheckStatus.WARNING,
                    "Secure Boot durumu doğrulanamadı.",
                )
            )

    if operation == "install":
        command = AptCommandBuilder.build("install", candidate.packages, simulate=True)
        rollback_command = AptCommandBuilder.build("remove", candidate.packages, simulate=True)
    else:
        command = AptCommandBuilder.build("remove", candidate.packages, simulate=True)
        rollback_command = None

    ready_for_apply = all(check.status is CheckStatus.PASS for check in checks)
    return TransactionPlan(
        candidate_id=candidate.identifier,
        operation=operation,
        command=command,
        rollback_command=rollback_command,
        checks=tuple(checks),
        ready_for_apply=ready_for_apply,
    )

