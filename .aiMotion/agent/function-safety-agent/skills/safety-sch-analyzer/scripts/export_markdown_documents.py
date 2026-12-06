#!/usr/bin/env python3
"""Export a Markdown report to standalone HTML and DOCX without external packages."""

from __future__ import annotations

import argparse
import html
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable
from xml.sax.saxutils import escape as xml_escape


CONTENT_TYPES_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
  <Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>
  <Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>
</Types>
"""

PACKAGE_RELS_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>
"""

DOCUMENT_RELS_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>
</Relationships>
"""

APP_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">
  <Application>FunctionSafety Markdown Exporter</Application>
  <DocSecurity>0</DocSecurity>
  <ScaleCrop>false</ScaleCrop>
  <Company>FunctionSafety</Company>
  <LinksUpToDate>false</LinksUpToDate>
  <SharedDoc>false</SharedDoc>
  <HyperlinksChanged>false</HyperlinksChanged>
  <AppVersion>1.0</AppVersion>
</Properties>
"""

SETTINGS_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:zoom w:percent="100"/>
  <w:defaultTabStop w:val="720"/>
  <w:characterSpacingControl w:val="doNotCompress"/>
</w:settings>
"""

STYLES_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:docDefaults>
    <w:rPrDefault><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial"/><w:sz w:val="22"/><w:szCs w:val="22"/></w:rPr></w:rPrDefault>
    <w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault>
  </w:docDefaults>
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>
  <w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:before="240" w:after="240"/></w:pPr><w:rPr><w:b/><w:sz w:val="36"/><w:szCs w:val="36"/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="Heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="360" w:after="160"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:sz w:val="32"/><w:szCs w:val="32"/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="Heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="280" w:after="140"/><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:b/><w:sz w:val="28"/><w:szCs w:val="28"/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="Heading3"><w:name w:val="Heading 3"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="220" w:after="120"/><w:outlineLvl w:val="2"/></w:pPr><w:rPr><w:b/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="Code"><w:name w:val="Code"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:before="0" w:after="0"/><w:shd w:fill="F6F8FA"/></w:pPr><w:rPr><w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/><w:sz w:val="18"/><w:szCs w:val="18"/></w:rPr></w:style>
</w:styles>
"""

NUMBERING_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:abstractNum w:abstractNumId="1"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="&#8226;"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr></w:lvl></w:abstractNum>
  <w:abstractNum w:abstractNumId="2"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="%1."/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr></w:lvl></w:abstractNum>
  <w:num w:numId="1"><w:abstractNumId w:val="1"/></w:num>
  <w:num w:numId="2"><w:abstractNumId w:val="2"/></w:num>
