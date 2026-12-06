---
name: safety-sch-analyzer
description: >
  Analyze servo drive functional safety schematic evidence from OrCAD/PST netlist files
  and schematic PDF sources. Use PROACTIVELY when a task involves schematic, netlist,
  PDF, servo drive, STO, functional safety, safety logic, block diagram, Mermaid,
  graph, circuit analysis, safety boundary extraction, DFA/CCF review, FMEDA seeds,
  FTA seeds, or V&V fault-injection inputs.
argument-hint: "Schematic PDF, OrCAD/PST netlist folder, target safety circuit, or safety-analysis objective, e.g. Control_board/netlist_0514 STO path extraction"
user-invocable: true
---

# Safety Schematic Analyzer Skill

## Purpose

Use this skill to extract functional safety design logic from servo drive control-board schematics, especially OrCAD/PST netlist files and schematic PDF evidence. The skill converts low-level net, component, and pin connectivity into reviewable safety logic paths, safety boundary candidates, circuit block diagrams, Mermaid graphs, evidence gaps, DFA/CCF questions, and FMEDA / FTA / V&V seeds.

This skill is an evidence-extraction and visualization layer for the function-safety-agent package. It supports `safety-expert`, `safety-assessor`, and `safety-standard`, but it does not replace design authority, independent assessment, standards interpretation, or certification judgement.

## Use This Skill When

- Analyzing servo drive schematic, netlist, PDF, OrCAD Capture, Allegro, or PST export evidence for functional safety relevance.
- Extracting STO, safety input, safety output, isolation, logic gate, buffer, gate-driver interface, MCU diagnostic, supply, ground, connector, or common-cause relationships from circuit evidence.
- Extracting complete STO diagnostic loops, including test injection, test optocouplers, channel nodes, feedback buffers, MCU digital inputs, MCU interrupt inputs, and MCU analog monitor inputs.
- Turning raw netlist connectivity into a safety logic chain, graph, block diagram, Mermaid diagram, or architecture visualization.
- Confirming whether a netlist-derived safety principle is visually supported by schematic PDF pages, page titles, signal labels, symbols, and notes.
- Preparing safety boundary inputs, FMEDA seed rows, FTA top-event seeds, DFA/CCF question lists, or V&V fault-injection cases.
- Checking whether firmware, MCU diagnostics, communications, maintenance tests, or user-information paths appear coupled to the credited safety path.
- Reviewing `netlist.log` warnings such as ignored no-connect pins, renamed power pins, or other schematic export issues that may affect safety interpretation.

## Do Not Use This Skill When

- The user only needs IEC 61508 / IEC 61800-5-2 / ISO 13849 interpretation without schematic or netlist analysis. Use `safety-standard` instead.
- The user needs design-side corrective action text, SRS updates, FMEDA argumentation, or V&V plan drafting from already-extracted evidence. Use `safety-expert` instead.
- The user needs independent certification-readiness findings from a completed work product. Use `safety-assessor` instead.
- The task requires issuing certification approval, declaring SIL3 / PL e achievement, or confirming Category 3 compliance.
- The task asks for full-board electrical design reverse engineering unrelated to functional safety.

## Input Sources

Load only the evidence needed for the requested analysis. Typical sources include:

| Source | Role in analysis |
|---|---|
| `pstxnet.dat` | Net-to-component-pin connectivity. Treat each `NET_NAME` block as the primary source for connected nodes. |
| `pstxprt.dat` | Expanded part list. Use it for component references, part names, schematic page paths, instance paths, and coordinates. |
| `pstchip.dat` | Library part definitions. Use it for pin names, pin numbers, part body attributes, values, and part numbers. |
| `netlist.log` | Export warnings and tool messages. Review no-connect overrides, pin renames, packaging warnings, and source limitations. |
| Schematic PDF | Human-readable schematic page names, functional blocks, signal labels, notes, block titles, drawing intent, and visual confirmation. |
| `scripts/parse_orcad_pst_netlist.py` | Deterministic parser that converts PST files into JSON graph data before safety analysis and diagram generation. |
| Safety-standard references | Evidence expectations for STO, SIL3 / PL e, Category 3, FMEDA, FTA, DFA/CCF, and V&V readiness. |

When the PDF is unavailable, image extraction is unavailable, or netlist files are incomplete, continue from the available source evidence and mark the affected conclusions as `needs PDF confirmation`, `needs netlist confirmation`, or `missing evidence`.

