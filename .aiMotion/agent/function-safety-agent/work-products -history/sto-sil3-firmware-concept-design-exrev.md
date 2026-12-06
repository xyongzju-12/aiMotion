# STO SIL3 / PL e Firmware Concept Design — Safety-MCU (STM32C031), Diagnostic-Coverage Layer

> Standards frame: IEC 61508-3 (software, **SC 2 — confirmed by the external assessor**),
> IEC 61508-2 (DC/SFF context), IEC 61800-5-2 (STO), EN ISO 13849-1 (PL e software / validation).
>
> Status: **Concept design (firmware layer of the target SIL 3 / PL e STO) — not frozen.** This
> document does **not** claim achieved SIL 3, PL e, Category 3, a diagnostic-coverage (DC) value,
> PFH/SFF, tool qualification, or certification readiness. All DC and software-capability results
> remain FMEDA / structural-coverage / V&V outputs. Items still to be confirmed (hardware truth
> tables, polarities, PST / demand-rate allocation, watchdog-coverage substantiation) are marked inline as
> **to be confirmed** and are consolidated, with their closure gates, in **§12**.
>
> **Normative reference material.** This document is self-contained. The only external material it
> relies on is objective, provided reference documentation assumed available to every reviewer: the
> **control-board circuit schematic (`TME85332_A60_01`)** and the **STM32C031 datasheet /
> reference manual (RM0490)**. Component designators (`IC24`, `PC1`…), net names (`STO1_EN`, `P5M_STO_DET`…),
> connectors (`CN5`, `CN8`) and MCU peripheral names (IWDG, EXTI, CRC…) used below are defined in
> those documents. No other document is required to review this concept.

---

## 1. Definitions and Referenced Hardware

### 1.1 Hardware blocks (plain names)

The diagnosed hardware is the control board **(`TME85332_A60_01`)**. Every pin,
net and device name in this document is bound to that schematic, and the hardware facts stated in this
section are confirmed by the hardware / system owner and are treated as **design inputs** for the
firmware concept. The hardware is referred to by **plain functional names** throughout, each mapping
to concrete parts as follows:

| Plain name | Schematic realization | Function |
|---|---|---|
| **Opto input stage** (channel A / channel B) | `PC1`/`PC2` (ch A), `PC3`/`PC4` (ch B) `TLP293` opto-couplers on the `CN5` STO demand inputs (`PC1`/`PC3` = main demand path; `PC2`/`PC4` = dynamic test-loop injection into the **same** channel node) | Galvanically isolated 1oo2 STO demand acquisition; each channel independent |
| **Enable chain** | Logic from the opto outputs generating `STO1_EN` / `STO2_EN` | Converts the isolated demand into the per-channel hardware enable signals |
| **Feedback buffer** | `IC13` (`74LVC2G17`), supplied from `P5M_STO`; receives **both** Channel A and Channel B opto-collector nodes and drives `STO1_TEST_FB` / `STO2_TEST_FB` to the Safety-MCU. The tap sits **upstream** of the `STO*_EN` RC network, so this signal observes the **opto / demand node**, not the `OE1` level | Buffers **both** channel feedback legs — a **shared hardware element** (common-cause point) between the two otherwise-independent test loops |
| **Output buffer stage** | `IC10` / `IC11` (`74HCT541`) output buffers, output-enable pins **OE1** (hardware STO inhibit, `STO*_EN`) and **OE2** (additive inhibit: `IC17`/`IC19` `74LVC1G32` **OR** of the Safety-MCU `STM_EN_*` **and** the external Safety-PCBA `SF_MCU*_1` via `CN11`) | Gates the PWM signals toward the power stage (`CN8`); disabling OE removes all gate drive |
| **Supply monitors** | Digital detectors `P5M_STO_DET` (`IC55`) and `P5M_DET` (`IC52`) — **both sit on 5 V rails**; range detectors `P5M_STO_DET2`, `P5M_DET2`, `P3.3M_DET2` | The two 5 V rails have **diverse** observation (fast digital edge + independent range). The `P3.3M` rail has **no digital detector**; `P3.3M_DET2` is its **designated monitoring channel**, and the constraint imposed by `VREF+ = VDDA = P3.3M` is resolved in **FW-SR-20** (`P3.3M_DET2` + `VREFINT`), with the `IC2` supervisor as the hardware undervoltage backstop |
| **Buffer-test path** | `STM_BUF_TEST_1/2` stimulus and feedback nets | Test stimulus/return used to diagnose the output buffer stage |
| **Safety-MCU** | `IC24` = `STM32C031K4U6` (Arm Cortex-M0+, 16 KB Flash, 12 KB SRAM with parity, 32-pin). `VDD/VDDA` (pin 4) = `P3.3M`, `VSS/VSSA` (pin 5) = `0VM`. The `OSC2A` crystal on `PC14`/`PC15` is the **48 MHz** type, so `SYSCLK = HSE 48 MHz`; the STM32C0 family has no PLL, so an external crystal is the only route to that frequency. `PA9`, `PA10`, `PA11`, `PA12` are **four independent physical pads**, usable as four separate GPIOs as long as the SYSCFG `PA11_RMP` / `PA12_RMP` remap stays **disabled** (FW-SR-22) | The diagnostic MCU running the firmware specified here |
| **Arbitration net** | `GPI01_FS` / `GPI02_FS` — a three-point net shared by `IC24` (`PB8`/`PB9`), `CN11` (external Safety PCBA) and the bases of `Q6`/`Q7`, whose collectors clamp `STM_EN_1` / `STM_EN_2`. `R334`/`R335` are marked **NC (not fitted)**, so the RZ/T2M is **not** on this net | Lets the external Safety PCBA override the Safety-MCU's additive inhibit; does **not** touch the `OE1` hardware STO path |
| **Main controller** | RZ/T2M motion-control MCU. Link to `IC24` is **SPI1 with the RZ/T2M as master and `IC24` as slave** (chip-select `SPI_SSL01_STM`) | Displays/records Safety-MCU status; **outside the STO safety boundary** |

**Confirmed hardware reaction time.** Torque removal is carried entirely by the hardware chain `CN5`
demand → opto input stage → `STO1_EN` / `STO2_EN` → `OE1`. The confirmed **typical** response
reference for this chain is **33 ms**; the value declared to the user shall be the **worst-case
maximum** over the specified tolerance, supply and temperature range, and the system STO reaction
requirement is **< 100 ms**. The firmware detect → confirm → react chain is **slower and less
deterministic** than the hardware chain, so it is **not credited** in the STO reaction budget;
firmware timing is a **diagnostic** budget only, kept separate from the hardware reaction budget
(§7.2).

### 1.2 Terms

| Term | Meaning |
|---|---|
| **DC** | Diagnostic coverage (IEC 61508-2) |
| **SC 2** | Systematic capability 2 (IEC 61508-3) — the **confirmed** development level for this firmware (§1.3, §11) |
| **DTI** | Diagnostic test interval — worst-case time from fault occurrence to confirmed detection, **including sampling and n-out-of-m confirmation time** (§7) |
| **`Treact`** | Reaction-time / delay-time **budget** from confirmed detection to safe outputs; a commissioning-time configuration item (§7). Its realized, measured value on target is `Treact,fw` |
| **`Treact,fw`** | **Class B** firmware reaction time actually achieved: confirmed detection → additive inhibit asserted + fault latched; established by worst-case measurement at 48 MHz (§7.2) |
| **PST** | Process safety time — system-level input (§7). For this STO the drive-level reaction requirement is derived from the machine's overall stopping performance / safety distance (EN ISO 13855), not from PST alone |
| **PTI** | Proof-test interval for faults not covered online |
| **`T_STO_resp`** | STO response time of the **hardware** path, from the `CN5` demand threshold to gate-drive removal at `CN8`; declared as a **worst-case maximum** `T_STO_resp,max` (§7.2). `T_STO_resp,typ` is the nominal-condition reference value and is **not** the declared figure |
| **`Tmismatch_max`** | Maximum permitted duration of A/B channel disagreement before a fault is latched (FW-SR-05); a **Class B** parameter |
| **`Tskew,hw,max`** | Maximum hardware channel skew between channel A and channel B (opto current-transfer-ratio spread + enable-network tolerance); a hardware input that bounds `Tmismatch_max` from below (§7.2, §12.2) |
| **MTTR** | Time from confirmed detection to repair or shutdown; an input to the hardware reliability model and to the fault-accumulation argument, defined in the safety manual |
| **Class A / B / C** | The three deliberately separated classes of time used in this document: **A** = safety-function time (hardware, credited), **B** = diagnostic time (firmware, credited for DC only), **C** = non-interference constraints (firmware, no credit). No value from one class may be used to relax another (§7.2) |
| **EDM** | External Device Monitoring — **not used** in this design; replaced by the A/B feedback truth table (FW-SR-05) |
| **Additive inhibit** | A firmware output that can command **only toward** the no-torque state and is **not required** for the hardware to reach the safe state |
| **Uncontrolled reset** | Any reset whose cause is not an authorized power-on / pin / commanded reset: watchdog reset, hard-fault escalation, unexpected software reset |
| **Reset cause** | The recorded trigger of the last MCU reset (power-on / BOR, NRST pin, commanded software, IWDG, hard-fault escalation), read from the reset status flags at startup to select the startup path (FW-SR-17) |
| **DU** | **Dangerous Undetected** — a dangerous failure mode not revealed by any diagnostic; the aim of the diagnostics (§5.2) is to turn DU into **DD** (Dangerous Detected) |
| **Completion token set** | The per-cycle collection of independent, time-bounded evidence tokens (one per diagnostic module: sequence + inverted copy + timestamp) that is the **sole** interface to the state machine and watchdog — a plain boolean "PASS" is never accepted (§4.2, §9) |
| **Token-fed refresh** | The windowed-IWDG feeding rule: the watchdog is refreshed **only** when a fresh, complete completion-token set is present this cycle — never by the state machine and never by a bare PASS (§9) |

