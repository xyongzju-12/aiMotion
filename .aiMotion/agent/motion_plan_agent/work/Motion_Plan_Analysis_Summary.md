# Motion Plan Agent — Reference 分析与 Tecno Card Motion 规划总结

> 分析日期: 2026-09-20
> 分析范围: `.aiMotion/agent/motion_plan_agent/reference/` (5份PPTX) + `work/Tecno Card Motion_partX.pptx`
> 知识库参考: `.aiMotion/knowledge/LXM18H_control_tuning_knowledge_map.md`
> 方法论参考: `.aiMotion/methodology/AI_Methodology_Systematic_Plan.md`

---

## 一、Reference 全景概览

Reference 目录包含 5 份 PPTX，按时间线梳理了从当前产品状态到下一代统一平台的完整演进逻辑：

| 文件 | 日期 | 主题 | 核心价值 |
|---|---|---|---|
| `LXM18H_Technical Update_20251105.pptx` | 2025-11 | LXM18H 当前功能补齐状态 | 基线：功能差距、竞争格局、市场分析 |
| `AI Tuning for Servo Drive.pptx` | 2025 | AI 调参技术路线 | 方案：RBFNN 技术路线与来源 (ZJU) |
| `NextGen_Servo_Platform_Architecture_v4.1_20260428.pptx` | 2026-04 | 下一代统一伺服平台架构 | 蓝图：ARM+FPGA 决策、四大产品形态、统一 FPGA IP 库 |
| `NextGen_LXM18H_Servo_Platform_FPGA_20260629.pptx` | 2026-06 | LXM18H FPGA 平台详细架构 | 细化：单轴/多轴/双轴架构设计 |
| `LXM_ServoDrive_Roadmap_20260920.pptx` | 2026-09 | 伺服产品与技术路线图 (最新) | 战略：三步走路线图、对标 SV680 |

---

## 二、Reference 核心发现

### 2.1 架构决策：ARM + FPGA 胜出

经过深度对比 (Slide 2 of v4.1)，**ARM + FPGA** 方案被选定为下一代统一平台基础：

| 关键维度 | RZ/T2M 双核ARM | ARM+FPGA | 胜出 |
|---|---|---|---|
| 电流环带宽 | ~5kHz (天花板) | >5kHz (可突破) | **FPGA** |
| 多轴扩展 | 2轴极限 | N轴无上限 | **FPGA** |
| 编码器协议 | 固定外设 | 任意协议自定义 | **FPGA** |
| 安全隔离 | MPU 软件域 | FPGA 硬逻辑物理隔离 | **FPGA** |
| 通信集成 | 内置 ESC/TSN | 需开发 | RZ/T2M |
| 软件扩展 (AI) | 双核800MHz 裕量极大 | 依赖 ARM 选型 | RZ/T2M |

FPGA 在**核心伺服控制维度**全面领先，RZ/T2M 在**通信和软件生态**有优势。

### 2.2 四大产品形态

```
Cost Optimized ◄──────────────────► Performance Optimized

Standalone Standard  →  Standalone Performance  →  Multi-Axis Integrated  →  Modular Drive
  单核ARM+FPGA           双核ARM+FPGA              双核ARM+大规模FPGA         模块化级联
  电流环31.25µs         电流环31.25µs             FOC×N 并行               可扩展16+轴
  带宽≥3.2kHz           带宽>5kHz                 同步<10ns
  通信125µs             通信62.5µs                共直流母线
```

### 2.3 三步走路线图

```mermaid
timeline
    title Servo Product & Technology Roadmap
    STEP 1 (NOW) : LXM18H 高性能补齐 : LXM18M 大功率扩展 → 完整单轴产品组合
    STEP 2 (+3Y) : ARM+FPGA 平台融合 : 统一内核/通信/编码器/安全/诊断
    STEP 3 (+6Y) : 多轴驱动 : 模块化驱动系统 → 系统级运动平台
```

### 2.4 核心算法资产拼图