</w:numbering>
"""


@dataclass
class Block:
    kind: str
    value: object
    meta: object = None


def parse_markdown(text: str) -> list[Block]:
    lines = text.splitlines()
    blocks: list[Block] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            i += 1
            continue

        fence_match = re.match(r"^```(\w+)?\s*$", stripped)
        if fence_match:
            language = fence_match.group(1) or ""
            i += 1
            code_lines = []
            while i < len(lines) and not re.match(r"^```\s*$", lines[i].strip()):
                code_lines.append(lines[i])
                i += 1
            if i < len(lines):
                i += 1
            blocks.append(Block("code", "\n".join(code_lines), language))
            continue

        heading_match = re.match(r"^(#{1,6})\s+(.+)$", line)
        if heading_match:
            blocks.append(Block("heading", heading_match.group(2).strip(), len(heading_match.group(1))))
            i += 1
            continue

        if is_table_start(lines, i):
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|") and lines[i].strip().endswith("|"):
                table_lines.append(lines[i])
                i += 1
            blocks.append(Block("table", parse_table(table_lines)))
            continue

        bullet_match = re.match(r"^[-*]\s+(.+)$", line)
        if bullet_match:
            items = []
            while i < len(lines):
                match = re.match(r"^[-*]\s+(.+)$", lines[i])
                if not match:
                    break
                items.append(match.group(1).strip())
                i += 1
            blocks.append(Block("list", items, "bullet"))
            continue

        number_match = re.match(r"^\d+\.\s+(.+)$", line)
        if number_match:
            items = []
            while i < len(lines):
                match = re.match(r"^\d+\.\s+(.+)$", lines[i])
                if not match:
                    break
                items.append(match.group(1).strip())
                i += 1
            blocks.append(Block("list", items, "number"))
            continue

        paragraph = [stripped]
        i += 1
        while i < len(lines) and lines[i].strip() and not starts_special_block(lines, i):
            paragraph.append(lines[i].strip())
            i += 1
        blocks.append(Block("paragraph", " ".join(paragraph)))
    return blocks


def starts_special_block(lines: list[str], index: int) -> bool:
    line = lines[index]
    return bool(
        re.match(r"^```", line.strip())
        or re.match(r"^(#{1,6})\s+", line)
        or re.match(r"^[-*]\s+", line)
        or re.match(r"^\d+\.\s+", line)
        or is_table_start(lines, index)
    )


def is_table_start(lines: list[str], index: int) -> bool:
    if index + 1 >= len(lines):
        return False
    first = lines[index].strip()
    second = lines[index + 1].strip()
    return first.startswith("|") and first.endswith("|") and bool(re.match(r"^\|[\s:|\-]+\|$", second))


def parse_table(table_lines: list[str]) -> list[list[str]]:
    rows = []
    for index, line in enumerate(table_lines):
        if index == 1 and re.match(r"^\|[\s:|\-]+\|$", line.strip()):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        rows.append(cells)
    return rows


def html_inline(text: str) -> str:
    parts = re.split(r"(`[^`]+`)", text)
    rendered = []
    for part in parts:
        if part.startswith("`") and part.endswith("`"):
            rendered.append(f"<code>{html.escape(part[1:-1])}</code>")
        else:
            rendered.append(html.escape(part))
    return "".join(rendered)


def render_html(blocks: list[Block], title: str) -> str:
    body = []
    for block in blocks:
        if block.kind == "heading":
            level = min(int(block.meta), 6)
            body.append(f"<h{level}>{html_inline(str(block.value))}</h{level}>")
        elif block.kind == "paragraph":
            body.append(f"<p>{html_inline(str(block.value))}</p>")
        elif block.kind == "list":
            tag = "ol" if block.meta == "number" else "ul"
            items = "\n".join(f"<li>{html_inline(str(item))}</li>" for item in block.value)
            body.append(f"<{tag}>\n{items}\n</{tag}>")
        elif block.kind == "table":
            rows = block.value
            html_rows = []
            for row_index, row in enumerate(rows):
                cell_tag = "th" if row_index == 0 else "td"
                cells = "".join(f"<{cell_tag}>{html_inline(cell)}</{cell_tag}>" for cell in row)
                html_rows.append(f"<tr>{cells}</tr>")
            body.append(f"<table>\n{''.join(html_rows)}\n</table>")
        elif block.kind == "code":
            code = html.escape(str(block.value))
            if block.meta == "mermaid":
                body.append(f"<pre class=\"mermaid\">{code}</pre>")
            else:
                body.append(f"<pre><code>{code}</code></pre>")

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>
:root {{ color-scheme: light; }}
body {{ font-family: Arial, Helvetica, sans-serif; margin: 40px auto; max-width: 1180px; line-height: 1.55; color: #202428; background: #ffffff; }}
h1 {{ font-size: 30px; border-bottom: 2px solid #2f5d7c; padding-bottom: 10px; }}
h2 {{ font-size: 23px; margin-top: 34px; border-bottom: 1px solid #d9e2ea; padding-bottom: 6px; }}
h3 {{ font-size: 19px; margin-top: 26px; }}
code {{ background: #f4f6f8; border: 1px solid #e2e8ee; border-radius: 4px; padding: 1px 4px; font-family: Consolas, monospace; font-size: 0.94em; }}
pre {{ background: #f6f8fa; border: 1px solid #d9e2ea; border-radius: 6px; padding: 14px; overflow-x: auto; }}
pre.mermaid {{ background: #ffffff; text-align: center; }}
table {{ border-collapse: collapse; width: 100%; margin: 16px 0 24px; font-size: 0.94em; }}
th, td {{ border: 1px solid #cfd8e3; padding: 8px 10px; vertical-align: top; }}
th {{ background: #eaf2f8; font-weight: 700; }}
tr:nth-child(even) td {{ background: #fafcfd; }}
ul, ol {{ padding-left: 28px; }}
.note {{ color: #5a6470; }}
@media print {{ body {{ margin: 18mm; max-width: none; }} pre {{ white-space: pre-wrap; }} }}
</style>
<script type="module">
import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@10.9.6/dist/mermaid.esm.min.mjs';
mermaid.initialize({{ startOnLoad: true, securityLevel: 'loose' }});
</script>
</head>
<body>
{chr(10).join(body)}
</body>
</html>
"""


