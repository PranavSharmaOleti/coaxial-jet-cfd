#!/usr/bin/env python3
"""Build the SMC017 supersonic-jet technical report as a formatted PDF.

Usage:
    python3 build_report.py
    python3 build_report.py --input research_package/reports/main_report.md \
                            --output research_package/reports/SMC017_supersonic_jet_technical_report.pdf

Dependencies: markdown, weasyprint
"""

from __future__ import annotations

import argparse
import html
import re
from pathlib import Path

try:
    import markdown
    from weasyprint import HTML
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "Missing dependency. Install with: pip install markdown weasyprint\n"
        f"Import error: {exc}"
    )

ROOT = Path(__file__).resolve().parent
DEFAULT_INPUT = ROOT / "research_package/reports/main_report.md"
DEFAULT_OUTPUT = ROOT / "research_package/reports/SMC017_supersonic_jet_technical_report.pdf"

CSS = r"""
@page {
  size: A4;
  margin: 18mm 16mm 20mm 16mm;
  @top-right {
    content: "SMC017 Supersonic Jet — Technical Report";
    font-family: "Noto Sans", "DejaVu Sans", sans-serif;
    font-size: 8pt;
    color: #666;
  }
  @bottom-center {
    content: counter(page);
    font-family: "Noto Sans", "DejaVu Sans", sans-serif;
    font-size: 9pt;
    color: #555;
  }
}

@page cover {
  margin: 0;
  @top-right { content: none; }
  @bottom-center { content: none; }
}

html {
  font-family: "Noto Sans", "DejaVu Sans", Arial, sans-serif;
  font-size: 10pt;
  color: #1a1a1a;
  line-height: 1.42;
}

body { margin: 0; }

.cover {
  page: cover;
  box-sizing: border-box;
  height: 297mm;
  padding: 34mm 22mm 24mm 22mm;
  border-top: 14mm solid #1f4e79;
  page-break-after: always;
}

.cover-kicker {
  color: #1f4e79;
  font-size: 11pt;
  font-weight: 700;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  margin-bottom: 16mm;
}

.cover-title {
  font-size: 27pt;
  line-height: 1.14;
  font-weight: 700;
  color: #122f4d;
  margin-bottom: 10mm;
}

.cover-subtitle {
  font-size: 13pt;
  color: #3f5367;
  margin-bottom: 18mm;
}

.cover-rule {
  width: 42mm;
  height: 1.4mm;
  background: #1f4e79;
  margin: 8mm 0 12mm 0;
}

.cover-meta {
  width: 100%;
  border-collapse: collapse;
  margin-top: 8mm;
  font-size: 10.5pt;
}

.cover-meta td {
  border-bottom: 0.3mm solid #d9e1e8;
  padding: 2.4mm 1mm;
}

.cover-meta td:first-child {
  width: 42mm;
  font-weight: 700;
  color: #345;
}

.cover-note {
  margin-top: 22mm;
  padding: 5mm 6mm;
  border-left: 1.5mm solid #1f4e79;
  background: #f3f7fb;
  font-size: 10.5pt;
}

.abstract {
  margin-top: 6mm;
  padding: 6mm 7mm;
  background: #f7f9fb;
  border: 0.3mm solid #d9e1e8;
  border-radius: 1.5mm;
}

.abstract h2 {
  margin-top: 0;
  font-size: 13pt;
  color: #1f4e79;
}

.keywords {
  margin-top: 3mm;
  font-size: 9.5pt;
  color: #444;
}

.conventions {
  margin: 4mm 0 7mm 0;
  padding: 5mm 6mm;
  background: #f7f9fb;
  border-left: 1.5mm solid #1f4e79;
}

.conventions ol { margin: 2mm 0 0 0; padding-left: 6mm; }

.table-index {
  font-size: 9pt;
  columns: 2;
  column-gap: 10mm;
}

.table-index li { break-inside: avoid; margin-bottom: 1.5mm; }

.nomenclature {
  width: 100%;
  border-collapse: collapse;
  margin: 4mm 0 8mm 0;
  font-size: 9pt;
}

.nomenclature th, .nomenclature td {
  border: 0.25mm solid #ccd6e0;
  padding: 1.6mm 2mm;
  text-align: left;
}

.nomenclature th {
  background: #edf3f8;
  color: #1f4e79;
}

.contents, .list-of-figures {
  page-break-after: always;
}

.contents h2, .list-of-figures h2 {
  color: #1f4e79;
  font-size: 16pt;
  border-bottom: 0.5mm solid #1f4e79;
  padding-bottom: 2mm;
}

#toc ul {
  list-style: none;
  padding-left: 4mm;
}

#toc > ul {
  padding-left: 0;
}

#toc a {
  color: #222;
  text-decoration: none;
}

#toc a::after {
  content: leader(".") target-counter(attr(href), page);
  color: #888;
}

h1, h2, h3, h4 {
  color: #122f4d;
  page-break-after: avoid;
}

h1 {
  font-size: 19pt;
  margin-top: 12mm;
  margin-bottom: 6mm;
  border-bottom: 0.7mm solid #1f4e79;
  padding-bottom: 2mm;
}

h2 {
  font-size: 14pt;
  margin-top: 9mm;
  margin-bottom: 4mm;
  border-left: 1.5mm solid #1f4e79;
  padding-left: 3mm;
}

h3 {
  font-size: 11.5pt;
  margin-top: 6mm;
  margin-bottom: 2.5mm;
}

p { margin: 0 0 3mm 0; text-align: justify; }

strong { color: #122f4d; }

table {
  width: 100%;
  border-collapse: collapse;
  margin: 3mm 0 6mm 0;
  font-size: 8.4pt;
  page-break-inside: auto;
}

thead { display: table-header-group; }

tr { page-break-inside: avoid; }

th, td {
  border: 0.25mm solid #c9d3dd;
  padding: 1.5mm 1.8mm;
  vertical-align: top;
  text-align: left;
}

th {
  background: #edf3f8;
  color: #1f4e79;
  font-weight: 700;
}

code, pre {
  font-family: "DejaVu Sans Mono", monospace;
  font-size: 8pt;
}

pre {
  background: #f4f6f8;
  border: 0.25mm solid #d9e1e8;
  border-radius: 1mm;
  padding: 3mm;
  white-space: pre-wrap;
  page-break-inside: avoid;
}

blockquote {
  margin: 4mm 0;
  padding: 3mm 5mm;
  border-left: 1.5mm solid #1f4e79;
  background: #f3f7fb;
  color: #244;
}

.report-figure {
  margin: 5mm 0 7mm 0;
  padding: 3mm;
  border: 0.25mm solid #d9e1e8;
  border-radius: 1mm;
  text-align: center;
  page-break-inside: avoid;
}

.report-figure img {
  width: 100%;
  max-height: 135mm;
  object-fit: contain;
}

.report-figure figcaption {
  margin-top: 2mm;
  font-size: 8.5pt;
  color: #444;
  text-align: center;
}

.figure-index {
  font-size: 9pt;
  columns: 2;
  column-gap: 10mm;
}

.figure-index li {
  break-inside: avoid;
  margin-bottom: 1.5mm;
}

hr {
  border: none;
  border-top: 0.3mm solid #d9e1e8;
  margin: 6mm 0;
}

a { color: #1f4e79; }
"""

