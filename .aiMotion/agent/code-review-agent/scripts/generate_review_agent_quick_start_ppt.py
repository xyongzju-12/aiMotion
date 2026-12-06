#!/usr/bin/env python3
"""Generate the Chinese Code Review Agent quick-start presentation."""

from __future__ import annotations

import argparse
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


SCRIPT_DIR = Path(__file__).resolve().parent
AGENT_DIR = SCRIPT_DIR.parent
DEFAULT_OUTPUT = AGENT_DIR / "references" / "Code_Review_Agent_Quick_Start_zh-CN.pptx"

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

NAVY = RGBColor(14, 27, 43)
NAVY_2 = RGBColor(23, 43, 64)
GREEN = RGBColor(61, 185, 126)
GREEN_DARK = RGBColor(34, 137, 91)
CYAN = RGBColor(68, 180, 214)
AMBER = RGBColor(245, 177, 66)
RED = RGBColor(229, 93, 93)
WHITE = RGBColor(247, 250, 252)
MUTED = RGBColor(176, 192, 207)
INK = RGBColor(30, 43, 54)
LIGHT = RGBColor(239, 245, 248)
MID = RGBColor(205, 219, 228)

FONT = "Microsoft YaHei"
MONO = "Cascadia Mono"


def set_background(slide, color=NAVY):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def set_run(run, size, color, bold=False, font=FONT):
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color


def add_text(slide, text, x, y, w, h, size=20, color=WHITE, bold=False,
             align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, font=FONT,
             margin=0.04, line_spacing=1.05):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = Inches(margin)
    frame.margin_right = Inches(margin)
    frame.margin_top = Inches(margin)
    frame.margin_bottom = Inches(margin)
    frame.vertical_anchor = valign
    paragraph = frame.paragraphs[0]
    paragraph.alignment = align
    paragraph.line_spacing = line_spacing
    run = paragraph.add_run()
    run.text = text
    set_run(run, size, color, bold, font)
    return box


def add_rich_lines(slide, lines, x, y, w, h, size=18, color=INK,
                   bullet=False, spacing=7, font=FONT):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = Inches(0.12)
    frame.margin_right = Inches(0.08)
    frame.margin_top = Inches(0.08)
    frame.margin_bottom = Inches(0.06)
    for index, item in enumerate(lines):
        text, item_color, is_bold = item
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.text = text
        paragraph.level = 0
        paragraph.space_after = Pt(spacing)
        paragraph.line_spacing = 1.05
        if bullet:
            paragraph.text = "•  " + paragraph.text
        for run in paragraph.runs:
            set_run(run, size, item_color or color, is_bold, font)
    return box


def add_box(slide, x, y, w, h, fill=WHITE, line=None, radius=True):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.color.rgb = line or fill
    return shape


def add_card(slide, title, body, x, y, w, h, accent=GREEN, number=None):
    add_box(slide, x, y, w, h, WHITE, MID)
    add_box(slide, x, y, 0.08, h, accent, accent, radius=False)
    if number is not None:
        add_box(slide, x + 0.25, y + 0.28, 0.58, 0.58, accent, accent)
        add_text(slide, str(number), x + 0.25, y + 0.27, 0.58, 0.56,
                 17, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        title_x = x + 1.0
        title_w = w - 1.25
    else:
        title_x = x + 0.3
        title_w = w - 0.55
    add_text(slide, title, title_x, y + 0.2, title_w, 0.45, 18, INK, True)
    add_text(slide, body, x + 0.3, y + 0.78, w - 0.55, h - 0.95, 13.5, RGBColor(73, 91, 105))


def add_header(slide, title, section):
    add_text(slide, section.upper(), 0.65, 0.32, 3.6, 0.3, 10, GREEN, True)
    add_text(slide, title, 0.65, 0.72, 12.0, 0.6, 27, WHITE, True)
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.65), Inches(1.4), Inches(1.05), Inches(0.05))
    line.fill.solid()
    line.fill.fore_color.rgb = GREEN
    line.line.color.rgb = GREEN


def add_footer(slide, page):
    add_text(slide, "LXM18H · Code Review Agent", 0.65, 7.12, 5.0, 0.2, 8.5, MUTED)
    add_text(slide, f"{page:02d}", 12.1, 7.08, 0.55, 0.25, 9, MUTED, True, PP_ALIGN.RIGHT)


