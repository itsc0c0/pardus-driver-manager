"""Turn catalog matches and pre-flight state into explainable recommendations."""

from __future__ import annotations

from .catalog import DriverCatalog
from .models import (
    Assessment,
    DriverCandidate,
    HardwareDevice,
    Recommendation,
    RecommendationStatus,
    SecureBootState,
    SystemReadiness,
)


class RecommendationEngine:
    """A deliberately conservative recommendation policy."""

    def evaluate(
        self,
        devices: tuple[HardwareDevice, ...],
        readiness: SystemReadiness,
        catalog: DriverCatalog,
        warnings: tuple[str, ...] = (),
    ) -> Assessment:
        recommendations: list[Recommendation] = []
        extra_warnings = list(warnings)
        for device in devices:
            matches = catalog.match(device)
            if not matches and device.vendor_id in {"10de", "14e4", "10ec"}:
                extra_warnings.append(
                    f"{device.pci_id} için katalogda sürüme özel bir eşleşme bulunamadı."
                )
            for candidate in matches:
                recommendations.append(self._evaluate_candidate(device, candidate, readiness))
        return Assessment(
            devices=devices,
            readiness=readiness,
            recommendations=tuple(recommendations),
            warnings=tuple(extra_warnings),
        )

    @staticmethod
    def _evaluate_candidate(
        device: HardwareDevice,
        candidate: DriverCandidate,
        readiness: SystemReadiness,
    ) -> Recommendation:
        reasons: list[str] = [
            f"PCI kimliği {device.pci_id}, katalog girdisi {candidate.identifier} ile eşleşti."
        ]
        blocked = False
        attention = False

        if candidate.is_active_for(device):
            reasons.append(
                f"Etkin çekirdek sürücüsü {device.kernel_driver}; bu seçenek zaten kullanımda görünüyor."
            )
            return Recommendation(
                device=device,
                candidate=candidate,
                status=RecommendationStatus.INSTALLED,
                reasons=tuple(reasons),
                action_allowed=False,
            )

        if candidate.requires_headers:
            if readiness.headers_available is False:
                blocked = True
                reasons.append(
                    "Çalışan çekirdeğin başlıkları bulunamadı; DKMS tabanlı işlem güvenle planlanamaz."
                )
            elif readiness.headers_available is None:
                attention = True
                reasons.append("Çekirdek başlığı durumu doğrulanamadı.")
            else:
                reasons.append("Çekirdek başlıkları bulundu.")

            if readiness.dkms_available is False:
                blocked = True
                reasons.append("DKMS komutu bulunamadı.")
            elif readiness.dkms_available is None:
                attention = True
                reasons.append("DKMS durumu doğrulanamadı.")

        if candidate.packages:
            if readiness.apt_available is False:
                blocked = True
                reasons.append("apt-get bulunamadı; güvenli paket planı oluşturulamaz.")
            elif readiness.apt_available is None:
                attention = True
                reasons.append("apt-get durumu doğrulanamadı.")

        if candidate.secure_boot_impact == "signed-or-mok":
            if readiness.secure_boot is SecureBootState.ENABLED:
                attention = True
                reasons.append(
                    "Secure Boot açık: imzalı paket veya MOK kaydı ve yeniden başlatma ile kullanıcı onayı gerekir."
                )
            elif readiness.secure_boot is SecureBootState.UNKNOWN:
                attention = True
                reasons.append("Secure Boot durumu doğrulanamadı.")

        if blocked:
            status = RecommendationStatus.BLOCKED
        elif attention:
            status = RecommendationStatus.ATTENTION
        elif not candidate.installable:
            status = RecommendationStatus.INFORMATION
            reasons.append(
                "Bu PoC katalog girdisi henüz dağıtım bakımcısı tarafından kurulum için onaylanmadı; yalnızca plan gösterilir."
            )
        else:
            status = RecommendationStatus.READY

        return Recommendation(
            device=device,
            candidate=candidate,
            status=status,
            reasons=tuple(reasons + list(candidate.notes)),
            action_allowed=candidate.installable and status is RecommendationStatus.READY,
        )