## Workflow

### 1. Intake

1. Identify the requested target: STO path, safety input, gate-driver inhibit chain, diagnostic path, safety boundary, DFA/CCF review, diagram generation, or evidence-gap analysis.
2. Confirm available input files: netlist connectivity, part list, library parts, schematic PDF, and netlist log.
3. When PST files are available, run `scripts/parse_orcad_pst_netlist.py` to produce a JSON graph before doing manual safety interpretation.
4. Record source limitations, missing files, parsing constraints, and assumptions before drawing conclusions.
5. Define the analysis scope tightly enough to avoid pulling unrelated full-board circuits into the result.

### 2. Source Inventory

1. Classify netlist files by role:
   - `pstxnet.dat`: net to component-pin connection relationship.
   - `pstxprt.dat`: component instance, page path, coordinate, and part name relationship.
   - `pstchip.dat`: library part, pin, body attribute, value, and part-number relationship.
   - `netlist.log`: export warnings, no-connect handling, pin renames, and possible schematic consistency issues.
2. Generate deterministic JSON graph data with:

   ```bash
   python scripts/parse_orcad_pst_netlist.py <netlist-folder> -o <output-json>
   ```

3. Use the JSON `stats`, `safety_seed_matches`, `seed_subgraph`, `graph`, `nets`, `components`, `component_pins`, and `warnings` sections as the structured evidence base.
4. Use the PDF to confirm schematic page names, block boundaries, visible signal labels, functional notes, and design intent.
5. Build a source-evidence map that separates exact netlist facts from parser output, PDF interpretation, and engineering inference.

### 3. PDF Visual Confirmation

Use this stage when the user asks whether the extracted safety principle is correct, whether the block diagram matches the schematic, or whether the netlist-derived path should be confirmed against the PDF.

1. Start from the JSON graph, not from visual inspection alone. Select only the safety-relevant path IDs, nets, components, pins, page markers, and coordinates that need confirmation.
2. Locate the PDF pages that correspond to the PST `page_marker`, `design_page`, component references, visible net labels, and nearby block titles. For the control-board reference, the PDF source is typically `.aiMotion/reference_base/Control_board/v1.0 _0514/CONTROL_380V_ECAT_2026.0513.pdf`.
3. If page images are needed, use the PDF skill or the bundled converter to create page PNGs for visual review:

   ```bash
   python skills/pdf/scripts/convert_pdf_to_images.py <schematic.pdf> <output-image-folder>
   ```

4. Review only the relevant pages or cropped regions where possible. Do not visually inspect the full board unless the safety boundary is unknown or the path crosses multiple pages.
5. For each path ID, confirm these items:
   - Component references are visible and match the graph evidence.
   - Net labels are visible and match the graph evidence.
   - Symbol type matches the inferred function, such as optocoupler, logic gate, buffer, transistor, fuse, connector, MCU, or output connector.
   - Pin names or pin numbers support the inferred direction, enable relationship, feedback relationship, or diagnostic relationship.
   - Page title, block title, notes, or drawing annotations support the intended safety function.
   - Cross-page off-sheet labels preserve the same signal identity.
   - Shared supplies, COM, grounds, connectors, and common packages are visible where they are credited or flagged as CCF/DFA concerns.
6. Assign one confirmation status per path or diagram edge:
   - `PDF-confirmed`: PDF visibly supports the netlist-derived relationship.
   - `PDF-partial`: PDF supports the component/net presence but not direction, safety intent, diagnostic credit, or complete path continuity.
   - `PDF-mismatch`: PDF visual evidence conflicts with the netlist-derived relationship or diagram abstraction.
   - `PDF-not-found`: expected component, net label, page, or annotation was not found in the reviewed PDF pages.
   - `PDF-not-reviewed`: PDF was unavailable or the page image could not be inspected.
7. Treat a mismatch as a blocking evidence issue for the affected safety principle. Do not hide it by simplifying the diagram.
8. If the PDF has no functional notes or safety labels, confirm only electrical visibility and mark safety intent as `not confirmed by PDF`.

### 4. Safety Seed Discovery

