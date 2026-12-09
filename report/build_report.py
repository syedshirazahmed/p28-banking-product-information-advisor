"""Build report/Group_78_A1_PhaseI_Report.pdf from the Markdown source.

The source contains include markers so the PDF always matches the repository:

    <!-- include-file PATH -->            a Markdown file (its top heading removed)
    <!-- include-text PATH -->            a text file, shown as a code block
    <!-- include-mermaid PATH N -->       the Nth ```mermaid block in PATH
    <!-- include-stream -->               the URL in STREAM_LINK.txt

Needs: `python -m pip install markdown` and Google Chrome (or Microsoft Edge)
(used headless to print the page). The Mermaid diagrams are drawn by
mermaid.js from a CDN, so the build needs internet access.

Usage, from the repository root:

    python report/build_report.py
"""

from __future__ import annotations

import html
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "report" / "Group_78_A1_PhaseI_Report.md"
OUTPUT = SOURCE.with_suffix(".pdf")

# Chrome first: in testing, headless Edge on Windows exited without writing a PDF.
BROWSERS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "google-chrome", "chromium", "chrome",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "msedge",
]

CSS = """
@page { size: A4; margin: 18mm 16mm; }
body { font-family: "Segoe UI", Arial, sans-serif; font-size: 10.5pt; line-height: 1.45; color: #111; }
h1 { font-size: 20pt; margin: 0 0 8pt; }
h2 { font-size: 14pt; margin: 18pt 0 6pt; border-bottom: 1px solid #ccc; padding-bottom: 2pt; }
h3 { font-size: 11.5pt; margin: 12pt 0 4pt; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0 10pt; font-size: 9pt; }
th, td { border: 1px solid #bbb; padding: 3pt 5pt; vertical-align: top; text-align: left; }
th { background: #f0f0f0; }
code { font-family: Consolas, monospace; font-size: 8.8pt; }
pre { background: #f6f6f6; border: 1px solid #ddd; padding: 6pt; white-space: pre-wrap; word-break: break-word; font-size: 8.3pt; }
pre.mermaid { background: none; border: none; text-align: center; }
pre.mermaid svg { max-height: 330px; max-width: 100%; }
tr, pre, .mermaid { page-break-inside: avoid; }
"""


def _mermaid_block(path: str, number: int) -> str:
    text = (ROOT / path).read_text(encoding="utf-8")
    blocks = re.findall(r"```mermaid\n(.*?)```", text, flags=re.S)
    return f'<pre class="mermaid">{html.escape(blocks[number - 1])}</pre>'


def _include_file(path: str) -> str:
    text = (ROOT / path).read_text(encoding="utf-8")
    text = re.sub(r"\A# .*\n", "", text)  # drop the file's own top heading
    return re.sub(r"^## ", "### ", re.sub(r"^### ", "#### ", text, flags=re.M), flags=re.M)


def _stream_link() -> str:
    text = (ROOT / "STREAM_LINK.txt").read_text(encoding="utf-8").strip()
    return text if text.startswith("http") else "[STREAM URL PENDING]"


def expand(source: str) -> str:
    source = source.replace("<!-- include-stream -->", _stream_link())
    source = re.sub(r"<!-- include-file (\S+) -->", lambda m: _include_file(m.group(1)), source)
    source = re.sub(
        r"<!-- include-text (\S+) -->",
        lambda m: "```text\n" + (ROOT / m.group(1)).read_text(encoding="utf-8").rstrip() + "\n```",
        source,
    )
    return re.sub(
        r"<!-- include-mermaid (\S+) (\d+) -->",
        lambda m: _mermaid_block(m.group(1), int(m.group(2))),
        source,
    )


def build_html(source: str) -> str:
    body = markdown.markdown(expand(source), extensions=["tables", "fenced_code"])
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Group 78 A1 Phase I Report</title>
<style>{CSS}</style>
<script src="https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"></script>
<script>mermaid.initialize({{startOnLoad: true, theme: "neutral"}});</script>
</head><body>{body}</body></html>"""


def find_browser() -> str:
    for candidate in BROWSERS:
        found = shutil.which(candidate) or (candidate if Path(candidate).exists() else None)
        if found:
            return found
    raise SystemExit("Microsoft Edge or Google Chrome is needed to print the PDF.")


def main() -> int:
    page = build_html(SOURCE.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmp:
        html_path = Path(tmp) / "report.html"
        html_path.write_text(page, encoding="utf-8")
        subprocess.run(
            [find_browser(), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
             f"--user-data-dir={Path(tmp) / 'profile'}",  # separate from any open browser
             "--virtual-time-budget=15000", f"--print-to-pdf={OUTPUT}", html_path.as_uri()],
            check=True, capture_output=True, timeout=120,
        )
    if not OUTPUT.exists() or OUTPUT.stat().st_size == 0:
        raise SystemExit("The browser did not write the PDF.")
    pending = re.findall(r"\[[A-Z][A-Z ]*(?:NAME|URL)[A-Z ]*\]|PENDING", expand(SOURCE.read_text(encoding="utf-8")))
    print(f"Wrote {OUTPUT.relative_to(ROOT)}")
    if pending:
        print(f"Note: {len(pending)} placeholder(s) or PENDING values still in the report.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