def split_inline_runs(text: str) -> list[tuple[str, bool]]:
    parts = re.split(r"(`[^`]+`)", text)
    runs: list[tuple[str, bool]] = []
    for part in parts:
        if not part:
            continue
        if part.startswith("`") and part.endswith("`"):
            runs.append((part[1:-1], True))
        else:
            runs.append((part, False))
    return runs


def w_text(text: str) -> str:
    escaped = xml_escape(text)
    preserve = " xml:space=\"preserve\"" if text[:1].isspace() or text[-1:].isspace() or "  " in text else ""
    return f"<w:t{preserve}>{escaped}</w:t>"


def w_run(text: str, *, bold: bool = False, code: bool = False) -> str:
    props = []
    if bold:
        props.append("<w:b/>")
    if code:
        props.append('<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/><w:shd w:fill="F6F8FA"/>')
    rpr = f"<w:rPr>{''.join(props)}</w:rPr>" if props else ""
    return f"<w:r>{rpr}{w_text(text)}</w:r>"


def w_paragraph(text: str, style: str | None = None, num_id: int | None = None, bold: bool = False) -> str:
    ppr = []
    if style:
        ppr.append(f'<w:pStyle w:val="{style}"/>')
    if num_id:
        ppr.append(f'<w:numPr><w:ilvl w:val="0"/><w:numId w:val="{num_id}"/></w:numPr>')
    ppr_xml = f"<w:pPr>{''.join(ppr)}</w:pPr>" if ppr else ""
    runs = []
    for segment, is_code in split_inline_runs(text):
        runs.append(w_run(segment, bold=bold, code=is_code))
    return f"<w:p>{ppr_xml}{''.join(runs)}</w:p>"