1. Search for safety-relevant net names, page names, component references, pin labels, and library part names.
2. Use these net-name seeds first: `STO`, `SF_`, `SAFE`, `P24S`, `COM`, `GATE`, `PWM`, `BUF`, `TEST`, `DIAG`, `MCU`, `RST`, `EN`, `OE`, `FLT`, `BK`, `BRAKE`, `DET`, `FB`, `AN`.
3. Use these component-type seeds: connector, optocoupler, digital isolator, logic gate, buffer, comparator, transistor, fuse, TVS, resistor network, gate driver, MCU, CPLD, safety MCU, power supply, and ground reference.
4. Include diagnostic and test nets as candidates, but do not credit them as safety mechanisms unless lifecycle evidence explicitly does so.
5. Preserve search misses. If expected STO labels are absent, report the absence instead of inventing names.

### 5. Graph Construction

1. Convert raw connectivity into a bipartite evidence graph:
   - Net node.
   - Component-pin node.
   - Component block node.
2. Link component blocks to part-list and library attributes when available.
3. Expand from each safety seed by controlled N-hop traversal. Stop expansion when the path enters unrelated power distribution, dense MCU pin banks, generic decoupling, or non-safety board areas unless those areas are part of the stated target.
4. Re-abstract the bipartite graph into an engineering safety diagram with these blocks where applicable:
   - External interface.
   - Input conditioning.
   - Isolation.
   - Logic decision.
   - Buffer / enable chain.
   - Gate-driver inhibit interface.
   - MCU / diagnostic observer.
   - Power and common resources.
5. Keep raw evidence available for each abstracted block so diagrams remain traceable.

### 6. Safety Logic Extraction

For each extracted safety path, identify:

- Source or demand input.
- Conditioning components.
- Isolation boundary.
- Logic relationship, including inversion, AND/OR gating, enable, output-enable, reset, latch, or buffer behavior when supported by evidence.
- Output effect on PWM, gate-driver enable, final shutoff interface, brake, or diagnostic observation.
- Safe-state contribution, if inferable from source evidence.
- Diagnostic or non-diagnostic classification.
- Firmware or MCU involvement.
- Evidence confidence: `source-backed`, `PDF-confirmed`, `inferred`, `ambiguous`, or `missing evidence`.

For STO diagnostic extraction, preserve the complete closed loop instead of separating injection and feedback into unrelated fragments. For example, when evidence supports it, represent the Channel A test loop as `GPIO_STO_TEST -> Q1 -> STO_TEST -> PC2 test optocoupler -> PC1 Channel A node -> IC13 -> STO1_RZ_FB`, and the Channel B test loop as `GPIO_STO_TEST -> Q1 -> STO_TEST -> PC4 test optocoupler -> PC3 Channel B node -> IC13 -> STO2_RZ_FB`.

For STO power monitoring, explicitly separate digital threshold monitoring from analog range monitoring:

- Digital monitor paths such as `IC55 -> P5M_STO_DET -> MCU interrupt-capable digital input` and `IC52 -> P3.3M_DET -> MCU interrupt-capable digital input`. Record expected logic convention when project evidence states it, such as normal high and abnormal low.
- Analog monitor paths such as `P5M_STO_DET1 -> MCU analog input` and `P3.3M_DET1 -> MCU analog input`. Classify these as range diagnostics that require thresholds, ADC scaling, and alarm reaction evidence.

After PDF review, upgrade or downgrade confidence based on the confirmation matrix. For example, a path may be `source-backed` by netlist connectivity but only `PDF-partial` if the PDF does not visibly confirm signal direction or safety intent.

Always distinguish:

- Candidate certified safety path.
- Diagnostic, maintenance, user-information, HMI, EtherCAT, or monitoring path.
- Power, ground, connector, supply, or common-cause dependency.
- Firmware or MCU involvement.
- Unknown relationship that needs PDF confirmation or design-owner confirmation.

### 7. Diagram Generation

1. Generate Mermaid `flowchart LR` diagrams by default.
2. Show STO_A / STO_B or equivalent safety channels separately when dual-channel safety is claimed or implied.
3. Show shared resources such as P24S, COM, connectors, buffer supplies, common ground, common logic ICs, MCU diagnostic coupling, or shared final interfaces.
4. Split diagrams when the node count exceeds 15 or when one diagram would mix unrelated concerns. Prefer separate diagrams for:
   - Safety boundary overview.
   - Channel A path.
   - Channel B path.
   - Diagnostic / MCU observation path.
   - Shared resource and CCF map.