def add_code(slide, text, x, y, w, h, size=11.5):
    add_box(slide, x, y, w, h, RGBColor(8, 18, 30), RGBColor(65, 88, 106), radius=True)
    return add_text(slide, text, x + 0.2, y + 0.16, w - 0.4, h - 0.3,
                    size, RGBColor(210, 238, 225), False, font=MONO, margin=0.02,
                    line_spacing=0.94)


def add_arrow(slide, x1, y1, x2, y2, color=GREEN):
    line = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2)
    )
    line.line.color.rgb = color
    line.line.width = Pt(2.2)
    line.line.end_arrowhead = True
    return line


def add_pill(slide, text, x, y, w, color=GREEN):
    add_box(slide, x, y, w, 0.38, color, color)
    add_text(slide, text, x, y + 0.005, w, 0.34, 10, WHITE, True,
             PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)


def build_presentation() -> Presentation:
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    blank = prs.slide_layouts[6]

    # 1 — Cover
    slide = prs.slides.add_slide(blank)
    set_background(slide)
    add_box(slide, 0.0, 0.0, 0.18, 7.5, GREEN, GREEN, radius=False)
    add_pill(slide, "TEAM QUICK START", 0.82, 0.72, 1.75)
    add_text(slide, "Code Review Agent", 0.82, 1.55, 8.9, 0.85, 36, WHITE, True)
    add_text(slide, "基本使用方法", 0.82, 2.4, 7.4, 0.65, 27, GREEN, True)
    add_text(slide, "从两个确定 Git 版本出发，生成可追溯证据并形成技术 Review 建议",
             0.82, 3.3, 8.8, 0.7, 18, MUTED)
    add_box(slide, 9.85, 1.15, 2.45, 4.55, NAVY_2, RGBColor(65, 88, 106))
    for idx, label in enumerate(("SHA", "JIRA", "RULES", "FINDINGS")):
        color = (GREEN, CYAN, AMBER, RED)[idx]
        add_pill(slide, label, 10.35, 1.7 + idx * 0.88, 1.45, color)
        if idx < 3:
            add_arrow(slide, 11.08, 2.1 + idx * 0.88, 11.08, 2.45 + idx * 0.88, MUTED)
    add_text(slide, "技术建议 ≠ Merge / Release / Safety Approval",
             0.82, 6.25, 9.0, 0.4, 13, AMBER, True)
    add_footer(slide, 1)

    # 2 — Macro methodology
    slide = prs.slides.add_slide(blank)
    set_background(slide)
    add_header(slide, "Review Methodology — Evidence-driven Engineering", "00 · METHODOLOGY")
    add_text(slide, "打通需求系统、Agent 平台与程序仓库，形成基于固定证据的 Review 闭环",
             0.7, 1.58, 11.9, 0.42, 15, MUTED)

    # Jira evidence source
    add_box(slide, 0.72, 2.3, 3.05, 2.55, NAVY_2, CYAN)
    add_pill(slide, "REQUIREMENT", 1.38, 2.58, 1.72, CYAN)
    add_text(slide, "Jira", 1.0, 3.15, 2.5, 0.55, 27, WHITE, True,
             PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    add_text(slide, "需求 · 验收条件\ncomments · attachments",
             1.0, 3.82, 2.5, 0.62, 12.5, MUTED, False, PP_ALIGN.CENTER)

    # Agent orchestration center
    add_box(slide, 5.02, 2.12, 3.28, 2.92, NAVY_2, GREEN)
    add_pill(slide, "ORCHESTRATION", 5.72, 2.42, 1.88, GREEN)
    add_text(slide, "Review Agent", 5.25, 3.03, 2.82, 0.58, 25, WHITE, True,
             PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    add_text(slide, "GitHub Copilot · Claude Code · Codex",
             5.32, 3.68, 2.68, 0.58, 11.8, MUTED, False, PP_ALIGN.CENTER)
    add_text(slide, "绑定 · 映射 · 分析 · 校验",
             5.37, 4.34, 2.58, 0.34, 12.5, GREEN, True, PP_ALIGN.CENTER)

    # GitHub code source
    add_box(slide, 9.53, 2.3, 3.05, 2.55, NAVY_2, AMBER)
    add_pill(slide, "SOURCE CODE", 10.22, 2.58, 1.68, AMBER)
    add_text(slide, "GitHub", 9.82, 3.15, 2.5, 0.55, 27, WHITE, True,
             PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    add_text(slide, "before / after SHA\ndiff · commits · tests",
             9.82, 3.82, 2.5, 0.62, 12.5, MUTED, False, PP_ALIGN.CENTER)

    flow_arrow = slide.shapes.add_shape(
        MSO_SHAPE.RIGHT_ARROW, Inches(3.78), Inches(3.45), Inches(1.1), Inches(0.24)
    )
    flow_arrow.fill.solid()
    flow_arrow.fill.fore_color.rgb = CYAN
    flow_arrow.line.color.rgb = CYAN
    add_text(slide, "需求证据", 3.88, 3.18, 0.9, 0.28, 10.5, CYAN, True, PP_ALIGN.CENTER)
    flow_arrow = slide.shapes.add_shape(
        MSO_SHAPE.LEFT_ARROW, Inches(8.43), Inches(3.45), Inches(1.1), Inches(0.24)
    )
    flow_arrow.fill.solid()
    flow_arrow.fill.fore_color.rgb = AMBER
    flow_arrow.line.color.rgb = AMBER
    add_text(slide, "代码证据", 8.53, 3.18, 0.88, 0.28, 10.5, AMBER, True, PP_ALIGN.CENTER)

    add_box(slide, 1.12, 5.48, 11.1, 0.92, RGBColor(10, 37, 51), GREEN)
    add_text(slide, "Jira 意图 × 固定 SHA 实现",
             1.38, 5.72, 3.05, 0.36, 15, WHITE, True, PP_ALIGN.CENTER)
    add_arrow(slide, 4.62, 5.94, 5.32, 5.94, GREEN)
    add_text(slide, "可追溯 Findings · 明确责任人 · 可复现技术报告",
             5.52, 5.68, 6.3, 0.42, 15, GREEN, True, PP_ALIGN.CENTER)
    add_footer(slide, 2)

    # 3 — Activation prompt
    slide = prs.slides.add_slide(blank)
    set_background(slide)
    add_header(slide, "如何激活 Code Review Agent", "00 · INVOCATION")
    add_text(slide, "在 Copilot / Codex / Claude 对话中直接输入：",
             0.72, 1.7, 6.2, 0.38, 16, GREEN, True)
    add_code(slide,
             "Code Review Test: 你是一位 Code Review 专家，\n"
             "请使用 C:\\Workspace\\LXM18H_Local\\.aiMotion\\agent\\code-review-agent。\n\n"
             "接下来需要 Review 的工作仓库为：\n"
             "C:\\Workspace\\Github\\LXM18H\n\n"
             "before_sha: 6ad5846bc5662524d9e0c7f3466e7b595c20b0f4\n"
             "after_sha:  3007c146014bf67700c846fe8d05f0175952c469\n\n"
             "请按照 Agent 流程进行 Review。",
             0.7, 2.15, 8.15, 3.95, 11.2)
    add_box(slide, 9.15, 1.7, 3.45, 4.4, WHITE, MID)
    add_text(slide, "建议同时提供", 9.48, 2.03, 2.7, 0.4, 18, INK, True)
    add_rich_lines(slide, [
        ("repository：LXM18H", INK, True),
        ("before_ref / after_ref", INK, False),
        ("每完成一步先汇报", INK, False),
        ("不修改产品源代码", GREEN_DARK, True),
    ], 9.38, 2.62, 2.85, 2.25, 14.5, INK, bullet=True, spacing=9)
    add_text(slide, "只有 SHA 而缺少 ref 时，\nAgent 应请求补充，不自行猜测。",
             9.5, 5.15, 2.75, 0.68, 12, RGBColor(73, 91, 105), True)
    add_footer(slide, 3)

    # 4 — Purpose
    slide = prs.slides.add_slide(blank)
    set_background(slide)
    add_header(slide, "Agent 做什么？", "01 · 定位")
    add_card(slide, "固定输入", "repository + before/after ref\n推荐同时固定完整 40 位 SHA", 0.7, 1.8, 3.85, 2.05, GREEN, 1)
    add_card(slide, "建立证据", "不可变 worktree、完整 commit range、Jira fields/comments/attachments", 4.75, 1.8, 3.85, 2.05, CYAN, 2)
    add_card(slide, "聚焦 Review", "功能映射后执行 requirements、logic、architecture、standards、tests、safety routing", 8.8, 1.8, 3.85, 2.05, AMBER, 3)
    add_box(slide, 0.7, 4.25, 11.95, 1.65, NAVY_2, RGBColor(65, 88, 106))
    add_text(slide, "输出边界", 1.0, 4.55, 1.7, 0.4, 17, GREEN, True)
    add_text(slide, "生成可复现的技术发现、证据和修正建议；不代替工程师做合并、发布、风险接受或安全认证决定。",
             2.6, 4.48, 9.35, 0.8, 18, WHITE, True)
    add_footer(slide, 4)

    # 5 — Workflow
    slide = prs.slides.add_slide(blank)
    set_background(slide)
    add_header(slide, "端到端 Review 流程", "02 · 全景")
    labels = [
        ("0", "环境与规则"), ("1", "SHA 快照"), ("2", "Commit 范围"),
        ("3", "Jira 证据"), ("4", "Evidence"), ("5–6", "专项 Review"),
        ("7", "校验与汇总"),
    ]
    start_x, y, width, gap = 0.62, 2.35, 1.55, 0.25
    for idx, (num, label) in enumerate(labels):
        x = start_x + idx * (width + gap)
        color = GREEN if idx in (0, 6) else (CYAN if idx in (2, 3) else AMBER)
        add_box(slide, x, y, width, 1.55, NAVY_2, color)
        add_pill(slide, num, x + 0.43, y + 0.25, 0.68, color)
        add_text(slide, label, x + 0.08, y + 0.9, width - 0.16, 0.38,
                 12.5, WHITE, True, PP_ALIGN.CENTER)
        if idx < len(labels) - 1:
            add_arrow(slide, x + width + 0.03, y + 0.78, x + width + gap - 0.03, y + 0.78, MUTED)
    add_text(slide, "核心门禁", 0.72, 4.55, 1.4, 0.35, 15, GREEN, True)
    add_rich_lines(slide, [
        ("before_sha 必须是 after_sha 的祖先", WHITE, True),
        ("所有下游 artifact 必须绑定同一 SHA pair", WHITE, True),
        ("NOT_RUN 是未知，不能被解释为 PASS", WHITE, True),
    ], 2.15, 4.38, 9.9, 1.45, 16, WHITE, bullet=True, spacing=6)
    add_footer(slide, 5)

    # 6 — Inputs and environment
    slide = prs.slides.add_slide(blank)
    set_background(slide)
    add_header(slide, "开始前：准备输入并通过环境门禁", "03 · Step 0")
    add_box(slide, 0.7, 1.75, 4.0, 4.65, WHITE, MID)
    add_text(slide, "必需输入", 1.0, 2.05, 2.0, 0.4, 19, INK, True)
    add_rich_lines(slide, [
        ("repository：LXM18H", INK, True),
        ("before：基线 branch/ref", INK, False),
        ("after：候选 branch/ref", INK, False),
        ("before_sha / after_sha：推荐完整 40 位", GREEN_DARK, True),
    ], 0.95, 2.62, 3.35, 2.1, 16, INK, bullet=True, spacing=8)
    add_text(slide, "前提：Jira 已创建，且范围内每个\ncommit message 都包含相关 Jira key",
             1.0, 5.12, 3.35, 0.85, 12.5, RGBColor(73, 91, 105), True)
    add_text(slide, "离线检查", 5.15, 1.9, 2.0, 0.35, 17, GREEN, True)
    add_code(slide,
             "py .aiMotion\\agent\\code-review-agent\\scripts\\review_env_check.py `\n"
             "  --repository LXM18H",
             5.1, 2.35, 7.55, 1.25, 12)
    add_text(slide, "检查 Jira / PAT / MCP", 5.15, 4.0, 3.1, 0.35, 17, CYAN, True)
    add_code(slide,
             "py .aiMotion\\agent\\code-review-agent\\scripts\\review_env_check.py `\n"
             "  --repository LXM18H --jira",
             5.1, 4.45, 7.55, 1.25, 12)
    add_text(slide, "只有对应 profile 的 PASS 才表示该阶段就绪。", 5.15, 5.95, 6.8, 0.35, 13, AMBER, True)
    add_footer(slide, 6)

    # 7 — Snapshots
    slide = prs.slides.add_slide(blank)
    set_background(slide)
    add_header(slide, "创建不可变 before / after 快照", "04 · Step 1")
    add_code(slide,
             "py .aiMotion\\agent\\code-review-agent\\scripts\\create_review_snapshot.py `\n"
             "  --repository LXM18H --role Developer `\n"
             "  --before main --before-sha <before-sha> `\n"
             "  --after <feature-ref> --after-sha <after-sha>",
             0.7, 1.8, 7.75, 2.4, 12.5)
    add_card(slide, "输出", "LXM18H-review/\n├─ before/ + after/\n├─ review-input.json\n└─ LXM18H-review-out/", 8.75, 1.8, 3.85, 2.4, GREEN)
    add_text(slide, "必须验证", 0.75, 4.7, 1.5, 0.35, 17, GREEN, True)
    add_rich_lines(slide, [
        ("SHA 可从声明 ref 到达，且 before ≠ after", WHITE, True),
        ("git merge-base --is-ancestor before after 成功", WHITE, True),
        ("两个 worktree clean、已注册、未混入本地未提交修改", WHITE, False),
    ], 2.1, 4.48, 10.1, 1.55, 15.5, WHITE, bullet=True, spacing=6)
    add_text(slide, "新 Review 覆盖原目录内容；同一轮后续阶段保留本轮证据。", 0.8, 6.4, 11.7, 0.4, 14, AMBER, True)
    add_footer(slide, 7)

    # 8 — Commit and Jira
    slide = prs.slides.add_slide(blank)
    set_background(slide)
    add_header(slide, "提取完整提交范围并收集 Jira 证据", "05 · Step 2–3")
    add_text(slide, "提交范围", 0.75, 1.75, 2.0, 0.35, 17, GREEN, True)
    add_code(slide,
             "py .aiMotion\\agent\\code-review-agent\\scripts\\extract_commit_jira_refs.py `\n"
             "  --review-input C:\\Workspace\\Github\\LXM18H-review\\review-input.json",
             0.7, 2.2, 12.0, 1.2, 11.5)
    add_text(slide, "Jira 证据", 0.75, 3.8, 2.0, 0.35, 17, CYAN, True)
    add_code(slide,
             "py .aiMotion\\skill\\Jira_mcp\\scripts\\collect_review_with_pat.py `\n"
             "  --review-input C:\\Workspace\\Github\\LXM18H-review\\review-input.json",
             0.7, 4.25, 12.0, 1.2, 11.5)
    add_pill(slide, "before_sha..after_sha", 0.8, 5.85, 2.3, GREEN)
    add_text(slide, "完整范围至少关联一个 Jira key", 3.35, 5.82, 3.8, 0.38, 12.5, WHITE, True)
    add_pill(slide, "PAT 安全", 7.35, 5.85, 1.35, AMBER)
    add_text(slide, "仅隐藏输入 / Credential Manager；禁止进入聊天、命令行和仓库",
             8.9, 5.78, 3.55, 0.65, 12, WHITE, True)
    add_footer(slide, 8)

    # 9 — Evidence and rules
    slide = prs.slides.add_slide(blank)
    set_background(slide)
    add_header(slide, "生成 Evidence，并固化 Review 规则", "06 · Step 4")
    add_code(slide,
             "py .aiMotion\\agent\\code-review-agent\\scripts\\create_review_evidence.py `\n"
             "  --review-input C:\\Workspace\\Github\\LXM18H-review\\review-input.json",
             0.7, 1.75, 12.0, 1.18, 11.5)
    add_box(slide, 0.7, 3.3, 4.15, 2.9, WHITE, MID)
    add_text(slide, "Evidence Package", 1.0, 3.58, 2.6, 0.4, 18, INK, True)
    add_text(slide,
             "evidence-manifest.json\nchanged-files.json / diff.patch\nfacts/*.json\njira-requirements/\nmappings/ / findings/",
             1.0, 4.12, 3.35, 1.65, 14, RGBColor(73, 91, 105), False, font=MONO)
    add_card(slide, "MOD-*", "模块职责、生命周期、所有权、并发与构建边界", 5.15, 3.3, 2.25, 2.9, GREEN)
    add_card(slide, "STD-*", "格式、命名、文档、禁用机制和分析证据", 7.62, 3.3, 2.25, 2.9, CYAN)
    add_card(slide, "SYN-*", "C11/C++17、类型、指针、表达式与预处理边界", 10.08, 3.3, 2.55, 2.9, AMBER)
    add_text(slide, "Catalog 全文和 SHA-256 固化在 facts/standards.json",
             5.2, 6.42, 7.2, 0.34, 12.5, GREEN, True)
    add_footer(slide, 9)

    # 10 — Lanes
    slide = prs.slides.add_slide(blank)
    set_background(slide)
    add_header(slide, "功能映射后执行六维专项 Review", "07 · Step 5–6")
    cards = [
        ("requirements", "需求清晰详细、验收条件、复杂度", GREEN),
        ("design & logic", "设计完整性、需求与代码一致性", CYAN),
        ("architecture", "开发方影响分析、独立追踪遗漏", AMBER),
        ("standards", "MOD / STD / SYN 规则与工具证据", GREEN),
        ("tests", "实际执行与覆盖充分性分别评估", CYAN),
        ("safety routing", "保留独立路由，不给安全结论", AMBER),
    ]
    for idx, (title, body, color) in enumerate(cards):
        row, col = divmod(idx, 3)
        add_card(slide, title, body, 0.7 + col * 4.03, 1.8 + row * 2.25, 3.78, 1.82, color)
    add_text(slide, "Finding = 具体规则/契约 + 精确证据 + 影响 + 修正建议 + 关闭证据",
             0.8, 6.48, 11.7, 0.36, 13.5, WHITE, True, PP_ALIGN.CENTER)
    add_footer(slide, 10)

    # 11 — Validation
    slide = prs.slides.add_slide(blank)
    set_background(slide)
    add_header(slide, "校验 Findings 并生成技术汇总", "08 · Step 7")
    add_code(slide,
             "py .aiMotion\\agent\\code-review-agent\\scripts\\validate_review_findings.py `\n"
             "  --evidence C:\\Workspace\\Github\\LXM18H-review\\review-evidence `\n"
             "  --synthesize",
             0.7, 1.75, 7.8, 1.75, 10.5)
    add_card(slide, "<repo>-review-out/", "technical-review.md\nreview-synthesis.json\nchecklist-results.md", 8.78, 1.75, 3.85, 1.75, GREEN)
    outcomes = [
        ("BLOCKED", "必要身份或证据不足", RED),
        ("FAIL", "存在开放 Critical / Major", RED),
        ("CONDITIONAL", "修正、未知、专项或 Reviewer 记录缺口", AMBER),
        ("PASS_WITHIN_SCOPE", "已执行且有证据的范围内未发现问题", GREEN),
    ]
    for idx, (name, meaning, color) in enumerate(outcomes):
        x = 0.7 + (idx % 2) * 6.05
        y = 4.05 + (idx // 2) * 1.05
        add_pill(slide, name, x, y, 1.9 if name != "PASS_WITHIN_SCOPE" else 2.4, color)
        add_text(slide, meaning, x + (2.05 if name != "PASS_WITHIN_SCOPE" else 2.55), y - 0.02,
                 3.55, 0.42, 12.5, WHITE, True)
    add_text(slide, "所有状态均为技术 Review 结论，不授予 merge / release / safety approval。",
             0.75, 6.35, 11.7, 0.42, 13, AMBER, True, PP_ALIGN.CENTER)
    add_footer(slide, 11)

    # 12 — Checklist
    slide = prs.slides.add_slide(blank)
    set_background(slide)
    add_header(slide, "一次 Review 的最短操作清单", "09 · QUICK CHECK")
    steps = [
        ("01", "范围有 Jira；角色与 refs/SHA 明确"),
        ("02", "环境检查 PASS；规则 catalog PASS"),
        ("03", "创建并验证 before / after 快照"),
        ("04", "提取完整 commit range 与 Jira key"),
        ("05", "收集 Jira 并生成 Evidence Package"),
        ("06", "完成映射、复杂度和五项评估"),
        ("07", "Reviewer 检查记录；校验并输出"),
    ]
    for idx, (num, label) in enumerate(steps):
        col = 0 if idx < 4 else 1
        row = idx if idx < 4 else idx - 4
        x = 0.75 + col * 6.05
        y = 1.72 + row * 1.12
        add_pill(slide, num, x, y, 0.62, GREEN if idx < 4 else CYAN)
        add_text(slide, label, x + 0.85, y - 0.02, 5.0, 0.48, 14.5, WHITE, True)
    add_box(slide, 6.8, 5.28, 5.75, 0.95, NAVY_2, AMBER)
    add_text(slide, "开始时只需告诉 Agent：\n仓库 + before ref/SHA + after ref/SHA",
             7.05, 5.48, 5.2, 0.58, 14, WHITE, True, PP_ALIGN.CENTER)
    add_text(slide, "证据优先 · SHA 固定 · 规则可追溯 · 未执行不算通过",
             0.75, 6.48, 11.7, 0.38, 14, GREEN, True, PP_ALIGN.CENTER)
    add_footer(slide, 12)

    slide = prs.slides.add_slide(blank)
    set_background(slide)
    add_header(slide, "Developer 与 Reviewer", "10 · ROLES")
    add_card(slide, "Developer（默认）", "完成全部基础技术审核\n输出自查与补充验证建议\n不要求已有 Code Review 记录", 0.7, 1.8, 5.85, 2.5, GREEN)
    add_card(slide, "Reviewer", "同样完成全部技术审核\n额外检查完整 commit message\n输出 review-record-coverage.json", 6.8, 1.8, 5.85, 2.5, CYAN)
    add_rich_lines(slide, [
        ("一份明确范围级记录可覆盖多个提交；逐提交识别未覆盖修改。", WHITE, True),
        ("缺少记录继续审核，默认 CONDITIONAL，不因这一项直接 FAIL。", WHITE, True),
        ("其他技术问题导致的 FAIL / BLOCKED 必须保留，不能降级。", WHITE, False),
    ], 0.85, 4.7, 11.6, 1.45, 16, WHITE, bullet=True, spacing=8)
    add_footer(slide, 13)

    slide = prs.slides.add_slide(blank)
    set_background(slide)
    add_header(slide, "统一工作目录与审核证据", "11 · OUTPUT")
    add_code(slide, "LXM18H-review/\n  before/ + after/\n  review_input/\n  review-evidence/\n  tools/ + logs/ + tmp/\n  LXM18H-review-out/", 0.7, 1.8, 5.2, 3.65, 17)
    add_card(slide, "逐项有结论", "PASS / GAP / UNKNOWN / NOT_APPLICABLE\n需求、设计、影响、测试执行、测试覆盖\n记录证据与关闭动作，不能只写无缺陷", 6.2, 1.8, 6.4, 2.05, GREEN)
    add_card(slide, "深度由复杂度与风险决定", "LOW / MEDIUM / HIGH / UNKNOWN\n关键控制路径的小改动也需深入审核\n测试计划、源文件及百分比不能证明执行", 6.2, 4.0, 6.4, 2.05, AMBER)
    add_text(slide, "详细检查项和当前契约：references/review-checklist.md", 0.85, 6.45, 11.6, 0.4, 14, GREEN, True)
    add_footer(slide, 14)

    prs.core_properties.title = "Code Review Agent 基本使用方法"
    prs.core_properties.subject = "LXM18H Code Review Agent 团队快速入门"
    prs.core_properties.author = "LXM18H Motion Control Team"
    prs.core_properties.keywords = "Code Review, LXM18H, Jira, GitHub, Agent, MCP, Evidence, Rules"
    return prs


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="output .pptx path")
    args = parser.parse_args()
    output = Path(args.output).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    presentation = build_presentation()
    presentation.save(output)
    print(f"Generated {len(presentation.slides)} slides: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
