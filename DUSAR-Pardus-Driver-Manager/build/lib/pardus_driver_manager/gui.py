"""Optional GTK3 interface for the read-only and dry-run PoC workflow."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from .recommendations import RecommendationEngine
from .transactions import PlanError, build_plan

if TYPE_CHECKING:
    from .catalog import DriverCatalog
    from .hardware import DemoSystemProbe, LiveSystemProbe
    from .models import Assessment, Recommendation


class GuiUnavailable(RuntimeError):
    """Raised when PyGObject/GTK3 cannot be loaded."""


def run_gui(probe: "LiveSystemProbe | DemoSystemProbe", catalog: "DriverCatalog") -> None:
    """Start the optional GTK3 shell without importing GTK during unit tests."""

    try:
        import gi

        gi.require_version("Gtk", "3.0")
        from gi.repository import Gtk
    except (ImportError, ValueError) as exc:  # pragma: no cover - system dependency
        raise GuiUnavailable("GTK3/PyGObject bulunamadı") from exc

    class DriverManagerWindow(Gtk.Window):  # type: ignore[misc]
        def __init__(self) -> None:
            super().__init__(title="Pardus Sürücü Yöneticisi — PoC")
            self.set_default_size(960, 700)
            self.set_border_width(14)
            self._probe = probe
            self._catalog = catalog
            self._content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
            self.add(self._content)
            self.connect("destroy", Gtk.main_quit)
            self.refresh()

        def refresh(self) -> None:
            for child in self._content.get_children():
                self._content.remove(child)
            devices, readiness, warnings = self._probe.inspect()
            assessment = RecommendationEngine().evaluate(devices, readiness, self._catalog, warnings)
            self._render_header(assessment)
            self._render_readiness(assessment)
            self._render_recommendations(assessment)
            self.show_all()

        def _render_header(self, assessment: "Assessment") -> None:
            header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            title = Gtk.Label()
            title.set_markup("<b><big>Pardus Sürücü Yöneticisi — PoC</big></b>")
            title.set_xalign(0)
            header.pack_start(title, True, True, 0)
            scan = Gtk.Button.new_with_label("Yeniden Tara")
            scan.connect("clicked", lambda _button: self.refresh())
            header.pack_end(scan, False, False, 0)
            self._content.pack_start(header, False, False, 0)

            info = Gtk.InfoBar()
            info.set_message_type(Gtk.MessageType.INFO)
            info.get_content_area().add(
                Gtk.Label(
                    label=(
                        "Bu kavram kanıtı gerçek kurulum başlatmaz. Yalnız doğrulanmış katalog girdileri "
                        "gelecek sürümde pkexec yardımcısı ile uygulanabilir olacaktır."
                    ),
                    xalign=0,
                    wrap=True,
                )
            )
            self._content.pack_start(info, False, False, 0)

            for warning in assessment.warnings:
                warning_label = Gtk.Label(label=f"ℹ {warning}", xalign=0, wrap=True)
                self._content.pack_start(warning_label, False, False, 0)

        def _render_readiness(self, assessment: "Assessment") -> None:
            readiness = assessment.readiness
            detail = (
                f"Çekirdek: {readiness.kernel_release}    |    "
                f"Secure Boot: {readiness.secure_boot.value}    |    "
                f"Başlıklar: {self._human_bool(readiness.headers_available)}    |    "
                f"DKMS: {self._human_bool(readiness.dkms_available)}"
            )
            frame = Gtk.Frame(label="Ön denetim")
            frame.add(Gtk.Label(label=detail, xalign=0, margin=10, wrap=True))
            self._content.pack_start(frame, False, False, 0)

        @staticmethod
        def _human_bool(value: bool | None) -> str:
            return "hazır" if value is True else "bulunamadı" if value is False else "bilinmiyor"

        def _render_recommendations(self, assessment: "Assessment") -> None:
            scroll = Gtk.ScrolledWindow()
            scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
            box.set_margin_top(4)
            if not assessment.recommendations:
                box.pack_start(
                    Gtk.Label(
                        label="Katalogla eşleşen desteklenen aygıt bulunamadı.", xalign=0, margin=10
                    ),
                    False,
                    False,
                    0,
                )
            for item in assessment.recommendations:
                box.pack_start(self._recommendation_card(item), False, False, 0)
            scroll.add(box)
            self._content.pack_start(scroll, True, True, 0)

        def _recommendation_card(self, item: "Recommendation") -> object:
            frame = Gtk.Frame(label=f"{item.device.description} — {item.candidate.label}")
            outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5, margin=10)
            outer.pack_start(
                Gtk.Label(
                    label=(
                        f"PCI: {item.device.pci_id} | Etkin sürücü: "
                        f"{item.device.kernel_driver or 'bilinmiyor'} | Durum: {item.status.value}"
                    ),
                    xalign=0,
                    wrap=True,
                ),
                False,
                False,
                0,
            )
            for reason in item.reasons:
                outer.pack_start(Gtk.Label(label=f"• {reason}", xalign=0, wrap=True), False, False, 0)
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            plan_button = Gtk.Button.new_with_label("APT dry-run planını göster")
            plan_button.connect("clicked", self._show_plan, item)
            row.pack_end(plan_button, False, False, 0)
            outer.pack_start(row, False, False, 0)
            frame.add(outer)
            return frame

        def _show_plan(self, _button: object, item: "Recommendation") -> None:
            try:
                plan = build_plan(item.candidate, self._last_readiness())
                text = json.dumps(plan.to_dict(), ensure_ascii=False, indent=2)
            except PlanError as exc:
                text = f"Plan oluşturulamadı: {exc}"
            dialog = Gtk.MessageDialog(
                transient_for=self,
                flags=0,
                message_type=Gtk.MessageType.INFO,
                buttons=Gtk.ButtonsType.CLOSE,
                text="İşlem planı (yalnız simülasyon)",
            )
            dialog.format_secondary_text(text)
            dialog.run()
            dialog.destroy()

        def _last_readiness(self):
            _devices, readiness, _warnings = self._probe.inspect()
            return readiness

    window = DriverManagerWindow()
    window.show_all()
    Gtk.main()