5. Place diagrams at the end of the response after the evidence tables and analysis.
6. Treat diagrams as analysis summaries, not certification evidence. Each diagram must be backed by source references or clearly marked as an inference.
7. After PDF visual confirmation, annotate diagram edges or adjacent tables with `PDF-confirmed`, `PDF-partial`, `PDF-mismatch`, or `PDF-not-reviewed` where this changes the confidence of the safety principle.

### 8. Functional Safety Interpretation

1. Apply `safety-standard` evidence discipline when explaining IEC 61508 / ISO 13849 implications.
2. Do not state that the design satisfies SIL3, PL e, Category 3, or certification readiness from schematic or netlist evidence alone.
3. Use cautious language such as:
   - `supports the argument`.
   - `appears consistent with available netlist evidence`.
   - `needs PDF confirmation`.
   - `evidence gap`.
   - `CCF/DFA concern`.
4. Translate schematic evidence into actionable safety artifacts:
   - FMEDA seed rows.
   - FTA top-event seeds.
   - DFA/CCF question list.
   - V&V fault-injection cases.
   - Safety manual assumptions.

### 9. Review Handoff

1. Send design-side improvement needs to `safety-expert`: safety concept, SRS, FMEDA, FTA, DFA/CCF, V&V, and safety manual updates.
2. Send independent challenge needs to `safety-assessor`: boundary gaps, unsupported claims, ambiguous firmware involvement, CCF risks, and evidence gaps.
3. Send standards interpretation questions to `safety-standard`: IEC 61508-3 applicability, ISO 13849 SRP/CS boundary, Category 3 evidence, DCavg, CCF, PFH/PFHd, and validation expectations.

## Safety Extraction Rules

- NEVER claim SIL3, PL e, Category 3, certification readiness, or compliance approval from schematic, netlist, PDF, graph, or Mermaid evidence alone.
- ALWAYS separate source-backed facts, inferred engineering interpretation, project assumptions, and missing evidence.
- ALWAYS flag firmware, MCU, diagnostic, test, communication, HMI, or maintenance involvement if it appears in or near the candidate safety path.
- ALWAYS treat shared supply, shared COM, connector, common logic IC, buffer enable, layout zone, ground reference, and common final interface as potential DFA/CCF review points.
- ALWAYS include STO supply monitoring when safety-related supplies such as `P5M_STO`, `P3.3M`, `P5M_STO_DET`, `P3.3M_DET`, `P5M_STO_DET1`, or `P3.3M_DET1` appear in the safety seed graph.
- ALWAYS distinguish digital threshold monitors from analog range monitors and state whether the receiving MCU pins are interrupt-capable digital inputs or analog inputs when pin labels support it.
- NEVER treat HMI, EtherCAT, maintenance test, MCU status, diagnostic report, or user information as a certified safety mechanism unless lifecycle evidence explicitly credits it.
- ALWAYS describe whether diagnostic paths are `credited`, `non-safety`, `maintenance-only`, `ambiguous`, or `not enough information`.
- ALWAYS state when a component function is inferred only from part naming and needs datasheet or PDF confirmation.
- Do not silently merge dual channels. If two paths share a component, supply, connector, ground, or logic package, report the coupling.

## Netlist Analysis Rules

- Treat `NET_NAME` and its `NODE_NAME` entries in `pstxnet.dat` as connectivity evidence, not as directionality evidence.
- Do not infer signal direction from netlist topology alone. Use pin names, library pin names, component type, PDF arrows, datasheets, or page context where available.
- Treat generic generated net names such as `N16781457` as unnamed electrical nodes. Resolve their meaning through connected pins, PDF context, or adjacent named nets.
- Use `pstxprt.dat` to map components to schematic page paths and coordinates. Prefer page evidence when explaining where a safety chain is located.
- Use `pstchip.dat` for library pin labels and part attributes, but do not assume the library name fully captures the safety behavior.
- Treat `netlist.log` warnings as possible evidence-gap or review-note inputs. Pay special attention to no-connect pins connected to nets, renamed power pins, package warnings, and gate-driver page warnings.
- Avoid unbounded traversal through power nets, ground nets, MCU banks, decoupling networks, and board-wide labels. Mark these as shared resources unless the user requests detailed expansion.
- When automated parsing is unavailable, perform a careful manual extraction from the relevant netlist excerpts and state the manual limitation.

## PDF Visual Confirmation Rules