> **Terminology rule.** The table above is the **single canonical definition table** for the timing
> symbols used in this document; no other section redefines them. The phrase **"response time"** is
> reserved exclusively for the Class A hardware quantity `T_STO_resp`. Firmware-side times are called
> **"diagnostic test interval" (DTI)** and **"reaction time" (`Treact` / `Treact,fw`)** and are never
> called a response time, so that no reader can read a firmware figure as an STO response figure.

### 1.3 Safety position (summary)

- Torque removal is **hardware-borne**: `CN5` demand → opto input stage → enable chain
  (`STO1_EN`/`STO2_EN`) → output buffer stage OE1 → PWM removed. An unpowered, halted, reset, or
  misbehaving Safety-MCU **cannot prevent** torque removal on a valid STO demand.
- The firmware is credited for **diagnostic coverage only** and for blocking unsafe re-enable. Its
  only physical credited outputs on Rev A60 are `STM_EN_1` (`PB6`) and `STM_EN_2` (`PB7`) → OR →
  `OE2`, and they are **additive inhibits**. The Safety-MCU **hosts no unrelated application** — it
  runs **only** the safety-diagnostic function — so no
  hardware partitioning (MPU) is required; the non-credited status-reporting code must still not
  interfere with the credited task (bounded WCET, static allocation, explicit memory ownership).
- **Systematic capability: SC 2 — confirmed.** The external assessor has accepted the one-level
  reduction from the SIL 3 hardware safety function for this diagnostic (non-actuation) firmware.
  The software lifecycle in §11 is executed at SC 2. The supporting rationale (independence of the
  diagnostic from the diagnosed function; a diagnostic-firmware failure does not disable the
  hardware safety function; detection of diagnostic failure by the measures in §9) is recorded in
  the assessment file and is not re-argued here.
- **Concept scope rule.** This document states **what** safety mechanism exists and **why** it is
  credited. **How much / how exactly** — register-level programming detail, cycle-by-cycle
  scheduling breakdowns, tolerance-corner derivations, log and wear structures — is maintained in
  the implementation and V&V artifacts. Only the numeric values that define an architectural
  assumption are stated here; a number that is not load-bearing for the safety argument does not
  belong in this document.

---

## 2. Firmware Safety Boundary

```mermaid
flowchart LR
    subgraph hw["Hardware STO (NOT firmware)"]
      cn5["CN5 demand"] --> opto["Opto input stage A/B"] --> en["STO1_EN / STO2_EN"] --> buf["Output buffer OE1 inhibit"]
    end
    subgraph fw["Firmware DC layer — Safety-MCU (this document)"]
      diag["Diagnostic core<br/>(tests, consistency, supply)"]
      wdg["Windowed IWDG<br/>+ program-flow supervision"]
      react["Fault reaction / safe defaults"]
    end
    peer["RZ/T2M main controller<br/>display/log of status<br/>(non-safety, not credited)"]
    en -.read.-> diag
    buf -.read.-> diag
    diag --> react
    wdg --> react
    react -.additive inhibit only.-> buf
    react -.status/log.-> peer
    classDef h fill:#e7f4ea,stroke:#2e7d46,color:#12351f;
    classDef f fill:#eaf2f8,stroke:#2f5d7c,color:#12303f;
    classDef n fill:#f4f6f8,stroke:#8a97a5,color:#333;
    class cn5,opto,en,buf h;
    class diag,wdg,react f;
    class peer n;
```

| In the firmware safety boundary (credited DC, SC 2) | Outside (excluded or non-safety) |
|---|---|
| Diagnostic core: two independent test loops, A/B consistency, supply plausibility, buffer test — all **online** (§5, FW-SR-15) | RZ/T2M normal motion-control firmware |
| Program-flow / windowed-IWDG supervision, stuck-pass defence (§9) | EtherCAT / HMI / user reporting |
| Safe-default and fault-reaction logic (internal PWM-permission state, `STM_EN_*` toward safe) | SPI payloads used only for logging/maintenance |
| Safety-MCU liveness via its **own windowed IWDG** (evidence-conditional refresh, §9) | Safety-MCU↔RZ/T2M **SPI-slave** link (display/log only, **not credited**); `Treact` as a runtime link input (handled as config item, §7); any firmware-driven **enable** as an actuation channel (would re-open the SC allocation and mandate the full IEC 61508-2 processing-element self-test set) |

> **Boundary is conditional.** The "additive-inhibit only / firmware not in the torque-removal
> path" property is **asserted, not yet proven**: it depends on the `74LVC1G32` OR-gate fail-safe
> direction (whose two inputs are the Safety-MCU `STM_EN_*` **and** the external Safety-PCBA
> `SF_MCU*_1` via `CN11` — so `OE2` is **not owned by the firmware alone**; the safety-card input
> and boundary ownership are part of the same open analysis) and the confirmed polarities
> (**to be confirmed** at hardware-semantics freeze, before any FMEDA credit). The verifiable invariant is **FW-SR-02 / FW-SR-13**: no firmware output or
> credible MCU output failure shall override, mask, or delay a valid hardware STO demand, and a
> single firmware/MCU failure shall not stop either channel reaching the safe state.

> **Two Rev A60 observability facts that bound what this firmware may claim.**
> **(a) No `OE1` readback exists.** `IC24` has **no pin** on `STO1_EN`, `STO2_EN`, `SF_MCU1_EN` or
> `SF_MCU2_EN`, and `STO1_TEST_FB` / `STO2_TEST_FB` are tapped **upstream** of the `STO*_EN` RC
> network. The firmware therefore has **no direct observation of the actual `OE1` level**; the only
> indirect observation is the buffer-test return (§5.2). No diagnostic may be written or credited as
> if `OE1` were read back.
> **(b) `OE2` is not owned by the firmware alone.** Besides the `CN11` input to the OR gate, the
> external Safety PCBA can raise `GPI01_FS` / `GPI02_FS` and clamp `STM_EN_1/2` through `Q6`/`Q7`,
> removing the firmware's additive-inhibit authority entirely. This does **not** affect the `OE1`
> hardware STO path, but it means the additive inhibit is **not a guaranteed-available mechanism**
> and must not be credited as one.

---

## 3. Software Safety Requirements (SW-SRS, concept level)

Requirements are unique and verifiable; each is verified by fault-injection, timing-boundary,
configuration-matrix, and structural-coverage testing in the V&V programme (separate work product).

