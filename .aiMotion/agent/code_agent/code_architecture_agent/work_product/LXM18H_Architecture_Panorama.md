# LXM18H 伺服驱动 —— 模块级架构全景

> 产出：Code Architecture Agent（只读结构分析，证据锚定 `src/`）
> 抽象层级：仅到「模块 / 模块间逻辑关系」，刻意忽略浮点·定点、A/B 锁存、命名/MISRA 等实现细节。
> 配套文件：`LXM18H_Architecture_Panorama.mmd`（图源） · `LXM18H_Architecture_Panorama.html`（可渲染）

---

## 1. 分层概览

控制主链路：**现场总线 → AXF（模式/整形/标度）→ DRV（位置→速度→电流级联）→ SVPWM/HWL → 电机**；反馈经编码器/传感器与观测器闭合各环。

| 层 | 职责 | 主要模块（实例 / 类） |
|---|---|---|
| ① Fieldbus | CiA402 报文与对象字典 | fbus / PROF402 |
| ② AXF | 运行模式、轨迹整形、单位标度、位置上报 | `theAxf` (CAxf)、`theAxfScaling` (CAxfScaling)；接口 `ToDrvCtrl`/`FromDrvCtrl` |
| ③ DRV | 三环级联、观测、抑振、整定、状态机 | `theDrive` (CDrive) 及 `PosCtrl`/`SpdCtrl`/`CurrCtrl`/`Statem`/`Rtu`/`WakeShake`；全局 `theObserver` |
| ④ HWL | 电压矢量→PWM→功率级 | `CurrCtrl.PWM` (CPWM)、ePWM 寄存器 |
| ⑤ 反馈 | 电流/电压/位置/速度采集 | `theSensors` (CSensors)、`theEncMgr` (CEncMgr)、`theMonitoring` (CMonitoring) |

---

## 2. AXF 层内部模块细分

`CAxf` = 多态运行模式（`CAxfUmode` 基类）+ 共享轨迹整形/标度处理器。活动模式由 `m_opmActInt` 指向，其 `Task250us()` 被周期驱动。

| 子模块（成员） | 类名 | 职责 | 证据 |
|---|---|---|---|
| 运行模式表 `m_theDS402OpModes[]` / `m_opmActInt` | `CAxfUmode`（多态） | 按 CiA402 模式生成设定值 | `axf.hpp:1121-1140` |
| CSP/CSV/CST · IP · PosPrf · Gear · Home · ManPos/ManTune · Profile* | `CAxfUmodeCsp/Csv/Cst/IP/...` | 各运行模式 | `axfumode*.hpp` |
| 标度换算 `theAxfScaling` | `CAxfScaling` | 用户↔内部单位 | `axfcycfast.cpp:680-704` |
| Jerk 滤波 `m_theJerkFilter` | `CAxfFIR` | 加加速度限制 | `axf.hpp:1129` |
| S 曲线 / 插补 | `CSCurve` / `CAxfInterpolation` | 速度曲线整形 / DSS 插补 | `axfscurvefilter.hpp` / `axfinterpolationdss.hpp` |
| 齿隙补偿 `m_pcAxfBackLashComp` | `CAxfBackLashComp` | 反向间隙补偿 | `axf.hpp:1147` |
| 偏置 `m_theOffsPos` / 距离停止 `m_pcAxfDistStop` | `CAxfOffsPos` / `CAxfDistStop` | 位置偏移 / 限距停止 | `axf.hpp:1132,1143` |
| 模拟量 / 数据集 | `CAxfAnalog` / `CDataSetTable` | 模拟输入 / 数据集表 | `axfanalog` / `axfdatasettable` |

AXF 编排：`axfcycfast.cpp` → `axfcycslow.cpp` → `axfcycmainloop.cpp`（`CAxf::TaskMainLoop`）。

---

## 3. DRV 模块职责清单

| 实例 | 类名 | 控制域 | 一句话职责 | 主要文件 |
|---|---|---|---|---|
| `theDrive`/`theDrvi` | `CDrive : CBasDrive` | 编排 | 按周期驱动全部控制模块 | `drv.hpp` + `drv.cpp` + `drvtaskcycle.cpp` |
| `PosCtrl` | `CPositionCtrl` | 位置环 | 位置误差→速度设定，含 ATG 前馈 | `drvposctrltasks.cpp` |
| `SpdCtrl` | `CSpeedCtrl` | 速度环 | 速度误差→q 电流设定，含抑振 | `drvspdctrltasks.cpp` |
| `CurrCtrl` | `CCurrentCtrl` | 电流环 | dq 电流 PI→电压矢量→PWM | `drvcurrctrltasks.cpp` + `drvcurrentctrl.hpp` |
| `theObserver` | `CObserver` | 观测器 | 估计位置/速度/摩擦/扰动；含弱磁 `Observer_FW` | `drvobserver.cpp` |
| `Rtu` | `CRtu` | 实时整定 | FFT 采样与在线辨识/整定 | `drvRtu.cpp` |
| `Statem` | `CStatem` | 状态机 | 使能/模式与参数切换门控 | `drvstatem.cpp` |
| `WakeShake` | `CDrvWakeShake` | 系统辨识 | 抖动激励初始换向 | `drvWakeAndShake.cpp` |
| `theSensors`/`theEncMgr` | `CSensors`/`CEncMgr` | 传感/编码器 | 反馈采集与变换 | SENSORS / ENC |
| `theMonitoring` | `CMonitoring` | 诊断 | 只读实际值做保护 | MONITORING |

