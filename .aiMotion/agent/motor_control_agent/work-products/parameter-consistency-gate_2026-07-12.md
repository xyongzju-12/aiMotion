# 参数一致性统一闸门（Parameter Consistency Gate）

> 产出：Motor Control Agent（`motor-control-parameter` skill 的可执行核对规则）
> 结构真值依据：`code_architecture_agent/work_product/LXM18H_Structural_GroundTruth_Baseline.md`（补正 D3：参数三元组 + gen）
> 适用：前述所有基线中标注"参数写回 5 文件一致性"的改动（刚性/惯量比/陷波中心/环增益/前馈/观测器带宽…）
> 核对日期：2026-07-12 · 全部声明附 `file:line`。**只读分析 + 核对清单**，不改源。

---

## 0. 为什么需要闸门

任一可调参数在代码里以**并行数组初始化**分散在多文件，靠**位置对齐（positional）**维系一致。改一处漏四处 → OD 地址错位、默认值失配、读写访问错参 → 静默故障。本闸门把"改一个参数须同步的全部落点"固化为可核对清单。

---

## 1. 单参数的全链路（样本：`uiStiffnessIndex`）

| # | 角色 | 文件:行 | 内容 | 对齐方式 |
|---|---|---|---|---|
| S | **结构声明** | `p_RTAtu_struct_C317.h:8` | `UINT16 uiStiffnessIndex;` | 字段顺序 = 主序 |
| D | **默认初值** | `p_RTAtu_defaults_C317.h:8` | `RTATU_STIFFINX_DEFAULT,` | **positional** 同序 |
| O | **对象映射** | `p_RTAtu_objects_C317.h:12` | `MAKE_MB_ADR(O_RTATU_STIFFINX)+0,` | **positional** 同序 |
| G1 | **OD 索引定义** | `objdefs_C317.h:704` | `#define O_RTATU_STIFFINX 0x00010015L` | 符号唯一 |
| G2 | **默认值/限值（gen）** | `gen/objLimit_C317.h:4109` + `objLimit_C317E.h:4139` | `#define RTATU_STIFFINX_DEFAULT ((UINT16)14)` | **双变体** |
| A | **访问器/读写** | `drvparam.cpp:336` `case SIX(O_RTATU_STIFFINX)` + `paramaccess_drive.h`/`Objlistaccess_C317.h` | 运行时读写句柄 | switch 分支 |
| DB | **真值源（上游）** | `LXM18E_All_Parameters.xlsm` → `Tools/ParameterManager/input/db_data/{params.csv, param_structs.json, objdefs_sheet.json}` | 生成 S/D/O/G | 手改 gen 会被覆盖 |

> 三元组文件头均标 **"DO NOT EDIT - FILE IS GENERATED FROM LXM18E_All_Parameters.xlsm"** —— S/D/O/G 全部由 DB 生成。

---

## 2. 一致性不变量（Gate 规则）

```mermaid
flowchart TB
    DB["真值源 xlsm / ParameterManager DB"] -->|生成| S["struct"]
    DB -->|生成| D["defaults"]
    DB -->|生成| O["objects"]
    DB -->|生成| G["objdefs + objLimit C317/C317E"]
    S -. positional 同序 .- D
    D -. positional 同序 .- O
    O -->|OD 符号| G
    A["drvparam 访问器"] -->|按 OD 符号| G
```

- **I1 位置对齐**：`struct / defaults / objects` 三文件条目数相同、顺序逐行一致。新增/删除字段必须在**三处同一位置**同步增删（否则默认值/OD 地址整体错位）。
- **I2 符号闭包**：每字段的 `O_XXX` 必须在 `objdefs_C317.h` 有定义、`XXX_DEFAULT`/限值在 `objLimit_C317.h` 有定义、访问器在 `drvparam.cpp` switch 有分支。四者缺一即断链。
- **I3 宽度-偏移**：`UINT32` 字段在 objects 用 `+1` 子偏移（如 `ulATTTunningPosRange…+1`、`OSTCmdValue…+1`），`UINT16` 用 `+0`。struct 类型宽度必须与 objects 偏移匹配。
- **I4 双变体**：`C317` 与 `C317E` 两板型的 gen 文件（`objLimit_C317.h` / `objLimit_C317E.h`）须同步。
- **I5 DB 优先**：一切改动走 **DB（xlsm/ParameterManager）→ 重新生成**；直接手改 gen/三元组文件会在下次生成被覆盖。
- **I6 值合法性**：默认值须落在 objLimit 的 min/max 内；越界报运行时错误（如惯量 `ERR_ATU_INE_OUT_OF_RANGE`）。