def w_table(rows: list[list[str]]) -> str:
    if not rows:
        return ""
    columns = max(len(row) for row in rows)
    width = 9360
    column_width = max(width // columns, 1000)
    grid = "".join(f'<w:gridCol w:w="{column_width}"/>' for _ in range(columns))
    row_xml = []
    borders = '<w:tblBorders><w:top w:val="single" w:sz="4" w:color="B8C7D6"/><w:left w:val="single" w:sz="4" w:color="B8C7D6"/><w:bottom w:val="single" w:sz="4" w:color="B8C7D6"/><w:right w:val="single" w:sz="4" w:color="B8C7D6"/><w:insideH w:val="single" w:sz="4" w:color="B8C7D6"/><w:insideV w:val="single" w:sz="4" w:color="B8C7D6"/></w:tblBorders>'
    for row_index, row in enumerate(rows):
        cells = []
        for column_index in range(columns):
            value = row[column_index] if column_index < len(row) else ""
            shading = '<w:shd w:fill="EAF2F8"/>' if row_index == 0 else ""
            cell_props = f'<w:tcPr><w:tcW w:w="{column_width}" w:type="dxa"/>{shading}</w:tcPr>'
            cells.append(f"<w:tc>{cell_props}{w_paragraph(value, bold=(row_index == 0))}</w:tc>")
        row_xml.append(f"<w:tr>{''.join(cells)}</w:tr>")
    tbl_pr = f'<w:tblPr><w:tblW w:w="{width}" w:type="dxa"/>{borders}<w:tblCellMar><w:top w:w="80" w:type="dxa"/><w:left w:w="120" w:type="dxa"/><w:bottom w:w="80" w:type="dxa"/><w:right w:w="120" w:type="dxa"/></w:tblCellMar></w:tblPr>'
    return f"<w:tbl>{tbl_pr}<w:tblGrid>{grid}</w:tblGrid>{''.join(row_xml)}</w:tbl>"


def render_document_xml(blocks: list[Block]) -> str:
    body_parts = []
    first_heading = True
    for block in blocks:
        if block.kind == "heading":
            level = int(block.meta)
            if first_heading and level == 1:
                body_parts.append(w_paragraph(str(block.value), "Title"))
                first_heading = False
            else:
                style = f"Heading{min(max(level, 1), 3)}"
                body_parts.append(w_paragraph(str(block.value), style))
        elif block.kind == "paragraph":
            body_parts.append(w_paragraph(str(block.value)))
        elif block.kind == "list":
            num_id = 2 if block.meta == "number" else 1
            for item in block.value:
                body_parts.append(w_paragraph(str(item), num_id=num_id))
        elif block.kind == "table":
            body_parts.append(w_table(block.value))
        elif block.kind == "code":
            label = "Mermaid diagram source:" if block.meta == "mermaid" else "Code block:"
            body_parts.append(w_paragraph(label, bold=True))
            for line in str(block.value).splitlines() or [""]:
                body_parts.append(w_paragraph(line, "Code"))
    sect_pr = '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1080" w:right="1080" w:bottom="1080" w:left="1080" w:header="720" w:footer="720" w:gutter="0"/></w:sectPr>'
    return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <w:body>{''.join(body_parts)}{sect_pr}</w:body>
</w:document>
'''


def render_core_xml(title: str) -> str:
    safe_title = xml_escape(title)
    return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:title>{safe_title}</dc:title>
  <dc:creator>FunctionSafety safety-sch-analyzer</dc:creator>
  <cp:lastModifiedBy>FunctionSafety safety-sch-analyzer</cp:lastModifiedBy>
</cp:coreProperties>
'''


def write_docx(blocks: list[Block], output_path: Path, title: str) -> None:
    document_xml = render_document_xml(blocks)
    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as package:
        package.writestr("[Content_Types].xml", CONTENT_TYPES_XML)
        package.writestr("_rels/.rels", PACKAGE_RELS_XML)
        package.writestr("docProps/core.xml", render_core_xml(title))
        package.writestr("docProps/app.xml", APP_XML)
        package.writestr("word/_rels/document.xml.rels", DOCUMENT_RELS_XML)
        package.writestr("word/document.xml", document_xml)
        package.writestr("word/styles.xml", STYLES_XML)
        package.writestr("word/numbering.xml", NUMBERING_XML)
        package.writestr("word/settings.xml", SETTINGS_XML)


def first_heading(blocks: Iterable[Block], fallback: str) -> str:
    for block in blocks:
        if block.kind == "heading" and block.meta == 1:
            return str(block.value)
    return fallback


def export(input_path: Path, html_path: Path, docx_path: Path) -> None:
    source = input_path.read_text(encoding="utf-8")
    blocks = parse_markdown(source)
    title = first_heading(blocks, input_path.stem.replace("-", " ").title())
    html_path.write_text(render_html(blocks, title), encoding="utf-8")
    write_docx(blocks, docx_path, title)


def main() -> int:
    parser = argparse.ArgumentParser(description="Export Markdown to HTML and DOCX.")
    parser.add_argument("input", type=Path, help="Input Markdown file")
    parser.add_argument("--html", type=Path, help="Output HTML path")
    parser.add_argument("--docx", type=Path, help="Output DOCX path")
    args = parser.parse_args()

    input_path = args.input
    if not input_path.is_file():
        raise SystemExit(f"Input file not found: {input_path}")
    html_path = args.html or input_path.with_suffix(".html")
    docx_path = args.docx or input_path.with_suffix(".docx")
    export(input_path, html_path, docx_path)
    print(f"Wrote {html_path}")
    print(f"Wrote {docx_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())