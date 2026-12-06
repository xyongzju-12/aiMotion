#!/usr/bin/env python3
"""Per-commit × per-dimension review summary DOCX (A3 landscape).

Reads findings and facts from the evidence tree and produces an A3 landscape
DOCX with:
  1. Title & Metadata
  2. Legend
  3. Per-Commit Dimension Summary Matrix
  4. Cross-Commit Roll-Up Table
  5. Jira Status Roll-Up

Usage:
  py generate_per_commit_review_docx.py --evidence-root <DIR> --output-root <DIR>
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

# ── Palette ───────────────────────────────────────────────────

PASS_BG   = "D5F5E3"
GAP_BG    = "FADBD8"
BLOCK_BG  = "F5B7B1"
COND_BG   = "FCF3CF"
NA_BG     = "E5E7E9"
HDR_BG    = "2C3E50"

STATUS_BG = {
    "PASS": PASS_BG, "PASS_WITHIN_SCOPE": PASS_BG,
    "GAP": GAP_BG, "BLOCKED": BLOCK_BG,
    "CONDITIONAL": COND_BG, "OBSERVATION": COND_BG,
    "NOT_APPLICABLE": NA_BG, "N/A": NA_BG, "\u2014": NA_BG,
}

DIM_LABELS = {
    "requirements": "Requirements",
    "design-and-logic": "Design & Logic",
    "architecture": "Impact Analysis",
    "standards": "Standards",
    "tests": "Tests",
}

DIM_ORDER = ["requirements", "design-and-logic", "architecture", "standards", "tests"]

DIM_FILE = {
    "requirements": "requirements.json",
    "design-and-logic": "logic.json",
    "architecture": "architecture.json",
    "standards": "standards.json",
    "tests": "tests.json",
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
    reqs = jr_data.get("requirements", [])
    if isinstance(reqs, list):
        for r in reqs:
            key = r.get("key", "")
            if not key:
                continue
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
                    "key": key, "issue_type": "", "status": "",
                    "summary": r.get("markdown", ""), "priority": "",
                })
    if not issues:
        il = jr_data.get("issues", [])
        if isinstance(il, list):
            issues = il
    return issues


def _bg(cell, color: str) -> None:
    tc = cell._tc; tcPr = tc.get_or_add_tcPr()
    s = OxmlElement("w:shd"); s.set(qn("w:fill"), color); s.set(qn("w:val"), "clear")
    tcPr.append(s)


def _txt(cell, text: str, bold: bool = False, size: int = 8, color: str | None = None):
    cell.text = ""; p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(1); p.paragraph_format.space_after = Pt(1)
    r = p.add_run(text); r.bold = bold; r.font.size = Pt(size); r.font.name = "Calibri"
    if color:
        r.font.color.rgb = RGBColor.from_string(color)


def _hdr(cell, txt: str, size: int = 9):
    _txt(cell, txt, bold=True, size=size, color="FFFFFF")


# ── Dimension assessment derivation ────────────────────────────

def derive_dim_assessments(dim_findings: dict[str, list[dict]], per_commit_findings: dict[str, dict[str, list[dict]]]) -> dict[str, dict[str, tuple[str, str]]]:
    """Derive per-commit x per-dimension status and comment from findings."""
    assessments: dict[str, dict[str, tuple[str, str]]] = {}
    # Build per-dim status across all commits
    dim_status: dict[str, str] = {}
    for dim in DIM_ORDER:
        items = dim_findings.get(dim, [])
        worst = "PASS"
        for f in items:
            outc = f.get("outcome", "")
            if "FAIL" in outc:
                worst = "BLOCKED"
                break
            elif "GAP" in outc or f.get("basis") == "EVIDENCE_GAP":
                if worst not in ("BLOCKED",):
                    worst = "GAP" if f.get("severity") in ("CRITICAL", "MAJOR") else "CONDITIONAL"
        dim_status[dim] = "PASS" if not items else worst

    # For each commit, derive comments from related findings
    commits_data = per_commit_findings

    for sha, cmt in commits_data.items():
        assessments[sha] = {}
        for dim in DIM_ORDER:
            items = cmt.get(dim, [])
            if not items:
                assessments[sha][dim] = ("\u2014", "No findings for this dimension.")
                continue
            worst = "PASS"
            comments: list[str] = []
            for f in items:
                fid = f.get("id", "?")
                sev = f.get("severity", "")
                outcome = f.get("outcome", "")
                title = f.get("title", "")
                if "FAIL" in outcome:
                    worst = "BLOCKED"
                elif sev == "CRITICAL":
                    worst = "GAP"
                elif worst not in ("BLOCKED", "GAP") and sev == "MAJOR":
                    worst = "CONDITIONAL"
                comments.append(f"[{sev}] {fid}: {title}")

            assessments[sha][dim] = (worst, " | ".join(comments[:2]))
    return assessments


# ── MD Writer ───────────────────────────────────────────────────

def _write_per_commit_md(
    md_path: Path, repo: str, role: str,
    bs: str, as_: str, ts: str, overall: str,
    sev_c: dict[str, int], all_f: list[dict],
    commits_raw: list[dict],
    assessments: dict[str, dict[str, tuple[str, str]]],
    jira_issues: list[dict],
) -> None:
    """Write the per-commit review summary as Markdown."""
    lines: list[str] = []
    a = lines.append

    a(f"# {repo} Code Review — Per-Commit Summary")
    a("")
    a("## Review Identity")
    a("")
    a("| Field | Value |")
    a("|---|---|")
    a(f"| Repository | {repo} |")
    a(f"| Review Range | `{bs[:12]}..{as_[:12]}` |")
    a(f"| Role | {role} |")
    a(f"| Overall Outcome | **{overall}** |")
    a(f"| Generated | {ts} |")
    a(f"| Total Findings | {len(all_f)} across {len(DIM_ORDER)} dimensions, {len(commits_raw)} commits |")
    a(f"| Severity | C={sev_c.get('CRITICAL',0)} M={sev_c.get('MAJOR',0)} m={sev_c.get('MINOR',0)} |")
    a("")

    # LEGEND
    a("## Legend")
    a("")
    a("| Status | Meaning |")
    a("|---|---|")
    a("| **BLOCKED** | Must fix before merge |")
    a("| **CONDITIONAL** | Corrections/unknowns remain |")
    a("| **GAP** | Missing required evidence |")
    a("| **PASS** | Supported by evidence |")
    a("| **N/A** | Not applicable |")
    a("")

    # Per-Commit Detail
    a("## Per-Commit Dimension Summary")
    a("")
    for c in commits_raw:
        sha = c.get("sha", "")[:12] if isinstance(c.get("sha"), str) else "?"
        data = assessments.get(sha, {})
        if not data:
            continue

        a(f"### Commit {sha} — {c.get('author','')} — {c.get('subject','')[:80]}")
        a("")
        jk = c.get("jira_keys", [])
        a(f"**Jira**: {', '.join(jk) if jk else '—'}")
        a("")
        a("| Dimension | Status | Key Issues / Comments |")
        a("|---|---|---|")
        for dim in DIM_ORDER:
            status, comment = data.get(dim, ("—", ""))
            a(f"| **{DIM_LABELS.get(dim, dim)}** | {status} | {comment} |")
        a("")

    # Cross-Commit Roll-Up
    a("## Cross-Commit Roll-Up")
    a("")
    hdr_cells = "| Dimension | " + " | ".join([c.get("sha", "")[:12] if isinstance(c.get("sha"), str) else "?" for c in commits_raw]) + " |"
    sep = "|---|" + "|".join(["---"] * len(commits_raw)) + "|"
    a(hdr_cells)
    a(sep)
    for dim in DIM_ORDER:
        vals = []
        for c in commits_raw:
            sha = c.get("sha", "")[:12] if isinstance(c.get("sha"), str) else "?"
            stat = assessments.get(sha, {}).get(dim, ("—", ""))[0]
            vals.append(stat)
        a(f"| **{DIM_LABELS.get(dim, dim)}** | " + " | ".join(vals) + " |")
    a("")

    # Jira Status
    a("## Jira Issue Status")
    a("")
    if jira_issues:
        a("| Key | Type | Status | Summary | Priority |")
        a("|---|---|---|---|---|")
        for iss in jira_issues:
            a(f"| {iss.get('key','')} | {iss.get('issue_type', iss.get('type',''))} | {iss.get('status','')} | {iss.get('summary','')} | {iss.get('priority','')} |")
    else:
        a("(Jira issues collected during Gate 2)")
    a("")

    a("---")
    a("")
    a(f"*Generated {ts} by Code Review Agent*")
    a("*Technical advice only — not a merge decision, release gate, or certification.*")

    with open(md_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def make_report(evidence_root: Path, output_path: Path) -> None:
    ev = evidence_root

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
    commits_raw: list[dict] = []
    ac = gf.get("after_commit")
    if isinstance(ac, dict):
        commits_raw.append(ac)
    for c in gf.get("commits_between", []):
        if isinstance(c, dict) and c.get("sha") != (ac or {}).get("sha"):
            commits_raw.append(c)

    # Group findings per-commit
    per_commit: dict[str, dict[str, list[dict]]] = {}
    for c in commits_raw:
        sha = c.get("sha", "")[:12] if isinstance(c.get("sha"), str) else "?"
        per_commit[sha] = {dim: [] for dim in DIM_ORDER}
    # Assign each finding to its related commits
    for f in all_f:
        rshas = f.get("related_shas", [])
        if not rshas:
            # Assign to the first commit as a default
            if commits_raw:
                first_sha = commits_raw[0].get("sha", "")[:12] if isinstance(commits_raw[0].get("sha"), str) else ""
                if first_sha:
                    if first_sha not in per_commit:
                        per_commit[first_sha] = {dim: [] for dim in DIM_ORDER}
                    per_commit[first_sha][f.get("_dim", "")].append(f)
        else:
            for rsha in rshas:
                short = rsha[:12]
                if short not in per_commit:
                    per_commit[short] = {dim: [] for dim in DIM_ORDER}
                per_commit[short][f.get("_dim", "")].append(f)

    assessments = derive_dim_assessments(dim_f, per_commit)

    # Metadata
    repo = manifest.get("repository", "Unknown")
    role = manifest.get("review_role", "Developer")
    bs = manifest.get("before_sha", "")
    as_ = manifest.get("after_sha", "")
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    # Severity counts
    sev_c = {"CRITICAL": 0, "MAJOR": 0, "MINOR": 0}
    for f in all_f:
        s = f.get("severity", "")
        sev_c[s] = sev_c.get(s, 0) + 1

    overall = "PASS"
    if sev_c["CRITICAL"] > 0:
        overall = "BLOCKED"
    elif sev_c["MAJOR"] > 0:
        overall = "CONDITIONAL"

    # ── Build DOCX ────────────────────────────────────────
    doc = Document()

    section = doc.sections[0]
    section.page_width = Cm(29.7)
    section.page_height = Cm(21.0)
    section.left_margin = Cm(1.0)
    section.right_margin = Cm(1.0)
    section.top_margin = Cm(1.0)
    section.bottom_margin = Cm(1.0)

    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(9)

    # TITLE
    t = doc.add_heading(f"{repo} Code Review \u2014 Per-Commit Summary", level=0)
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER

    mt = doc.add_table(rows=6, cols=2, style="Light Grid Accent 1")
    for i, (k, v) in enumerate([
        ("Repository", repo),
        ("Review Range", f"{bs[:12]}..{as_[:12]}"),
        ("Review Role", role),
        ("Overall Outcome", overall),
        ("Generated", ts),
        ("Total Findings", f"{len(all_f)} findings across {len(DIM_ORDER)} dimensions, {len(commits_raw)} commits"),
    ]):
        _txt(mt.rows[i].cells[0], k, bold=True, size=9)
        _txt(mt.rows[i].cells[1], v, size=9)
    doc.add_paragraph("")

    # LEGEND
    doc.add_heading("Legend", level=2)
    legend = doc.add_table(rows=1, cols=5, style="Light Grid Accent 1")
    for j, (label, bg, desc) in enumerate([
        ("BLOCKED", BLOCK_BG, "Must fix before merge"),
        ("CONDITIONAL", COND_BG, "Corrections/unknowns remain"),
        ("GAP", GAP_BG, "Missing required evidence"),
        ("PASS", PASS_BG, "Supported by evidence"),
        ("N/A", NA_BG, "Not applicable"),
    ]):
        cell = legend.rows[0].cells[j]
        _bg(cell, bg)
        _txt(cell, f"{label}\n{desc}", bold=True, size=7)
    doc.add_paragraph("")

    # ── PER-COMMIT DIMENSION MATRIX ──────────────────────
    doc.add_heading("Per-Commit Dimension Summary", level=1)

    for c in commits_raw:
        sha = c.get("sha", "")[:12] if isinstance(c.get("sha"), str) else "?"
        data = assessments.get(sha, {})
        if not data:
            continue

        hdr = doc.add_heading(
            f"Commit {sha} \u2014 {c.get('author','')} \u2014 {c.get('subject','')[:80]}",
            level=2,
        )
        jk = c.get("jira_keys", [])
        doc.add_paragraph(f"Jira: {', '.join(jk) if jk else '\u2014'}")

        tbl = doc.add_table(rows=len(DIM_ORDER) + 1, cols=3, style="Table Grid")
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER

        for row in tbl.rows:
            row.cells[0].width = Cm(3.5)
            row.cells[1].width = Cm(2.5)
            row.cells[2].width = Cm(20.5)

        hdr_cells = tbl.rows[0].cells
        for j, label in enumerate(["Dimension", "Status", "Key Issues / Comments"]):
            _bg(hdr_cells[j], HDR_BG)
            _hdr(hdr_cells[j], label, size=9)

        for i, dim in enumerate(DIM_ORDER):
            status, comment = data.get(dim, ("\u2014", ""))
            row = tbl.rows[i + 1]
            _txt(row.cells[0], DIM_LABELS.get(dim, dim), bold=True, size=8)
            _txt(row.cells[1], status, bold=True, size=8)
            _bg(row.cells[1], STATUS_BG.get(status, "FFFFFF"))
            if status in ("BLOCKED", "GAP"):
                _txt(row.cells[1], status, bold=True, size=8, color="C0392B")
            _txt(row.cells[2], comment, size=7)

        doc.add_paragraph("")

    # ── CROSS-COMMIT ROLL-UP ──────────────────────────────
    doc.add_heading("Cross-Commit Roll-Up", level=1)

    ru = doc.add_table(rows=len(DIM_ORDER) + 1, cols=len(commits_raw) + 1, style="Table Grid")
    ru_hdr = ru.rows[0].cells
    _bg(ru_hdr[0], HDR_BG); _hdr(ru_hdr[0], "Dimension", 9)
    for j, c in enumerate(commits_raw):
        sha = c.get("sha", "")[:12] if isinstance(c.get("sha"), str) else "?"
        _bg(ru_hdr[1 + j], HDR_BG); _hdr(ru_hdr[1 + j], sha, 9)

    for i, dim in enumerate(DIM_ORDER):
        row = ru.rows[i + 1].cells
        _txt(row[0], DIM_LABELS.get(dim, dim), bold=True, size=8)
        for j, c in enumerate(commits_raw):
            sha = c.get("sha", "")[:12] if isinstance(c.get("sha"), str) else "?"
            stat = assessments.get(sha, {}).get(dim, ("\u2014", ""))[0]
            _txt(row[1 + j], stat, bold=True, size=8)
            _bg(row[1 + j], STATUS_BG.get(stat, "FFFFFF"))
            if stat in ("BLOCKED", "GAP"):
                _txt(row[1 + j], stat, bold=True, size=8, color="C0392B")
    doc.add_paragraph("")

    # ── JIRA STATUS ──────────────────────────────────────
    doc.add_heading("Jira Issue Status", level=1)
    jira_issues = _extract_jira_issues(ev, jr)
    if jira_issues:
        jt = doc.add_table(rows=len(jira_issues) + 1, cols=5, style="Table Grid")
        jh = jt.rows[0].cells
        for j, label in enumerate(["Key", "Type", "Status", "Summary", "Priority"]):
            _bg(jh[j], HDR_BG); _hdr(jh[j], label, 9)
        for i, iss in enumerate(jira_issues):
            rc = jt.rows[i + 1].cells
            _txt(rc[0], iss.get("key", ""), bold=True, size=8)
            _txt(rc[1], iss.get("issue_type", iss.get("type", "")), size=8)
            _txt(rc[2], iss.get("status", ""), size=8)
            _txt(rc[3], iss.get("summary", ""), size=7)
            _txt(rc[4], iss.get("priority", ""), size=8)
    else:
        doc.add_paragraph("(Jira issues collected during Gate 2)")

    # FOOTER
    doc.add_paragraph("")
    fp = doc.add_paragraph()
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fr = fp.add_run(
        "Technical advice only \u2014 not a merge decision, release gate, or certification. "
        "Generated by Code Review Agent."
    )
    fr.italic = True; fr.font.size = Pt(8)

    # ── Write MD FIRST (before DOCX, so MD still works if DOCX is locked) ──
    md_path = output_path.with_suffix(".md")
    _write_per_commit_md(
        md_path, repo, role, bs, as_, ts, overall,
        sev_c, all_f, commits_raw, assessments, jira_issues,
    )
    print(f"Per-commit MD  : {md_path}")

    doc.save(str(output_path))
    print(f"Per-commit DOCX: {output_path}")


def main():
    p = argparse.ArgumentParser(description="Generate per-commit per-dimension DOCX.")
    p.add_argument("--evidence-root", required=True)
    p.add_argument("--output-root", required=True)
    a = p.parse_args()
    out_dir = Path(a.output_root)
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest = _load(Path(a.evidence_root) / "evidence-manifest.json")
    repo = manifest.get("repository", "Unknown")
    output = out_dir / f"{repo}_Per_Commit_Review_Summary.docx"
    make_report(Path(a.evidence_root), output)


if __name__ == "__main__":
    main()