- Use PDF visual confirmation to validate a netlist-derived safety principle, not to replace deterministic netlist parsing.
- Confirm each safety path against the PDF by page, visible component reference, visible net label, symbol type, pin label or pin number, and nearby block title or note.
- Use PST `page_marker`, `design_page`, and component coordinates to narrow the PDF review scope before converting or inspecting pages.
- Do not upgrade a relationship to `PDF-confirmed` unless the visual schematic supports the actual relationship being claimed. Seeing the same component reference is not enough to confirm direction, safety intent, diagnostic credit, or fail-safe behavior.
- If PDF visual evidence contradicts the JSON graph or Mermaid diagram, mark the affected item as `PDF-mismatch` and preserve both evidence records for design-owner review.
- If the PDF confirms electrical connectivity but not safety intent, mark the path `PDF-partial` and keep the functional-safety claim as `needs lifecycle evidence`.
- If page images are too low-resolution, rotated, missing, OCR-poor, or visually ambiguous, state the limitation and avoid confirmation claims.
- Never treat a PDF title, note, or label containing `safety`, `STO`, or `safe` as proof of SIL, PL, Category, diagnostic coverage, or certification readiness.

## Diagram Generation Rules

- Use Mermaid `flowchart LR` unless the user explicitly asks for another diagram type.
- Quote all multi-word labels in double quotes.
- Use simple alphanumeric node IDs only. Do not use hyphens, dots, slashes, spaces, parentheses, colons, semicolons, angle brackets, or ampersands in node IDs.
- Prefer short labels. Move detailed evidence into tables, not into diagram labels.
- Keep each diagram to about 15 nodes or fewer. Split complex circuits into multiple focused diagrams.
- Use dashed arrows for inferred, diagnostic, or non-credited relationships when helpful, and explain the convention in text.
- Show source limitations before the diagram when any relationship is inferred or PDF confirmation is missing.
- Place all Mermaid diagrams at the end of the response.

## Output Format

Use this structure unless the user requests a narrower output:

### 1. Analysis Scope

- Input files reviewed.
- Target circuit or safety question.
- Source limitations, missing inputs, and assumptions.

### 2. Safety-Relevant Object Inventory

| Object type | Name / reference | Connected evidence | Safety relevance | Confidence |
|---|---|---|---|---|

Include nets, components, pins, PDF pages, schematic blocks, warnings, and inferred functional blocks as applicable.

### 3. Extracted Safety Logic

| Path ID | Source | Chain | Output effect | Safety relevance | Diagnostic credit status | Evidence |
|---|---|---|---|---|---|---|

Use path IDs such as `SCH-STO-A-001`, `SCH-STO-B-001`, `SCH-DIAG-001`, or `SCH-CCF-001`.

### 4. PDF Visual Confirmation Matrix

| Path / diagram edge | PDF page or image | Visual evidence checked | Confirmation status | Mismatch or gap | Action |
|---|---|---|---|---|---|

Use this section when a PDF is available or when the user asks how to confirm that the safety principle is correct. Include component references, net labels, pin labels, symbol type, page notes, cross-page labels, and shared resources that were visually reviewed. Use only these status values: `PDF-confirmed`, `PDF-partial`, `PDF-mismatch`, `PDF-not-found`, or `PDF-not-reviewed`.

### 5. Safety Boundary Candidate

- Included elements.
- Excluded elements.
- Ambiguous elements.
- Firmware / MCU / diagnostic involvement.
- Source-backed facts versus assumptions.

### 6. Evidence Gap and Risk Notes

| Gap or risk | Why it matters | Affected safety argument | Recommended closure evidence | Priority |
|---|---|---|---|---|

Include boundary gaps, missing PDF confirmation, missing component function, CCF/DFA concerns, netlist warnings, and diagnostic-credit ambiguity.

### 7. FMEDA / FTA / V&V Seeds

| Artifact | Seed item | Source evidence | Suggested owner | Closure evidence |
|---|---|---|---|---|

Include candidate failure modes, top events, fault-injection cases, validation evidence, and safety manual assumptions.

### 8. Handoff Recommendation

- `safety-expert`: design-side artifact updates or closure actions.
- `safety-assessor`: independent review questions and evidence gaps.
- `safety-standard`: standards interpretation questions or evidence expectations.

### 9. Generated Diagrams

Place Mermaid diagrams here at the end of the response. Include overview, channel path, diagnostic path, and CCF/shared-resource map as needed.

## Progressive Disclosure Suggestions

Use bundled resources before falling back to manual extraction. Add future references rather than expanding this file indefinitely:

