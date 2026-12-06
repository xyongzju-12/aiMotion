# Legacy Card 2–5 research material

> NOT VALIDATED. Retained from the previous skill for future redesign. Format, quantitative claims, and technical assumptions are not approved for generation. Card 1 is maintained separately.

## Card 2: Multi-Axis Platform — Asian-Style Servo Drive

### ① Technology Description

面向亚洲市场（以汇川、台达等为竞品对标）的**紧凑型多轴一体伺服驱动平台**，以共直流母线和 FPGA 并行多轴 FOC 为核心技术特征。

**核心架构**:
- 单控制板驱动 2~4 轴，FPGA 内 N 套 FOC IP 核并行执行
- 共直流母线 250–800V DC，能量自平衡（制动能量被电动轴吸收）
- 轴间硬同步 < 10ns（FPGA 硬连线统一时基）
- 板内龙门/电子凸轮零延迟（不经网络，紧耦合轴组同板）

**功率配置**: 不对称设计
- 主轴 ×2: SiC（高动态·低损耗）
- 辅轴 ×2: IGBT（成本优先）

**系列细分**:
| SKU | 轴数 | 典型应用 |
|---|---|---|
| M2 | 2 轴 | 龙门双驱 / 双轴同步 |
| M3 | 3 轴 | SCARA(3) / XYZ |
| M4 | 4 轴 | SCARA·Delta / XYZθ |

**技术特点**:
- 轴间硬同步 < 10ns（统一时基，N 轴采样/施力同时刻）
- 板内龙门/电子凸轮零延迟
- N 轴 FOC 完全并行，无算力瓶颈
- 1 套 ARM+FPGA 驱多轴，每轴 BOM 显著下降
- 共直流母线能量互济，减小制动发热
- 紧凑设计，体积最小

**与竞品对比**:
- vs 汇川 SV680: 对标亚洲多轴一体方案，FPGA 硬同步 <10ns vs 网络级同步
- vs 台达 ASDA-A3: 更优的集成度和每轴成本

### ② Potential Applications & Impacts

**Potential applications in BU/LoB offer:**
- SCARA/Delta 机器人（3-4 轴一体驱动）
- 紧凑型包装机械（电子凸轮、多轴同步）
- 多工位贴片/检测设备
- 半导体封测设备（XY 龙门 + Z 轴）
- 电子电工小型多轴设备

**Potential positive impacts on the offer:**
- 以紧凑尺寸和成本优势切入亚洲风格多轴伺服市场
- 补充 LXM18H/LXM18M 在多轴一体方案中的空白
- 共直流母线设计降低系统能耗，符合绿色制造趋势
- 龙门和电子凸轮的零延迟特性形成技术壁垒

### ③ Implementation Diagram

```mermaid
graph LR
    subgraph Control["Single Control Board"]
        ARM["Dual-Core ARM"]
        FPGA["Large-Scale FPGA"]
    end
    
    subgraph FPGA_Internal["FPGA Parallel FOC Engines"]
        F1["FOC #1<br/>31.25µs"]
        F2["FOC #2<br/>31.25µs"]
        F3["FOC #3<br/>31.25µs"]
        F4["FOC #4<br/>31.25µs"]
        SYNC["Hard Sync < 10ns"]
    end
    
    subgraph Power["Power Stages"]
        P1["SiC<br/>主轴 M1"]
        P2["SiC<br/>主轴 M2"]
        P3["IGBT<br/>辅轴 M3"]
        P4["IGBT<br/>辅轴 M4"]
    end
    
    DC["DC Bus 250-800V<br/>共直流母线"]
    
    ARM --> FPGA
    FPGA --> F1 --> P1
    FPGA --> F2 --> P2
    FPGA --> F3 --> P3
    FPGA --> F4 --> P4
    DC -.-> P1
    DC -.-> P2
    DC -.-> P3
    DC -.-> P4
```

### ④ Benefits

**For customer benefits:**
- 紧凑尺寸：1 套 ARM+FPGA 驱多轴，大幅减小柜体空间
- 低成本：共用电源/外壳/控制板，每轴 BOM 显著低于单轴方案
- 节能：共直流母线制动能量回收，降低运营成本

**For Schneider Electric benefits:**
- 获取亚洲市场份额并在特定行业应用（机器人、包装）中积累专长
- 利用 FPGA 并行能力形成与汇川/台达的技术差异化
- 共直流母线设计延伸至 Modular Drive，形成平台化

---

## Card 3: AI Tuning

### ① Technology Description

