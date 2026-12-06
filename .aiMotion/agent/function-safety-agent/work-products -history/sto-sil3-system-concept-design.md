# STO SIL3 / PL e System Concept Design (Control + Power + Diagnostic MCU)

> Author role: Servo Safety Expert (design-side), `safety-expert` skill.
> Standards frame: IEC 61508-1/-2/-3, IEC 61800-5-2 (STO), EN ISO 13849-1 (PL e / Cat 3).
> **Hardware baseline: control board `v3.0_0729` (`TME85332` Rev A60) + power board 3 kW.**
> Status: **Concept design (target SIL 3 / PL e).** This is an internal design-readiness
> work product. It does **not** claim achieved SIL 3, PL e, Category 3, PFH/SFF/DCavg/CCF
> values, certification readiness, or design freeze. All quantitative results remain FMEDA /
> FTA / DFA / V&V outputs and closure obligations.

> **Revision note.** This revision re-bases the concept on the **v3.0_0729** control board and
> aligns it with the firmware concept (`sto-sil3-firmware-concept-design-exrev.md`) and
> the accepted third-party peer-review findings. Owner decisions and confirmations are design inputs
> here: **D-1** external crystal **48 MHz** (`SYSCLK = HSE 48 MHz`); **D-2** `PA9`/`PA10`/`PA11`/`PA12`
> are four independent pads used **without** SYSCFG remap; **D-3** `P3.3M_DET2` is the designated
> `P3.3M` monitoring channel; **D-4** the firmware reaction is **not credited** in the STO reaction
> budget. The software systematic capability is **SC 2 (assessor-confirmed)**, replacing the SC 3
> assumption of the first issue.
>
> **Timing re-base (supersedes the earlier provisional figures).** The system STO reaction
> requirement is **`T_STO_resp,max` < 100 ms**; the owner-confirmed **typical** hardware response is
> **33 ms**; the `OE` effective level is **2 V** and the enable-network effective series capacitance
> is **5 µF**. The previously stated `< 500 ms` requirement and the `≈ 135–195 ms` / `τ ≈ 377 ms`
> RC derivation are **withdrawn**: the time constant implied by the corrected component values
> cannot be reconciled with the confirmed 33 ms, so this concept states **no RC figure of its own**
> and refers the quantitative derivation to the hardware analysis evidence (OQ-12). Timing is now
> organised into the three separated classes of §8.

## 0. Source Evidence and Traceability

| # | Input work product | Layer | Role in this concept |
|---|---|---|---|
| I1 | `control-board-v2-0707-functional-safety-standard-review-opinion.md` | Standard review (findings STD-V2-001…009) | Defines the closure gaps this concept must address |
| I2 | `control-board-v2-0707-independent-safety-review-opinion.md` | Assessor review | Independent challenge set (cross-checked) |
| I3 | `power-board-3kw-netlist-safety-logic.md` | Power stage | Torque-producing chain, gate-drive supply, S2 boundary |
| I4 | `control-board-sto-stm32c031-datasheet-analysis.md` | Diagnostic MCU | STM32C031 diagnostic/self-monitoring capability |
| I5 | `control-board-netlist-safety-logic.md` | Control stage | Dual STO channel, PWM buffer inhibit, feedback loops |
| I6 | `control-board-sto-diagnostic-concept-design.md` (v3) | Control diagnostics | DC-only firmware boundary (D1–D8) |
| I7 | `control-board-functional-safety-block-design.md` | Architecture | HFT = 1 pure-hardware actuation decision |
| **I8** | `control-board-v3-0729-functional-safety-analysis.md` (r2) | **Control stage, v3.0_0729** | Current hardware baseline: net renames, sheet renumbering, supply-monitor re-allocation, assembly variants. **Its `STO*_EN` RC timing figures are superseded by I11** |
| **I9** | `sto-firmware-3rd-review-expert-response.md` | Peer-review disposition | Accepted third-party findings and their evidence basis |
| **I10** | `sto-sil3-firmware-concept-design-exrev.md` | Firmware layer | SC 2 firmware concept, `FW-SR-01…23`, Class A/B/C timing separation |
| **I11** | Owner-confirmed hardware timing inputs (hardware analysis evidence) | **Hardware / system confirmation** | `OE` effective level **2 V**; enable-network effective series capacitance **5 µF**; `T_STO_resp,typ` **33 ms**; system requirement **< 100 ms**. Supersedes the I8 RC-derived reaction figures |
| **I12** | `sto-sil3-firmware-concept-design-exrev-independent-assessment-2026-08-05.md` | Independent assessment | Timing-budget standards review; source of the Class A/B/C separation and the budget-shortfall rule |

**Source limitation.** Control-board and power-board logic derive from PST-netlist connectivity
with partial PDF confirmation. Signal direction, enable polarity, and safety intent are inferred
where marked. The single highest-priority physical confirmation (§12, OQ-1) — that removing
`CTL_PWM_*` at the S2/CN8 boundary removes IGBT gate drive and motor torque — is **not yet
measured**. This concept is written to be assessable, not to assert unproven results.

---

## 1. STO Safety Function Definition (closes STD-V2-001 scope, STD-V2-009 seed)

