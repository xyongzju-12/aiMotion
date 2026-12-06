---
name: techpan
description: Extract the Tecno Card Motion PPTX layout and create or revise four-region technology cards. Use for Techpan/Tecno Card deliverables, including FPGA servo current-loop cards; pair each card with evidence and a focused technical plan when requested.
license: Proprietary. All rights reserved.
---

# Techpan — Tecno Card Motion

Use this directory as the maintained source. `.aiMotion/skill/techpan` is a compatibility entrypoint.

## Layout contract

The original PPTX and the user's 2026-09-20 clarification agree:

| Region | Exact heading | Content |
|---|---|---|
| Upper left | Technology description | Implementation mechanism and qualified targets |
| Lower left | Potential applications in BU/LoB offer | Product variants and applications mapped to the offer |
| Upper right | Implementation diagram | Signal/control/data flow; original template has no required heading |
| Lower right | Potential positive impacts on the offer | Customer and Schneider Electric benefits as **subsections** |

Applications and impacts are separate regions. Customer benefits are not a fifth region. Keep the original 10 × 5.625 inch format, green headers and white background; allow internal spacing changes for readability. Read [the template guide](references/techpan-template-guide.md) for coordinates and input syntax.

## Workflow

1. **Extract before interpreting.** Read source shapes, tables, groups, notes and important images. Use `scripts/extract_techpan.py` for this template family. It records source geometry, source text and missing content; an empty source region remains empty. Inspect important diagrams visually. Source extraction: [Tecno Card Motion](../../work/extracted/Tecno_Card_Motion_PartX_extracted.md).
2. **Select one card.** Use [the card index](references/techpan-card-content.md). For Card 1 read [the slide content](references/card1-fpga-platform-content.md) and [the FPGA current-loop plan](references/card1-fpga-current-loop-plan.md). For Card 2 read [the slide content](references/card2-multi-axis-platform-content.md) and [the multi-axis/common-DC-bus plan](references/card2-multi-axis-platform-plan.md). For Card 3 read [the slide content](references/card3-ai-tuning-content.md) and [the model-size-neutral AI tuning plan](references/card3-ai-tuning-plan.md). Cards 4–5 await redesign. Reconcile user edits in existing PPTX files before regenerating any selected card.
3. **Write the four regions.** Keep the card brief; put equations, budgets, alternatives, risks and validation in the technical plan or notes. Distinguish targets, proposed choices and verified results. A source slide proves a proposal exists, not measured performance. Leave unknown benefits unquantified.
4. **Generate.** The Python generator reads the maintained Markdown format and creates editable native PowerPoint blocks/arrows or inserts a local diagram image. It reconstructs the four-region layout using the template dimensions; it does not clone all source decoration. No network renderer is needed. Migrate old combined Applications & Impacts Markdown explicitly.
5. **Verify.** Check mapping, card count, complete diagram, source/target labels and relationships. Render with PowerPoint or LibreOffice, inspect clipping/overflow, and revise. Structural validation is not visual acceptance. Follow the available PPTX workflow for independent visual review of substantial changes.

## Commands

Run from the repository root using Python with `python-pptx`:

```powershell
.venv/Scripts/python.exe .aiMotion/agent/motion_plan_agent/skills/techpan/scripts/extract_techpan.py --template ".aiMotion/agent/motion_plan_agent/work/Tecno Card Motion_partX.pptx" --output ".aiMotion/agent/motion_plan_agent/work/extracted/Tecno_Card_Motion_PartX_extracted.md"

.venv/Scripts/python.exe .aiMotion/agent/motion_plan_agent/skills/techpan/scripts/generate_techpan.py --template ".aiMotion/agent/motion_plan_agent/work/Tecno Card Motion_partX.pptx" --content ".aiMotion/agent/motion_plan_agent/skills/techpan/references/card1-fpga-platform-content.md" --card 1 --output ".aiMotion/agent/motion_plan_agent/work/card1_fpga_current_loop/Card1_FPGA_Current_Loop.pptx"

powershell -NoProfile -ExecutionPolicy Bypass -File .aiMotion/agent/motion_plan_agent/skills/techpan/scripts/render_powerpoint.ps1 -InputPath ".aiMotion/agent/motion_plan_agent/work/card1_fpga_current_loop/Card1_FPGA_Current_Loop.pptx" -OutputDirectory ".aiMotion/agent/motion_plan_agent/work/card1_fpga_current_loop/rendered"
```

