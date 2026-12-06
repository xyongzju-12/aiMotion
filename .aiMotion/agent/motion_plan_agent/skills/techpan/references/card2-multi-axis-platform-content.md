# Card 2 — FPGA parallel axes and modular common DC bus

Maintained Markdown v2. Depends on the user-edited Card 1 baseline: ΔΣ / Encoder interfaces, floating-point current control, filtering and deterministic updates. See [the technical plan](card2-multi-axis-platform-plan.md).

## Card 2: Multi-Axis Platform

### Technology description

- 复用 Card 1 浮点 FOC IP，实现 FPGA 多轴并行电流环。
- 各轴独立 ΔΣ / Encoder、滤波、PI 与 PWM；共享时基。
- 以双轴单元构建模块，按轴数与功率组合扩展。
- 电源模块供给共直流母线，各逆变单元在直流侧并联。
- 母线能量互济；配置预充、制动 / 回馈及支路保护。

### Potential applications in BU/LoB offer

- 双轴：龙门双驱、双工位设备，复用同板并行控制。
- 紧凑多轴：SCARA、包装与电子设备，组合双轴单元。
- 模块化系统：按需混配功率，扩展包装 / 加工产线。

### Implementation diagram

```techpan-diagram
{
  "nodes": [
    {"id":"ctrl","text":"Motion controller · communication / sync","box":[0.02,0.00,0.96,0.16],"kind":"external"},
    {"id":"module_a","text":"Module A: ARM + FPGA\nFOC1 ∥ FOC2 · ΔΣ/ENC","box":[0.02,0.25,0.45,0.25],"kind":"primary"},
    {"id":"module_b","text":"Module B…N: ARM+FPGA\nFOC1 ∥ FOC2 · ΔΣ/ENC","box":[0.53,0.25,0.45,0.25],"kind":"primary"},
    {"id":"inv_a","text":"Inverters → M1 / M2","box":[0.02,0.60,0.45,0.16]},
    {"id":"inv_b","text":"Inverters → M3 / M4 …","box":[0.53,0.60,0.45,0.16]},
    {"id":"supply","text":"Power module","box":[0.00,0.86,0.22,0.14],"kind":"external"},
    {"id":"bus","text":"DC+ / DC− common bus","box":[0.29,0.86,0.71,0.14],"kind":"note"}
  ],
  "edges": [
    {"from":"ctrl","to":"module_a","from_port":"bottom","from_offset":0.234375,"to_port":"top","kind":"sync"},
    {"from":"ctrl","to":"module_b","from_port":"bottom","from_offset":0.765625,"to_port":"top","kind":"sync"},
    {"from":"module_a","to":"inv_a","from_port":"bottom","to_port":"top"},
    {"from":"module_b","to":"inv_b","from_port":"bottom","to_port":"top"},
    {"from":"supply","to":"bus","kind":"power"},
    {"from":"bus","to":"inv_a","from_port":"top","from_offset":0.00,"to_port":"bottom","kind":"power","bidirectional":true},
    {"from":"bus","to":"inv_b","from_port":"top","from_offset":0.655,"to_port":"bottom","kind":"power","bidirectional":true}
  ],
  "caption":"蓝：通信 / 同步  灰绿：轴内控制  橙：DC 能量交换"
}
```

### Potential positive impacts on the offer

**For customer benefits**
- 紧凑扩轴、减少重复供电与布线；制动能量可供其他轴使用。
**For Schneider Electric benefits**
- 复用 FOC IP 与轴模块，形成可组合的多轴产品系列。

### Status

FPGA 并行电流环拓展 | 共直流母线 | 模块化轴单元

### Evidence and notes

- Current Card 1 baseline: user-edited work/card1_fpga_current_loop/Card1_FPGA_Current_Loop.pptx, inspected 2026-09-20. Delta-sigma current sensing, encoder feedback, floating-point processing and filtering are the current direction. See card1_user_baseline.json in the Card 2 work folder for source text and hash.
- Original Card 2: work/Tecno Card Motion_partX.pptx slide 2 — compact, application-specific multi-axis drive and common DC bus. The four-region mapping is preserved.
- Platform sources: reference/NextGen_Servo_Platform_Architecture_v4.1_20260428.pptx slides 7–9 and reference/NextGen_LXM18H_Servo_Platform_FPGA_20260629.pptx slides 3–6. They describe replicated FOC, common bus, dual-axis units and modular expansion. Their absolute zero-delay/unlimited-axis claims are not adopted.
- Diagram shows the modular configuration using a dual-axis control/power unit as an example. Each module owns local ARM/control functions and parallel FPGA current loops. The top motion controller supplies network commands and synchronization, not per-cycle current feedback computation. A compact single-board multi-axis variant can replicate more FOC channels in one FPGA; this is distinct from linking multiple modules over a network.
- Each inverter drives its own motor. Only the DC-side branches are paralleled; phase outputs are not tied together. Communication/synchronization paths are distinct from the DC power rails.
- Double-ended orange connections between bus and axis inverters show motoring/regenerating energy exchange. The single supply arrow does not imply a regenerative rectifier. Surplus braking energy requires rated chopper/resistor, capacitor storage or an explicitly selected regenerative front-end; savings depend on duty cycles.
- Shared clock means a common scheduling reference, not zero phase skew or guaranteed simultaneous physical torque. Cross-module synchronization is separately budgeted and verified; Card 1 31.25 μs update / 16 kHz PWM remain proposed targets, not measured N-axis capability.
- Branch protection, precharge, discharge, capacitance, bus current, thermal limits, per-axis protection and system-level stop behavior are defined in references/card2-multi-axis-platform-plan.md. STO does not isolate the DC bus. No hot-swap capability is claimed.
- External engineering references: https://www.microchip.com/en-us/solutions/technologies/motor-control-and-drive/motor-control-products/fpga ; https://www.beckhoff.com/en-us/products/motion/servo-drives/ax8000-multi-axis-servo-system/tabular-product-overview/ ; https://www.beckhoff.com/media/downloads/information-media/flyer_beckhoff_ax8000_e.pdf . External products illustrate implementation patterns, not this project's performance or savings.