| Attribute | Definition |
|---|---|
| **Safety function** | Safe Torque Off (STO) per IEC 61800-5-2: prevent the drive from delivering torque-producing energy to the motor. |
| **Demand source** | External safety controller / machine safety circuit via hard-wired STO interface `CN5` (two independent channels, P24S-referenced). |
| **Safe state** | No torque-producing current in the motor: all six inverter IGBTs (`IGBT1` FP50R06W2E3) and the brake-chopper IGBT held OFF because the isolated gate drivers (`UCC23513` ×7) receive no drive signal. |
| **Demand mode** | High-demand / continuous mode (servo drive) → PFH route (IEC 61508). |
| **Target integrity** | **SIL 3** (IEC 61508) / **PL e, Category 3** (ISO 13849-1), architecture **1oo2, HFT = 1**. |
| **Response time** | STO demand at `CN5` → gate-drive removal at `GATE_*` within **`T_STO_resp,max` ≤ 100 ms (system requirement)**. This is a **hardware-only** budget (D-4): the owner-confirmed **typical** reference is **33 ms**, and the value declared to the user shall be the **worst-case maximum** over the specified tolerance, supply and temperature range — **never** the typical figure. Firmware reaction is **not** part of it (§8). |
| **Reset / restart** | STO is **not** auto-recovering: removal of demand alone must **not** restart motion. Restart requires an explicit, separately-generated enable (automatic restart prevention — machine-level, safety-manual obligation). |
| **Exclusions (not provided by STO)** | No electrical isolation, no braking, no controlled/quick stop, no holding torque, no protection against external/gravitational load, no motor disconnect. STO alone does not prevent coasting or vertical-axis fall. |

---

## 2. Safety Boundary and Wave Scope (closes STD-V2-002)

### 2.1 Wave partition

- **Wave 1 (this concept) = pure-hardware STO.** Torque removal is achieved by hardware only.
  Firmware provides **diagnostic coverage (DC) only** and is on the DC path, never on the
  torque-removal path (I6/I7, decisions D1–D4).
- **Wave 2 (out of scope here)** = safety-card functions (FSoE, SS1, SS2, SOS, SLS, SDI, SSM, SBC).
  `CN11 Safety PCBA` and any Safety_MCU (`IC24`) advanced functions belong to Wave 2 and must not
  couple into the Wave 1 credited chain (see §2.3).

### 2.2 Elements INSIDE the credited Wave 1 STO boundary

| Sub-function | Elements (evidence) |
|---|---|
| STO input / demand | `CN5`, channel-A conditioning (`R67/R66`), channel-B conditioning (`R96/R101`), `P24S`, `0VS` |
| Channel isolation | `PC1`/`PC2` (ch A), `PC3`/`PC4` (ch B) optocouplers |
| Enable generation | `STO1_EN`, `STO2_EN` |
| Final inhibit (control) | `IC10` and `IC11` (74HCT541) OE1 gating; PWM buffer chain `GPIO_PWM_* → IC10 → IC11 → PWM_* → CN8` |
| Control↔power boundary | `CN8` (control) ↔ **`S2`** (power, 44-pin) mating pair; nets `CTL_PWM_UH/UL/VH/VL/WH/WL/BRK` |
| Isolated gate drive | `UCC23513` ×7 (`PC8/9/10` high-side, `PC13/14/15/16` low-side+brake) |
| Torque execution | `GATE_*` networks → `IGBT1` (FP50R06W2E3 EasyPIM) |

> **CN8 ↔ S2 identity.** The control-board PWM output connector `CN8` and the power-board input
> connector `S2` are the mating pair; control-side `PWM_*` = power-side `CTL_PWM_*`. This concept
> treats the pair as one boundary interface and requires both pinouts to be reconciled (OQ-5).

### 2.3 Boundary decision for the ambiguous elements (STD-V2-002 closure)

| Element | Decision | Rationale | Residual obligation |
|---|---|---|---|
| `SF_MCU1_EN` / `SF_MCU2_EN` → `IC10.OE2` / `IC11.OE2` | **Diagnostic-only, additive-safe.** May command **only toward** the no-torque state; is **not required** to reach safe state (OE1 STO path is sufficient and independent). | A stuck/failed `SF_MCU*_EN` cannot release torque because OE1 (STO channel) independently disables the buffer. Additive inhibits are permitted; additive **enables** are not credited. | FMEDA must confirm `SF_MCU*_EN` has no state that **forces** `IC10/IC11` output enabled against an STO demand (OE truth table, OQ-2). |
| `CN11 Safety PCBA` | **Outside Wave 1 credited chain** (Wave 2 interface). | Keeps IEC 61508-3 Wave 1 exclusion clean and prevents boundary drift. | Verify no `CN11` fault can force `SF_MCU*_EN` to an enable that overrides STO (isolation/DFA). Note that `CN11` also feeds the second input of the `IC17`/`IC19` OR gates and, through `GPI01_FS`/`GPI02_FS` and `Q6`/`Q7`, can **remove** the Safety-MCU's additive-inhibit authority — neither path touches `OE1`. |
| `GPI01_FS` / `GPI02_FS` arbitration net | **Not credited.** Read-only input to the Safety-MCU. | The net is shared by `IC24` (`PB8`/`PB9`), `CN11` and the bases of `Q6`/`Q7`, whose collectors clamp `STM_EN_1/2`. `R334`/`R335` are marked **NC**, so the non-safety RZ/T2M is **not** connected to it. | Firmware must keep `PB8`/`PB9` input-only (FW-SR-21); `R334`/`R335` must be enforced as **safety do-not-populate** (§6). |
| `IC24 Safety_MCU` | **Not credited for Wave 1 STO actuation.** Diagnostic/coordination only. | Wave 1 integrity is hardware-borne (HFT = 1); Safety_MCU failure affects availability, not safe-state integrity. | If FMEDA later credits `IC24`/STM32C031 for DC, IEC 61508-3 **SC 2** software evidence applies (already scoped, §5). |
| `STM32C031` STO diagnostic MCU | **Credited for DC only** (I4/I6/I10). Never in torque-removal path. | Dynamic time-correlated tests + windowed watchdog bound its failure direction to "diagnostic unavailable", not "torque released". | Full software lifecycle **SC 2** (§5) + stuck-pass substantiation. |
| `IC64` → `SPI_MISO0_FS` | **Build-variant constraint, not a credited element.** | `IC64` is a non-tristate buffer that permanently drives the safety SPI `MISO` net toward `CN11`; it contends with `IC24.PA6`. | `IC24` and the external Safety PCBA are **mutually exclusive build variants**; the target configuration must be declared before FMEDA. |
| EDM readback | **Not present in this design.** | No external device monitoring exists on the v3 board; channel consistency is obtained by comparing the two channel observations instead (I10, FW-SR-05). | Any document text implying an EDM or an `STO*_EN` readback must be corrected. |