PowerPoint rendering requires an available Windows desktop/COM session. If unavailable use another installed renderer; actual visual inspection is required before claiming visual acceptance.

## Card 1 engineering rules

- Focus on acquisition/alignment → Clarke/Park → d/q PI and feedforward → vector limiting/anti-windup → inverse Park/SVPWM → synchronized PWM.
- Distinguish calculation latency, loop update rate, PWM rate and measured current-loop bandwidth; keep speed-loop bandwidth separate.
- Budget ADC/ΔΣ filter delay, angle age, FPGA pipeline, shadow-register commit and actuator delay.
- Define numeric scaling, saturation, atomic parameter transfer, stale-command handling, reset and trip/rearm behavior.
- The current user baseline selects floating-point control, ΔΣ acquisition plus Encoder, and filtering. Establish the floating-point format and filter design with evidence; keep fixed-point and SAR as explicitly labelled alternatives. Evaluate replicated versus time-shared arithmetic against each axis deadline.
- A hardware PWM trip is protection; it does not prove STO/SIL certification.
- Do not claim unlimited axes, zero latency, universal FPGA superiority, cost percentages or achieved bandwidth.

## Card 2 engineering rules

- Extend Card 1 with independent per-axis current-loop state, acquisition, angle alignment, filtering, limits and synchronized PWM commit. Budget resources and worst-case timing with all axes active.
- Distinguish FPGA parallel loops within an axis module from communication/synchronization across modules; do not put the fast current-loop feedback path across the fieldbus by implication.
- Connect inverter units in parallel on the DC side. This is not motor-phase output paralleling. Identify module boundaries and shared versus per-axis functions.
- Draw control, synchronization and power paths distinctly. Show two-way energy exchange between inverters and the DC bus; grid regeneration requires an explicitly selected regenerative front end.
- Address simultaneous regeneration, bus energy/capacitance, precharge, braking/regeneration, discharge and branch-fault behavior. Energy reuse depends on the motion profile; do not promise quantified savings without data.
- Define module power/logic interfaces, startup/shutdown, group-command epochs and fault response. Modularity does not imply hot swapping or certified functional safety.
- Stage validation from two concurrent loops to a loaded shared bus and then multiple synchronized modules. Maximum axes, power ratings, timing and cost remain targets until verified.

## Card 3 engineering rules

- Compare board models, host LLMs, classical identification/optimization and hybrids against the same targets and experiment budgets. Choose by total tuning time, measured control performance and autonomous completion; model size does not establish superiority.
- Inspect the source RBF diagram, including image labels. Distinguish source facts, the user's board-deployment premise and proposed extensions; network size, loss, training location and proven gains are not supplied by the two-slide reference.
- Use reference, measured response, actual control effort and operating context. Score tracking against the original command so command filtering or slowing the trajectory cannot conceal degraded performance.
- Separate real-time servo execution, board inference/adaptation, host numerical optimization and LLM task planning. Route all candidates through the same unit-aware parameter/experiment checks, atomic update, monitoring and recovery mechanism.
- Treat executable parameter rules, retrieved examples and model fine-tuning as separate knowledge mechanisms. Keep versions and applicability conditions; test whether each adds value.
- Require strong non-LLM baselines, component ablation, held-out machines/loads/trajectories and measured resource use. Distinguish inference speed from end-to-end tuning time and successful explanation from successful autonomous tuning.
- Parameter bounds and probabilistic search constraints do not by themselves prove closed-loop stability. Online weight updates and time-varying gain scheduling need separate validation from fixed-parameter tuning.

## Delivery

Provide maintained content, editable PPTX, rendered preview/PDF, the requested technical plan, and validation results. Modify only the selected card unless asked to expand scope.