| Resource | Purpose |
|---|---|
| `scripts/parse_orcad_pst_netlist.py` | Deterministic parser that converts PST files into JSON graph data. Use this first when PST files are available. |
| `scripts/export_markdown_documents.py` | Exporter that renders generated Markdown work products. |
| `agents/function-safety-agent/work-products/control-board-netlist-safety-logic.md` | Worked example: control-board STO safety logic extracted from netlist evidence. |
| `agents/function-safety-agent/work-products/control-board-pdf-confirmation.md` | Worked example: PDF visual confirmation of the netlist-derived safety path. |
| `skills/pdf/scripts/convert_pdf_to_images.py` | Converts schematic PDF pages into PNG images for visual confirmation when direct PDF inspection is insufficient. |

## Quality Checklist

- [ ] Input files and source limitations are stated before analysis.
- [ ] Netlist facts, PDF observations, engineering inferences, assumptions, and missing evidence are separated.
- [ ] PDF visual confirmation matrix is included when a schematic PDF is available or the user asks to confirm the safety principle.
- [ ] PDF confirmation checks visible component references, net labels, symbol types, pin labels or pin numbers, page notes, and cross-page labels.
- [ ] `PDF-confirmed`, `PDF-partial`, `PDF-mismatch`, `PDF-not-found`, and `PDF-not-reviewed` are used consistently.
- [ ] Safety-relevant nets, components, pins, pages, and warnings are inventoried with confidence levels.
- [ ] STO or safety-channel paths are not merged unless the evidence shows convergence.
- [ ] Firmware, MCU, diagnostic, communication, maintenance, and user-information paths are classified without unsupported diagnostic credit.
- [ ] Complete diagnostic loops are preserved, including test injection through optocouplers back to feedback nets when evidence supports the loop.
- [ ] STO power monitors are inventoried as digital threshold monitors and analog range monitors when related `DET` / `DET1` nets appear.
- [ ] Shared supplies, COM, connectors, ground, common logic packages, buffer enables, layout zones, and final interfaces are flagged for DFA/CCF review.
- [ ] FMEDA, FTA, DFA/CCF, V&V, and safety manual seeds are produced when relevant.
- [ ] Mermaid diagrams use `flowchart LR`, quoted labels, simple node IDs, and manageable node counts.
- [ ] No SIL3, PL e, Category 3, certification readiness, or compliance approval claim is made.
- [ ] Handoff recommendations identify whether `safety-expert`, `safety-assessor`, or `safety-standard` should act next.

## Common Pitfalls

| Pitfall | Correction |
|---|---|
| Treating netlist connectivity as signal direction | Use pin names, PDF context, datasheets, or state that direction is inferred. |
| Treating PDF visual agreement as proof of safety correctness | PDF can confirm schematic representation, but safety correctness still needs datasheets, FMEDA, diagnostics, CCF, validation, and lifecycle evidence. |
| Marking a path PDF-confirmed because one component is visible | Confirm the complete claimed relationship: component, net label, symbol type, pins, page context, and cross-page continuity. |
| Accepting a block diagram as safety evidence | Link every diagram block back to netlist, PDF, or a stated assumption. |
| Crediting MCU diagnostics because an MCU pin observes a net | Classify as non-safety or ambiguous unless lifecycle and FMEDA evidence credit it. |
| Splitting a test injection path from its feedback return | Preserve the complete test loop when the schematic shows `GPIO_STO_TEST` driving optocoupler test paths that return through `STO*_RZ_FB`. |
| Missing STO supply monitors because they are not in the PWM inhibit chain | Add digital and analog supply monitors to the diagnostic map and V&V seeds; do not treat them as torque-removal elements. |
| Missing shared P24S / COM / connector dependencies | Always map common resources and feed them into DFA/CCF questions. |
| Pulling the whole board into a safety graph | Limit N-hop traversal and stop at unrelated dense power, MCU, or decoupling areas. |
| Treating unnamed nets as meaningless | Resolve generated net names through connected pins, page context, and neighboring named nets. |
| Ignoring `netlist.log` warnings | Review no-connect, pin rename, and packaging warnings as possible evidence gaps. |
| Using Mermaid labels that do not render | Quote multi-word labels and keep node IDs alphanumeric. |
| Claiming PL e or SIL3 from dual inputs | Report that dual-channel evidence may support an argument, but PL/SIL needs FMEDA, DC/DCavg, CCF, PFH/PFHd, validation, lifecycle evidence, and assessor review. |