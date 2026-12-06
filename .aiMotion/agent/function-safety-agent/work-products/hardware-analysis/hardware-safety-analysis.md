# Hardware Safety Evidence: Dual-Channel STO and Firmware Interfaces

Date: 2026-10-08 | Status: CONDITIONAL engineering evidence handoff

This is a fresh extraction from the supplied control-board v3.0_0729 and power-board S3 sources. Historical work products were not used. This report is not a Safety Concept, SRS, FMEDA, certification decision, or proof of SIL 3 / PL e.

## 1. Scope, sources and method

The analysis covers STO input conditioning, optocouplers, PWM inhibition, the board-to-board interface, gate-driver endpoints, STM32 diagnostics, supply monitoring and common resources. Brake, fan and optional Safety-PCBA connections are included only where they expose dependencies or boundary questions.

Sequence actually performed:

1. Ran the Skill's deterministic PST parser independently on both boards.
2. Validated parsed counts and IC24's STO test-output connections.
3. Selected nets, components, pins and page markers from the JSON graphs.
4. Extracted PDF text for page location; rendered candidate pages with PyMuPDF.
5. Visually reviewed control PDF pages 5, 8, 9, 10 and 22; power PDF pages 2, 4, 7 and 8.
6. Saved source hashes, pin-level excerpts, PDF confirmation scope, diagrams and open items.

| Evidence key | Source | Parsed result / role |
|---|---|---|
| C | [evidence/control_graph.json](evidence/control_graph.json) | 717 nets, 1,143 components, 3,342 component pins, 59 export warnings |
| P | [evidence/power_graph.json](evidence/power_graph.json) | 268 nets, 528 components, 1,288 component pins, 2 export warnings |
| Baseline | [evidence/source_manifest.json](evidence/source_manifest.json) | SHA-256 and sizes for both PDFs, six PST files, two logs; parser hash |
| Excerpts | [evidence/safety_excerpts.json](evidence/safety_excerpts.json) | Selected connectivity, full focused-component pins, page markers and warnings |
| PDF index | [evidence/pdf_page_index.json](evidence/pdf_page_index.json) | One-based PDF page numbers, renders and extracted text; not a review-completion claim |
| Checks | [evidence/evidence_checks.json](evidence/evidence_checks.json) | Machine checks for pin maps, PWM cascade and report links |

For C/P facts, locate the `nets` array entry with the matching `name`, or the `components` array entry with the matching `ref`, then inspect `nodes` or `pins`. `source_line` / `source_lines` point to the original PST connectivity; component instance records identify part-list pages and coordinates. C and P references are board-local: identical reference designators do not identify the same physical component.

### Evidence vocabulary

- **Verified circuit fact:** parser connectivity supported by the reviewed PDF symbol, pin, label or circuit trace.
- **Inference:** interpretation of circuit action, including expected inhibition, testing or fault response. It requires fitted-part data and/or validation.
- **Requires confirmation:** lifecycle credit, timing, thresholds, assembly state, physical isolation or project allocation not established by these sources.
- **PDF-confirmed** refers only to the expressly stated electrical/symbol/annotation claim. It does not confirm diagnostic coverage, fail-safe performance or safety integrity.

## 2. Safety-relevant inventory