基于 **RBFNN（径向基函数神经网络）** 的伺服驱动器 AI 自动调参技术，将传统人工多轮试调过程压缩为数据驱动的自动化参数优化流程。

**技术方案**:
- 来源：浙江大学 (ZJU) 技术转移
- 方法：RBFNN 在线/离线学习控制参数优化
- 输入特征：位置指令轨迹
- 输出：整定参数组合（惯量、刚性、陷波器、摩擦补偿等）

**与一键整定的关系**:
传统一键整定流程（6 步：目标设定 → 惯量学习 → 共振学习 → 摩擦辨识 → 刚性寻优 → 结果验证）中，AI Tuning 将步骤 2-5 的启发式搜索替换为神经网络驱动的智能优化。

**平台部署**:
- 运行在 ARM II 核（通信/AI 核）的 AI 推理引擎中
- 集成到 SE 配置工具，面向调试工程师一键使用
- 支持离线训练 + 在线推理 / 在线自适应两种模式

**差异化优势**:
- 将调试从 "依赖专家经验" 变为 "标准化一键操作"
- 自动在性能、稳定性、鲁棒性之间寻优
- 降低工程师经验门槛，提高多机一致性

### ② Potential Applications & Impacts

**Potential applications in BU/LoB offer:**
- 半导体设备（固晶机、键合机）— 需要极高调试一致性的多机台场景
- 电子电工设备（贴片机、点胶机）— 快速换线需求
- 通用机械（机床、包装）— 降低终端用户调试门槛
- 机器人（SCARA/Delta）— 多轴联合整定

**Potential positive impacts on the offer:**
- 调试时间从 "数小时-数天" 缩短到 "分钟级"
- 降低 SE 现场服务工程师的派遣需求
- 提升 SE 伺服产品在易用性方面的品牌溢价
- 为后续 AI 预测性维护积累数据采集和推理框架

### ③ Implementation Diagram

```mermaid
graph TD
    subgraph TRADITIONAL["Traditional Manual Tuning"]
        HO["Human Operator"] -->|分析结果| ADJ1["手动调整参数"]
        ADJ1 --> RUN1["机器运行"]
        RUN1 --> RES1["处理结果"]
        RES1 -->|反馈| HO
    end
    
    subgraph AI_TUNING["AI Tuning (RBFNN)"]
        AI["RBFNN<br/>AI Engine"] -->|自动优化| ADJ2["自动调整参数"]
        ADJ2 --> RUN2["机器运行"]
        RUN2 --> RES2["处理结果<br/>+ 位置指令特征"]
        RES2 -->|数据反馈| AI
    end
    
    subgraph DEPLOY["Deployment on ARM II Core"]
        INFER["AI Inference Engine"]
        TRAIN["Offline Training<br/>(ZJU RBFNN Model)"]
        CONFIG["SE Configuration Tool<br/>One-Click Tuning UI"]
    end
    
    AI_TUNING --> DEPLOY
    TRAIN --> INFER
    INFER --> CONFIG
```

### ④ Benefits

**For customer benefits:**
- （待根据客户调研补充具体量化价值，如调试时间缩短 X%）

**For Schneider Electric benefits:**
- AI 自动调参能力作为差异化竞争优势（当前 LXM18/18M 暂无或需提升）
- 从 ZJU 获得成熟 RBFNN 技术，降低自主研发风险
- 为未来 AI 产品线（预测性维护、数字孪生）建立技术基座

---

## Card 4: Predictive Maintenance with AI

### ① Technology Description

基于 AI 推理引擎的**伺服驱动器预测性维护**功能，通过在 ARM II 核上部署异常检测与健康评估算法，实现设备故障提前预警和维护计划优化。

**技术方案**（待细化）:
- 数据采集：电机电流、振动频谱（FFT 分析）、温度、编码器信号、母线电压
- 算法选型：异常检测（Autoencoder/Isolation Forest）、趋势预测（LSTM/TCN）、剩余寿命估计
- 部署位置：ARM II 核 AI 推理引擎（与 AI Tuning 共享框架）
- 输出：健康指数、预警等级、建议维护窗口

**平台基础**:
- ARM II 核已预留 AI·Script·诊断能力
- 示波器·黑盒诊断数据可作为初始训练数据源
- 与 Card 3 (AI Tuning) 共享 AI 推理框架，降低开发重复

### ② Potential Applications & Impacts

**Potential applications in BU/LoB offer:**
- 半导体产线设备 — 非计划停机成本极高
- 光伏/锂电制造 — 长周期连续运行
- 大型机床 — 关键传动部件磨损监测
- 包装产线 — 多轴联动设备综合健康管理