**Boundary rule:** no element remains "ambiguous". Every element is now either *credited actuation
(hardware)*, *credited DC (with SC 2 software obligations)*, or *excluded/monitoring*.

---

## 3. End-to-End Torque-Removal Chain (closes STD-V2-001 — the final no-torque argument)

The v2-0707 review's Critical finding STD-V2-001 was that no-torque was only argued to `CN8`.
This concept closes the argument **through the power stage to the motor** by integrating I3.

```mermaid
flowchart LR
    demand["STO demand at CN5<br/>(2 channels, P24S ref)"]
    subgraph ctl["Control board (Wave 1 hardware)"]
      chA["PC1/PC2 opto A -> STO1_EN"]
      chB["PC3/PC4 opto B -> STO2_EN"]
      buf["IC10 + IC11 74HCT541<br/>OE1 = STO inhibit"]
      pwm["PWM_* removed"]
    end
    boundary["CN8 <-> S2 boundary<br/>CTL_PWM_* de-asserted"]
    subgraph pwr["Power board (Wave 1 hardware)"]
      opto["UCC23513 x7 LEDs<br/>not driven"]
      gate["GATE_* no drive"]
      igbt["IGBT1 6-pack + brake OFF"]
    end
    motor["No torque-producing<br/>current in motor"]
    demand --> chA --> buf
    demand --> chB --> buf
    buf --> pwm --> boundary --> opto --> gate --> igbt --> motor
```

### 3.1 Torque-removal causal claim (primary, credited)

**Claim.** An STO demand on **either** channel drives `STO1_EN` or `STO2_EN` to the inhibit state,
which disables the `IC10`/`IC11` output buffers, so `CTL_PWM_*` at `S2` stop toggling. Each
`UCC23513` gate driver is an **opto-input isolated driver whose secondary output follows its
primary LED current**; with no primary drive the secondary holds the IGBT gate at the OFF level.
With all seven IGBTs OFF, no torque-producing current flows. This is the **credited** STO mechanism
and it is **independent of the gate-drive supply and of `P24S`**.

### 3.2 Secondary / defence-in-depth mechanisms (NOT independently credited yet)

| Mechanism | Effect | Credit status |
|---|---|---|
| Gate-drive supply collapse (`TR1`/`IC2` UC2844/`Q1` SMPS) | Loss of `P16H/I/J/F` → no gate drive | **Not credited** as an STO channel — single SMPS is a CCF concern (§6), not an independent channel. Confirm behaviour only. |
| `P24S` (safety 24 V, `S2.43`) removal | May remove control-side/gate-drive energy | **Causality unproven** (OQ-1). Not credited until measured. Do **not** claim P24S cutoff as a torque-removal channel without evidence. |

> **Why the primary claim does not depend on `P24S`.** Because `UCC23513` outputs follow their
> primary LED current, removing the PWM stimulus is sufficient to hold the IGBTs off regardless of
> whether gate-drive supply or `P24S` remain present. `P24S` and SMPS behaviour are **defence-in-
> depth**, and their independence/CCF must not be over-credited (STD-V2-008). If measurement (OQ-1)
> shows torque removal actually **relies** on supply collapse, the architecture must be re-analysed,
> because a single SMPS is not a 1oo2 element.

---

## 4. Architecture and SRP/CS Decomposition (closes STD-V2-004)

### 4.1 1oo2 / HFT = 1 reliability model

```mermaid
flowchart LR
    subgraph chA["Channel A (STO1)"]
      a1["CN5.3 input A"] --> a2["PC1/PC2 opto A"] --> a3["STO1_EN"] --> a4["IC10 OE1"]
    end
    subgraph chB["Channel B (STO2)"]
      b1["CN5.4 input B"] --> b2["PC3/PC4 opto B"] --> b3["STO2_EN"] --> b4["IC11 OE1"]
    end
    a4 --> comb["Series buffer inhibit<br/>IC10 -> IC11 -> PWM_*"]
    b4 --> comb
    comb --> shared["Shared final path:<br/>S2 -> UCC23513 -> IGBT1 -> motor"]
```

Each channel can **independently** inhibit torque (either buffer disabled removes PWM). This is the
1oo2 (de-energize-to-safe) structure required for HFT = 1. The **final power path** (S2 →
UCC23513 → IGBT1 → motor) is **physically shared** and is therefore a **DFA/CCF subject**, not a
redundant element (§6).

### 4.2 SRP/CS subsystem table (ISO 13849)