| ID | Requirement |
|---|---|
| **FW-SR-01** | On power-up/reset, firmware shall drive all inhibit/enable outputs to the **safe (no-torque / disabled)** state **before** any RZ/T2M communication or diagnostic stimulus. |
| **FW-SR-02** | **No firmware-controlled output — for any commanded state or any credible MCU output failure (stuck-high/low/Hi-Z, reverse-config, wrong-pull, mode-overwrite, AF-misconfig, MCU-off-with-peripheral-powered, power-sequencing skew) — shall override, mask, or delay a valid hardware STO demand.** (Normal running legitimately drives permission outputs out of the safe state; the invariant is **non-override of a demand**, not "never leave safe".) Verified by the OR/OE truth table plus output-fault injection before any FMEDA credit. |
| **FW-SR-03** | Firmware shall run two **independent** dynamic test loops — loop 1 (`STM_STO1_TEST` → feedback sampled at **`STO1_TEST_FB`**) and loop 2 (`STM_STO2_TEST` → feedback sampled at **`STO2_TEST_FB`**) — and store per-channel results **separately** before any combined decision. The diagnostic sampling points are **`STO1_TEST_FB` / `STO2_TEST_FB`** (decided); the same two signals also carry the **real demand state** of their channel, so the test/demand separation of FW-SR-04/16 is load-bearing rather than convenient. The loops are independent in stimulus (`PA9`/`Q1` vs `PA10`/`Q2`) and opto/node path; their **feedback legs share the external buffer `IC13` and its `P5M_STO` supply** — a hardware common-cause point (§5.2) handled by the HW-FMEDA/DFA and detected by firmware only as both-channel feedback loss or supply fault, not as an independent per-channel fault. |
| **FW-SR-04** | Firmware shall verify each test loop by **time-correlated** stimulus/response: response valid only inside the settling+sampling window, and the feedback must **return to baseline**. The test-pulse width shall be **short (candidate 200 µs)** and shall in no case exceed **10 ms** — at least an order of magnitude below the real-demand qualification filter (FW-SR-16) — so that a test pulse can never be qualified as a demand and never releases STO or produces torque. Independently of any firmware filter, the `STO*_EN` network is a low-pass whose time constant is **orders of magnitude longer than the test pulse**, so the excursion a 200 µs pulse can produce at `OE1` stays far below the confirmed **OE effective level of 2 V**; test-pulse non-interference is therefore a **structural hardware property**, not only a firmware property. The numeric attenuation and its tolerance sensitivity are taken from the hardware analysis evidence using the confirmed network values (series capacitance **5 µF**) and are not restated in this concept text. Both arguments shall be recorded; the firmware limit shall not be relaxed on the strength of the hardware one. |
| **FW-SR-05** | Firmware shall run an A/B **consistency** check between the two channel observations `STO1_TEST_FB` and `STO2_TEST_FB` using the **confirmed polarity truth table**, and shall latch a fault when the two channels disagree for longer than `Tmismatch_max`. On Rev A60 the Safety-MCU has **no `STO*_EN` readback pin** and no EDM, so the check is **channel-A-against-channel-B**, not enable-against-feedback; no part of this design may be written as if `STO*_EN` were readable. |
| **FW-SR-06** | Firmware shall monitor the STO supplies **continuously online** via the digital detectors (`P5M_STO_DET` on `PB4`, `P5M_DET` on `PB5`; high-priority EXTI reaction) and via the range detectors (`P5M_STO_DET2` on `PB0`, `P5M_DET2` on `PB2`, `P3.3M_DET2` on `PB1`), latching a fault on confirmed out-of-range. **Both digital detectors sit on 5 V rails**; the `P3.3M` rail has no digital detector and is covered by **FW-SR-20** instead. |
| **FW-SR-07** | On any confirmed diagnostic failure, watchdog event, or program-flow error, firmware shall **latch** the fault, hold outputs safe, and require a **controlled reset** with explicit authorization and safe preconditions. Clearing the latch shall never by itself produce an operation permission. |
| **FW-SR-08** | Firmware shall satisfy the **Class B diagnostic timing budget** of §7.2: a dangerous fault in a diagnosed element shall be revealed **before the next STO demand** and within the fault-accumulation bound assumed by the hardware reliability model, and the DTI used here shall be the **same interval used in the PFH/PFHd calculation**. The DTI is configurable in the range **2 ms … 100 ms**; the worst-case **n-out-of-m confirmation time is part of the DTI** (§7). This is a **diagnostic** budget only: the firmware is **not** part of the STO reaction time `T_STO_resp` (§1.1, §7.2). All fixed implementation parameters are candidate values until the assumed maximum demand rate, mission profile and PST/PTI allocation are fixed by the system-level safety analysis. |
| **FW-SR-09** | Firmware shall provide **program-flow / sequence supervision** and detect a frozen/runaway scheduler or silent halt via the **Independent Watchdog (IWDG) in window mode** (hardware-started via option byte, clocked by the independent LSI oscillator, lower + upper refresh bound), with a **stated maximum detection time** derived from the configured window at the **worst-case LSI tolerance in both directions**, and **without reliance on RZ/T2M**. Because the LSI tolerance widens the usable window, firmware shall additionally run a **timebase cross-measurement** (LSI period measured against the system clock via timer capture) as a timebase-plausibility diagnostic, included in the completion-token set (§9). |
| **FW-SR-10** | Firmware shall treat all pin numbers, polarities, OE active levels, and the `74LVC1G32` OR fail-safe direction as **centrally-managed, traceable configuration items** (compile-time-generated, read-only const, versioned + CRC per FW-SR-14) — not runtime-changeable and not scattered hard-coded constants. |
| **FW-SR-11** | Firmware shall not use the RZ/T2M link as the **sole** path to reach or maintain the STO safe state. On Rev A60 that link is **SPI1 with the Safety-MCU as slave** (`PA1`/`PA2`/`PA4`/`PA6`; chip-select `SPI_SSL01_STM` driven by the RZ/T2M), so the Safety-MCU **cannot initiate a transfer**: all reporting is **master-polled** (§10) and no safety timing may depend on it. |
| **FW-SR-12** | Firmware shall establish startup integrity before permitting `READY`: MCU startup self-diagnostics, configuration-dataset CRC (FW-SR-14), and **option-byte readback** (IWDG hardware-enable, BOR level, boot-selection, reset-mode, readout-protection level, SRAM-parity enable) against the expected production values; any mismatch → safe state, refuse `READY`. |
| **FW-SR-13** | A **single** firmware or MCU failure shall not prevent **either** hardware STO channel from reaching its safe state, and shall not by itself produce an operation permission. |
| **FW-SR-14** | The credited board/diagnostic configuration (pin/polarity/OE map, thresholds, timing, **and the expected option-byte image**) shall be a **single, centrally-managed, compile-time-generated, read-only** dataset — versioned + CRC-protected and verified at startup; on CRC failure the firmware shall **downgrade to the safe state** and refuse `READY`. |
| **FW-SR-15** | **Online diagnosis in all operating states.** The opto test loops (FW-SR-03/04), the supply monitors (FW-SR-06), and the **output-buffer diagnosis** shall run **online** in `READY` and `DRIVE_RUNNING` — not only at startup. Buffer online diagnosis comprises (a) the periodic buffer test via `STM_BUF_TEST_*` within a validated non-interrupting window, and (b) **demand-time verification**: whenever STO is active, firmware shall verify the **absence of PWM activity at the buffer output side** within the reaction budget, so a buffer OE stuck-enabled fault is detected **at every demand**. |
| **FW-SR-16** | **Test-pulse / real-demand discrimination.** A **real STO demand** is qualified by a **persistence filter of 10 ms**: a demand-direction level lasting ≥ 10 ms is a demand, unconditionally. Test-pulse responses are short (≈ 200 µs, FW-SR-04) and are **rejected by this filter by construction**. The real-demand detection path shall be **independent of the test-window logic**: a qualified demand arriving inside a test window is processed as a demand, and the running test is **aborted and marked invalid (not FAIL)**. |
| **FW-SR-17** | **Reset-cause qualification and restart limitation.** At every startup, firmware shall read and then clear the MCU reset-cause flags. Only power-on / pin / authorized commanded resets may enter the normal startup path. An **uncontrolled reset** (IWDG, hard-fault escalation, unexpected software reset) shall route directly to `DIAGNOSTIC_FAULT` after safe defaults; a previously latched fault (persisted per §8) shall be **restored, not cleared**, by any reset. Firmware shall maintain a **consecutive-uncontrolled-reset counter** (persisted per §8); above a configured threshold the fault becomes **permanent**, clearable only by an authorized external procedure defined in the safety manual. |
| **FW-SR-18** | **Production debug/boot protection.** Production firmware shall enforce: readout protection (**RDP**) at the level defined in the safety manual, boot-selection option bytes fixed to main-Flash boot (BOOT0 mis-boot prevented via `nBOOT_SEL`), and the debug interface locked per the RDP level. The expected values are part of the FW-SR-14 dataset and are verified at startup (FW-SR-12). The field-service unlock/re-lock procedure shall be defined in the **software safety manual**. |
| **FW-SR-19** | **Hardware-forced additive inhibit (TIM1 break).** `STM_EN_1` (`PB6`) and `STM_EN_2` (`PB7`) shall be driven as **`TIM1_CH3` / `TIM1_CH4`** outputs with the idle states set to the inhibit level (`OIS3 = OIS4 = 1`, which matches the `R68 ∥ R431` pull-up to `P3.3M`), so that an **SRAM parity error, CPU lockup / hard-fault escalation, or clock-security-system trip** clears `MOE` in hardware and forces both additive inhibits active **without the CPU executing any code**. While TIM1 owns these pins the firmware shall change them only through the timer's forced-output modes, never through the GPIO output register. A break event shall latch and shall be re-enabled only through the controlled reset path (FW-SR-07/17). **No diagnostic coverage may be credited to this mechanism until the available internal break sources and their latching behaviour are confirmed against RM0490 and demonstrated by fault injection.** |
| **FW-SR-20** | **`P3.3M` rail monitoring.** `P3.3M_DET2` (`PB1`) is the designated monitoring channel for the `P3.3M` rail (§1.1). Because `VDD/VDDA` — and therefore `VREF+` — **is** `P3.3M` itself, the divided input `P3.3M / 2` (`R414`/`R415` = 10 kΩ/10 kΩ) yields a **constant** ADC reading and cannot on its own reveal a rail deviation. The monitor shall therefore be implemented as **two parts that must both pass**: **(a) absolute measurement** — sample the internal reference `VREFINT` and compute `VDDA = P3.3M` from it (`VDDA = V_CAL × VREFINT_CAL / VREFINT_meas`, with `V_CAL` and the calibration-value location taken from the device datasheet), window-checked with n-out-of-m confirmation; **(b) signal-path plausibility** — `P3.3M_DET2` shall read mid-scale (≈ 0x800) within tolerance, which detects divider, track and ADC-input faults that would otherwise leave (a) unverifiable. A confirmed failure of either part latches `SUPPLY_FAULT`. The `IC2` supervisor remains the **hardware** undervoltage backstop and is not a firmware diagnostic. If the `VREFINT` calibration accuracy proves insufficient for the required window, a **hardware change request** shall be raised rather than the requirement relaxed. |
| **FW-SR-21** | **Arbitration pins are input-only.** `GPI01_FS` (`PB8`) and `GPI02_FS` (`PB9`) share their net with `CN11` and with the bases of `Q6`/`Q7`, whose collectors clamp `STM_EN_1` / `STM_EN_2`. Firmware shall configure both as high-impedance inputs, shall never drive them, and shall verify their mode registers at startup and periodically; a "configured as output" condition is a confirmed fault. Driving them active would disable the firmware's **own** additive-inhibit path, so this case is part of the FW-SR-02 output-fault-injection matrix. |
| **FW-SR-22** | **Pin-remap configuration item.** The design uses `PA9`, `PA10`, `PA11`, `PA12` as four independent pads (§1.1). `SYSCFG_CFGR1.PA11_RMP` and `SYSCFG_CFGR1.PA12_RMP` shall remain **disabled (default)**; the expected value is part of the FW-SR-14 dataset and is read back at startup per FW-SR-12. An unintended remap would move the `PA9`/`PA10` I/O onto the feedback pads and silently couple the test stimulus into the feedback path — a fault that could produce a **false PASS**. On mismatch the firmware shall enter the safe state and refuse `READY`. |
| **FW-SR-23** | **System clock and timebase.** `SYSCLK` shall be the **48 MHz HSE** from the `OSC2A` crystal (§1.1) with the **clock security system (CSS) enabled**; a CSS trip shall both raise the TIM1 break of FW-SR-19 and latch a fault. The **LSI** clocks the windowed IWDG (§9) and the **HSI** serves as the CSS fallback and as the diverse reference for the timebase cross-measurement of FW-SR-09. All worst-case-execution-time results in §7 shall be established at 48 MHz, and the per-tick cycle budget shall be stated and verified by measurement. |