ABSTRACT = """
This report presents a reproducible numerical verification of an idealised exit-plane supersonic jet and a comparative study of two derived underexpanded configurations.
The investigation uses OpenFOAM Foundation v13 with the density-based shockFluid solver, SST k-omega turbulence closure, and localEuler local time stepping.
The pressure-based steady formulation was investigated first but was rejected following repeated limiter saturation and pressure-correction failure.
Three configurations were executed on an identical mesh and numerical framework with exactly eight MPI ranks and 100000 LTS iterations: the supplied ideally expanded SMC017-derived baseline and two underexpanded sensitivity cases at exit static pressures of 150 kPa and 200 kPa.
The methodology separates solver output, derived quantities, and interpretation. Jet mass flow, centreline Mach number, shock-cell locations, supersonic core length, field ranges, and mass-balance behaviour are compared using documented post-processing procedures.
Both underexpanded cases reproduce the expected expansion fan, Mach overshoot, compression train, and extended supersonic core. The strongest case also has the lowest final mass imbalance.
The study is verified numerically and is explicitly not a physical validation or a claim of full convergence under the strict sustained mass-balance gate.
"""

NOMENCLATURE = [
    ("Mj", "jet exit Mach number"),
    ("NPR", "nozzle pressure ratio, p0 / p∞"),
    ("p0", "total pressure"),
    ("pe", "jet exit static pressure"),
    ("p∞", "ambient static pressure"),
    ("T0", "total temperature"),
    ("Te", "jet exit static temperature"),
    ("k", "turbulent kinetic energy"),
    ("omega", "specific turbulence dissipation rate"),
    ("nut", "turbulent kinematic viscosity"),
    ("LTS", "local time stepping"),
    ("RANS", "Reynolds-averaged Navier–Stokes"),
]


def build_cover() -> str:
    rows = "".join(
        f"<tr><td>{html.escape(k)}</td><td>{html.escape(v)}</td></tr>"
        for k, v in [
            ("Document", "Technical research report"),
            ("Project", "SMC017-derived supersonic exit-plane jet"),
            ("Solver", "OpenFOAM Foundation v13 — shockFluid"),
            ("Turbulence", "SST k-omega RANS"),
            ("Configurations", "BASE_IDEAL, UND_150, UND_200"),
            ("Execution", "8 MPI ranks for all final runs"),
            ("Status", "Verified numerically, not validated physically"),
        ]
    )
    return f"""
    <section class="cover">
      <div class="cover-kicker">CFD verification and configuration study</div>
      <div class="cover-title">Numerical Verification and Underexpansion Comparison of an Exit-Plane Supersonic Jet</div>
      <div class="cover-subtitle">Formal technical report with post-processing methodology</div>
      <div class="cover-rule"></div>
      <table class="cover-meta">{rows}</table>
      <div class="cover-note">
        <strong>Scope statement.</strong>
        This document reports numerical verification of a supersonic jet model and a comparison of derived underexpanded configurations.
        It does not claim physical validation, code-to-code validation against ANSYS field data, or full convergence under the strict mass-balance gate.
      </div>
    </section>
    """