| SRP/CS block | Members | Channel(s) | Diagnostics applied | Notes |
|---|---|---|---|---|
| **SB1 Input** | `CN5`, input conditioning A/B | A + B (2ch) | Supply monitors (`P5M_STO_DET`, `P5M_STO_DET2`); consistency | External wiring is machine-builder responsibility |
| **SB2 Isolation** | `PC1/PC2`, `PC3/PC4` | A + B (2ch) | `STO*_TEST` dynamic loop; A/B consistency | CTR degradation, stuck output are key modes |
| **SB3 Enable logic** | `STO1_EN`, `STO2_EN` (incl. the RC network that sets the reaction time) | A + B (2ch) | A/B consistency at `STO*_TEST_FB` — **indirect**, there is no `STO*_EN` readback and no EDM | Additive `SF_MCU*_EN` excluded from credit |
| **SB4 Final inhibit** | `IC10`, `IC11` (OE1) + PWM buffer chain | Series (both must pass to allow torque) | `STM_BUF_TEST_*` buffer test + demand-time "no PWM" verification | OE-stuck-enabled is the key dangerous mode; only detectable at a demand or a proof test |
| **SB5 Boundary** | `CN8`↔`S2` connector pair, `CTL_PWM_*` | Shared | Connector integrity (design/DFA) | Single connector = CCF (§6) |
| **SB6 Gate drive** | `UCC23513` ×7, `GATE_*` networks | Shared | OC (`IC4`), measurement (`IC3/PC17/PC18`) | Driver output-stuck-on is key mode |
| **SB7 Power switch** | `IGBT1` FP50R06W2E3 | Shared | OC / desat (to confirm) | Short-circuit failure modes to FMEDA |
| **SBD Diagnostic** | STM32C031 (`IC24`), windowed IWDG, TIM1 break | DC layer | Self-diagnostics (I4/I10) | Credited for DC only, **SC 2** software |

MTTFd (per channel), DCavg (from SBD diagnostics mapped to SB1–SB7 DU modes), CCF score, and
PFHd/PFH follow from FMEDA on this decomposition (closure obligation, §7).

---

## 5. Diagnostic Concept and Software Credit (closes STD-V2-003, STD-V2-007)

### 5.1 Credit decision

- **Actuation:** hardware only (SB1–SB7). **No software is credited to reach the safe state**, and
  per **D-4** no software contribution is counted in the STO reaction time `T_STO_resp` — the
  firmware's detect/confirm/react chain is slower and less deterministic than the hardware path, so
  crediting it could not improve the reaction argument and would pull the firmware into the
  actuation role.
- **Diagnostic coverage:** **credited** and provided by the STM32C031 STO diagnostic MCU alone. The
  RZ/T2M is **not** in the diagnostic loop and provides no credited liveness (I10 §10). Because DC
  is credited, this firmware is developed under **IEC 61508-3 SC 2** (assessor-confirmed — one level
  below the SIL 3 hardware safety function, justified by its non-actuation, diagnostic-only role)
  and ISO 13849 software/validation (SW-SRS, architecture, coding standard, structural-coverage
  tests, tool qualification, validation).

### 5.2 STM32C031 diagnostic suitability (from I4)

| STO diagnostic need | STM32C031 mechanism (I4 evidence) | Use |
|---|---|---|
| 5 V rail plausibility (`P5M_STO_DET2`, `P5M_DET2`) | 12-bit ADC + **analog watchdog** (HW window, IRQ on breach, p20) | Periodic supply-range diagnostic without polling |
| 3.3 V rail plausibility (`P3.3M_DET2`, D-3) | ADC + **`VREFINT`** absolute reference | `VREF+` **is** `P3.3M`, so the divided input alone is ratiometric and constant; the rail value is obtained from `VREFINT` and `P3.3M_DET2` supplies signal-path plausibility (I10, FW-SR-20). `IC2` remains the hardware undervoltage backstop |
| Edge-critical supply detect (`P5M_STO_DET`, `P5M_DET`) | EXTI latches sub-clock pulses (p19) | High-priority falling-edge capture. **In v3 both digital detectors are on 5 V rails** |
| Program-flow / stuck-pass defence | **Windowed IWDG (LSI)** + evidence-conditional refresh + LSI/system-clock cross-measurement | Required program-flow supervision. WWDG is **not** in the baseline; it stays available if the FMEDA needs a second, sysclk-domain watchdog |
| Local safe-state on internal fault | SRAM parity / CPU hard-fault / CSS → **TIM1 timer break** (Table 4, p16). `STM_EN_1` = `PB6` = `TIM1_CH3`, `STM_EN_2` = `PB7` = `TIM1_CH4`, idle states set to inhibit | **Adopted** as a CPU-independent hardware-forced **additive inhibit** (I10, FW-SR-19). Still **not credited** for DC until RM0490 confirmation + fault injection |
| Clock integrity | HSE 48 MHz + **CSS**, HSI fallback, LSI for IWDG (D-1) | Three diverse clock sources; CSS trip raises the TIM1 break and latches a fault |
| Status reporting to RZ/T2M | **SPI1 slave** (RZ/T2M is master) | Master-polled display/log only — **non-safety, no liveness credit** |

**Caveats (I4).** Datasheet is **preliminary (DS13867 Rev 1) and NDA**; **no register maps** (defer
to RM0490); STM32C031 is a **general-purpose (non-lockstep, parity-not-ECC)** MCU. No DC/SFF value
may be assumed from these mechanisms — each must be substantiated in FMEDA and validated.

### 5.3 Diagnostic-to-failure-mode mapping seed (STD-V2-007)

| SRP/CS block | Dangerous-undetected (DU) mode | Diagnostic | Detection window / reaction |
|---|---|---|---|
| SB2 opto A/B | Stuck output, CTR loss | `STM_STO*_TEST` dynamic loop → `STO*_TEST_FB` | Within `Tdiag_OPTO`; react `Treact` (§8) |
| SB3 enable | `STO1_EN`/`STO2_EN` stuck allow | A/B consistency between the two `STO*_TEST_FB` observations (no EDM, no `STO*_EN` readback) | Within `Tdiag_CONSIST` |
| SB4 buffer | `IC10`/`IC11` OE stuck-enabled, output stuck-active | `STM_BUF_TEST_*` buffer test + demand-time "no PWM" verification + PWM plausibility | Startup + `Tdiag_BUF`; **OE-stuck-enabled is only revealed at a real demand or at the proof test** |
| SB1/SB6 supply | `P5M_STO`/`P5M` out of range | ADC analog watchdog + digital monitors | EXTI/IRQ, near-immediate |
| SB1/SB6 supply | `P3.3M` out of range | `VREFINT` absolute measurement + `P3.3M_DET2` plausibility (FW-SR-20); `IC2` hardware backstop | Within `Tdiag_SUPPLY` |
| SBD MCU | Halt / stuck-pass | Windowed IWDG with evidence-conditional refresh + timebase cross-measurement | Within the **stated watchdog maximum detection time** derived from the IWDG window at worst-case LSI tolerance (§8.2) |
| SBD MCU | SRAM parity / CPU lockup / CSS trip | TIM1 break → hardware-forced additive inhibit (FW-SR-19) | Immediate, CPU-independent |

