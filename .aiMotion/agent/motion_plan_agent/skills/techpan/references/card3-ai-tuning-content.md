# Card 3 — AI Tuning across model sizes

Maintained Markdown v2. See [the technical plan](card3-ai-tuning-plan.md) for evidence, candidate methods, training, benchmarks and engineering gates.

## Card 3: AI Tuning

### Technology description

- 以设定、反馈与工况为输入，优化增益、前馈及滤波。
- 板端 RBF 等小模型：快速参数推荐与受限工况适应。
- 上位机 LLM：结合参数规则，诊断问题并规划试调。
- 融合辨识与约束优化，形成试验、评价、更新闭环。
- 按调参用时、控制性能与自主完成率择优组合。

### Potential applications in BU/LoB offer

- 配置工具：引导调试、自动试调与结果解释。
- 板端整定：离线可用，适应换载与重复工况。
- 多轴设备：扩展至轴组协同调参与配方复用。

### Implementation diagram

```techpan-diagram
{
  "nodes": [
    {"id":"host","text":"Host LLM + rules\nGoals / diagnosis","box":[0.04,0.00,0.41,0.25],"kind":"primary"},
    {"id":"solver","text":"ID + optimizer\nParameter proposal","box":[0.56,0.00,0.44,0.25]},
    {"id":"rbf","text":"On-board RBF\nWarm start / adapt","box":[0.04,0.36,0.41,0.25]},
    {"id":"gate","text":"Board gate\nValidate / rollback","box":[0.56,0.36,0.44,0.25],"kind":"primary"},
    {"id":"data","text":"r / y / u + KPI\nFeedback / scoring","box":[0.04,0.72,0.41,0.25],"kind":"external"},
    {"id":"drive","text":"Servo + plant\nRun / measure","box":[0.56,0.72,0.44,0.25],"kind":"external"}
  ],
  "edges": [
    {"from":"host","to":"solver"},
    {"from":"solver","to":"gate","from_port":"bottom","to_port":"top"},
    {"from":"rbf","to":"gate"},
    {"from":"gate","to":"drive","from_port":"bottom","to_port":"top"},
    {"from":"drive","to":"data","from_port":"left","to_port":"right"},
    {"from":"data","to":"rbf","from_port":"top","to_port":"bottom"},
    {"from":"data","to":"host","from_port":"left","to_port":"left","via":[[0.00,0.845],[0.00,0.125]]}
  ],
  "caption":"混合路线示意；LLM 不进入实时伺服闭环"
}
```

### Potential positive impacts on the offer

**For customer benefits**
- 减少试调与专家介入；改善跟踪、残振及换型一致性。
**For Schneider Electric benefits**
- 沉淀调参规则、模型与案例，复用到工具及驱动平台。

### Status

小模型 / LLM / 混合路线探索 | 效率 · 性能 · 自主程度

### Evidence and notes

- Scope: model-size-neutral servo parameter tuning. The hybrid architecture is the leading engineering hypothesis, not a measured winner. Board-only RBF, host LLM candidate tuning, non-LLM identification/optimization and hybrid variants share the same comparison criteria.
- Internal source: reference/AI Tuning for Servo Drive.pptx, slides 1–2. Slide 2 was visually inspected, including its raster diagram: position request, training/control regions, gain/feedforward/filter adjustment. It does not specify network size, loss, training dataset, resource use, convergence or measured gains. Board deployment is the user's stated baseline; do not infer a particular ARM core or FPGA deployment from that diagram.
- Reference parameters visible in slide 2: K_pp, K_vp, K_vi, K_vf, K_af and T_p, T_pvf, T_v, T_vf, T_c. Their exact meanings/units and firmware mappings must be verified. Current regulator G_c(s) is drawn separately; its PI coefficients are not explicitly labelled as neural-network outputs. Notch tuning is a proposed extension, not evidence from this source diagram.
- r = reference/setpoint; y = measured response; u = actual applied control effort. Timestamped telemetry and deterministic KPI calculations feed both the host numerical tools and the board model. Diagram arrows show the supervisory tuning cycle; the servo's fast control feedback is local inside Servo + plant.
- Host LLM retrieves versioned rules, interprets goals and diagnosis, and calls numerical identification/optimization tools. It can propose candidates in the LLM comparison arm, but every arm uses the same board-enforced validation and experiment interface. The board RBF and host solver are alternative or coordinated proposal sources, not concurrent unarbitrated writers.
- Parameter gate belongs to the board execution layer. It checks units, allowlisted parameters, operating state, bounded coupled changes and configuration epochs. Runtime monitoring, abort, controlled fallback and last-verified recipe recovery supplement prechecks; range checks alone do not prove stability. Model/host timeout must not interrupt the real-time servo loop.
- RBF warm-start/adaptation, richer features than position request, constrained numerical optimization, LLM rule retrieval/training and outcome distillation are proposed work packages. Their superiority is not assumed; benchmark first.
- Optimization preserves the external reference/throughput requirements. Command filtering must not mask tracking error by changing the scoring reference. Cost includes excitation, recovery, data processing and inference latency, not inference alone.
- The technical plan defines common baselines, grouped held-out cases, equal evaluation budgets, numerical performance metrics and autonomous completion rates; no fixed speedup, globally optimal tuning or zero-risk guarantee is claimed.
- Primary external evidence and scope limits are listed in card3-ai-tuning-plan.md section 11, including MathWorks autotuning, SafeOpt, ControlAgent, DX 2025 LLM stage selection and version-pinned arXiv 2606.11015v2. None is proof of this project's servo performance.