def build_front_matter(toc: str, image_alts: list[str], table_captions: list[tuple[str, str]]) -> str:
    keywords = "supersonic jet, underexpanded jet, OpenFOAM, shockFluid, SST k-omega, shock cells, numerical verification"
    nom_rows = "".join(
        f"<tr><td>{html.escape(sym)}</td><td>{html.escape(desc)}</td></tr>"
        for sym, desc in NOMENCLATURE
    )
    fig_items = "".join(
        f"<li>Figure {i}. {html.escape(alt)}</li>"
        for i, alt in enumerate(image_alts, start=1)
    )
    table_items = "".join(
        f"<li>Table {num}. {html.escape(caption)}</li>"
        for num, caption in table_captions
    )
    return f"""
    <section class="abstract">
      <h2>Abstract</h2>
      <p>{ABSTRACT.strip()}</p>
      <p class="keywords"><strong>Keywords:</strong> {keywords}</p>
    </section>

    <section class="conventions">
      <h2>Documentation conventions</h2>
      <p>
        This report follows a formal technical-documentation convention with numbered evidence classes, explicit method description, tabulated results, and Oxford-style numbered references.
        Claims are separated into verified solver evidence, derived post-processing quantities, and interpretation.
      </p>
      <ol>
        <li>Source-verified inputs and official tutorial provenance are cited in the text by numbered references.</li>
        <li>Solver evidence consists of field files, function-object histories, and mesh/solver logs.</li>
        <li>Derived quantities are computed only by the documented post-processing scripts.</li>
        <li>Interpretation is confined to the discussion section and is bounded by the limitations section.</li>
      </ol>
    </section>

    <h2>Nomenclature</h2>
    <table class="nomenclature">
      <thead><tr><th>Symbol</th><th>Meaning</th></tr></thead>
      <tbody>{nom_rows}</tbody>
    </table>

    <section class="contents">
      <h2>Contents</h2>
      <nav id="toc">{toc}</nav>
    </section>

    <section class="list-of-figures">
      <h2>List of figures</h2>
      <ol class="figure-index">{fig_items}</ol>
    </section>

    <section class="list-of-figures">
      <h2>List of tables</h2>
      <ol class="table-index">{table_items}</ol>
    </section>
    """


def convert_markdown(md_text: str) -> tuple[str, str, list[str]]:
    md = markdown.Markdown(
        extensions=["tables", "fenced_code", "sane_lists", "toc"],
        extension_configs={"toc": {"toc_depth": "2-3"}},
    )
    body = md.convert(md_text)
    toc = md.toc

    alts = [m.group(1) for m in re.finditer(r"!\[([^\]]*)\]\([^)]+\)", md_text)]

    counter = {"n": 0}
    img_re = re.compile(r'<p>\s*<img\s+alt="([^"]*)"\s+src="([^"]+)"\s*/>\s*</p>')

    def figureize(match: re.Match[str]) -> str:
        counter["n"] += 1
        alt = html.unescape(match.group(1))
        src = html.unescape(match.group(2))
        caption = html.escape(alt)
        return (
            '<figure class="report-figure">'
            f'<img src="{html.escape(src, quote=True)}" alt="{caption}"/>'
            f'<figcaption><strong>Figure {counter["n"]}.</strong> {caption}</figcaption>'
            "</figure>"
        )

    body = img_re.sub(figureize, body)
    return body, toc, alts


def build_html(md_text: str) -> str:
    body, toc, alts = convert_markdown(md_text)
    table_captions = re.findall(r"^Table\s+(\d+)\.\s+(.+)$", md_text, flags=re.M)
    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>SMC017 Supersonic Jet — Technical Report</title>
<style>{CSS}</style>
</head>
<body>
{build_cover()}
{build_front_matter(toc, alts, table_captions)}
<main>
{body}
</main>
</body>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the technical PDF report.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    md_path = args.input.resolve()
    out_path = args.output.resolve()
    if not md_path.is_file():
        raise SystemExit(f"Input Markdown not found: {md_path}")

    md_text = md_path.read_text(encoding="utf-8")
    html_text = build_html(md_text)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    HTML(string=html_text, base_url=str(md_path.parent)).write_pdf(str(out_path))

    print(f"PDF_OK {out_path}")
    print(f"SIZE_BYTES {out_path.stat().st_size}")


if __name__ == "__main__":
    main()