Every diagnostic here yields DC **only after** test interval, thresholds, pass/fail timing,
stuck-pass analysis, and fault-injection results are supplied (FMEDA/V&V, §7).

---

## 6. DFA / CCF Analysis (closes STD-V2-008)

| CCF / dependent-failure item | Source | Affected claim | Required mitigation evidence | Priority |
|---|---|---|---|---|
| Single `CN8`↔`S2` connector carries all `CTL_PWM_*` + `P24S` + `0VS` | I3 §2, I5 | Boundary integrity, channel independence | Connector reliability, pin-fault (open/short/adjacent-short) analysis, vibration/crimp, keep-out | **High** |
| Single SMPS `TR1`+`IC2`(UC2844)+`Q1` produces **all** gate-drive rails | I3 §3.1 | Do not credit supply collapse as an independent STO channel | FMEDA supply-fault injection; confirm primary STO (PWM removal) is supply-independent (§3.1) | **High** |
| Low-side + brake share **`P16F/N8F`** rail (3 IGBTs + brake) | I3 §3.1 | Common-mode loss/enable of 3 low-side legs | Supply partitioning/DFA; effect analysis on simultaneous low-side behaviour | **High** |
| `P24S` shared safety 24 V, causality to torque unproven | I3 §5, I5 | STO channel independence, supply CCF | OQ-1 measurement; do not over-credit `P24S` | **High** |
| Shared supplies/grounds `P5M_STO`, `P5M`, `P3.3M`, `0VS`, `0VM` | I1 §5, I5 | Channel independence | Layout/grounding/EMC/EFT/surge/ESD review | Medium |
| **Shared feedback buffer `IC13` (`74LVC2G17`, `P5M_STO`) carries both channel observations** | I8, I10 | Both diagnostic loops lose their return leg together | HW-FMEDA/DFA cut-set; firmware sees it only as both-channel loss or `P5M_STO` fault | **High** |
| **Shared reset domain: `IC2` (SGM809B) resets both the RZ/T2M and the Safety-MCU; `CN11.6 FUSA_RST` also reaches the Safety-MCU** | I8 | Simultaneous loss of the diagnostic layer and the main controller | Reset-cause qualification (FW-SR-17); confirm `IC2` output stage and the one-way `D15` path | Medium |
| **Assembly variants: "NC" 0 Ω / 10 kΩ parts that would bypass credited elements if fitted** — `R57`…`R63` (bypass the second series buffer `IC11`, HFT 1→0), `R455`/`R456` (bypass the `IC17`/`IC19` OR), `R507`/`R508` (brake OR), `R334`/`R335` (connect the non-safety RZ/T2M to the arbitration net) | I8 §6.8 | Silent loss of redundancy or of the arbitration boundary | Enforce a **safety do-not-populate list** in the BOM + AOI + first-article and end-of-line test | **High** |
| Common logic family (74HCT541 both channels; 74LVC ORs) | I5 | Systematic/common-component CCF | Diversity or ISO 13849 CCF scoring justification | Medium |
| Shared diagnostic MCU (STM32C031) for both channels' DC | I4/I6 | DC common-mode (stuck-pass) | Dynamic-timing diversity + windowed IWDG with evidence-conditional refresh; stuck-pass residual-rate FMEDA | Medium |
| Shared thermal zone of `IGBT1` 6-pack | I3 | Final power-path CCF | Thermal/derating analysis | Medium |

CCF must be **substantiated**, not just listed: ISO 13849-1 Annex F scoring (target ≥ 65) and/or
IEC 61508 β-factor rationale, backed by layout/separation/diversity evidence.

---

## 7. Quantitative Targets and Closure Obligations (STD-V2-005, STD-V2-006)

**No values are asserted.** The following are **targets** and the evidence that must produce them.

| Quantity | Target | Evidence to produce it |
|---|---|---|
| Architecture | 1oo2, HFT = 1 | §4 decomposition + single-fault analysis |
| PFH (IEC 61508) | ≤ 1e-7 /h (SIL 3, high-demand) | FMEDA with failure-rate source (e.g. SN 29500 / IEC 62380 / field data) + mission profile |
| SFF | ≥ 99 % (Type B, HFT = 1, Route 1H) *or* Route 2H reliability data | FMEDA safe/dangerous split + DC |
| DCavg (ISO 13849) | ≥ 90 % (Category 3 / PL e) | §5.3 diagnostics mapped to DU modes, validated |
| MTTFd (per channel) | High (per ISO 13849 Table) | Component counts + failure rates per channel |
| CCF score | ≥ 65 (Annex F) | §6 mitigations with evidence |
| Proof-test interval (PTI) | Application input | Latent-fault coverage (§8) + safety manual |
| Process safety time (PST) / machine stopping performance | Application input (system owner) | Upstream allocation of `T_STO_resp` from the machine's stopping performance / safety distance per EN ISO 13855 (§8.1) |
| Maximum STO demand rate + mission profile | Application input (system owner) | Governs the **Class B** diagnostic interval and therefore the admissibility of the DC credit (§8.2) |

Mission profile, service life, and proof-test interval are **system/FSM inputs** required before
calculation.

---

## 8. Timing and Response