---

## 4. Software Architecture and Partitioning

The architecture is a **three-layer functional block diagram** (principle-level, not a detailed
design). The layering mirrors the safety credit:

| Layer | Role | Safety position |
|---|---|---|
| **Layer 1 (top)** — STO diagnostic hardware | The **diagnosed object** | The credited **actuation** (OE1 chain) is here; firmware only observes it and additively inhibits it |
| **Layer 2 (middle)** — STO Safety-MCU | The **diagnoser** (credited DC firmware, SC 2) | Credited for **diagnostic coverage only**; never in the torque-removal path |
| **Layer 3 (bottom)** — RZ/T2M main controller | The **observer** | **Outside the STO boundary**; non-safety, not credited |

Layer interaction is limited to **four flows** (table below): downward sense/feedback, upward
**additive inhibit** (explicitly **not** the credited safe-state actuation — that is
hardware-borne), downward non-safety status report, and upward read-only `Treact` configuration.

```mermaid
flowchart TB
    subgraph L1["Layer 1 (top) — STO diagnostic hardware · diagnosed objects · credited actuation (OE1)"]
        direction LR
        SUP["Supply monitors<br/>_DET digital + _DET2 range"]
        OPTO["Opto input stage<br/>test loops A / B"]
        ENA["Enable chain<br/>STO1/2_EN readback"]
        BUF["Output buffer stage<br/>OE1 STO · OE2 additive"]
        BUFT["Buffer-test path<br/>stimulus + return"]
        SUP -. "powers A/B paths" .-> OPTO
        OPTO --> ENA --> BUF
        BUFT -. "diagnoses" .-> BUF
    end

    subgraph L2["Layer 2 (middle) — STO Safety-MCU · credited DC firmware · SC 2"]
        direction LR
        GATE["Admission gate<br/>config CRC<br/>option bytes · reset cause"]
        ACQ["Acquisition<br/>input filtering /<br/>debouncing (per-input)"]
        ENG["Diagnostic engines A/B<br/>consistency · supply<br/>independent state"]
        TOK["Completion<br/>token set<br/>(sole evidence path)"]
        SM["Diagnostic<br/>state machine"]
        LATCH["Fault latch<br/>(not self-clearing)"]
        OUT["Output driver<br/>safe defaults first"]
        WDG["Windowed IWDG (LSI)<br/>token-fed refresh<br/>+ timebase cross-check"]
        GATE --> SM
        ACQ --> ENG --> TOK --> SM --> LATCH --> OUT
        TOK --> WDG
        WDG -. "reset re-enters via<br/>safe defaults" .-> OUT
    end

    subgraph L3["Layer 3 (bottom) — RZ/T2M main controller · outside the STO boundary · non-safety"]
        direction LR
        DISP["STO status display<br/>and fault history log"]
        TCFG["Treact / delay-time<br/>config item<br/>(commissioning, read-only)"]
    end

    L1 == "F1 · sense & feedback<br/>(credited DC inputs)" ==> L2
    L2 -- "F2 · additive inhibit only<br/>STM_EN_1 and STM_EN_2 → OE2<br/>(NOT the credited actuation)" --> L1
    L2 -- "F3 · status report<br/>(non-safety, not credited)" --> L3
    L3 -. "F4 · Treact as controlled<br/>configuration item (FW-SR-14)" .-> L2

    L1 ~~~ L2
    L2 ~~~ L3

    classDef hw fill:#fdf3e7,stroke:#b6802a,color:#5a3d10;
    classDef sw fill:#eaf2f8,stroke:#2f5d7c,color:#12303f;
    classDef ns fill:#f4f6f8,stroke:#8a97a5,color:#333;
    class SUP,OPTO,ENA,BUF,BUFT hw;
    class GATE,ACQ,ENG,TOK,SM,LATCH,OUT,WDG sw;
    class DISP,TCFG ns;
```

> **Diagram maintenance note.** The inter-layer edges attach to the subgraph IDs (never to inner
> nodes) so the in-layer left-to-right direction is honored, and the invisible ranking links
> `L1 ~~~ L2 ~~~ L3` pin the top-to-bottom layer order against the upward flows F2/F4. Both are
> load-bearing; do not remove them.

### 4.1 The four flows

| Flow | Direction | Content | Credit |
|---|---|---|---|
| **F1** | L1 → L2 | Channel observation (**sampled at `STO1_TEST_FB` / `STO2_TEST_FB`** — carries both the test response and the real demand), buffer-test return (`STM_BUF_TEST_FB_1/2`), supply monitors, arbitration state (`GPI01_FS` / `GPI02_FS`, read-only) | **Credited DC input** (FW-SR-03…06, 15, 20, 21) |
| **F2** | L2 → L1 | `STM_EN_1/2` → OR → `OE2` — the **only** physical credited outputs | **Additive inhibit only** — commands only toward no-torque; not required, and not credited, for reaching the safe state (FW-SR-02/13); hardware-forced on internal faults (FW-SR-19) |
| **F3** | L2 → L3 | Diagnostic status, fault events, **fault history**, maintenance counters — **read out by the RZ/T2M master over SPI** | **Non-safety** (display/log); no liveness or DC credit (FW-SR-11) |
| **F4** | L3 → L2 | `Treact` / delay-time value | **Commissioning-time configuration item**, read-only, CRC-protected (FW-SR-14); missing/invalid → safe state + refuse `READY` |

### 4.2 Layer-2 internal blocks (credited core)

Two structural rules are the stuck-pass defence (§9): **(1)** nothing reaches the state machine or
the watchdog except through the **completion-token set** — a plain boolean "PASS" is not an accepted
interface; **(2)** the watchdog is fed by **tokens**, not by the state machine, so a state machine
stuck in a "healthy" loop cannot keep the watchdog alive.

| Block | Responsibility |
|---|---|
| **Admission gate** | Startup integrity before `READY`: config CRC, option-byte readback, MCU startup self-diagnostics, **reset-cause qualification** (FW-SR-12/17/18) |
| **Acquisition** | Sample all F1 inputs at the **62.5 µs base period** (§7); apply **per-input input filtering / debouncing** (window, min-pulse, edge-vs-level) — not a single uniform debounce |
| **Diagnostic engines A/B** | Two **independent** dynamic test-loop engines, diverse timing, fully separate state/counters/result storage; A/B consistency; supply cross-plausibility (`_DET` vs `_DET2`) |
| **Completion token set** | Per-module, time-bounded evidence (sequence + inverted copy + timestamp); the **sole** path to state machine and watchdog |
| **Diagnostic state machine** | §6 states and transitions; holds decisions, never raw evidence |
| **Fault latch** | Latches confirmed faults; **not clearable by software alone**; **direct edge to the output driver**, so the safe state does not depend on the state machine continuing to run |
| **Output driver / safe defaults** | The **only** block driving credited outputs; applies safe defaults on every power-up, reset and watchdog restart **before** communication, stimulus, or state-machine execution (FW-SR-01). Owns the TIM1 forced-output path of FW-SR-19 |
| **Windowed IWDG** | See §9; refresh only on a fresh, complete token set; timebase cross-check included in the token set |
| Status reporting (→ F3) | SPI-slave register image / CRC-16 / sequence — **non-safety, not credited**; the master decides when to read |

### 4.3 Software layering and classification

| Layer | Content | Classification |
|---|---|---|
| Platform / LL (low-level) drivers | GPIO, ADC (incl. `VREFINT` channel), EXTI, TIM1 (break + forced output), IWDG, CRC unit, ADC analog watchdog, SPI1 slave, option-byte and SYSCFG access | Supporting; tool/library evidence per SC 2 |
| **Credited diagnostic core** | Admission gate, acquisition, engines A/B, token set, state machine, fault latch, output driver, watchdog strategy | **Credited (SC 2)** |
| Status reporting | SPI-slave register image, CRC/sequence, maintenance counters | **Non-safety** (display/log only) |
| Application policy | Re-enable authorization, drive-state gating | Supporting; must not weaken safe defaults |

---

## 5. Diagnostic Function Set

### 5.1 MCU signal allocation (control board `TME85332_A60_01` — netlist-confirmed)

All 32 pins of `IC24` (`STM32C031K4U6`) are accounted for below. The map is taken from the
`TME85332_A60_01` PST netlist and cross-checked against the schematic sheets.