| Object | Verified source observation | Functional interpretation / limit |
|---|---|---|
| CN5 | C9: pin 3 feeds PC1 conditioning; pin 4 feeds PC3 conditioning; pin 1 is 0VS; pin 2 connects through FU3 to P24S | Two STO input circuits. External demand voltage, timing and fault assumptions need specification. |
| PC1 / PC3 | C9: TLP293 optocoupler symbols; isolated transistor nodes feed STO1_EN / STO2_EN and feedback conditioning | Demand isolation and inversion are supported by the symbols. CTR, lifetime and fault behavior are not established. |
| IC10 / IC11 | C10: 74HCT541 symbols; each has active-low OE1 and OE2; six PWM channels pass through IC10 then IC11 | Two separately controlled stages in the same six-PWM stream, not two independent inverter output paths. |
| IC24 | C5 and C graph agree on STM32C031K4U6, 32-pin symbol | Device identity is verified at schematic/library level, not fitted-BOM level. Peripheral configuration and device specifications remain to be checked. |
| IC13 | C9: one 74LVC2G17 package handles both STO feedback channels; VCC=P5M_STO, GND=0VM | Shared feedback resource; not independent feedback ICs. |
| IC17 / IC19 | C9: separate 74LVC1G32 OR gates drive the buffers' OE2 nets | STM32 and optional Safety-PCBA signals can affect inhibition. Assembly and authority priority need confirmation. |
| CN8 / S2 | C22/P8: matching PWM signal positions at pins 15-20; P24S=43, 0VS=44, P12C=41; shared P5M and 0VM pins | Candidate physical handoff, not proof of connector mating/orientation or released board compatibility. |
| Power PC9/PC15, PC8/PC14, PC10/PC13 | P4: paired U/V/W gate-driver symbols, driven through resistors by CTL_PWM nets | Library VALUE is UCC23513DWYR; PDF also names NSI6801C-DSWFR. Fitted variant and datasheet behavior are open. |
| IGBT1 | P2: six motor gate nets terminate at G1-G6 | Final torque-inhibition behavior is not demonstrated by connectivity alone. |
| IC55 / IC52 | C10: dual-output supply-monitor circuits, with cross-powered VDD and resistor conditioning | Monitor function is symbol-supported; thresholds, polarity and failure response require device and validation evidence. |

## 3. Extracted paths and evidence table

All diagnostic credit is **not established**. None of the following rows establishes an accepted safety mechanism or achieved safety integrity.