```
┌─────────────────────────────────────────────────────┐
│              03 下一代共平台 · 算法底座                │
│  应用能力层 │ 运动控制层 │ 电机反馈层 │ 实时执行层       │
├─────────────────────────────────────────────────────┤
│              02 LXM18MEL · 高级算法拼图                │
│  直线电机 │ 龙门控制 │ 第三方电机 │ 多编码器 │ 全闭环    │
├─────────────────────────────────────────────────────┤
│              01 LXM18ME · 资产缺口补齐                 │
│  3控制层文件缺失 + 6 FPGA文件缺失 → 建立替代方案        │
└─────────────────────────────────────────────────────┘
```

### 2.5 安全演进路径

```
Wave 1: STO SIL3 (基板)
    ↓
Wave 2: 全功能安全卡 SIL3
    ├─ FSoE (IEC 61784-3, ETG.5100)
    ├─ SS1/SS2/SOS/SSM/SBC/SDI/SLS
    └─ Safety IO
         ↓
    目标: Cat.3 / PLe (ISO 13849-1)
```

### 2.6 AI Tuning 技术路径

- **方法**: RBFNN (径向基函数神经网络)
- **来源**: 浙江大学 (ZJU) 技术转移
- **集成**: SE 配置工具
- **平台位置**: ARM II 核 (通信/AI 核) 中的 AI 推理引擎
- **覆盖**: 惯量辨识、共振点识别、刚性寻优

### 2.7 竞争格局关键发现

| 维度 | 现状 |
|---|---|
| 中高端市场格局 | 欧美品牌负增长（下游需求下滑+国产竞争），安川 M2 头部，汇川唯一国产份额持有者 |
| LXM18H 对标 | SV680（速度环带宽 >4.0kHz vs 3.5kHz，通信 62.5µs vs 125µs） |
| 安全能力差距 | LXM18H 目标 SIL3 全功能安全 vs LXM18M SIL2 |
| 短板 | 核心控制资产不完整（控制层3文件+FPGA 6文件缺失），贴牌产品限制独立迭代 |

---

## 三、Tecno Card Motion PartX 待规划内容分析

### 3.1 五个技术卡片总览

| Card | 主题 | 客户价值状态 | SE 内部价值 | 关键技术点 |
|---|---|---|---|---|
| **Card 1** | 伺服 NG Platform (FPGA) | ✓ 已定义 | ✓ 已定义 | ΔΣ I/F, ESC, 单核/双核/多轴架构 |
| **Card 2** | Multi-Axis Asian Style | ✓ 已定义 | ✓ 已定义 | 共直流母线, 紧凑设计, 特定行业 |
| **Card 3** | AI Tuning | ✗ 待定义 | ✓ 已定义 | AI 驱动参数优化 |
| **Card 4** | Predictive Maintenance | ✗ 待定义 | ✓ 已定义 | AI 健康监测与故障预警 |
| **Card 5** | LV DC + WBG | ✗ 待定义 | ✓ 已定义 | 48-100V, SiC/GaN, 驱动电机一体化 |

### 3.2 卡片与 Reference 映射关系

| Card | Reference 覆盖度 | 差距分析 |
|---|---|---|
| **Card 1** | ★★★★★ 充分 | v4.1 + FPGA 架构已详述四大产品形态和统一 IP 库 |
| **Card 2** | ★★★★☆ 较充分 | 多轴架构已有但"亚洲风格"的具体竞品对标和产品定义待细化 |
| **Card 3** | ★★★☆☆ 有基础 | RBFNN 方案雏形存在，但需从技术路线转化为产品化实施计划（里程碑、资源、集成方案） |
| **Card 4** | ★★☆☆☆ 薄弱 | Reference 仅提及 AI 推理引擎预留，无预测性维护的传感器方案、算法选型、数据策略 |
| **Card 5** | ★☆☆☆☆ 极薄弱 | v4.1 Slide 9 仅末尾提及 48V (12-100V) 宽电压 + 驱动电机一体化，缺少技术方案 |

### 3.3 卡片间横向关联