| Function | Net | Pin # | Safety-MCU pin | Resource | Notes |
|---|---|---|---|---|---|
| Ch A test stimulus | `STM_STO1_TEST` → `Q1` → `STO1_TEST` | 19 | `PA9` | GPIO out | Loop 1 only |
| Ch B test stimulus | `STM_STO2_TEST` → `Q2` → `STO2_TEST` | 21 | `PA10` | GPIO out | Loop 2 only; **independent** of loop 1 |
| Ch A observation (**test response + real demand**) | `STO1_TEST_FB` | 22 | `PA11` | GPIO in / EXTI | Via shared buffer `IC13` (`P5M_STO`); tapped **upstream** of the `STO1_EN` RC — **not** an `OE1` readback |
| Ch B observation (**test response + real demand**) | `STO2_TEST_FB` | 23 | `PA12` | GPIO in / EXTI | Via shared buffer `IC13` (`P5M_STO`); tapped **upstream** of the `STO2_EN` RC — **not** an `OE1` readback |
| Additive inhibit A | `STM_EN_1` → `IC17` OR → `SF_MCU1_EN` → `IC10.OE2` | 30 | `PB6` | **`TIM1_CH3`** (FW-SR-19) | **Additive inhibit only**; OR 2nd input = Safety-PCBA `SF_MCU1_1` (`CN11`); also clamped by `Q6`; pulled to inhibit by `R68 ∥ R431` |
| Additive inhibit B | `STM_EN_2` → `IC19` OR → `SF_MCU2_EN` → `IC11.OE2` | 31 | `PB7` | **`TIM1_CH4`** (FW-SR-19) | **Additive inhibit only**; OR 2nd input = Safety-PCBA `SF_MCU2_1` (`CN11`); also clamped by `Q7` |
| Arbitration input A | `GPI01_FS` | 32 | `PB8` | **GPIO input only** | Shared with `CN11` and the `Q6` base — **never driven** (FW-SR-21) |
| Arbitration input B | `GPI02_FS` | 1 | `PB9` | **GPIO input only** | Shared with `CN11` and the `Q7` base — **never driven** (FW-SR-21) |
| 5 V_STO digital monitor | `P5M_STO_DET` (`IC55`) | 28 | `PB4` | GPIO in / EXTI | Normal high, abnormal low |
| 5 V digital monitor | `P5M_DET` (`IC52`) | 29 | `PB5` | GPIO in / EXTI | Normal high, abnormal low |
| 5 V_STO range monitor | `P5M_STO_DET2` (`R115`/`R116`) | 15 | `PB0` | ADC | ≈ 1.49 V at nominal — effective |
| 3.3 V range monitor | `P3.3M_DET2` (`R414`/`R415`) | 16 | `PB1` | ADC | Ratiometric ⇒ constant mid-scale; used **together with `VREFINT`** per FW-SR-20 |
| 5 V range monitor | `P5M_DET2` (`R416`/`R417`) | 17 | `PB2` | ADC | ≈ 1.49 V at nominal — effective |
| Buffer test A (stimulus / return) | `STM_BUF_TEST_1` / `STM_BUF_TEST_FB_1` | 10 / 7 | `PA3` / `PA0` | GPIO out / in | **Online** periodic + demand-time verification (FW-SR-15) |
| Buffer test B (stimulus / return) | `STM_BUF_TEST_2` / `STM_BUF_TEST_FB_2` | 14 / 12 | `PA7` / `PA5` | GPIO out / in | **Online** periodic + demand-time verification (FW-SR-15) |
| RZ/T2M report link | `SPI_RSPCK0_FS` / `SPI_MOSI0_FS` / `SPI_MISO0_FS` / `SPI_SSL01_STM` | 8 / 9 / 13 / 11 | `PA1` / `PA2` / `PA6` / `PA4` | **SPI1 slave** | **Display/log (non-safety, not credited)**; master-polled (§10); `Treact` config via FW-SR-14 |
| Debug | `STM_SWDIO` / `STM_SWCLK` | 24 / 25 | `PA13` / `PA14` | SWD | Locked in production (FW-SR-18) |
| Reset | `FUSA_RST` domain | 6 | `PF2-NRST` | reset | Reset domain shared with the RZ/T2M via `IC2`; also reachable from `CN11.6` |
| Clock | `OSC2A` **48 MHz** crystal (§1.1) | 2 / 3 | `PC14` / `PC15` | HSE | `SYSCLK = HSE 48 MHz`, CSS enabled (FW-SR-23) |
| Supply | `P3.3M` / `0VM` | 4 / 5 | `VDD/VDDA` / `VSS/VSSA` | — | `VREF+` **is** `P3.3M` — the reason `P3.3M_DET2` alone cannot see a rail deviation (FW-SR-20) |
| Unused (no connection) | — | 18, 20, 26, 27 | `PA8`, `PC6`, `PA15`, `PB3` | — | Reserved. `PA8` is `TIM1_CH1` and is the only spare pin with hardware-break capability |
| Base scheduler | **62.5 µs base period** (16 kHz) | — | SysTick / TIM | periodic IRQ | Sampling / n-out-of-m confirmation / timeouts (§7) |
| Watchdog | windowed | — | **IWDG (LSI)** | — | Program-flow / stuck-pass (§9) |

> **Pad and remap note.** `PA9`, `PA10`, `PA11`, `PA12` are **four separate pads** on this
> package (pins 19, 21, 22, 23). Pins 22 and 23 appear in the datasheet as `PA11[PA9]` /
> `PA12[PA10]` only because the SYSCFG remap can move the `PA9` / `PA10` I/O onto them. This design
> uses the **default, un-remapped** configuration, so all four pads are independently usable;
> `SYSCFG_CFGR1.PA11_RMP` and `.PA12_RMP` must stay **0** and are verified configuration items
> (FW-SR-22).

> **Signals the firmware cannot see.** There is **no** Safety-MCU pin on `STO1_EN`, `STO2_EN`,
> `SF_MCU1_EN` or `SF_MCU2_EN`. Every diagnostic in §5.2 is therefore
> written against the signals in the table above and against them only.

> **Input filtering / debouncing (per-input).** A single uniform debounce is **not** applied to all
> inputs. Each input class — safety-demand readback, diagnostic feedback, test-pulse return,
> supply-fault edge, logic-device output — is given its **own filtering / debouncing rule** (window,
> min-pulse, edge vs level) so filtering does not delay detection, miss narrow pulses, mask
> oscillating faults, or collide with a test window. The base period of **62.5 µs** provides up to
> 16 samples per 1 ms for n-out-of-m confirmation (§7).

### 5.2 Diagnostic-to-DU-mode mapping (concept; feeds FMEDA)

*DU = **Dangerous Undetected**.* This table maps each hardware block's **dangerous-undetected
failure mode** to the firmware diagnostic that detects it (turning DU into **DD**, Dangerous
Detected), the operating states where the diagnostic is active, and the reaction. It is the
**concept-level input to the FMEDA**, not a DC claim — no coverage value is asserted here.

| Target block | DU mode | Firmware diagnostic | Operating states | Reaction |
|---|---|---|---|---|
| Opto input stage A | Stuck output / CTR loss | Loop 1 dynamic test (200 µs-class pulses, observed at `STO1_TEST_FB`) | **Startup + READY + DRIVE_RUNNING (online)** | Latch `OPTO_A_FAULT`, outputs safe |
| Opto input stage B | Stuck output / CTR loss | Loop 2 dynamic test (independent) | **Startup + READY + DRIVE_RUNNING (online)** | Latch `OPTO_B_FAULT`, outputs safe |
| Enable chain | `STO*_EN` stuck-allow | A/B consistency between the two channel observations (FW-SR-05) — **indirect**, since `STO*_EN` itself is not readable | Continuous | Latch `CONSIST_FAULT` |
| Output buffer stage | OE stuck-enabled / output stuck-active | **Online buffer test** (validated non-interrupting window) **+ demand-time verification of no PWM at the buffer output** whenever STO is active **+** PWM plausibility | **Startup + online + every STO demand** | Latch `BUF_FAULT` |
| Supply rails (5 V, 5 V_STO) | Rail out of range | Digital EXTI (`P5M_STO_DET`, `P5M_DET`) + independent range monitors (`P5M_STO_DET2`, `P5M_DET2`), continuous | Continuous | Latch `SUPPLY_FAULT` |
| Supply rail (3.3 V) | Rail out of range | **`VREFINT` absolute measurement + `P3.3M_DET2` path plausibility** (FW-SR-20); `IC2` supervisor is the hardware backstop, not a firmware diagnostic | Continuous | Latch `SUPPLY_FAULT` |
| Safety-MCU itself | Halt / stuck-pass / timebase drift | **Windowed IWDG** + token-conditional refresh + timebase cross-measurement + MCU startup self-diagnostics | Continuous | Reset to safe default within the stated watchdog detection time (§7.2) |
| Safety-MCU itself | SRAM parity error / CPU lockup / CSS trip | **TIM1 break → hardware-forced inhibit** (FW-SR-19) — no CPU participation | Continuous | Outputs forced to inhibit in hardware; latched fault on restart |

> **Shared feedback element (CCF).** Both opto test loops return through the single buffer `IC13`
> (`74LVC2G17`, supplied from `P5M_STO`). The loops are independent in stimulus and opto/node path
> but **not** on the return leg; firmware detects the shared-element failure only indirectly (both
> feedback legs stuck/implausible, or `P5M_STO` out-of-range via the supply monitors). `IC13` +
> `P5M_STO` are HW-FMEDA/DFA cut-set items, **not** firmware-diagnosable as an independent
> per-channel fault.