| Path ID | Source-backed chain | Evidence | Interpretation and items requiring confirmation |
|---|---|---|---|
| SCH-STO-A-001 | CN5.3 -> R67/R66 -> PC1 LED; PC1.4 -> R904/R486 -> STO1_EN -> IC10.1 (OE1) | C: listed component pins; C9/C10 | Channel A can control first-stage PWM inhibition. Expected de-energized-demand inhibition is an inference pending supply/fault and optocoupler checks. |
| SCH-STO-B-001 | CN5.4 -> R96/R101 -> PC3 LED; PC3.4 -> R907/R487 -> STO2_EN -> IC11.1 (OE1) | C; C9/C10 | Channel B can control second-stage PWM inhibition. Do not merge it with A. |
| SCH-PWM-001 | GPIO_PWM_UH/VH/WH/UL/VL/WL -> R474-R479 -> IC10.A1-A6 -> IC10.Y1-Y6 -> IC11.A1-A6 -> IC11.Y1-Y6 -> R462-R467 -> PWM_UH/VH/WH/UL/VL/WL | C; C10 | Both stages process all six signals. OE bubbles support active-low enable interpretation; disabled-output bias and powered/unpowered behavior need validation. |
| SCH-LINK-001 | C CN8.15/16/17/18/19/20 correspond to P S2.15/16/17/18/19/20 for UH/UL/VH/VL/WH/WL | C/P; C22/P8 | Pin-position correspondence is verified; physical mating, orientation and revision compatibility are not. |
| SCH-DRV-001 | CTL_PWM pairs -> gate-driver input resistors -> P PC9/PC15 (U), PC8/PC14 (V), PC10/PC13 (W) -> gate networks -> IGBT1 | P; P4/P2 | Paired inputs connect in opposite LED polarities. Gate-off behavior must be checked for the fitted driver, power-loss states and differential input combinations. |
| SCH-DIAG-A-001 | IC24.19/PA9 -> STM_STO1_TEST -> R81 -> Q1 -> STO1_TEST -> PC2 LED; PC2 transistor joins PC1 LED input; PC1.4 -> R64 -> IC13.1/6 -> R444 -> STO1_TEST_FB -> IC24.22 | C; C5/C9 | Complete injection/observation loop. It acts on the channel input circuit; scheduling, expected transitions, pulse limits and coverage are open. |
| SCH-DIAG-B-001 | IC24.21/PA10 -> STM_STO2_TEST -> R412 -> Q2 -> STO2_TEST -> PC4 LED; PC4 transistor joins PC3 LED input; PC3.4 -> R103 -> IC13.3/4 -> R445 -> STO2_TEST_FB -> IC24.23 | C; C5/C9 | Separate injection, shared IC13 feedback package. Actual MCU pin remapping/configuration needs device verification. |
| SCH-BUF-A-001 | IC24.10/PA3 -> STM_BUF_TEST_1 -> R480 -> IC10.A7; IC10.Y7 -> R119 -> STM_BUF_TEST_FB_1 -> IC24.7/PA0 | C; C5/C10 | First-stage test bit and feedback. A test bit does not prove detection of every PWM-channel fault. |
| SCH-BUF-B-001 | IC24.14/PA7 -> STM_BUF_TEST_2 -> IC11.A7; IC11.Y7 -> R98 -> STM_BUF_TEST_FB_2 -> IC24.12/PA5 | C; C5/C10 | Second-stage test bit and feedback. OE tests and actual PWM-channel coverage need a fault model. |
| SCH-MCU-001 | IC24.30/PB6 -> STM_EN_1 -> R453 -> IC17 -> SF_MCU1_EN -> IC10.19; IC24.31/PB7 -> STM_EN_2 -> R541 -> IC19 -> SF_MCU2_EN -> IC11.19 | C; C5/C9/C10 | MCU has an actuation interface, not observation only. Whether it is credited in safety fault reaction is a design/lifecycle decision. |
| SCH-SUP-D01 | P5M_STO divider/window network -> IC55.OUTA+OUTB -> P5M_STO_DET -> IC24.28/PB4; IC55.VDD=P5M | C; C10/C5 | Digital threshold-monitor candidate. Interrupt capability/configuration and normal-high/fault-low convention are not verified here. |
| SCH-SUP-D02 | P5M divider/window network -> IC52.OUTA+OUTB -> P5M_DET -> IC24.29/PB5; IC52.VDD=P5M_STO | C; C10/C5 | Opposite cross-power dependency. Detection under loss of monitor power or MCU power is open. |
| SCH-SUP-A01 | P5M_STO -> R115/R116 -> R70 -> P5M_STO_DET2 -> IC24.15/PB0; P3.3M -> R414/R415 -> R442 -> P3.3M_DET2 -> IC24.16/PB1; P5M -> R416/R417 -> R441 -> P5M_DET2 -> IC24.17/PB2 | C; C5 | PDF labels these as analog diagnostics. ADC availability, scaling, reference dependency, tolerances, limits and reaction need verification. No separate P3.3M digital-monitor net was found. |
| SCH-CCF-001 | PC1 and PC3 observation returns share IC13, P5M_STO and 0VM; both test/feedback groups terminate at IC24 | C; C5/C9 | Shared diagnostic failure modes and common software/supply dependencies must be analyzed. |
| SCH-CCF-002 | P12C -> IC14/LMR54410FDBVR -> L14 -> P5M_STO; P5M -> IC5 -> P3.3M; IC10 VCC=P5M_STO and IC11 VCC=P5M | C; C8/C10/C5 | Rails are distinct, not one shared 5 V net. Both arrive through one board interface; upstream independence is unproven. |
| SCH-CCF-003 | P P24S supplies the fan branch (L22/Q2/S3) and S2.43; C CN8.43 P24S feeds the CN5.2 branch through FU3 | P/C; P7/P8/C22/C9 | Fan/STO-side supply coupling is source-backed. Fan short/EMC/load disturbance propagation requires analysis/testing. |
| SCH-CARD-001 | CN11.3/5 SF_MCU2_1/SF_MCU1_1 feed OE2 logic; GPI01_FS/GPI02_FS connect IC24 to Q6/Q7; CN11 also exposes test/feedback, reset and SPI-related signals | C; C5/C9/C10/C22 | Optional Safety-PCBA interaction is a boundary question. Do not assume the card is fitted or credit its unspecified firmware/communications. |

### PWM connector correspondence

