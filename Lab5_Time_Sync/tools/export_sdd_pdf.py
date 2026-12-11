"""Export Doc/lab5/System_Design_Document.md to PDF.

    python Lab5_Time_Sync/tools/sdd_figures.py      # regenerate the SVG figures
    python Lab5_Time_Sync/tools/export_sdd_pdf.py

Reuses export_report_pdf.py (markdown-it + headless Edge) with the SDD as the
source and a denser stylesheet: no forced page break before each section,
and a two-column grid for the PCB sheets.
"""
import export_report_pdf as base

base.SRC = base.ROOT / "Doc" / "lab5" / "System_Design_Document.md"
base.OUT = base.SRC.with_suffix(".pdf")
base.CSS = (base.CSS
            .replace("break-before: page; break-after: avoid; }", "break-after: avoid; }")
            .replace("font-size: 10pt;\n       line-height: 1.38;", "font-size: 9.6pt;\n       line-height: 1.32;")
            + """
h2 { margin: 12pt 0 5pt; }
figure { margin: 6pt 0 8pt; }
figure img[src$=".svg"] { width: 100%; }
.grid2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); column-gap: 10pt; row-gap: 4pt;
         break-inside: avoid; }
.grid2 figure { margin: 0; }
.grid2 figure img { width: 100%; height: auto; max-height: 2.0in; object-fit: contain;
                    border: 0.6pt solid #b4c0cc; }
.grid2 figcaption { font-size: 8pt; margin-top: 1pt; }
p.caption { font-size: 8.8pt; color: #4a5a6b; font-style: italic; text-align: center; margin: 2pt 0 8pt; }
""")

if __name__ == "__main__":
    base.main()