Three classes of time are used and are **deliberately kept apart**: **Class A** is the
safety-function time, carried by hardware and credited; **Class B** is the diagnostic time, for
which the firmware is credited with diagnostic coverage only; **Class C** are non-interference
constraints that exist so that Class B activity can never disturb Class A. **No value from one class
may be used to relax another class**, and no analysis, tuning, optimisation or measurement result
may transfer timing credit from Class A to Class B — any such transfer re-opens the SC 2 allocation
of §5 and re-classifies the firmware as an actuation channel.

### 8.1 Class A — safety-function timing (hardware, credited)

| Quantity | Definition and measurement boundary | Value | Evidence |
|---|---|---|---|
| `T_STO_resp,max` | From the `CN5` demand crossing the guaranteed-off input threshold, to removal of the last active gate drive at `GATE_*` | **≤ 100 ms (system requirement)** | Worst-case measurement report (VV-11) |
| `T_STO_resp,typ` | Same boundary, nominal conditions | **33 ms** — modelled / simulated / calculated reference; **shall not be published as the declared STO response time** | Hardware analysis evidence (I11) |
| Worst-case corner | Enable-network tolerance, `OE` effective-level tolerance, supply tolerance, temperature range | **To be confirmed** | Hardware tolerance analysis (OQ-9) |
| Upstream allocation | The drive's share of the machine's overall stopping performance / safety distance (EN ISO 13855) | System input | Machine-level safety requirement (OQ-6) |

**Confirmed hardware inputs.** These are **design inputs** to this concept, not results derived in
it:

| Class A input | Confirmed value / status | Where the evidence lives |
|---|---|---|
| `OE` effective level | **2 V** | Hardware analysis work product (I11) |
| Enable-network effective series capacitance | **5 µF** | Hardware analysis work product, corrected network values (I11) |
| `T_STO_resp,typ` | **33 ms** | Hardware analysis work product (I11) |
| System reaction requirement | **< 100 ms** | System safety requirement specification |

> **Margin status and the withdrawn RC derivation.** The confirmed **33 ms** typical leaves roughly
> a **3×** margin to the **< 100 ms** requirement. Margin may only be claimed against the
> **worst-case maximum**, which is **not yet measured**, so the Class A margin is **provisional**
> and the worst-case corner is a closure-critical unknown. The time constant implied by the
> corrected component values and the confirmed typical response are **not yet reconciled**
> (**OQ-12**); publishing a recomputed figure would re-create that inconsistency, so this concept
> deliberately states **no RC or attenuation figure of its own**. The enable-network component
> values nevertheless remain **change-controlled safety-relevant hardware parameters**.

The firmware contributes **nothing** to this class (D-4, §5.1).

### 8.2 Class B — diagnostic timing (firmware, credited for DC only)

The firmware neither actuates nor accelerates torque removal, so its diagnostic interval is **not**
governed by the STO reaction time. It is governed by the conditions under which a DC credit is
admissible in an HFT = 1 / Category 3 architecture: a dangerous fault in one channel shall be
revealed **before the next demand** and **before a second independent fault can accumulate**.

| Quantity | Rule | Owner / input |
|---|---|---|
| DTI | Sampling + n-out-of-m confirmation + decision are **all** inside the DTI | Firmware (`Tdiag_*`, I10 §7) |
| Diagnostic reaction | Confirmed detection → additive inhibit asserted + fault latched; worst-case value established by **measurement** | Firmware |
| Demand-rate adequacy | The fault shall be revealed **before the next STO demand**, with an order-of-magnitude margin to the assumed maximum demand rate | System: maximum demand rate + mission profile (OQ-6) |
| Fault-accumulation bound | Detection + reaction + repair or shutdown shall fit the multiple-fault tolerance assumed in the reliability model | System: **MTTR** + post-detection policy, safety manual |
| PFH consistency | The DTI used here shall be the **same interval** used in the PFH / PFHd calculation | FMEDA (§7) |
| Latent-fault coverage | DU modes not covered online → defined **PTI** + safety-manual maintenance, consistent with the assumed mission time | System / FSM (OQ-6) |
| Watchdog liveness | Safety-MCU halt / runaway revealed within a **stated maximum detection time**, derived from the IWDG window at the **worst-case LSI tolerance in both directions** — *not* stated against PST | Firmware; no peer heartbeat exists |

### 8.3 Class C — non-interference constraints (Class B shall never disturb Class A)

| Constraint | Rule |
|---|---|
| Test pulse vs demand filter | Test pulse ≈ 200 µs ≪ the 10 ms real-demand qualification filter (I10, FW-SR-16) |
| Structural attenuation | The `STO*_EN` network is a low-pass whose time constant is **orders of magnitude longer** than a test pulse, so the excursion a test pulse can produce at `OE1` stays far below the confirmed **2 V** `OE` effective level. This is a **hardware** property, independent of any firmware filter; the numeric attenuation and its tolerance sensitivity live in the hardware analysis evidence and are not restated here |
| A/B skew | Hardware channel skew (opto CTR spread + enable-network tolerance) shall be bounded and shall be smaller than the firmware mismatch-detection window |
| Diagnostic activity | No diagnostic action may delay, mask or override a valid STO demand (VV-12, FW-SR-02) |

> **Budget-shortfall rule.** If the **Class B** budget cannot be met, the **DC credit shall be
> reduced in the FMEDA** — the safety requirement shall not be relaxed. If the **Class A** budget
> cannot be met, a **hardware change request** shall be raised. Neither class may be closed by
> borrowing margin from the other.

`PST`, `PTI`, the assumed maximum STO demand rate and the mission profile are **system inputs**
(system / FSM owner, OQ-6). Firmware `Tdiag_*`, `Tsettle_*` and the diagnostic reaction time
(I10 §7) are sized to satisfy §8.2 only. Apart from the Class A figures above, no numeric timing
value is asserted here.