| CN8 / S2 pin | Control net | Power net | Power driver pair |
|---|---|---|---|
| 15 | PWM_UH | CTL_PWM_UH | PC9 / PC15 |
| 16 | PWM_UL | CTL_PWM_UL | PC9 / PC15 |
| 17 | PWM_VH | CTL_PWM_VH | PC8 / PC14 |
| 18 | PWM_VL | CTL_PWM_VL | PC8 / PC14 |
| 19 | PWM_WH | CTL_PWM_WH | PC10 / PC13 |
| 20 | PWM_WL | CTL_PWM_WL | PC10 / PC13 |

### Symbol-supported logic, not a validated truth table

The C10 symbols show active-low OE1 and OE2 on each 74HCT541. With valid power and device operation, enabling both OE inputs low is expected to pass the buffer signals; a high OE input is expected to disable them. The C9 optocoupler pull-ups are consistent with a missing/de-energized STO input producing an inhibit level. These are functional inferences, not demonstrated single-fault behavior.

Do not infer that a high-impedance output is inherently safe. C10 shows output pull-downs and marks several optional resistor links NC. The safety argument must use the fitted BOM, resistor values, downstream loading, startup sequencing and driver input truth table.

## 4. PDF visual confirmation matrix

The page numbers below are PDF pages, not assumed PST page-marker conversions. Rendered-but-unreviewed pages remain PDF-not-reviewed.

| Paths / claim | Reviewed image | What was visually checked | Status | Residual limit |
|---|---|---|---|---|
| IC24 identity and interfaces | [evidence/control-page-05.png](evidence/control-page-05.png) | IC24 name, numbered pins, STO and buffer test/feedback, PB4/PB5 digital labels, PB0/PB1/PB2 analog labels, PB6/PB7 outputs, reset/SPI/clock/supplies | PDF-confirmed | Peripheral configuration, ADC/EXTI capabilities, temperature selection and fitted device unverified |
| SCH-STO-A-001 / B-001 | [evidence/control-page-09.png](evidence/control-page-09.png), [evidence/control-page-10.png](evidence/control-page-10.png) | CN5 input traces, PC1/PC3, protection, pull-ups, STO1_EN/STO2_EN and matching OE1 labels | PDF-confirmed | Fault-safe performance, electrical demand levels and response time unverified |
| SCH-PWM-001 | [evidence/control-page-10.png](evidence/control-page-10.png) | Six IC10 outputs feeding six IC11 inputs, both active-low OE symbols, downstream resistor links/pull-downs and distinct VCC labels | PDF-confirmed | Unpowered operation, loading and all-channel inhibition unverified |
| SCH-LINK-001 | [evidence/control-page-22.png](evidence/control-page-22.png), [evidence/power-page-08.png](evidence/power-page-08.png) | PWM pin numbers/order, P24S, 0VS, P12C, P5M and 0VM pin positions | PDF-partial | Physical connector continuity and board-pair release approval unverified |
| SCH-DRV-001 | [evidence/power-page-04.png](evidence/power-page-04.png), [evidence/power-page-02.png](evidence/power-page-02.png) | Gate-driver input pairs, supply domains, gate-output networks and IGBT gate endpoints | PDF-confirmed | Fitted driver choice, differential logic and safe output under faults unverified |
| SCH-DIAG-A-001 / B-001 | [evidence/control-page-09.png](evidence/control-page-09.png), [evidence/control-page-05.png](evidence/control-page-05.png) | Separate Q1/Q2, PC2/PC4 injection, connection to PC1/PC3 input, IC13 and named feedback to IC24 | PDF-confirmed | Test waveform, fault model, timing, diagnostic credit and reaction unverified |
| SCH-BUF-A-001 / B-001 | [evidence/control-page-10.png](evidence/control-page-10.png), [evidence/control-page-05.png](evidence/control-page-05.png) | A7/Y7 test paths and MCU test/feedback labels for each stage | PDF-confirmed | These paths alone do not demonstrate coverage of A1-A6/Y1-Y6 |
| SCH-MCU-001 / SCH-CARD-001 | [evidence/control-page-09.png](evidence/control-page-09.png), [evidence/control-page-22.png](evidence/control-page-22.png) | IC17/IC19 OR symbols, OE2 labels, Q6/Q7, MCU pins and CN11 optional-card interfaces | PDF-confirmed | Assembly state, control priority and lifecycle boundary unverified |
| SCH-SUP-D01 / D02 | [evidence/control-page-10.png](evidence/control-page-10.png), [evidence/control-page-05.png](evidence/control-page-05.png) | Monitor input dividers, tied outputs, cross-powered VDD, output conditioning and MCU digital destinations | PDF-confirmed | Actual monitor device, window, polarity, interrupt capability and safe reaction unverified |
| SCH-SUP-A01 | [evidence/control-page-05.png](evidence/control-page-05.png) | Three divider/filter/clamp circuits, analog annotation and PB0/PB1/PB2 destinations | PDF-confirmed | ADC/reference validation and alarm thresholds unverified |
| SCH-CCF-001 / 002 | [evidence/control-page-08.png](evidence/control-page-08.png), [evidence/control-page-09.png](evidence/control-page-09.png), [evidence/control-page-10.png](evidence/control-page-10.png) | Separate regulator/rail labels, shared IC13/0VM, and rail use by buffers/monitors | PDF-confirmed | Distinct rails do not prove independence or acceptable CCF |
| SCH-CCF-003 | [evidence/power-page-07.png](evidence/power-page-07.png), [evidence/power-page-08.png](evidence/power-page-08.png) | Fan/STO-24V shared-supply annotation, P24S fan branch and connector pin 43 | PDF-confirmed | Disturbance containment and branch fault behavior unverified |
| End-to-end safe torque state, DC/SFF/PFH/PL | Circuit evidence above only | No fault-injection, quantitative or lifecycle results provided | PDF-partial | These cannot be concluded from the drawings |

