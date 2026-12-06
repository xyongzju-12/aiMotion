#!/usr/bin/env python3
"""Generate the detailed Code Review Synthesis DOCX from the evidence tree.

Reads findings JSONs, git facts, Jira requirements, and manifest and produces
a comprehensive DOCX with:

  1. Review Identity (version, author, SHA, range, Jira keys)
  2. Overall Assessment
  3. Severity Summary
  4. Dimension Summary Table
  5. All Findings Detail (grouped by dimension)
  6. Commits Reviewed
  7. Jira Issue Status
  8. Recommendations & Improvement Suggestions

Usage:
  py generate_review_synthesis_docx.py --evidence-root <DIR> --output-root <DIR>
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from docx import Document
    from docx.shared import Pt, Cm, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
except ImportError:
    print("ERROR: python-docx required. pip install python-docx")
    raise

# ── Palettes ──────────────────────────────────────────────────

SEV_COLORS = {
    "CRITICAL": RGBColor(0xCC, 0x00, 0x00),
    "MAJOR":    RGBColor(0xD4, 0x8B, 0x00),
    "MINOR":    RGBColor(0x00, 0x70, 0xBB),
}

DIM_LABELS = {
    "requirements":     "Requirements Traceability",
    "design-and-logic": "Design & Logic",
    "architecture":     "Architecture & Impact",
    "standards":        "Standards & Compliance",
    "tests":            "Test Coverage",
}

DIM_ORDER = ["requirements", "design-and-logic", "architecture", "standards", "tests"]

DIM_FILE = {
    "requirements": "requirements.json",
    "design-and-logic": "logic.json",
    "architecture": "architecture.json",
    "standards": "standards.json",
    "tests": "tests.json",
}

SEV_MEANING = {
    "CRITICAL": "Must fix before merge/release",
    "MAJOR":    "Should fix; may block if unresolved",
    "MINOR":    "Nice to fix; does not block",
}


# ── Helpers ───────────────────────────────────────────────────

def _load(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _extract_jira_issues(ev: Path, jr_data: dict) -> list[dict]:
    """Extract Jira issue summaries from jira-requirements evidence."""
    issues: list[dict] = []

    # Try requirements list in jira-requirements.json
    reqs = jr_data.get("requirements", [])
    if isinstance(reqs, list):
        for r in reqs:
            key = r.get("key", "")
            if not key:
                continue
            # Try loading raw issue JSON for type/status/summary/priority
            raw_path = ev / "jira-requirements" / "issues" / f"{key}.json"
            raw = _load(raw_path)
            if raw:
                fields = raw.get("fields", {})
                if isinstance(fields, str):
                    try:
                        fields = eval(fields)
                    except Exception:
                        fields = {}
                issues.append({
                    "key": key,
                    "issue_type": (fields.get("issuetype", {}) or {}).get("name", ""),
                    "status": (fields.get("status", {}) or {}).get("name", ""),
                    "summary": fields.get("summary", r.get("markdown", "")),
                    "priority": (fields.get("priority", {}) or {}).get("name", ""),
                })
            else:
                issues.append({
                    "key": key,
                    "issue_type": "",
                    "status": "",
                    "summary": r.get("markdown", ""),
                    "priority": "",
                })

    # Fallback: try top-level issues list
    if not issues:
        il = jr_data.get("issues", [])
        if isinstance(il, list):
            issues = il

    return issues


def _bg(cell, color: str) -> None:
    tc = cell._tc; tcPr = tc.get_or_add_tcPr()
    s = OxmlElement("w:shd"); s.set(qn("w:fill"), color); s.set(qn("w:val"), "clear")
    tcPr.append(s)


def _style(cell, size: int = 10, bold: bool = False):
    for p in cell.paragraphs:
        for r in p.runs:
            r.font.size = Pt(size); r.font.name = "Calibri"
            if bold: r.bold = True


def _hdr(cell, txt: str, size: int = 10):
    cell.text = ""; p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(2); p.paragraph_format.space_after = Pt(2)
    r = p.add_run(txt); r.bold = True; r.font.size = Pt(size); r.font.name = "Calibri"
    r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)


def _cols(table, widths: list[float]):
    for row in table.rows:
        for i, w in enumerate(widths):
            if i < len(row.cells):
                row.cells[i].width = Cm(w)


# ── MD Writer ─────────────────────────────────────────────────

def _write_synthesis_md(
    md_path: Path, repo: str, run_id: str, role: str,
    bs: str, as_: str, bb: str, ab: str, cf: int, rf: int,
    n_commits: int, all_jk: list[str], overall: str,
    sev_c: dict[str, int], dim_f: dict[str, list[dict]],
    all_f: list[dict], commits: list[dict],
    jira_issues: list[dict], ts: str,
) -> None:
    """Write the detailed review report as Markdown."""
    lines: list[str] = []
    a = lines.append

    a(f"# {repo} Firmware Code Review — Detailed Report")
    a("")
    a("## 1. Review Identity / 版本信息")
    a("")
    a("| Field | Value |")
    a("|---|---|")
    a(f"| **Project / Repository** | {repo} |")
    a(f"| **Review Run ID** | `{run_id}` |")
    a(f"| **Role** | {role} |")
    a(f"| **Generated** | {ts} |")
    a(f"| **Before Branch** | {bb} (`{bs[:12]}...`) |")
    a(f"| **After Branch** | {ab} (`{as_[:12]}...`) |")
    a(f"| **Change Range** | `{bs[:12]}..{as_[:12]}` |")
    a(f"| **Files Changed** | {cf} total, {rf} reviewed |")
    a(f"| **Commits** | {n_commits} |")
    a(f"| **Jira Keys** | {', '.join(sorted(set(all_jk))) if all_jk else '(none)'} |")
    a(f"| **Overall Assessment** | **{overall}** |")
    a("")

    # 2. Overall Assessment
    a("## 2. Overall Assessment / 总体评估")
    a("")
    a(f"**Overall: {overall}**")
    a("")

    # 3. Severity Summary
    a("## 3. Severity Summary / 严重等级概览")
    a("")
    a("| Severity | Count | Meaning | Action |")
    a("|---|---|---|---|")
    sev_meaning = {
        "CRITICAL": "Must fix before merge/release",
        "MAJOR": "Should fix; may block if unresolved",
        "MINOR": "Nice to fix; does not block",
    }
    for sev in ("CRITICAL", "MAJOR", "MINOR"):
        cnt = sev_c.get(sev, 0)
        if cnt == 0:
            continue
        meaning = sev_meaning.get(sev, "")
        action = "❌ Block" if sev == "CRITICAL" else "⚠️ Review" if sev == "MAJOR" else "ℹ️ Note"
        a(f"| **{sev}** | {cnt} | {meaning} | {action} |")
    a("")

    # 4. Dimension Summary
    a("## 4. Dimension Summary / 维度概要")
    a("")
    a("| Dimension | Findings (C/M/m) | CRITICAL | Key Highlights |")
    a("|---|---|---|---|")
    for dim in DIM_ORDER:
        items = dim_f.get(dim, [])
        crit = sum(1 for it in items if it.get("severity") == "CRITICAL")
        maj = sum(1 for it in items if it.get("severity") == "MAJOR")
        minr = sum(1 for it in items if it.get("severity") == "MINOR")
        highlights = "; ".join([it.get("title", "") for it in items[:2]]) or "No findings"
        a(f"| **{DIM_LABELS.get(dim, dim)}** | {len(items)} ({crit}C/{maj}M/{minr}m) | {crit} | {highlights} |")
    a("")

    # 5. Findings Detail
    a("## 5. Findings Detail / 主要问题详情")
    a("")
    for dim in DIM_ORDER:
        items = dim_f.get(dim, [])
        if not items:
            continue
        idx = DIM_ORDER.index(dim) + 1
        a(f"### 5.{idx} {DIM_LABELS.get(dim, dim)}")
        a("")
        for f in items:
            fid = f.get("id", "?")
            sev = f.get("severity", "")
            title = f.get("title", "")
            desc = f.get("description", "")
            outcome = f.get("outcome", "")
            basis = f.get("basis", "")
            gids = f.get("functional_group_ids", [])

            a(f"#### {fid} [{sev}] {title}")
            a("")
            a(f"- **Outcome**: {outcome} | **Basis**: {basis}")
            if desc:
                a("")
                a(desc)
            ev_items = f.get("evidence", [])
            if ev_items:
                a("")
                a("**Evidence Sources:**")
                for ei in ev_items:
                    if isinstance(ei, dict):
                        a(f"  - [{ei.get('authority','?')}] {ei.get('source','?')}")
            if gids:
                a("")
                a(f"**Functional Groups**: {', '.join(gids)}")
            a("")

    # 6. Commits Reviewed
    a("## 6. Commits Reviewed / 提交记录")
    a("")
    a("| SHA | Author | Date | Subject | Jira Keys |")
    a("|---|---|---|---|---|")
    for c in commits:
        sha = c.get("sha", "")[:12]
        auth = c.get("author", "")
        date = (c.get("authored_at", "") or c.get("committed_at", ""))[:10] if isinstance(c.get("authored_at"), str) else ""
        subj = c.get("subject", "")
        jk = c.get("jira_keys", [])
        a(f"| `{sha}` | {auth} | {date} | {subj} | {', '.join(jk) if jk else '—'} |")
    a("")

    # 7. Jira Status
    a("## 7. Jira Issue Status / Jira状态")
    a("")
    if jira_issues:
        a("| Key | Type | Status | Summary | Priority |")
        a("|---|---|---|---|---|")
        for iss in jira_issues:
            a(f"| {iss.get('key','')} | {iss.get('issue_type', iss.get('type',''))} | {iss.get('status','')} | {iss.get('summary','')} | {iss.get('priority','')} |")
    else:
        a("(Jira issues collected during Gate 2; see `facts/jira-requirements.json`)")
    a("")

    # 8. Recommendations
    a("## 8. Recommendations / 改进建议")
    a("")
    critical = [f for f in all_f if f.get("severity") == "CRITICAL"]
    major = [f for f in all_f if f.get("severity") == "MAJOR"]

    a("### 8.1 Critical Actions / 必须修复")
    a("")
    if critical:
        for f in critical:
            a(f"- **[{f.get('id','')}]** {f.get('title','')} (*{DIM_LABELS.get(f.get('_dim',''), '')}*)")
    else:
        a("No critical actions required.")
    a("")

    a("### 8.2 Major Recommendations / 建议修复")
    a("")
    if major:
        for f in major:
            a(f"- **[{f.get('id','')}]** {f.get('title','')} (*{DIM_LABELS.get(f.get('_dim',''), '')}*)")
    else:
        a("No major recommendations.")
    a("")

    a("---")
    a("")
    a(f"*Generated {ts} by Code Review Agent ({role})*")
    a("*This is technical advice, not a merge decision, release gate, or certification.*")

    with open(md_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


# ── Generator ─────────────────────────────────────────────────

def generate(evidence_root: str | Path, output_root: str | Path) -> Path:
    ev = Path(evidence_root)
    out = Path(output_root)
    out.mkdir(parents=True, exist_ok=True)

    manifest = _load(ev / "evidence-manifest.json")
    gf = _load(ev / "facts" / "git.json")
    jr = _load(ev / "facts" / "jira-requirements.json")
    sc = _load(ev / "facts" / "review-scope.json")

    # Collect findings
    all_f: list[dict] = []
    dim_f: dict[str, list[dict]] = {}
    for dim in DIM_ORDER:
        fp = ev / "findings" / DIM_FILE.get(dim, f"{dim}.json")
        data = _load(fp)
        items = data.get("findings", []) if isinstance(data, dict) else []
        for it in items:
            it["_dim"] = dim
        all_f.extend(items)
        dim_f[dim] = items

    # Commits
    commits = []
    ac = gf.get("after_commit")
    if isinstance(ac, dict):
        commits.append(ac)
    for c in gf.get("commits_between", []):
        if isinstance(c, dict) and c.get("sha") != (ac or {}).get("sha"):
            commits.append(c)

    jira_issues = _extract_jira_issues(ev, jr)

    # Metadata
    repo = manifest.get("repository", "Unknown")
    run_id = manifest.get("run_id", "N/A")
    role = manifest.get("review_role", "Developer")
    bs = manifest.get("before_sha", "")
    as_ = manifest.get("after_sha", "")
    bb = gf.get("before_branch", "")
    ab = gf.get("after_branch", "")
    cf = gf.get("changed_file_count", 0)
    rf = len(sc.get("reviewed_changed_paths", [])) if sc else cf
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    all_jk: list[str] = []
    for c in commits:
        for k in c.get("jira_keys", []):
            all_jk.append(k)
    # Fallback: read Jira keys from jira-requirements.json top-level
    if not all_jk:
        top_jk = jr.get("jira_keys", [])
        if isinstance(top_jk, list):
            all_jk = top_jk

    # Severity
    sev_c = {"CRITICAL": 0, "MAJOR": 0, "MINOR": 0}
    for f in all_f:
        s = f.get("severity", "")
        sev_c[s] = sev_c.get(s, 0) + 1

    overall = "PASS"
    if sev_c["CRITICAL"] > 0:
        overall = "FAIL \u2014 CRITICAL issues found"
    elif sev_c["MAJOR"] > 0:
        overall = "CONDITIONAL \u2014 MAJOR issues require resolution"
    elif sev_c["MINOR"] > 0:
        overall = "CONDITIONAL (Minor issues)"

    # ── Build DOCX ────────────────────────────────────────
    doc = Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(10.5)

    # TITLE
    t = doc.add_heading(f"{repo} Firmware Code Review", level=0)
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    s = doc.add_heading("\u8be6\u7ec6\u5ba1\u67e5\u62a5\u544a / Detailed Review Report", level=1)
    s.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph("")

    # ── 1. REVIEW IDENTITY ──────────────────────────────
    doc.add_heading("1. Review Identity \u2014 \u7248\u672c\u4fe1\u606f", level=1)

    rows = [
        ("\u9879\u76ee / Repository", repo),
        ("Review Run ID", run_id),
        ("\u5ba1\u67e5\u89d2\u8272 / Role", role),
        ("\u751f\u6210\u65f6\u95f4 / Generated", ts),
        ("Before Branch", f"{bb} ({bs[:12]}...)"),
        ("After Branch", f"{ab} ({as_[:12]}...)"),
        ("\u53d8\u66f4\u8303\u56f4 / Change Range", f"{bs[:12]}..{as_[:12]}"),
        ("\u6587\u4ef6\u6570 / Files Changed", f"{cf} total, {rf} reviewed"),
        ("\u63d0\u4ea4\u6570 / Commits", str(len(commits))),
        ("\u5173\u8054 Jira Keys", ", ".join(sorted(set(all_jk))) if all_jk else "(none)"),
        ("\u603b\u4f53\u8bc4\u4f30 / Overall", overall),
    ]

    mt = doc.add_table(rows=len(rows), cols=2, style="Light Grid Accent 1")
    _cols(mt, [5, 12])
    for i, (k, v) in enumerate(rows):
        mt.cell(i, 0).text = k; _style(mt.cell(i, 0), 10, bold=True)
        mt.cell(i, 1).text = str(v); _style(mt.cell(i, 1), 10)
    doc.add_paragraph("")

    # ── 2. OVERALL ASSESSMENT ────────────────────────────
    doc.add_heading("2. Overall Assessment \u2014 \u603b\u4f53\u8bc4\u4f30", level=1)
    doc.add_paragraph(f"Overall: {overall}").runs[0].bold = True
    doc.add_paragraph("")

    # ── 3. SEVERITY SUMMARY ──────────────────────────────
    doc.add_heading("3. Severity Summary \u2014 \u4e25\u91cd\u7b49\u7ea7", level=1)
    st = doc.add_table(rows=1, cols=4, style="Light Grid Accent 1")
    st.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, txt in enumerate(["Severity", "Count", "Meaning", "Action"]):
        _hdr(st.rows[0].cells[i], txt); _bg(st.rows[0].cells[i], "2C3E50")

    for sev in ("CRITICAL", "MAJOR", "MINOR"):
        cnt = sev_c.get(sev, 0)
        if cnt == 0:
            continue
        row = st.add_row()
        row.cells[0].text = sev; row.cells[1].text = str(cnt)
        row.cells[2].text = SEV_MEANING.get(sev, "")
        row.cells[3].text = "\u274c Block" if sev == "CRITICAL" else "\u26a0\ufe0f Review" if sev == "MAJOR" else "\u2139\ufe0f Note"
        for j in range(4):
            _style(row.cells[j], 10, bold=(j == 0))
        for r in row.cells[0].paragraphs[0].runs:
            r.font.color.rgb = SEV_COLORS.get(sev, RGBColor(0, 0, 0))
    doc.add_paragraph("")

    # ── 4. DIMENSION SUMMARY ─────────────────────────────
    doc.add_heading("4. Dimension Summary \u2014 \u7ef4\u5ea6\u6982\u8981", level=1)
    dt = doc.add_table(rows=1, cols=4, style="Light Grid Accent 1")
    _cols(dt, [4, 2.5, 2, 8.5])
    for i, txt in enumerate(["Dimension", "Findings (C/M/m)", "CRITICAL", "Key Highlights"]):
        _hdr(dt.rows[0].cells[i], txt); _bg(dt.rows[0].cells[i], "2C3E50")

    for dim in DIM_ORDER:
        items = dim_f.get(dim, [])
        crit = sum(1 for it in items if it.get("severity") == "CRITICAL")
        maj = sum(1 for it in items if it.get("severity") == "MAJOR")
        minr = sum(1 for it in items if it.get("severity") == "MINOR")
        highlights = "; ".join([it.get("title", "") for it in items[:2]]) or "No findings"

        row = dt.add_row()
        row.cells[0].text = DIM_LABELS.get(dim, dim)
        row.cells[1].text = f"{len(items)} ({crit}C/{maj}M/{minr}m)"
        row.cells[2].text = str(crit)
        row.cells[3].text = highlights
        for j in range(4):
            _style(row.cells[j], 9)
        _style(row.cells[0], 9, bold=True)
        if crit > 0:
            _bg(row.cells[2], "F5B7B1")
    doc.add_paragraph("")

    # ── 5. FINDINGS DETAIL ───────────────────────────────
    doc.add_heading("5. Findings Detail \u2014 \u4e3b\u8981\u95ee\u9898\u8be6\u60c5", level=1)

    for dim in DIM_ORDER:
        items = dim_f.get(dim, [])
        if not items:
            continue
        idx = DIM_ORDER.index(dim) + 1
        doc.add_heading(f"5.{idx} {DIM_LABELS.get(dim, dim)}", level=2)

        for f in items:
            fid = f.get("id", "?")
            sev = f.get("severity", "")
            title = f.get("title", "")
            desc = f.get("description", "")
            outcome = f.get("outcome", "")
            basis = f.get("basis", "")
            gids = f.get("functional_group_ids", [])

            h = doc.add_heading(f"{fid} [{sev}] {title}", level=3)
            for r in h.runs:
                r.font.color.rgb = SEV_COLORS.get(sev, RGBColor(0, 0, 0))

            mp = doc.add_paragraph()
            mp.add_run(f"Outcome: {outcome}  |  Basis: {basis}").font.size = Pt(9)

            if desc:
                doc.add_paragraph(desc)

            ev_items = f.get("evidence", [])
            if ev_items:
                pe = doc.add_paragraph()
                pe.add_run("Evidence Sources: ").bold = True
                for ei in ev_items:
                    if isinstance(ei, dict):
                        src = ei.get("source", "?")
                        auth = ei.get("authority", "?")
                        pe.add_run(f"\n  \u2022 [{auth}] {src}").font.size = Pt(9)

            if gids:
                pg = doc.add_paragraph()
                pg.add_run(f"Functional Groups: {', '.join(gids)}").font.size = Pt(9)

            doc.add_paragraph("")

    # ── 6. COMMITS ───────────────────────────────────────
    doc.add_heading("6. Commits Reviewed \u2014 \u63d0\u4ea4\u8bb0\u5f55", level=1)
    ct = doc.add_table(rows=1, cols=5, style="Light Grid Accent 1")
    _cols(ct, [2.5, 2.5, 3, 5.5, 3.5])
    for i, txt in enumerate(["SHA", "Author", "Date", "Subject", "Jira Keys"]):
        _hdr(ct.rows[0].cells[i], txt, 9); _bg(ct.rows[0].cells[i], "2C3E50")

    for c in commits:
        row = ct.add_row()
        sha = c.get("sha", "")[:12]
        auth = c.get("author", "")
        date = (c.get("authored_at", "") or c.get("committed_at", ""))[:10] if isinstance(c.get("authored_at"), str) else ""
        subj = c.get("subject", "")
        jk = c.get("jira_keys", [])
        row.cells[0].text = sha; row.cells[1].text = auth; row.cells[2].text = date
        row.cells[3].text = subj; row.cells[4].text = ", ".join(jk) if jk else "\u2014"
        for cell in row.cells:
            _style(cell, 8)
        if not jk:
            _bg(row.cells[4], "FFF3CD")
    doc.add_paragraph("")

    # ── 7. JIRA STATUS ───────────────────────────────────
    doc.add_heading("7. Jira Issue Status \u2014 Jira\u72b6\u6001", level=1)
    if jira_issues:
        jt = doc.add_table(rows=1, cols=5, style="Light Grid Accent 1")
        _cols(jt, [2.5, 2.5, 2.5, 6.5, 3])
        for i, txt in enumerate(["Key", "Type", "Status", "Summary", "Priority"]):
            _hdr(jt.rows[0].cells[i], txt, 9); _bg(jt.rows[0].cells[i], "2C3E50")
        for iss in jira_issues:
            row = jt.add_row()
            row.cells[0].text = iss.get("key", "")
            row.cells[1].text = iss.get("issue_type", iss.get("type", ""))
            row.cells[2].text = iss.get("status", "")
            row.cells[3].text = iss.get("summary", "")
            row.cells[4].text = iss.get("priority", "")
            for cell in row.cells:
                _style(cell, 8)
    else:
        doc.add_paragraph("(Jira issues collected during Gate 2; see facts/jira-requirements.json)")
    doc.add_paragraph("")

    # ── 8. RECOMMENDATIONS ───────────────────────────────
    doc.add_heading("8. Recommendations \u2014 \u6539\u8fdb\u5efa\u8bae", level=1)

    critical = [f for f in all_f if f.get("severity") == "CRITICAL"]
    major = [f for f in all_f if f.get("severity") == "MAJOR"]

    doc.add_heading("8.1 Critical Actions (Must Fix)", level=2)
    if critical:
        for f in critical:
            dp = doc.add_paragraph(style="List Bullet")
            dp.add_run(f"[{f.get('id','')}] ").bold = True
            dp.add_run(f"{f.get('title','')} ({DIM_LABELS.get(f.get('_dim',''), '')})")
    else:
        doc.add_paragraph("No critical actions.", style="List Bullet")

    doc.add_heading("8.2 Major Recommendations (Should Fix)", level=2)
    if major:
        for f in major:
            dp = doc.add_paragraph(style="List Bullet")
            dp.add_run(f"[{f.get('id','')}] ").bold = True
            dp.add_run(f"{f.get('title','')} ({DIM_LABELS.get(f.get('_dim',''), '')})")
    else:
        doc.add_paragraph("No major recommendations.", style="List Bullet")

    # ── FOOTER ───────────────────────────────────────────
    doc.add_paragraph("")
    fp = doc.add_paragraph()
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fr = fp.add_run(
        "This is technical advice, not a merge decision, release gate, or certification. "
        "Generated by Code Review Agent."
    )
    fr.italic = True; fr.font.size = Pt(8)

    output_path = out / f"{repo}_Code_Review_Detail.docx"
    doc.save(str(output_path))
    print(f"Detailed review DOCX: {output_path}")

    # ── Also write MD ────────────────────────────────────
    md_path = out / f"{repo}_Code_Review_Detail.md"
    _write_synthesis_md(
        md_path, repo, run_id, role, bs, as_, bb, ab, cf, rf,
        len(commits), all_jk, overall, sev_c, dim_f, all_f,
        commits, jira_issues, ts,
    )
    print(f"Detailed review MD  : {md_path}")

    return output_path


def main():
    p = argparse.ArgumentParser(description="Generate detailed Code Review DOCX.")
    p.add_argument("--evidence-root", required=True)
    p.add_argument("--output-root", required=True)
    a = p.parse_args()
    generate(a.evidence_root, a.output_root)


if __name__ == "__main__":
    main()