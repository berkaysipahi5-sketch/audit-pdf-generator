from __future__ import annotations

import argparse
import json
import os
import sys
import unicodedata
from pathlib import Path
from typing import Any, Sequence

MPL_CACHE_DIR = Path(os.environ.get("TMP", str(Path.cwd()))) / "matplotlib-cache"
MPL_CACHE_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(MPL_CACHE_DIR))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle


MM_TO_PT = 72 / 25.4
PAGE_W_MM = 210
PAGE_H_MM = 297
MARGIN_MM = 20
TOTAL_PAGES = 8
DEFAULT_COLORS = {
    "primary": "#2563EB",
    "dark": "#0D1B2A",
    "muted": "#64748B",
    "light": "#F1F5F9",
    "light_alt": "#F8FAFC",
    "border": "#CBD5E1",
    "red": "#DC2626",
    "green": "#16A34A",
    "amber": "#D97706",
}


def mm(value: float) -> float:
    return value * MM_TO_PT


def normalize_text(value: str) -> str:
    markers = ("Ã", "Å", "Ä", "â")
    if any(marker in value for marker in markers):
        try:
            return value.encode("latin1").decode("utf-8")
        except UnicodeError:
            return value
    return value


def transliterate(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", normalize_text(text))
    return normalized.encode("ascii", "ignore").decode("ascii")


def read_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"Input JSON not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in {path}: {exc.msg} (line {exc.lineno}, column {exc.colno})") from exc


def require_type(value: Any, expected: type | tuple[type, ...], path: str) -> None:
    if not isinstance(value, expected):
        names = ", ".join(t.__name__ for t in (expected if isinstance(expected, tuple) else (expected,)))
        raise ValueError(f"Expected {path} to be {names}, got {type(value).__name__}")


def require_keys(obj: dict[str, Any], path: str, keys: Sequence[str]) -> None:
    missing = [key for key in keys if key not in obj]
    if missing:
        raise ValueError(f"Missing required key(s) at {path}: {', '.join(missing)}")


def validate_color(value: str, path: str) -> None:
    require_type(value, str, path)
    if len(value) != 7 or not value.startswith("#"):
        raise ValueError(f"Expected {path} to be a hex color like #2563EB")
    try:
        int(value[1:], 16)
    except ValueError as exc:
        raise ValueError(f"Expected {path} to be a valid hex color, got {value}") from exc


def validate_input(data: dict[str, Any]) -> None:
    top_keys = [
        "customer",
        "findings",
        "site_analysis",
        "site_analysis_footer",
        "gbp",
        "competitors",
        "action_plan",
        "recommendation",
        "contact",
    ]
    require_keys(data, "root", top_keys)

    customer = data["customer"]
    require_type(customer, dict, "customer")
    require_keys(customer, "customer", ["slug", "legal_name", "sector", "domain", "report_date"])

    findings = data["findings"]
    require_type(findings, dict, "findings")
    require_keys(findings, "findings", ["critical", "opportunity"])
    require_type(findings["critical"], list, "findings.critical")
    if len(findings["critical"]) != 3:
        raise ValueError("findings.critical must contain exactly 3 items for the summary page")

    require_type(data["site_analysis"], list, "site_analysis")
    for index, row in enumerate(data["site_analysis"]):
        path = f"site_analysis[{index}]"
        require_type(row, dict, path)
        require_keys(row, path, ["standard", "current_status", "current_text"])

    gbp = data["gbp"]
    require_type(gbp, dict, "gbp")
    require_keys(gbp, "gbp", ["summary", "actions"])
    require_type(gbp["actions"], list, "gbp.actions")

    competitors = data["competitors"]
    require_type(competitors, dict, "competitors")
    require_keys(competitors, "competitors", ["headers", "rows", "critical_note"])
    require_type(competitors["headers"], list, "competitors.headers")
    if len(competitors["headers"]) != 4:
        raise ValueError("competitors.headers must contain exactly 4 values")
    require_type(competitors["rows"], list, "competitors.rows")
    for index, row in enumerate(competitors["rows"]):
        path = f"competitors.rows[{index}]"
        require_type(row, dict, path)
        require_keys(row, path, ["dimension", "values"])
        require_type(row["values"], list, f"{path}.values")
        if len(row["values"]) != 3:
            raise ValueError(f"{path}.values must contain exactly 3 entries")

    require_type(data["action_plan"], list, "action_plan")
    if len(data["action_plan"]) != 5:
        raise ValueError("action_plan must contain exactly 5 items")
    for index, item in enumerate(data["action_plan"]):
        path = f"action_plan[{index}]"
        require_type(item, dict, path)
        require_keys(item, path, ["number", "title", "duration", "details"])

    recommendation = data["recommendation"]
    require_type(recommendation, dict, "recommendation")
    require_keys(
        recommendation,
        "recommendation",
        ["headline", "pitch", "package_name", "package_items", "exchange_label", "exchange_text", "process"],
    )
    require_type(recommendation["package_items"], list, "recommendation.package_items")

    contact = data["contact"]
    require_type(contact, dict, "contact")
    require_keys(contact, "contact", ["heading", "intro", "name", "title", "whatsapp", "email", "web", "cta"])

    brand = data.get("brand", {})
    if brand:
        require_type(brand, dict, "brand")
        for key in ("primary", "dark"):
            if key in brand:
                validate_color(brand[key], f"brand.{key}")
        if "footer_text" in brand:
            require_type(brand["footer_text"], str, "brand.footer_text")