No electrical PDF/netlist mismatch was identified in the reviewed relationships. This is not an assertion that every component, optional fitting or complete board revision matches.

## 5. Safety boundary candidate

**Candidate hardware safety chain:** external STO channel inputs -> CN5 conditioning/isolation -> IC10/IC11 PWM gating -> CN8/S2 interface -> power gate-driver networks -> IGBT motor gate endpoints. Include supplies, grounds, output bias and interconnections needed for that argument.

**Candidate safety-related firmware interfaces:** IC24 test injection, feedback evaluation, buffer-test channels, digital and analog supply monitoring, and PB6/PB7-controlled OE2 inhibition. These are electrically connected. The design owner must decide which functions receive safety credit and supply the corresponding lifecycle, coverage and validation evidence. The hardware chain cannot be called firmware-free while relying on these diagnostics or reactions for the integrity claim.

**Ambiguous / variant-dependent:** CN11 Safety-PCBA, Q6/Q7 selector behavior, optional NC links, fitted gate-driver and monitor alternatives, boot/reset/debug behavior, and SPI/reset authority. Keep them visible in the boundary analysis rather than assuming presence or exclusion.

**Not credited by this extraction:** ordinary SPI/status communication, HMI/reporting, maintenance functions, brake control, precharge, dynamic braking and fan control. Their electrical fault coupling still needs consideration. STO is not an electrical isolation, controlled-stop or mechanical-brake claim.

**Allocation supplied by owner:** SIL 3 / PL e are targets; software systematic capability SC 2 is a supplied allocation, not a conclusion drawn from these schematics. Its external assessment record and compatibility argument remain required downstream.

## 6. Open evidence items and risk notes

These are extraction gaps, not fabricated assessor findings or measured failures. High-priority items block a final credited safety baseline, but can be carried explicitly into a provisional draft.