> **How "no PWM at the buffer output" is observed — substitution argument.** No Safety-MCU pin
> reads the `OE1` level or the buffer output nets directly. The observation is made through the
> **buffer-test return** (`STM_BUF_TEST_FB_1/2`): the test bit shares the **same output-enable** as
> the six PWM bits of the same package, so driving the test input active while reading the return
> **inactive** proves the package is in high-impedance, and the 10 kΩ pull-downs on the buffer
> outputs guarantee a defined level while it is. Per-bit stuck-active failures are **not** covered by
> this observation — they are covered by the **second series buffer** in the hardware architecture.
> This argument shall be recorded as such and demonstrated by fault injection (forcing `OE1`/`OE2`
> enabled under an STO demand); it shall **not** be paraphrased as "the firmware reads the buffer
> output".

Each mapping yields DC **only after** test interval, thresholds, pass/fail timing, stuck-pass
analysis, and fault-injection results are supplied in the FMEDA and the V&V programme.

---

## 6. Diagnostic State Machine

```mermaid
stateDiagram-v2
    [*] --> POWER_ON_INIT
    POWER_ON_INIT --> STARTUP_SELF_TEST : controlled reset cause, outputs safe, MCU self-diag pass
    POWER_ON_INIT --> DIAGNOSTIC_FAULT : uncontrolled reset cause / restored latched fault / restart limit
    STARTUP_SELF_TEST --> READY : both test loops + supply + buffer pass
    STARTUP_SELF_TEST --> DIAGNOSTIC_FAULT : any startup test fail
    READY --> DRIVE_RUNNING : app gate + no fault
    READY --> STO_ACTIVE : STO demand (10 ms qualified)
    READY --> DIAGNOSTIC_FAULT : online diagnostic fault
    DRIVE_RUNNING --> STO_ACTIVE : STO demand (10 ms qualified)
    DRIVE_RUNNING --> DIAGNOSTIC_FAULT : consistency/supply/WDG fault or mismatch > Tmismatch_max
    STO_ACTIVE --> READY : controlled re-enable + diagnostics pass
    STO_ACTIVE --> DIAGNOSTIC_FAULT : channel fails to reach safe state in timeout / buffer PWM still active
    DIAGNOSTIC_FAULT --> POWER_ON_INIT : controlled reset, authorization + safe preconditions
```

| State | PWM permission | Key cyclic action |
|---|---|---|
| `POWER_ON_INIT` | Disabled | Safe defaults (FW-SR-01), read+clear reset cause (FW-SR-17), init IO/ADC/IWDG/CRC, option-byte readback, MCU startup self-diagnostics, baseline sample |
| `STARTUP_SELF_TEST` | Disabled | Both independent test loops, supply check, buffer test |
| `READY` | Drive-state gated | **Online**: test loops, A/B consistency, supply monitors, buffer test window, watchdog service |
| `DRIVE_RUNNING` | Enabled if all enables permit | **Online**: short-pulse test loops (200 µs-class, cannot be qualified as demand per FW-SR-16), consistency, supply, buffer test in validated window |
| `STO_ACTIVE` | Disabled | Confirm both channels reach the demanded state within timeout; **verify no PWM at the buffer output** (FW-SR-15); non-releasing diagnostics |
| `DIAGNOSTIC_FAULT` | Disabled (latched) | Hold safe, persist **minimal fault record** (§8), publish `FAULT_EVENT` + full context in the SPI-slave register image for the RZ/T2M master to poll (§10), block re-enable |

> **Safety-MCU output semantics.** The credited output has an explicit meaning: default
> **`SAFETY_INHIBIT` active** (fail-to-inhibit); any diagnostic-OK indication means **diagnostic
> status only — it is not a drive-enable**. Drive enable is authorized elsewhere; the Safety-MCU
> only provides `safe_ok`/inhibit. **Clearing the diagnostic latch shall not by itself produce an
> operation permission**; after any reset, safe init and the startup self-tests re-run before
> `READY`. `READY → DRIVE_RUNNING` requires an external authorization request whose
> loss/stuck/duplicate is rejected; `STO_ACTIVE → READY` requires two-channel recovery within
> timeout, a fresh reset **edge** (held-high invalid), and separation of *fault-reset* from
> *STO-restart*.

---

## 7. Timing and Scheduling Framework

### 7.1 Fixed design decisions

| Parameter | Value | Rationale |
|---|---|---|
| **System clock** | **`SYSCLK` = 48 MHz** (HSE crystal `OSC2A`, CSS enabled) | Confirmed hardware baseline (§1.1). The STM32C0 family has no PLL, so 48 MHz must come from the crystal or from the internal 48 MHz RC; the crystal is the chosen source. All WCET results are established at this frequency (FW-SR-23) |
| **Per-tick cycle budget** | **3000 CPU cycles per 62.5 µs tick**; credited cyclic task including ISR preemption ≤ **60 %** (≤ 1800 cycles) | Leaves headroom for jitter, Flash wait states and worst-case interrupt nesting. Verified by measurement on target, not by estimate; the per-module WCET breakdown behind this budget is maintained in the implementation / V&V artifacts (§1.3 concept scope rule) |
| **Base sampling / computation period** | **62.5 µs** (16 kHz) | Design decision. Gives ≥ 16 samples per 1 ms — enough for n-out-of-m confirmation even at the tightest DTI setting |
| **Fault confirmation** | **n-out-of-m over consecutive 62.5 µs samples** (candidate: 12-of-16 within a **1 ms confirmation window**; per-input tables per §5.1) | EMC robustness in the servo environment; a disturbance shorter than the confirmation window cannot latch a false fault, a real fault confirms within ≤ 1 ms |
| **DTI (configurable)** | **2 ms … 100 ms** | Application-selectable; the **confirmation time is included in the DTI**. The lower bound is **2 ms, not 1 ms**, so that the 1 ms confirmation window is not the entire budget and the reaction still fits with margin. This upper bound is a **Class B diagnostic** parameter and is **unrelated** to the `T_STO_resp ≤ 100 ms` hardware requirement despite the identical figure |
| **Test-pulse width** | **≈ 200 µs (candidate), ≤ 10 ms (hard limit)** | Short enough to be rejected by the 10 ms demand filter with two orders of margin; long enough for opto settling + sampling (verified by timing-boundary testing) |
| **Real-demand qualification filter** | **10 ms persistence** | A demand-direction level ≥ 10 ms is a real STO demand, unconditionally (FW-SR-16) |

### 7.2 Timing budget rules and their separation

Three classes of time are used in this concept and are **deliberately kept apart**: **Class A** is the
safety-function time, carried by hardware; **Class B** is the diagnostic time, for which the firmware
is credited with diagnostic coverage only; **Class C** are non-interference constraints that exist so
that Class B activity can never disturb Class A. **No value from one class may be used to relax
another class.**

#### Class A — safety-function timing (hardware, credited)

| Quantity | Definition and measurement boundary | Value | Evidence |
|---|---|---|---|
| `T_STO_resp,max` | From the `CN5` demand crossing the guaranteed-off input threshold, to removal of the last active gate-drive edge at `CN8` | **≤ 100 ms (system requirement)** | Worst-case measurement report |
| `T_STO_resp,typ` | Same boundary, nominal conditions | **33 ms** — simulation / calculation reference; **shall not be published as the declared STO response time** | Hardware analysis evidence |
| Worst-case corner | RC tolerance, OE effective-level tolerance, supply tolerance, temperature range | **To be confirmed** | Hardware tolerance analysis |
| Upstream allocation | The drive's share of the machine's overall stopping performance / safety distance (EN ISO 13855) | System input | System safety requirement |

The firmware contributes **nothing** to this class.

**Class A evidence traceability.** The figures above are hardware **design inputs** to this concept,
not results derived in it. Their source and status are traced as follows:

| Class A input | Confirmed value / status | Where the evidence lives |
|---|---|---|
| `OE` effective level | **2 V** | Hardware analysis work product (device-characteristic basis) |
| Enable-network effective series capacitance | **5 µF** | Hardware analysis work product (corrected network values) |
| `T_STO_resp,typ` | **33 ms**, on a modelled / simulated / calculated basis | Hardware analysis work product |
| `T_STO_resp,max` and its tolerance corner | **To be confirmed** by worst-case measurement | Worst-case measurement report (closure-blocking, §12.2 S-2) |
| System reaction requirement | **< 100 ms** | System safety requirement specification |

**Margin status.** The confirmed **33 ms** typical leaves roughly a **3×** margin to the **< 100 ms**
requirement. Margin may only be claimed against the **worst-case maximum**, which is not yet
measured, so the Class A margin is **provisional** and the worst-case corner is a closure-critical
unknown. The time constant implied by the corrected network values and the confirmed typical
response are **not yet reconciled**; that reconciliation is a hardware-side action (§12.3 H-3) whose
outcome shall not be pre-empted by any firmware-side derivation. This concept therefore states **no
RC or attenuation figure of its own**.

#### Class B — diagnostic timing (firmware, credited for DC only)

The firmware neither actuates nor accelerates torque removal, so its diagnostic interval is **not**
governed by the STO reaction time. It is governed by the conditions under which a DC credit is
admissible in an HFT ≥ 1 / Category 3 architecture: a dangerous fault in one channel shall be revealed
**before the next demand** and **before a second independent fault can accumulate**.