---

## 3. 各基线参数 → 落点映射（改动预检表）

改下列参数时，按同一链路核对 S/D/O/G/A + DB：

| 基线域 | 典型参数 | 结构族 | 备注 |
|---|---|---|---|
| 刚性/抑振 | `uiStiffnessIndex`, `uiANotchMode`, `uiVibDetLevel` | `param_RTAtu` | 刚性表 `m_uiStiffTable` 是**代码常量非参数**，改表另走 §4 |
| 整定 | `uiTuningMode`, `uiInertiaRatio`, `uiATGen/uiATGmode`, `uiVibDetCylicNum` | `param_RTAtu` | ATG/整定时序 |
| 惯量 | `ulInertiaSystem`(`p_user`), `uiInertiaRatioDefault` | `param_user`/`param_RTAtu` | 辨识输出写回 |
| 观测器 | `ulSpdObsInertia`, `uiSpdObsActive`, `uiIFWEnableFlg` | `param_ctrlglob` | `p_ctrlglob_*_C317.h` 三元组 |
| 速度/位置/电流环增益 | 环 Kp/Ki/Kpp 等 | `param_ctrlset`(A/B) | `p_ctrlset_*_C317.h`；注意 A/B 双组闩锁 |

> `param_ctrlset` 为 A/B 双参组（运行中闩锁切换，见速度/位置环基线），改动须两组一致 + 闩锁语义正确。

---

## 4. 代码常量表（非 DB 参数）的一致性

刚性表 `m_uiStiffTable[32][6]` / `m_uiStiffTable2/3/_1X`（`drv.hpp:45+`）、`StiffTable_To_FRTable[33]`（`App_AttAtu.cpp:43`）是**源码常量**，不经 DB。改动须：
- 各表**行数一致**（32 级）且 `StiffTable_To_FRTable` 索引域 = 33（0..32）匹配。
- 与消费点（`drv.cpp:1351` 查表、`drvRtu.cpp` 刚性上限）的索引边界一致。
- 单调性/带宽比不变量（见刚性基线 §3）。

---

## 5. Verification / 核对流程

改任一参数时执行：
1. **定位结构族**（param_RTAtu / param_user / param_ctrlglob / param_ctrlset）。
2. **DB 优先**：确认改动已进 ParameterManager DB（若走生成链）；否则手改会被覆盖。
3. **五点核对**：S 有字段 → D 同位有默认 → O 同位有 OD 映射（宽度偏移正确）→ G 有 `O_XXX`+`XXX_DEFAULT`（C317 **和** C317E）→ A 有访问器分支。
4. **值域**：默认值 ∈ objLimit[min,max]。
5. **双变体差异**：确认 C317 与 C317E 该参一致（或有意差异且两处都改）。
6. **消费点**：grep 该参在控制律的读取点，确认量纲/缩放解释一致（见各基线 TBC 项）。
7. **A/B 组**（仅 ctrlset）：两组同步 + 闩锁切换语义。

---

## 6. Evidence Gaps & Handoffs

- **TBC**：`paramaccess_drive.h` 生成机制与 `Objlistaccess_C317.h` 访问宏的确切展开、`MAKE_MB_ADR`/`SIX` 宏定义 —— 需读 gen 头确认。
- **生成工具链**：`Tools/ParameterManager` 从 xlsm 到 gen 的确切生成脚本/命令未核 —— 交 Code Architecture Agent 或工具链负责人确认"改 DB 后如何重新生成"。
- **数值/量纲**：本闸门只保证**结构一致**，不判定参数**物理值正确**（后者需电机数据 + 控制理论，见各基线 TBC）。物理值改动仍须 motor_control 理论校验。
- **安全参数**：STO/Safe State/看门狗相关参数的改动 → **交 Function Safety Agent**，不得仅凭本闸门放行。
- **本闸门定位**：结构一致性守门，是参数改动的**必要非充分**条件；通过后仍需对应基线的验证计划（§5）。