| Gap ID | Priority | Gap / why it matters | Required closure evidence |
|---|---|---|---|
| HW-G01 | High | Released board-pair compatibility and physical CN8/S2 mating are not established by matching pin positions | Approved revisions, assembled BOMs, connector orientation/pin-1 evidence and continuity check |
| HW-G02 | High | MCU has inhibition and test interfaces; safety-credit boundary is undecided | Owner allocation of diagnostics/fault reaction, software lifecycle scope and external SC 2 decision record |
| HW-G03 | High | STO input polarity, timing and channel fault behavior are not validated | Demand specification; loss/short/cross-channel/stuck-optocoupler and single-fault tests |
| HW-G04 | High | Disabled-buffer high impedance, pull-downs and driver differential inputs must actually remove torque | Fitted-part datasheets, loading/bias analysis, powered/unpowered/reset/fault injection and motor torque-inhibition validation |
| HW-G05 | High | Buffer test bits and STO feedback do not themselves establish diagnostic coverage or reaction time | FMEDA fault mapping, credited detection cases, test scheduling/pulse limits, WCET/reaction budget and injection records |
| HW-G06 | High | Shared IC13, IC24, 0VM, connector and upstream supply resources affect independence | DFA/CCF, layout/ground/supply review, common-power and shared-feedback failure tests |
| HW-G07 | High | Fan and STO-side supply share P24S | Fan stall/short and transient containment analysis; fuse/branch protection and disturbance tests |
| HW-G08 | High | Schematic shows MCU ADC/digital destinations, but pinmux, remapping and EXTI/ADC capability are not verified | STM32 device/pin documentation, actual configuration and acquisition/interrupt tests |
| HW-G09 | High | Monitor choice, cross-power behavior, thresholds, ADC reference dependence and fault reaction are unverified | Fitted monitor datasheet; tolerance/threshold analysis; rail ramp/drop/out-of-range and MCU-loss tests |
| HW-G10 | High | Optional NC links and Safety-PCBA selector/OR logic vary by assembly | Variant BOM, NC/DNP interpretation, selector truth table and demonstrated safe authority priority |
| HW-G11 | Medium | Export warnings can hide intent: C IC10.9/.11 and IC11.9/.11 have ignored no-connect markers | Owner reconciliation of those four diagnostic/test pins; retain original logs; correct/re-export if necessary |
| HW-G12 | Medium | File labels and internal source dates are not an approved release record | Confirm provenance: power PST names include 2026.0512, PDF filename is 2026.06.16, reviewed title blocks state 08MAY2026; do not silently equate these baselines |
| HW-G13 | High | Quantitative safety and standards/lifecycle evidence not supplied by the drawings | Failure data, FMEDA/DC/SFF/PFH, PL-specific evidence, applicable editions and verified requirement/test links |

### Export warning disposition

- Control log: 59 warning entries. Four are directly relevant to the observed test/feedback buffers: IC10.9 (A8), IC10.11 (Y8), IC11.9 (A8), IC11.11 (Y8). The netlist connects them despite ignored no-connect properties. They are not disconnected pins in this evidence graph.
- Power log: two long part-name renaming warnings. No STO-labelled export warning was found; this does not clear other electrical or revision risks.
- All warnings remain in the full graphs and safety excerpts. No warning was removed to simplify a diagram.
- Schematic NC annotations and ignored no-connect export properties are different issues; the parser cannot certify fitted/DNP status.

## 7. Handoff and gate

**CONDITIONAL:** usable source-backed hardware evidence and electrically supported diagrams are available. Proceed to a provisional Safety Concept and SRS only with these limitations explicit. Final safety credit, compliance and baseline acceptance remain blocked by missing owner/lifecycle, assembly and validation evidence.

Next design-side work: `safety-standard` frames applicability and evidence expectations; `safety-expert` derives the Safety Concept before SRS requirements. Carry path IDs and HW-G IDs into traceability. Do not invent timing, DC, SFF, PFH or test outcomes.

## 8. Safety diagrams

Solid arrows summarize observed circuit/signal paths, including internal component function supported by symbols; they are not netlist-only direction proofs. Dashed arrows indicate diagnostic/control/dependency or inferred system effect. The CN8/S2 edge is provisional physical mating. No diagram edge indicates accepted certification credit.

### 8.1 Dual-channel hardware and MCU boundary overview