| Quantity | Rule | Firmware parameter |
|---|---|---|
| DTI | Sampling + n-out-of-m confirmation + decision are **all** inside the DTI | `Tdiag_*`, confirmation (n, m); configurable 2 ms … 100 ms |
| `Treact,fw` | Confirmed detection → additive inhibit asserted + fault latched | worst-case execution time at 48 MHz, established by **measurement** |
| Demand-rate adequacy | The fault shall be revealed **before the next STO demand**, with an order-of-magnitude margin between diagnostic rate and the assumed maximum demand rate | test-loop scheduling period vs assumed demand rate (**to be confirmed** from the mission profile) |
| Fault-accumulation bound | Detection + reaction + repair or shutdown shall fit the multiple-fault tolerance assumed in the hardware reliability model | MTTR / post-detection handling defined in the safety manual |
| PFH consistency | The DTI used here shall be the **same interval** used in the PFH / PFHd calculation | FMEDA / PFH worksheet |
| Latent-fault coverage | DU not covered online → **PTI** + safety-manual maintenance; the PTI shall be consistent with the assumed mission time | proof-test scope (minimized by FW-SR-15 online coverage) |
| Watchdog liveness | MCU halt / runaway shall be revealed within a **stated maximum detection time**, derived from the IWDG window at the worst-case LSI tolerance in both directions | IWDG window (§9); a hung CPU additionally forces the additive inhibit in hardware via TIM1 break (FW-SR-19), independently of this time |
| Startup window | From power-on to `READY` the diagnostics are not yet valid; outputs shall be safe for the **whole** window and its duration shall be stated | startup self-test duration |

#### Class C — non-interference constraints (Class B shall never disturb Class A)

| Constraint | Rule |
|---|---|
| Test pulse vs demand filter | Test pulse ≈ 200 µs ≪ the 10 ms demand-qualification filter (FW-SR-16); the `STO*_EN` low-pass supplies the independent structural argument (FW-SR-04) |
| Test validity | Response accepted only inside the settling + sampling window; feedback must return to baseline (`Tsettle`, `Tsample`, `Treturn`) |
| A/B skew | `Tskew,hw,max` < `Tmismatch_max` < the mismatch-detection requirement |
| EXTI event rate | Each source has a bounded event rate; exceeding it is itself a confirmed fault (§9) |

`PST`, `PTI`, the assumed maximum demand rate and the mission profile are **system inputs**, supplied
by the system-level safety analysis (**to be confirmed**). At concept level only the allocation
principle is fixed: the **Class B** budget is allocated across sensing → diagnostic confirmation →
firmware reaction and is then verified by measurement with margin, while **Class A hardware
propagation is never allocated inside Class B**. Until allocation closure, no numeric PST / DC value
is asserted.

> **The firmware is not part of the STO reaction time.** The credited torque-removal path is
> hardware-only: `CN5` demand → opto input stage → `STO*_EN` → `OE1` → PWM removed. Hardware
> confirmation gives a **typical** response reference of **33 ms** for this board revision under the
> agreed threshold and model assumptions; the value declared to the user shall be the **worst-case
> maximum**, not this typical figure. The firmware detect → confirm → react chain is **slower and
> less deterministic** than the hardware path, so crediting firmware cannot improve the
> reaction-time argument and would instead pull firmware into the actuation role. It is therefore
> **excluded from `T_STO_resp` by decision**, and Class A and Class B remain separate budgets: the
> two shall not be merged, and neither shall be used to relax the other. **No analysis, tuning,
> optimisation or measurement result may transfer timing credit from Class A to Class B**; any such
> transfer re-opens the integrity allocation of §1.3, re-classifies the firmware as an actuation
> channel, and makes the full IEC 61508-2 processing-element self-test set mandatory. If the system
> requirement is ever tightened below the hardware path's demonstrated worst-case capability, this
> concept must be re-opened. The RC derivation, its tolerance sensitivity and the worst-case corner
> remain in the hardware analysis evidence, not in this concept text.

> **Benchmarking is not compliance evidence.** Published STO response figures for comparable drive
> products span the single-digit to tens-of-milliseconds range and depend strongly on where each
> vendor places the measurement boundary, so they are not comparable without that boundary. Such
> figures may be used as **non-normative design reference only**. Acceptance of this design is
> governed solely by the allocated system requirement (`T_STO_resp,max ≤ 100 ms`) and by the proven
> architecture — never by comparison with another product.

> **Budget-shortfall rule.** If the **Class B** budget cannot be met, the **DC credit shall be
> reduced in the FMEDA** — the safety requirement shall not be relaxed. If the **Class A** budget
> cannot be met, a **hardware change request** shall be raised. Neither class may be closed by
> borrowing margin from the other.

> **`Treact` / delay-time setting — controlled configuration item (FW-SR-14).** The delay-time
> setting is supplied by RZ/T2M at **commissioning**, held **read-only**, versioned +
> CRC-protected, and **not runtime-changeable over the link**. On a
> missing / stale / CRC-failed / out-of-range value the firmware **downgrades to the safe state and
> refuses `READY`**. The **Class B** budget is re-verified whenever the configuration changes.
> Because the value is not accepted from the link at runtime, the link **remains non-safety** (§10).

---

## 8. Fault Reaction, Safe Defaults, Restart Prevention, Fault Persistence

- **Safe defaults (FW-SR-01):** internal PWM permission = `DISABLED`, `STM_EN_* = safe/inhibit` on
  every power-up, reset, and watchdog restart, applied **before** comm or stimulus. The hardware
  pull-ups on `STM_EN_1/2` and the TIM1 idle states (FW-SR-19) hold the same direction while the
  CPU is not yet running.
- **Fault reaction (FW-SR-07):** confirmed diagnostic fault, supply fault, or program-flow/IWDG
  event → **reach the safe state first** (register-level output + latch), **then** record.
- **Fault persistence — concept-level principle.** The persistent carrier is a **reserved Flash
  area** (minimal fault record only: fault code, reset cause, reset counter, CRC). The sequence is
  fixed as **safe-state first, persistence second**; no Flash operation is allowed in fault ISR.
  Any persistence failure shall not weaken the fault latch or safe output state. Detailed log
  structure, wear budget and write-sequence evidence are maintained in implementation/V&V artifacts.
- **Restart prevention:** re-enable requires explicit authorization + safe preconditions + passing
  diagnostics; removal of the fault/STO condition alone must not re-enable. **Reset-cause
  qualification (FW-SR-17)** closes the remaining path: an uncontrolled (IWDG/hard-fault) reset
  routes to `DIAGNOSTIC_FAULT`, restored latched faults survive the reset, and the consecutive-
  uncontrolled-reset counter escalates to a permanent fault above threshold.
- **ISR discipline:** supply-fault ISR minimal and non-blocking; latch + force outputs safe;
  shared-with-ISR variables `volatile`.

---

## 9. Program-Flow, Watchdog (IWDG), and Stuck-Pass Defence

**Design decision: the watchdog is the Independent Watchdog (IWDG) in window mode.** A second
window watchdog (WWDG) is **not** part of the concept baseline.

> **IWDG scheme.**
> - Clocked by the **LSI** (independent low-speed RC oscillator), separate from the main system
>   clock — it keeps counting even if the main clock fails or stops, so it detects a hung CPU whose
>   clock has died. **Hardware-started via option byte** (`IWDG_SW` = hardware mode, verified per
>   FW-SR-12), so no software action is needed to arm it and it **cannot be stopped by software**.
> - In **window mode** a refresh is valid **only while the down-counter is below the configured
>   window value**: refreshing **too early** (runaway / too-fast loop) forces an immediate reset,
>   and refreshing **too late** (stall) also resets. Every refresh is thus bounded into a
>   **[min, max] time window**.
> - **LSI tolerance is a stated limitation, not ignored.** The LSI is an uncalibrated RC oscillator
>   with a wide tolerance band; the IWDG window must be sized to contain that band, which reduces
>   its sensitivity to moderate too-fast/too-slow drift. The compensating measure is the
>   **timebase cross-measurement** (FW-SR-09): the LSI period is measured against the system clock
>   by timer capture each cycle; an out-of-plausibility result withholds its completion token → the
>   refresh stops → reset to safe. This **addresses** the common-cause case "all time windows drift
>   together with the system clock" that a single watchdog cannot see; the coverage actually achieved
>   against that case is established by fault injection, not by this argument.
> - The IWDG reset **re-enters through safe defaults and reset-cause qualification** (FW-SR-01/17):
>   it can never silently clear a latched fault or grant `READY`.

- **Stuck-pass defence — concept-level principle.** The watchdog is treated as **internal
  monitoring**, not an independent channel. Therefore refresh is allowed only on a **fresh,
  complete completion-token set** from independent diagnostic modules; no plain PASS flag is
  accepted. Coverage credit is assigned only from fault-injection evidence, not from architecture
  description alone. The **fault-injection matrix** that has to substantiate it — stuck refresh,
  token starvation, frozen scheduler, runaway loop, LSI drift in **both** directions, and refresh
  attempted outside the window — is defined in the **V&V plan** (separate work product); until that
  evidence exists, no coverage figure is attached to this mechanism.
- **Program-flow supervision:** sequence/flow checkpoints across the cyclic schedule satisfy the
  IEC 61508-3 SC 2 program-flow expectation.

> **Refresh-window timeline evidence.** The refresh point shall be measured against the IWDG
> window across the defined tolerance and worst-case execution conditions. The acceptance criterion
> is binary: valid refreshes remain inside the configured window; late/missing tokens force reset.
> Detailed timing plots are maintained in V&V evidence artifacts.