子模块归属：`CurrCtrl` 内含 `Notch1/2`、`ANotch1/2`、`CurrPT1`、`PWM`；`SpdCtrl` 内含 `AntiResSup1/2/3`；`theObserver` 内含 `Observer_FW`。

---

## 4. 贯穿五层的架构全景图

图例：`==>` 主链路（下行） · `-->` 层内次序 · `-.->` 反馈/辅助注入。节点括号内为驱动周期。

```mermaid
flowchart TD
    subgraph L1["① Fieldbus 现场总线"]
      FB["CiA402 对象字典 / 报文<br/>(EtherCAT · CANopen · Profinet)"]
    end
    subgraph L2["② AXF 轴功能层  theAxf (CAxf)"]
      direction TB
      OPM["活动运行模式 m_opmActInt (CAxfUmode 多态)<br/>CSP/CSV/CST · IP · PosPrf · Gear · Home · ManPos · Profile* (250µs/MainLoop)"]
      SHP["轨迹整形: Jerk滤波 CAxfFIR · S曲线 CSCurve · 插补 CAxfInterpolation"]
      GEO["几何修正: 齿隙 CAxfBackLashComp · 偏置 CAxfOffsPos · 距离停止 CAxfDistStop"]
      SCAL["标度换算 theAxfScaling (用户↔内部单位)"]
      OPM --> SHP --> GEO --> SCAL
    end
    IF_DN(["ToDrvCtrl 设定值/模式请求 (下行)"])
    IF_UP(["FromDrvCtrl.lPosAct 实际位置 (上行)"])
    subgraph L3["③ DRV 驱动控制核心  theDrive (CDrive)"]
      direction TB
      POS["位置环 PosCtrl (CPositionCtrl) +ATG前馈  (250µs)"]
      SPD["速度环 SpdCtrl (CSpeedCtrl) +抑振 AntiResSup1/2/3  (62.5µs / 250µs)"]
      CUR["电流环 CurrCtrl (CCurrentCtrl) +Notch/ANotch/CurrPT1  (62.5µs / 250µs / 1ms)"]
      POS -->|速度设定| SPD -->|q电流设定 m_fIqRefCtrl| CUR
      subgraph AUX["旁路模块"]
        direction LR
        OBS["观测器 theObserver (CObserver)<br/>+弱磁 Observer_FW  (62.5µs/250µs)"]
        RTU["实时整定 Rtu (CRtu)  (62.5/125/250µs/1ms/Main)"]
        STM["状态机 Statem (CStatem)  (1ms/Main)"]
        WK["换向辨识 WakeShake (CDrvWakeShake)"]
      end
    end
    subgraph L4["④ 执行 / HWL"]
      PWM["SVPWM  CurrCtrl.PWM (CPWM)"]
      HW["ePWM 寄存器 / 功率级 / 死区"]
      PWM --> HW
    end
    subgraph L5["⑤ Motor 电机"]
      MOT["PMSM 电机"]
    end
    subgraph FBK["反馈 / 传感 (跨环闭合)"]
      direction LR
      ENC["编码器 theEncMgr (CEncMgr)"]
      SEN["传感 theSensors (CSensors)<br/>电流/电压/位置/速度采集+dq变换  (62.5µs/250µs)"]
      MON["监控 theMonitoring (CMonitoring)  (只读诊断)"]
    end
    FB ==> OPM
    SCAL ==> IF_DN ==> POS
    CUR ==>|电压矢量 Ud/Uq| PWM
    HW ==>|三相电压| MOT
    MOT -.电流/位置.-> ENC
    ENC -.位置/速度.-> SEN
    MOT -.相电流采样.-> SEN
    SEN -.dq电流.-> CUR
    SEN -.速度反馈.-> SPD
    ENC -.位置反馈.-> POS
    POS ==> IF_UP ==> OPM
    OBS -.位置/速度/摩擦/DOB.-> SPD
    OBS -.弱磁 Id 调节.-> CUR
    CUR -.IqLim 饱和限幅.-> SPD
    RTU -.在线调参.-> SPD
    RTU -.在线调参.-> CUR
    STM -.使能/模式门控.-> POS
    STM -.模式仲裁 uiOpmRequest.-> OPM
    WK -.初始换向角.-> CUR
    SEN -.实际值.-> MON
    MON -.保护/限幅.-> STM
```

---

## 5. 读图要点

- **五层纵向主链路（粗实线）**：`CiA402 → AXF运行模式 → 整形/标度 → [ToDrvCtrl] → 位置环 → 速度环 → 电流环 → SVPWM → HWL → 电机`。
- **AXF 内部四级流水线**：运行模式 → Jerk/S曲线整形 → 齿隙/偏置几何修正 → 标度换算 → `ToDrvCtrl` 下发。
- **DRV 三环频率嵌套**：位置环(250µs) ⊃ 速度环(62.5µs) ⊃ 电流环(62.5µs)，内环最快。
- **两条闭环**：① 编码器/传感 → 三环（控制闭环）；② `FromDrvCtrl.lPosAct` → AXF 运行模式（层间位置闭环）。
- **门控与保护**：`Statem` 统管使能与模式仲裁（同时作用于 AXF 与 DRV）；`theMonitoring` 只读实际值回馈状态机。

---

## 6. 证据缺口

- `theAxf` 各 CiA402 模式内部设定值生成逻辑未逐一展开（保持模块粒度）。
- 速度环 `m_fIqRefCtrl` → `CurrCtrl` 最终交付点（setter vs 主动读取）未逐行确认；模块级级联方向已确认。
- `WakeShake` 触发时机由状态机管理，未在图中展开时序。

---
*本产物由只读结构分析生成；文件路径/类名可能随迭代漂移，引用前请核对源码。*