**Potential positive impacts on the offer:**
- 从 "被动维修" 升级为 "预测性维护"，提升产品服务化收入
- 降低客户非计划停机损失
- 差异化竞争：多数国产伺服（汇川等）尚未标配预测性维护
- 为 SE 的 EcoStruxure 平台提供边缘侧数据

### ③ Implementation Diagram

```mermaid
graph LR
    subgraph DATA["Data Acquisition"]
        I1["Current/Torque"]
        I2["Vibration/FFT"]
        I3["Temperature"]
        I4["Encoder Signal"]
    end
    
    subgraph AI_ENGINE["AI Inference Engine (ARM II)"]
        DETECT["Anomaly<br/>Detection"]
        PREDICT["Trend<br/>Prediction"]
        HEALTH["Health Index<br/>Estimation"]
    end
    
    subgraph OUTPUT["Output"]
        DASH["Dashboard<br/>Health Status"]
        ALERT["Alert<br/>Warning Level"]
        PLAN["Maintenance<br/>Schedule"]
    end
    
    DATA --> AI_ENGINE
    AI_ENGINE --> OUTPUT
```

### ④ Benefits

**For customer benefits:**
- （待定义 — 需客户调研补充：减少非计划停机 X%，降低维护成本 X%）

**For Schneider Electric benefits:**
- 预测性维护作为高端伺服差异化功能
- 与 AI Tuning 共享 AI 推理框架，边际开发成本低
- 与 EcoStruxure 平台协同，增强 SE 整体解决方案竞争力

---

## Card 5: LV DC Servo Drive with WBG

### ① Technology Description

基于**宽禁带半导体 (WBG: SiC/GaN)** 技术的**低压直流伺服驱动器**，面向 48V (12–100V) 宽电压范围应用，实现驱动+电机一体化设计。

**技术方向**（待细化）:
- 电压范围：48V 标称（12–100V 宽输入）
- 功率器件：SiC MOSFET / GaN HEMT
- 架构：驱动+电机一体化（集成设计）
- 目标：高开关频率（>100kHz）、小体积、高效率

**WBG 技术优势**:
- SiC: 高耐压、低导通电阻、高温稳定
- GaN: 极高开关速度、零反向恢复、适合高频低压
- 相比传统 Si IGBT: 开关损耗降低 50-80%，体积缩小 30-50%

**平台复用**:
- 基于 Card 1 的统一 FPGA 平台，共享 FOC_CORE / ENC_IF 等 IP 核
- 功率级独立设计以适配低压 WBG 器件特性

**参考方向**（来自 v4.1 架构）:
- 宽电压输入：48V (12–100V)
- 驱动+电机一体化
- 可能面向 AGV/AMR、协作机器人、医疗设备等低压应用

### ② Potential Applications & Impacts

**Potential applications in BU/LoB offer:**
- AGV/AMR 移动机器人（轮毂电机驱动）
- 协作机器人关节模组（一体化设计）
- 医疗设备（低压安全要求）
- 物流分拣设备
- 服务机器人

**Potential positive impacts on the offer:**
- 开辟低压直流伺服新市场，与现有交流伺服形成互补
- WBG 技术可复用到主平台功率级，提升整体效率
- 驱动+电机一体化方案降低客户系统集成门槛
- 契合 AGV/协作机器人等快速增长市场需求

### ③ Implementation Diagram

```mermaid
graph TD
    subgraph INPUT["Input"]
        DC48["DC 48V<br/>(12-100V)"]
    end
    
    subgraph DRIVE["LV DC Servo Drive"]
        WBG["WBG Power Stage<br/>SiC/GaN"]
        FPGA2["FPGA<br/>FOC + ENC"]
        ARM2["ARM<br/>Control + Comm"]
    end
    
    subgraph MOTOR["Integrated Motor"]
        PMSM["PMSM / BLDC"]
        ENC2["Encoder<br/>Feedback"]
    end
    
    DC48 --> WBG
    WBG --> PMSM
    ARM2 --> FPGA2
    FPGA2 --> WBG
    ENC2 --> FPGA2
```

### ④ Benefits

**For customer benefits:**
- （待定义 — 需市场调研补充）

**For Schneider Electric benefits:**
- 低压直流伺服 + WBG 技术作为前瞻性技术储备
- 驱动+电机一体化方案降低客户集成门槛
- WBG 功率器件经验可反哺主平台功率级设计