```mermaid
flowchart LR
    subgraph Inputs["External STO demand"]
        A["CN5.3 Channel A"]
        B["CN5.4 Channel B"]
    end
    subgraph Control["Control board - candidate safety boundary"]
        OA["PC1 -> STO1_EN"]
        OB["PC3 -> STO2_EN"]
        PWM["RZ GPIO PWM x6"]
        BA["IC10 PWM buffer"]
        BB["IC11 PWM buffer"]
        MCU["IC24 STM32C031K4U6"]
        ORA["IC17 -> OE2 A"]
        ORB["IC19 -> OE2 B"]
    end
    H["CN8 / S2 mating unverified"]
    D["Power gate drivers x6"]
    I["IGBT1 motor gates"]
    A --> OA
    B --> OB
    OA -->|"OE1"| BA
    OB -->|"OE1"| BB
    PWM --> BA --> BB --> H --> D --> I
    MCU -.-> ORA -.-> BA
    MCU -.-> ORB -.-> BB
```

### 8.2 Channel A input and feedback

```mermaid
flowchart LR
    A["CN5.3"] --> R["R67 / R66 and protection"] --> P["PC1 input optocoupler"]
    P --> E["STO1_EN -> IC10.OE1"]
    P --> F["R64 -> IC13.1 / .6"] --> FB["R444 -> STO1_TEST_FB"] --> M["IC24.22 input"]
    S["P5M_STO / 0VM"] -.-> P
    S -.-> F
```

### 8.3 Channel B input and feedback

```mermaid
flowchart LR
    B["CN5.4"] --> R["R96 / R101 and protection"] --> P["PC3 input optocoupler"]
    P --> E["STO2_EN -> IC11.OE1"]
    P --> F["R103 -> IC13.3 / .4"] --> FB["R445 -> STO2_TEST_FB"] --> M["IC24.23 input"]
    S["P5M / 0VM"] -.-> P
    SF["IC13 VCC = P5M_STO"] -.-> F
```

### 8.4 Complete diagnostic injection loops

```mermaid
flowchart LR
    MA["IC24.19 STM_STO1_TEST"] -.-> QA["R81 -> Q1"] -.-> TA["STO1_TEST -> PC2 LED"]
    TA -.-> PA["PC2 transistor -> PC1 LED node"] -.-> FA["PC1 -> R64 -> IC13 channel 1"] -.-> RA["R444 -> IC24.22 feedback"]
    MB["IC24.21 STM_STO2_TEST"] -.-> QB["R412 -> Q2"] -.-> TB["STO2_TEST -> PC4 LED"]
    TB -.-> PB["PC4 transistor -> PC3 LED node"] -.-> FB["PC3 -> R103 -> IC13 channel 2"] -.-> RB["R445 -> IC24.23 feedback"]
```

### 8.5 Buffer and supply diagnostics

```mermaid
flowchart LR
    M["IC24 STM32"] -.-> B1["PA3 test -> IC10 A7/Y7 -> PA0 feedback"] -.-> M
    M -.-> B2["PA7 test -> IC11 A7/Y7 -> PA5 feedback"] -.-> M
    S1["P5M_STO"] --> D1["IC55 powered by P5M"] --> P1["P5M_STO_DET -> PB4"] -.-> M
    S2["P5M"] --> D2["IC52 powered by P5M_STO"] --> P2["P5M_DET -> PB5"] -.-> M
    S1 --> AD["Analog dividers / filters"]
    S2 --> AD
    S3["P3.3M"] --> AD --> ADC["DET2 nets -> PB0 / PB1 / PB2"] -.-> M
```

### 8.6 Shared resources and unresolved safety credit

```mermaid
flowchart LR
    P["Power upstream supply / TR1"] -.-> S["P24S / 0VS"]
    S --> F["Fan branch L22 / Q2 / S3"]
    S --> H["S2.43 -> CN8.43 provisional"] --> CN["FU3 / CN5.2 STO-side supply"]
    P -.-> C["P12C -> control IC14 -> P5M_STO"]
    C -.-> R["Shared IC13 feedback and IC10 VCC"]
    P -.-> V["P5M -> IC11 and P3.3M"]
    V -.-> M["Single IC24 test / monitor / inhibit"]
    G["Shared 0VM / connectors / layout"] -.-> R
    G -.-> M
    O["Optional CN11 Safety PCBA"] -.-> M
```