> **EXTI discipline.** Supply-fault and feedback-edge EXTI handlers shall only **record an event**
> (source + timestamp) and set a flag; confirmation, latching and the output decision are made in the
> periodic task. This keeps n-out-of-m confirmation on one code path and prevents an interrupt storm
> from starving the credited cyclic task. Each EXTI source shall have a bounded event rate; exceeding
> it is itself a confirmed fault (oscillating / chattering input) and shall be latched.
- **Coverage is claimed only as fault-injection-substantiated, not "stuck-pass solved".** The
  MCU-fault DC and reaction time are established by a traceable fault-mode coverage table +
  residual-failure-rate estimate in the FMEDA. If the substantiated internal coverage is
  insufficient, an additional **internal diverse** measure (not an inter-MCU link) shall be added;
  the trigger point for that decision is defined with the FMEDA.

---

## 10. RZ/T2M Status-Reporting Link — Non-Safety, SPI Slave

The system has **only one other MCU** besides the Safety-MCU: the **RZ/T2M** main motion
controller. On Rev A60 the link is **SPI1**, with the **RZ/T2M as master** and the **Safety-MCU as
slave** (`SPI_RSPCK0_FS`, `SPI_MOSI0_FS`, `SPI_MISO0_FS`, chip-select `SPI_SSL01_STM` driven by the
RZ/T2M). It is used **only to display/record** diagnostic status, fault events and **fault
history** (§8). RZ/T2M is **not in the diagnostic loop**, carries **no credited safety function**,
and provides **no credited liveness** — Safety-MCU liveness is ensured **solely by its own windowed
IWDG** (§9). Consequently **no safety-communication concept is required** on this link.

> **Slave role — design consequence.** The Safety-MCU is a SPI slave and cannot push events.
> Reporting is master-polled register-image readout. This channel is non-safety: local safe-output
> action completes before reporting visibility, and reporting latency is not a safety budget input.
> **All runtime safety decisions** — demand qualification, fault confirmation, latching, and the
> additive inhibit — are taken **locally inside the Safety-MCU boundary** and depend on neither the
> content, nor the timing, nor the availability of this link (FW-SR-11/13).

| Element | Rule |
|---|---|
| Direction / purpose | RZ/T2M master reads the Safety-MCU slave: **status / fault display, history logging only** (non-safety) |
| Not credited | No heartbeat liveness credit, no DC credit, no safe-state path (FW-SR-11) |
| `Treact` / delay-time config | Commissioning-time configuration item (FW-SR-14), **not** accepted from the link at runtime; missing/invalid/CRC-fail/out-of-range → safe state + refuse `READY` (§7) |
| Register image (robustness only) | Version + Type + Sequence + Length + Payload + **CRC-16** — protects the *report*, not a safety claim |
| Fault event | Local outputs are already safe **before** the event is published for polling; an unpolled event is a reporting loss, never a safety loss |
| Reset request | Any reset command from RZ/T2M is accepted **only** with explicit key + safe preconditions (link is not trusted for safety) |
| Failure handling | CRC/sequence/timeout errors counted for maintenance; **loss or corruption of the link has no STO safety consequence** — it degrades reporting and maintenance visibility only, never the safe state |
| Bus sharing | `SPI_MISO0_FS` is also driven by the non-tristate buffer `IC64` toward the external Safety PCBA. `IC24` and the external Safety PCBA are therefore **mutually exclusive build variants**; the firmware shall not be written to tolerate both being present |

**Boundary guard.** If a credited safety function is ever placed on this link, it re-enters the
safety boundary and a full safety-communication concept (black/white channel, residual-error-rate
budget, timeout/fault model, validation) becomes mandatory. That is **explicitly excluded** by this
design.

---

## 11. IEC 61508-3 Software Lifecycle (SC 2) and Tool Obligations

The systematic capability is **SC 2 — confirmed by the external assessor** (§1.3). Crediting
firmware for DC triggers the obligations below (not asserted complete — obligations):

| Obligation | Evidence to produce |
|---|---|
| SW safety requirements | This SW-SRS (§3) refined to verifiable, traced requirements |
| SW architecture | §4 single-application design with **verified interference control** + defensive design + parity/hard-fault→timer-break integrity |
| Coding standard | MISRA C:2023 subset, no dynamic memory/recursion/exceptions, `clang-format`, naming rules, Doxygen on public APIs |
| Module/integration test | Per-diagnostic unit tests; fault-injection integration tests |
| **Structural coverage** | Statement + branch/decision coverage on the credited core (MC/DC not mandated at SC 2; recommended for the most critical decision logic) |
| **Tool qualification** | Compiler/linker/static-analyzer confidence-from-use or qualification; static analysis with 100 % Mandatory+Required findings resolved |
| Configuration mgmt | Versioned repository, SemVer, ticket-linked commits (IEC 61508-3 CM) |
| Verification & validation | V&V plan and validation report (separate work products; fault-injection, timing-boundary, configuration-matrix, and structural-coverage testing traced to each FW-SR) |
| **Software safety manual** | Diagnostic limitations, timing assumptions, re-enable rules, **debug/boot protection and field-service unlock procedure (FW-SR-18)**, permanent-fault clear procedure (FW-SR-17), Flash fault-record wear budget (§8) |

Also under ISO 13849-1 software/validation measures proportionate to PL e (V-model development,
review, testing of the safety-related embedded software).

---

## 12. Open Items and Closure Gates

This concept is **not frozen**. The items below are the ones that block progression; everything else
in this document is a design decision that is stable at concept level. No DC, PFH, SFF, SIL or PL
value is asserted anywhere in this document, and none may be asserted before Gate 2 (§12.4).

### 12.1 Single authority per subject (cross-document consistency)

Each subject below has exactly **one** authoritative source. Design documents quote it; they do not
re-derive it, and a change at the source re-opens the sections listed.

| Subject | Single authority | Re-opens |
|---|---|---|
| Systematic-capability allocation (**SC 2**) | The external assessment file (§1.3) | §1.3, §11 |
| STO reaction requirement and `T_STO_resp` | System safety requirement specification + hardware analysis work product | §1.1, §7.2 Class A |
| Class B diagnostic interval, DC and PFH inputs | FMEDA / PFH worksheet | FW-SR-08, §5.2, §7.2 Class B |
| Credited board/diagnostic configuration | The FW-SR-14 dataset (single, compile-time-generated, CRC-protected) | FW-SR-10/12/14/22 |
| Hardware pin, net and polarity semantics | Control-board schematic `TME85332_A60_01` | §1.1, §5.1 |

### 12.2 System inputs still required (closure-blocking)

| # | Required input | What it blocks |
|---|---|---|
| **S-1** | Assumed **maximum STO demand rate** and the mission profile | The Class B criterion is defined *relative to the demand rate*; without it no DC credit can be closed |
| **S-2** | **Worst-case measured `T_STO_resp`** and the tolerance corner at which it occurs | The declared STO response time; the Class A margin stays provisional until then |
| **S-3** | Post-detection handling policy and **MTTR** | Whether and how the fault-accumulation term enters the hardware reliability model |
| **S-4** | **PST** and **PTI** numeric values, consistent with the mission time | Latent-fault coverage and the proof-test scope of §7.2 |
| **S-5** | Hardware maximum channel skew `Tskew,hw,max` (opto CTR spread + enable-network tolerance) | Bounds `Tmismatch_max` **from below** (FW-SR-05); without it the mismatch window cannot be set |

### 12.3 Hardware semantics still to be confirmed

| # | Item | What it blocks |
|---|---|---|
| **H-1** | `74LVC1G32` OR fail-safe direction and the confirmed OE / demand **polarity truth table** | FW-SR-02/05/10 and the "additive-inhibit only" boundary claim of §2 — no FMEDA credit before this |
| **H-2** | TIM1 internal **break sources and latch behaviour**, confirmed against RM0490 and demonstrated by fault injection | Any coverage credit for FW-SR-19 |
| **H-3** | Reconciliation of the enable-network time constant implied by the corrected component values with the confirmed **33 ms** typical response | The Class A evidence chain of §7.2; hardware-side action |
| **H-4** | The **build variant** in force (`IC24` fitted vs external Safety PCBA fitted, §10) and the authority the external card holds over `STM_EN_*` through `GPI0x_FS` / `Q6` / `Q7` | The availability of the additive inhibit. The variant shall be stated explicitly in the safety manual and exercised as a **testable** case in the V&V configuration matrix — it shall never be an implicit assumption |
| **H-5** | Confirmation that no shared element can mask **both** channel diagnostics beyond the ones already identified (`IC13` + `P5M_STO`, §5.2) | The independence argument behind the two test loops (FW-SR-03) |

### 12.4 Closure gates

| Gate | Entry condition | Releases |
|---|---|---|
| **Gate 1 — allocation freeze** | S-1 and S-2 supplied; H-1 confirmed | Freezing the Class A / Class B budgets and the FMEDA input of §5.2 |
| **Gate 2 — diagnostic-architecture freeze** | H-2 … H-5 closed; S-3 … S-5 supplied | Assigning any DC value; fixing the DTI and `Tmismatch_max` |
| **Gate 3 — implementation baseline** | Gate 1 and Gate 2 closed; V&V plan issued with the **fault-injection matrix**, the **timing-boundary tests** and **requirement-trace closure** | SC 2 implementation and the structural-coverage evidence of §11 |

The mandatory next evidence lane is the V&V plan: fault-injection matrix (§9, FW-SR-02), timing-
boundary tests (§7), and requirement-trace closure across FW-SR-01 … FW-SR-23. Quantitative DC, PFH
and SFF results remain out of scope of this document until the FMEDA and that V&V evidence exist.