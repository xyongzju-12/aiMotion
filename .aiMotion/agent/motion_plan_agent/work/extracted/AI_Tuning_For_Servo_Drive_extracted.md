# AI Tuning for Servo Drive — 提取内容

> 源文件: `reference/AI Tuning for Servo Drive.pptx`
> 提取日期: 2026-09-20
> 总页数: 2

> 2026-09-20 视觉复核补充：第2页关键参数位于嵌入图片中，单独提取文本会遗漏。原图已渲染到 `work/card3_ai_tuning/source_rendered/slide-02.png`。板端部署来自用户本轮说明；网络规模、训练位置、损失、运行周期和实测收益均未由这两页给出。

---

## Slide 1: AI Tuning 概述

### 标题
**AI Tuning Technology for Servo Drive — Approach and Milestone**

### 背景
- 2025 年在研项目
- 技术来源: **浙江大学 (ZJU) 技术转移**
- 集成目标: 集成到 SE 配置工具
- 策略: 持续改进与测试

### 传统人工调参与 AI 调参对比

#### 传统人工调参 (Traditional Manual Tuning)
```
parameter adjustment → machine processing → processing results
       ↑                                              ↓
       └── Human Operator (HO) ────────────────────────┘
            HO analyzes results → HO adjusts control parameters
```

#### AI 调参 (AI Tuning)
```
parameter adjustment → machine processing → processing results
       ↑                                              ↓
       └─────────────── AI ───────────────────────────┘
            AI analyzes results → AI adjusts control parameters
```

**核心**: AI 调参将参数优化过程自动化，相比传统人工方法更高效且数据驱动。

---

## Slide 2: 基于 RBFNN 的 AI 调参方案

### 方法
**RBFNN (Radial Basis Function Neural Network) — 径向基函数神经网络**

### 架构

```
Control ←→ Training
   ↑
Position Request 作为神经网络输入
```

- 图示区分训练与控制，并标注训练完成后设置网络参数；未明确说明持续在线训练机制或训练执行位置
- 位置指令作为神经网络输入特征
- 原图可见：位置K_pp、速度控制K_vp/K_vi、速度/加速度前馈K_vf/K_af，以及T_p、T_pvf、T_v、T_vf、T_c等指令/反馈/前馈滤波参数
- d/q电流控制器G_c(s)另外绘出；不能把电流指令低通T_c当作电流PI参数
- 新Card 3增加反馈/工况特征、LLM规则与工具、辨识/约束优化、陷波及摩擦扩展等，属于新的技术规划，不是这两页已实现的能力

---

## 补充说明 (来自参考材料的交叉信息)

### AI Tuning 在统一平台中的位置

在 `NextGen_Servo_Platform_Architecture_v4.1` 中:
- **Standalone Performance**: ARM II 核集成 AI 推理引擎，包含 AI 整定（惯量/共振/刚性寻优）
- **One Touch Tuning**: 一键整定作为 L4 核心控制层的子功能

### 与一键整定的关系

LXM18H 高级一键整定流程:
1. 目标设定 → 2. 惯量学习 → 3. 共振学习 → 4. 摩擦辨识 → 5. 刚性寻优 → 6. 结果验证

上述流程可作为AI Tuning的整定基线。神经网络是否替代或辅助其中某一步、是否比现有方法更有效，需要逐项验证；原两页没有提供该覆盖范围或比较结果。