```mermaid
graph TD
    subgraph Platform
        C1[Card 1: FPGA NG Platform]
    end
    subgraph Product
        C2[Card 2: Multi-Axis Asian]
        C5[Card 5: LV DC + WBG]
    end
    subgraph Intelligence
        C3[Card 3: AI Tuning]
        C4[Card 4: Predictive Maintenance]
    end
    
    C1 -->|架构承载| C2
    C1 -->|使能| C5
    C1 -->|ARM II AI 引擎| C3
    C1 -->|ARM II AI 引擎| C4
    C3 -.->|共享 AI 推理能力| C4
    C5 -->|WBG 技术可复用| C1
```

**关键洞察**: Card 3 (AI Tuning) 和 Card 4 (Predictive Maintenance) 共享 ARM II 核的 AI 推理引擎资源，应统一规划 AI 框架以避免重复开发。

### 3.4 缺失项：Safety Card 建议

Reference 中安全演进路径清晰（STO SIL3 → FSoE 全功能安全），但 Work PPTX 未包含安全卡片。建议 Motion Plan Agent 主动提出 **Card 6: Functional Safety Platform**，涵盖：
- STO SIL3 基板安全
- FSoE 全功能安全卡
- ISO 13849-1 Cat.3/PLe 认证路线

---

## 四、Motion Plan Agent 规划建议

### 4.1 优先级矩阵

```
                    战略价值
                低            高
           ┌───────────┬───────────┐
    高     │ Card 2    │ Card 1    │
           │ Multi-Axis│ FPGA NG   │
实         │           │ Platform  │
施   ├───────────┼───────────┤
难    低     │ Card 5    │ Card 3/4  │
度         │ LV DC+WBG │ AI Tuning │
           │           │ Pred Maint│
           └───────────┴───────────┘
```

### 4.2 建议的规划输出物

每个 Card 应产出：

1. **技术规格书 (Technical Specification)**: 功能定义、性能指标、架构方案
2. **竞争对标分析 (Competitive Benchmarking)**: 对标 SV680/Σ-X/A7 等竞品
3. **开发路线图 (Development Roadmap)**: 分期里程碑、资源需求、依赖关系
4. **技术风险评估 (Risk Assessment)**: 关键技术风险及缓解方案
5. **客户价值主张 (Customer Value Proposition)**: 量化收益（TCO、调试时间、良率等）

### 4.3 关键依赖与前提

| 依赖项 | 影响 Card | 状态 |
|---|---|---|
| ARM+FPGA 架构决策落地 | Card 1, 2, 5 | v4.1 已决策，待实施 |
| FPGA IP 核库 (FOC/ENC/PWM/STO) 开发 | Card 1, 2 | 规划中 |
| RBFNN AI Tuning 算法验证 | Card 3 | ZJU 技术转移中 |
| 控制算法资产补齐 (3 控制层 + 6 FPGA 文件) | Card 1, 2 | 待启动 |
| WBG 器件 (SiC/GaN) 供应链与成本评估 | Card 5 | 待启动 |
| SE 配置工具 AI 集成接口 | Card 3, 4 | 待定义 |

### 4.4 后续步骤

1. **Card 1 优先启动**: 它是所有其他 Card 的平台基础，Reference 中已有充分素材
2. **Card 3+4 联合规划**: 共享 AI 推理框架，避免重复
3. **Card 2 细化亚洲风格定义**: 需要具体竞品对标（如汇川 SV680 多轴方案、台达 ASDA 系列）
4. **Card 5 可行性研究先行**: WBG 技术选型、低压直流市场调研
5. **补充 Safety Card**: 基于 Reference 中安全演进路径

---

## 五、文件索引

| 提取文件 | 路径 |
|---|---|
| LXM18H Technical Update | `work/extracted/LXM18H_Technical_Update_extracted.md` |
| LXM ServoDrive Roadmap | `work/extracted/LXM_ServoDrive_Roadmap_extracted.md` |
| NextGen Platform Architecture | `work/extracted/NextGen_Servo_Platform_Architecture_extracted.md` |
| NextGen LXM18H FPGA | `work/extracted/NextGen_LXM18H_FPGA_extracted.md` |
| AI Tuning for Servo Drive | `work/extracted/AI_Tuning_For_Servo_Drive_extracted.md` |
| Tecno Card Motion PartX | `work/extracted/Tecno_Card_Motion_PartX_extracted.md` |