class FontConfig:
    def __init__(self, regular: FontProperties, bold: FontProperties, unicode_ready: bool) -> None:
        self.regular = regular
        self.bold = bold
        self.unicode_ready = unicode_ready

    def safe(self, text: str) -> str:
        text = normalize_text(text)
        return text if self.unicode_ready else transliterate(text)


def setup_fonts() -> FontConfig:
    candidates = [
        Path(r"C:\Windows\Fonts\DejaVuSans.ttf"),
        Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans.ttf",
    ]
    bold_candidates = [
        Path(r"C:\Windows\Fonts\DejaVuSans-Bold.ttf"),
        Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans-Bold.ttf",
    ]

    regular_path = next((path for path in candidates if path.exists()), None)
    bold_path = next((path for path in bold_candidates if path.exists()), regular_path)
    if regular_path and bold_path:
        return FontConfig(
            regular=FontProperties(fname=str(regular_path), size=11),
            bold=FontProperties(fname=str(bold_path), size=11),
            unicode_ready=True,
        )

    return FontConfig(
        regular=FontProperties(family="DejaVu Sans", size=11),
        bold=FontProperties(family="DejaVu Sans", weight="bold", size=11),
        unicode_ready=False,
    )


class AuditPDFBuilder:
    def __init__(self, output_path: Path, data: dict[str, Any], fonts: FontConfig) -> None:
        self.output_path = output_path
        self.data = data
        self.fonts = fonts
        self.colors = dict(DEFAULT_COLORS)
        self.colors.update(data.get("brand", {}))
        self.footer_text = data.get("brand", {}).get("footer_text", "helmlabs.com.tr · Sakarya · 2026")
        self.pdf = PdfPages(str(output_path))

    def close(self) -> None:
        self.pdf.close()

    def render(self) -> None:
        self.page_cover()
        self.page_summary()
        self.page_site_analysis()
        self.page_gbp()
        self.page_competitors()
        self.page_action_plan()
        self.page_offer()
        self.page_contact()

    def save_page(self, fig) -> None:
        self.pdf.savefig(fig)
        plt.close(fig)

    def new_page(self, page_number: int):
        fig = plt.figure(figsize=(8.27, 11.69))
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_xlim(0, mm(PAGE_W_MM))
        ax.set_ylim(0, mm(PAGE_H_MM))
        ax.axis("off")
        self.header(ax, page_number)
        self.footer(ax)
        return fig, ax

    def header(self, ax, page_number: int) -> None:
        if page_number > 1:
            ax.plot(
                [mm(MARGIN_MM), mm(150)],
                [mm(PAGE_H_MM - 18), mm(PAGE_H_MM - 18)],
                color=self.colors["primary"],
                lw=1.4,
            )
        self.text(
            ax,
            PAGE_W_MM - MARGIN_MM,
            PAGE_H_MM - 16,
            f"{page_number}/{TOTAL_PAGES}",
            size=9,
            color=self.colors["muted"],
            align="right",
        )

    def footer(self, ax) -> None:
        self.text(
            ax,
            PAGE_W_MM / 2,
            10,
            self.footer_text,
            size=9,
            color=self.colors["muted"],
            align="center",
        )

    def text(
        self,
        ax,
        x_mm: float,
        y_mm: float,
        text: str,
        *,
        size: int = 11,
        color: str | None = None,
        align: str = "left",
        bold: bool = False,
        valign: str = "top",
        linespacing: float = 1.3,
    ) -> None:
        font = self.fonts.bold if bold else self.fonts.regular
        font = font.copy()
        font.set_size(size)
        ax.text(
            mm(x_mm),
            mm(y_mm),
            self.fonts.safe(text),
            fontproperties=font,
            fontsize=size,
            color=color or self.colors["dark"],
            ha={"left": "left", "center": "center", "right": "right"}[align],
            va={"top": "top", "center": "center", "bottom": "bottom"}[valign],
            linespacing=linespacing,
        )

    def wrap(self, text: str, chars: int) -> str:
        words = self.fonts.safe(text).split()
        lines: list[str] = []
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if len(candidate) <= chars:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        return "\n".join(lines)

    def box(self, ax, x_mm: float, y_top_mm: float, w_mm: float, h_mm: float, fill: str, edge: str) -> None:
        ax.add_patch(
            Rectangle(
                (mm(x_mm), mm(y_top_mm - h_mm)),
                mm(w_mm),
                mm(h_mm),
                facecolor=fill,
                edgecolor=edge,
                linewidth=1,
            )
        )

    def section_title(self, ax, y_mm: float, title: str) -> float:
        self.text(ax, MARGIN_MM, y_mm, title, size=18, color=self.colors["primary"], bold=True)
        ax.plot([mm(MARGIN_MM), mm(95)], [mm(y_mm - 9), mm(y_mm - 9)], color=self.colors["primary"], lw=1.3)
        return y_mm - 16

    def info_box(self, ax, y_mm: float, title: str, body: str, fill: str, edge: str, title_color: str) -> float:
        height = 27
        self.box(ax, MARGIN_MM, y_mm, PAGE_W_MM - (2 * MARGIN_MM), height, fill, edge)
        self.text(ax, MARGIN_MM + 5, y_mm - 4, title, size=12, color=title_color, bold=True)
        self.text(ax, MARGIN_MM + 5, y_mm - 12, self.wrap(body, 88), size=11)
        return y_mm - height - 5

    def bullet(self, ax, y_mm: float, marker: str, text: str, marker_color: str, size: int = 11) -> float:
        wrapped = self.wrap(text, 88)
        self.text(ax, MARGIN_MM + 3, y_mm, marker, size=size + 1, color=marker_color, bold=True, align="center")
        self.text(ax, MARGIN_MM + 10, y_mm, wrapped, size=size)
        return y_mm - ((wrapped.count("\n") + 1) * 6.2) - 1

    def table(
        self,
        ax,
        y_top_mm: float,
        headers: Sequence[str],
        rows: Sequence[Sequence[str]],
        widths_mm: Sequence[float],
        char_limits: Sequence[int],
        alignments: Sequence[str] | None = None,
    ) -> float:
        alignments = alignments or ["left"] * len(headers)
        x_mm = MARGIN_MM
        header_h = 10
        for header, width in zip(headers, widths_mm):
            self.box(ax, x_mm, y_top_mm, width, header_h, self.colors["primary"], self.colors["primary"])
            self.text(ax, x_mm + width / 2, y_top_mm - 3.3, header, size=10, color="white", bold=True, align="center")
            x_mm += width

        y_cursor = y_top_mm - header_h
        for index, row in enumerate(rows):
            wrapped_values = [self.wrap(value, limit) for value, limit in zip(row, char_limits)]
            line_count = max(value.count("\n") + 1 for value in wrapped_values)
            row_height = max(9, 4.8 * line_count + 3)
            fill = self.colors["light"] if index % 2 == 0 else self.colors["light_alt"]
            x_mm = MARGIN_MM
            for value, width, alignment in zip(wrapped_values, widths_mm, alignments):
                self.box(ax, x_mm, y_cursor, width, row_height, fill, self.colors["border"])
                text_x = x_mm + 2 if alignment == "left" else x_mm + width / 2
                self.text(
                    ax,
                    text_x,
                    y_cursor - 2.8,
                    value,
                    size=10,
                    align="center" if alignment == "center" else "left",
                )
                x_mm += width
            y_cursor -= row_height
        return y_cursor - 5

    def status_text(self, row: dict[str, str]) -> str:
        icons = {"missing": "✗", "warning": "⚠", "ok": "✓"}
        label = normalize_text(row["current_text"])
        return f"{icons.get(row['current_status'], '•')} {label}"

    def page_cover(self) -> None:
        customer = self.data["customer"]
        fig, ax = self.new_page(1)
        self.text(ax, PAGE_W_MM / 2, 265, "HELM LABS", size=24, color=self.colors["primary"], bold=True, align="center")
        self.text(ax, PAGE_W_MM / 2, 205, "Dijital Sağlık Raporu", size=28, bold=True, align="center")
        self.text(
            ax,
            PAGE_W_MM / 2,
            185,
            f"{customer['legal_name']} için hazırlandı",
            size=14,
            color=self.colors["muted"],
            align="center",
        )
        self.text(ax, PAGE_W_MM / 2, 172, customer["report_date"], size=12, color=self.colors["primary"], bold=True, align="center")
        ax.plot([mm(55), mm(155)], [mm(122), mm(122)], color=self.colors["primary"], lw=2)
        self.text(ax, PAGE_W_MM / 2, 32, "helmlabs.com.tr · Sakarya", size=11, color=self.colors["muted"], align="center")
        self.save_page(fig)

    def page_summary(self) -> None:
        findings = self.data["findings"]
        fig, ax = self.new_page(2)
        y = self.section_title(ax, 270, "Yönetici Özeti")
        for item in findings["critical"]:
            y = self.bullet(ax, y, "✗", item, self.colors["red"])
        y -= 6
        self.info_box(
            ax,
            y,
            "Ana Fırsat",
            findings["opportunity"],
            "#F0FDF4",
            "#86EFAC",
            self.colors["green"],
        )
        self.save_page(fig)

    def page_site_analysis(self) -> None:
        customer = self.data["customer"]
        rows = [(item["standard"], self.status_text(item)) for item in self.data["site_analysis"]]
        fig, ax = self.new_page(3)
        y = self.section_title(ax, 270, f"Mevcut Web Site Analizi ({customer['domain']})")
        y = self.table(ax, y, ["Modern Standart", "Sizin Siteniz"], rows, [82, 88], [28, 32])
        self.text(ax, MARGIN_MM, y, self.data["site_analysis_footer"], size=11, color=self.colors["red"], bold=True)
        self.save_page(fig)

    def page_gbp(self) -> None:
        gbp = self.data["gbp"]
        fig, ax = self.new_page(4)
        y = self.section_title(ax, 270, "Google'da Görünürlüğünüz")
        self.text(ax, MARGIN_MM, y, self.wrap(gbp["summary"], 96), size=11)
        y -= 18
        self.text(ax, MARGIN_MM, y, "Önerilen aksiyonlar", size=12, bold=True)
        y -= 10
        for item in gbp["actions"]:
            y = self.bullet(ax, y, "☐", item, self.colors["primary"])
        self.save_page(fig)

    def page_competitors(self) -> None:
        competitors = self.data["competitors"]
        headers = [normalize_text(value) for value in competitors["headers"]]
        rows = [[row["dimension"], *row["values"]] for row in competitors["rows"]]
        fig, ax = self.new_page(5)
        y = self.section_title(ax, 270, "3 Yerel Rakip ile Karşılaştırma")
        y = self.table(
            ax,
            y,
            headers,
            rows,
            [45, 42, 42, 41],
            [20, 16, 16, 16],
            ["left", "center", "center", "center"],
        )
        self.info_box(ax, y, "Kritik Not", competitors["critical_note"], "#FFF7ED", "#FDBA74", self.colors["amber"])
        self.save_page(fig)

    def page_action_plan(self) -> None:
        fig, ax = self.new_page(6)
        y = self.section_title(ax, 270, "30 Gün İçinde Yapılacaklar")
        for item in self.data["action_plan"]:
            duration = f"({item['duration']})" if item["duration"] else ""
            detail_line = " — ".join(part for part in [duration, item["details"]] if part).strip()
            self.text(ax, MARGIN_MM, y, f"{item['number']}.", size=14, color=self.colors["primary"], bold=True)
            self.text(ax, MARGIN_MM + 12, y, item["title"], size=12, bold=True)
            self.text(ax, MARGIN_MM + 12, y - 8, self.wrap(detail_line, 82), size=11, color=self.colors["muted"])
            y -= 28
        self.save_page(fig)

    def page_offer(self) -> None:
        recommendation = self.data["recommendation"]
        fig, ax = self.new_page(7)
        y = self.section_title(ax, 270, recommendation["headline"])
        y = self.info_box(ax, y, "Pilot Teklif", recommendation["pitch"], "#EFF6FF", "#93C5FD", self.colors["primary"])
        self.text(ax, MARGIN_MM, y, recommendation["package_name"], size=12, bold=True)
        y -= 10
        for item in recommendation["package_items"]:
            y = self.bullet(ax, y, "•", item, self.colors["primary"])
        y -= 4
        y = self.info_box(
            ax,
            y,
            recommendation["exchange_label"],
            recommendation["exchange_text"],
            self.colors["light_alt"],
            self.colors["border"],
            self.colors["dark"],
        )
        self.text(ax, MARGIN_MM, y, recommendation["process"], size=11, color=self.colors["primary"], bold=True)
        self.save_page(fig)

    def page_contact(self) -> None:
        contact = self.data["contact"]
        fig, ax = self.new_page(8)
        y = self.section_title(ax, 270, contact["heading"])
        self.text(ax, MARGIN_MM, y, self.wrap(contact["intro"], 96), size=11)
        y -= 16
        self.box(ax, MARGIN_MM, y, PAGE_W_MM - (2 * MARGIN_MM), 52, self.colors["light"], self.colors["border"])
        self.text(ax, MARGIN_MM + 6, y - 6, f"{contact['name']} · {contact['title']}", size=13, bold=True)
        self.text(ax, MARGIN_MM + 6, y - 18, f"WhatsApp: {contact['whatsapp']}", size=11)
        self.text(ax, MARGIN_MM + 6, y - 27, f"E-mail: {contact['email']}", size=11)
        self.text(ax, MARGIN_MM + 6, y - 36, f"Web: {contact['web']}", size=11)
        y -= 64
        self.box(ax, MARGIN_MM, y, PAGE_W_MM - (2 * MARGIN_MM), 24, self.colors["primary"], self.colors["primary"])
        self.text(ax, PAGE_W_MM / 2, y - 8, contact["cta"], size=12, color="white", bold=True, align="center")
        self.save_page(fig)


def build_pdf(input_path: Path, output_path: Path) -> None:
    data = read_json(input_path)
    validate_input(data)
    fonts = setup_fonts()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    builder = AuditPDFBuilder(output_path, data, fonts)
    try:
        builder.render()
    finally:
        builder.close()


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a reusable Helm Labs audit PDF from JSON input.")
    parser.add_argument("--input", required=True, type=Path, help="Path to the audit input JSON file")
    parser.add_argument("--output", required=True, type=Path, help="Path to the output PDF file")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    try:
        build_pdf(args.input, args.output)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"PDF generated: {args.output}")
    print(f"Input: {args.input}")
    print(f"Page count: {TOTAL_PAGES}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