---

## 9. Reset / Restart and Fault Reaction

- **Automatic restart prevention:** removal of STO demand must not by itself restart motion; an
  explicit, separately generated enable is required (machine-level; safety-manual obligation).
- **Fault reaction:** any confirmed diagnostic mismatch, supply fault, or watchdog timeout → latch
  fault, hold the internal PWM permission disabled (`STM_EN_1/2` = inhibit), keep the drive in the
  no-torque state, log fault code + timestamp + control quantities to NVM (per repo safety
  constitution §4), require a controlled reset.
- **Safe defaults:** the internal PWM permission defaults to DISABLED on power-up/reset; the
  `STM_EN_*` hardware pull-ups and the TIM1 idle states hold the same direction before the CPU
  runs; every diagnostic fault keeps it disabled. There is no `PWM_PERMISSION` pin on this board —
  the permission is an internal state expressed through `STM_EN_1`/`STM_EN_2`.

---

## 10. Safety Manual Assumptions (closes STD-V2-009 seed)

| Topic | Integration obligation |
|---|---|
| STO limits | STO is not isolation, not braking, not controlled stop, not holding torque; does not prevent coasting or vertical-load fall. |
| External wiring | Two independent STO channels from a certified safety controller; dual-channel demand is the credited HFT = 1 state. |
| Restart | Machine must provide automatic restart prevention; STO demand removal alone must not restart. |
| Proof test | Perform STO proof test at the defined PTI; procedure to be provided (fault-injection style, §11). |
| Environment / EMC | Installation (e.g. IP54 cabinet), grounding, cable routing, EMC/EFT/surge conditions per drive specification. |
| Vertical / stored energy | External brake / mechanical measures required for suspended loads; STO does not hold load. |
| Residual risks | List residual dangerous failures and exclusions; do not over-credit the drive STO boundary. |

---

## 11. Verification and Validation Plan (seeds; closes STD-V2 V&V gaps)

| V&V case | Method | Pass criterion | Closes |
|---|---|---|---|
| **VV-1 Final no-torque (system)** | Assert STO at `CN5`; force `CTL_PWM_*` active at S2; measure `GATE_*` and motor current | No IGBT gate drive; no torque-producing motor current | STD-V2-001, OQ-1 |
| VV-2 Single-fault ch A | Force `STO1_EN` inhibit, `STO2_EN` allow (and reverse) | Torque removed on single-channel demand | HFT = 1 |
| VV-3 `SF_MCU*_EN` fault | Drive `SF_MCU*_EN` to every state under STO demand | Cannot force buffer output enabled against STO | STD-V2-002, OQ-2 |
| VV-4 Supply-collapse dependency | Cut gate-drive SMPS / `P24S` with PWM forced active | Characterise (must confirm primary STO is supply-independent) | STD-V2-008, OQ-1 |
| VV-5 Low-side shared rail | Remove `P16F` | Characterise common-mode effect on 3 low-side + brake | STD-V2-008 |
| VV-6 Opto diagnostic | Inject CTR loss / stuck output; run `STO_TEST` | Detected within `Tdiag_OPTO`; reaction ≤ `Treact` | STD-V2-007 |
| VV-7 Supply monitors | Force `P5M_STO`/`P3.3M` out of range | ADC analog-watchdog IRQ + digital monitor low; safe reaction | STD-V2-007 |
| VV-8 Diagnostic-MCU halt | Halt STM32C031 / stall scheduler | Watchdog reset to safe default within the **stated watchdog maximum detection time** (§8.2); **torque stays removed** | STD-V2-003 |
| VV-9 Connector fault | Open/short/adjacent-short S2/CN8 PWM + P24S pins | No dangerous torque enable | STD-V2-008 |
| VV-10 EMC/environment | EFT/surge/ESD/thermal per profile | No loss of STO safe state | STD-V2-006/008 |
| **VV-11 STO reaction time** | Remove the `CN5` demand; oscilloscope on `STO1_EN`/`STO2_EN` and on `GATE_*`. Repeat over the **tolerance, supply and temperature corners** to establish the worst case | `T_STO_resp,max` ≤ **100 ms** at the worst-case corner; the nominal measurement is consistent with the confirmed **33 ms** typical reference. The measured worst case — not the typical — becomes the declared response time (§8.1) | D-4, §1, OQ-9 |
| **VV-12 Test-pulse non-interference** | Inject 200 µs, 1 ms and 10 ms test pulses while running | `STO*_EN` excursion stays far below the confirmed **2 V** `OE` effective level; PWM uninterrupted; no torque disturbance | I10 FW-SR-04/16 |
| **VV-13 TIM1 hardware-forced inhibit** | Inject an SRAM parity error, force CPU lockup, stop the HSE | `PB6`/`PB7` reach the inhibit level with the CPU unresponsive; PWM removed at `CN8` | I10 FW-SR-19 |
| **VV-14 `P3.3M` monitoring** | Bias `P3.3M` to 3.0 / 3.3 / 3.6 V | `VREFINT`-derived value tracks the rail; out-of-window latches `SUPPLY_FAULT`; `P3.3M_DET2` stays mid-scale | D-3, FW-SR-20 |
| **VV-15 Arbitration pins** | Attempt to drive `PB8`/`PB9`; raise `GPI0x_FS` from `CN11` | Firmware never drives them and detects a wrong pin mode; `OE1` path unaffected by the clamp | FW-SR-21 |
| **VV-16 Assembly variants** | AOI / first-article / end-of-line inspection | `R57`…`R63`, `R455`, `R456`, `R507`, `R508`, `R334`, `R335` are **unpopulated** | §6 |

Each case traces to an SRS requirement and an FMEDA/FTA node.

---

## 12. Residual Risks and Open Questions

| ID | Open question | Impact if unresolved | Owner |
|---|---|---|---|
| **OQ-1** | Does removing `CTL_PWM_*` at S2 (or cutting `P24S`) actually remove IGBT gate drive and motor torque? | Whole no-torque claim (STD-V2-001) unproven; may reveal supply-dependency (not 1oo2) | Power HW / V&V |
| OQ-2 | OE truth table of `IC10`/`IC11` for all `STO*_EN` × `SF_MCU*_EN` combinations | Boundary credit of `SF_MCU*_EN` | Control HW / FMEDA |
| OQ-3 | Are `RY1`/`RY2` (power board) safety-related (motor disconnect / dynamic brake)? | Additional safety functions may be miscredited | Power HW / safety-assessor |
| OQ-4 | Is `IC4` (AMC23C12) OC protection credited? Thresholds/latch/reaction? | Hardware protection DC | Power HW / FMEDA |
| OQ-5 | Reconcile `CN8`(control) ↔ `S2`(power) pinout including netlist rename warnings | Boundary correctness | Both HW owners |
| OQ-6 | PST, PTI, **maximum STO demand rate**, mission profile, service life, **MTTR / post-detection policy** | All quantitative targets (§7) blocked; without the demand rate and MTTR the **Class B** DC credit (§8.2) cannot be closed | System / FSM |
| ~~OQ-7~~ | ~~Is `TIM1 BKIN` to be credited as a local actuator, or monitor-only?~~ **Resolved:** adopted as a CPU-independent **hardware-forced additive inhibit** (`PB6` = `TIM1_CH3`, `PB7` = `TIM1_CH4`, idle = inhibit), **not** credited as an actuation channel. DC credit still pending RM0490 confirmation + fault injection. | — | Firmware safety (FW-SR-19) |
| **OQ-8** | Which build variant is the target product: on-board Safety-MCU `IC24`, or the external Safety PCBA via `CN11`? `IC64` permanently drives `SPI_MISO0_FS` and `Q6`/`Q7` can strip `IC24`'s inhibit authority, so the two are mutually exclusive | Determines who owns `OE2`, the DC allocation, and the whole §2.3 boundary table | System safety / HW |
| **OQ-9** | Establish `T_STO_resp,max` by **worst-case measurement** over the tolerance, supply and temperature corners, and confirm the **< 100 ms** requirement against the machine-level hazard analysis / stopping-performance allocation. The enable-network component values remain change-controlled safety-relevant parameters | The Class A margin stays **provisional** and no response time may be declared; if the requirement is ever tightened below the hardware capability, firmware would have to be credited → SC 2 allocation void | System / FSM + Control HW |
| **OQ-12** | Reconcile the time constant implied by the corrected enable-network values (effective series capacitance **5 µF**) with the confirmed **33 ms** typical response, and document the reconciliation in the hardware analysis work product | §8.1 Class A evidence chain is incomplete; until then no RC or attenuation figure may be published in any concept document | Control HW |
| **OQ-10** | Confirm the `IC17`/`IC19` OR truth table and the `OE1` × `OE2` combination table by measurement (still the single most load-bearing unproven item) | `SF_MCU*_EN` boundary credit, FW-SR-02 | Control HW / FMEDA |
| **OQ-11** | Is the `VREFINT` calibration accuracy sufficient for the required `P3.3M` window? If not, an independent 3.3 V window comparator must be re-added | 3.3 V rail DC | Firmware safety / HW |

---

## 13. Handover

- **safety-assessor:** independently challenge the §3 primary causal claim (supply-independence),
  the §2.3 boundary decisions, and the §6 CCF sufficiency; verify no over-credit of `P24S`, single
  SMPS, `RY1/RY2`, or diagnostics.
- **safety-standard:** confirm IEC 61800-5-2 evidence expectation for power-stage torque removal,
  and IEC 61508 / ISO 13849 treatment of a **mixed signal-channel (1oo2) + shared power-path**
  architecture (how DCavg/CCF/HFT are argued across the shared SB5–SB7 blocks).
- **FMEDA / reliability:** execute §4 decomposition → §7 quantities; map §5.3 diagnostics to DU modes.
- **Control hardware:** close **OQ-12** (reconcile the enable-network time constant with the
  confirmed 33 ms) and own the worst-case `T_STO_resp` measurement of **OQ-9** / VV-11.
- **Firmware safety:** own the **SC 2** software evidence for the credited DC firmware
  (`sto-sil3-firmware-concept-design-exrev.md`) and close OQ-11.

---

## 14. Standard-Review Closure Cross-Reference

| Review finding (I1) | Status in this concept | Where |
|---|---|---|
| STD-V2-001 STO safe state not complete | **Scoped closed** (argument to motor + VV-1) — pending OQ-1 measurement | §1, §3, §11 |
| STD-V2-002 Boundary not closed (`SF_MCU*`, `CN11`, `IC24`) | **Closed by decision** (all ambiguous elements classified) | §2.3 |
| STD-V2-003 IEC 61508-3 software applicability | **Decided** (DC credited → **SC 2** obligations) | §5 |
| STD-V2-004 SRP/CS decomposition incomplete | **Provided** (SB1–SB7 + SBD) | §4.2 |
| STD-V2-005 Category 3 / PL e evidence absent | **Targets + closure path** (no value asserted) | §7 |
| STD-V2-006 IEC 61508 SIL3 evidence absent | **Targets + closure path** (no value asserted) | §7 |
| STD-V2-007 Diagnostics not mapped | **Mapping seed** provided | §5.3 |
| STD-V2-008 CCF/DFA not established | **Analysis + evidence obligations** | §6 |
| STD-V2-009 Safety manual only seeded | **Assumptions defined** | §10 |
</content>
</invoke>