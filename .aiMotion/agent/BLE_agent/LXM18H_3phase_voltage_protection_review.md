# LXM18H 三相机型（`uiPhaseLine == 3`）电压保护逻辑系统梳理与阈值审查

> 范围：SMPS 开关电压、Umains（交流进线）电压保护、DC bus 过压/欠压/制动斩波。
> 依据：`src/LXM16D_PLUS/func/MONITORING/` 固件源码 + `Tools/BLE/BLE_LXM18H/*.ble` 电压参数。
> 所有引用均带 **文件 + 行号**，行号以当前工作区源码为准。

---

## 0. 定标常数（所有电压阈值换算的基础）

| 常数 | 值 | 含义 |
|---|---|---|
| `U_USR_SC` | 30000 | 内部标幺满量程对应的用户单位 [0.1V]，即 1.0 标幺 = 3000 V |
| `U_SC` | 300 | 内部标幺满量程 [V]，即 1.0 标幺 = 300 V |
| `U_SI_USR` | 10 | 1 V 对应的用户单位 [0.1V] |
| `FREQ_SC` | — | 频率标幺满量程（见 `glbconst.h`） |

**换算公式**（用于下述所有阈值）：
- `m_fUkz*` 标幺 = `uiUkz*` / `U_USR_SC`，物理值 = 标幺 × 300 V
- `m_fUmainsLim*` 标幺 = `uiUmains*` / `U_USR_SC`，物理值 = 标幺 × 300 V

**关键代码**：
- `drvmonparascal.cpp:1479` `m_fUkzMax = (float)uiVar1 / (float)U_USR_SC;`
- `drvmonparascal.cpp:1367` `m_fUmainsLimL = (float)theParamManu.uiUmainsL / (float)U_USR_SC;`

---

## 1. SMPS 开关电压（24V/5V 逻辑电源）

### 1.1 检测链

| 层 | 文件:行 | 逻辑 |
|---|---|---|
| 硬件检测 | `src/LXM16D_PLUS/core/HWL/ADC/hwladc_C31x.cpp:211-225` | 1ms 任务：`m_uiSupplyP5M >= P5M_TO_ADCRAWDATA(5.05)` 时计数，连续 `ADC_CONTRL_POWER_OKTM(=300)` 次后 `m_bSupplyIsOk=TRUE`；否则立即 `FALSE` |
| 阈值宏 | `LXM18H_IAR960/src/hwl_entry/hwl_ADC.h:23-33` | `ADC_DATA_RANGE=4096`、`ADC_FULLSCALE_ANALOG_P5M=6.03V`、`P5M_TO_ADCRAWDATA(x)=x*4096/6.03`、`ADC_CONTRL_POWER_OKTM=300` |
| 读取接口 | `src/LXM16D_PLUS/core/HWL/ADC/hwladc_C31x.hpp:98-101` | `getSupplyStatus()` 直接返回 `m_bSupplyIsOk` |
| 监控层 | `src/LXM16D_PLUS/func/MONITORING/drvmontasks.cpp:753-766` | 1ms 任务：`getSupplyStatus() || m_bUkzFltFixEnb` → 置 `STATUS2_SMPSOK`；否则清位并发 `ERR_DRV_SMPS` |
| 门控 | `src/LXM16D_PLUS/func/MONITORING/drvmontasks.cpp:82,765` | `STATUS2_SMPSOK` 不置位时，250us/1ms 监控任务直接 `return`（监控停摆） |

### 1.2 阈值与迟滞

- **P5M 5V 轨**：判"有电"阈值 = **5.05 V**，去抖 **300 ms**（`hwladc_C31x.cpp:211`、`hwl_ADC.h:33`）。
- **SMPS_VBUS（母线供电）**：另有两档阈值用于控制/掉电保存（`hwl_ADC.h:35-37`）：
  - `CONTRL_POWER_IS_OK()` = **180 V**
  - `POWER_FAIL_SAVE_QUARD_START()` = **140~170 V** 窗口（掉电保存触发，见 `hwlpowerfail.cpp:143-146,203`）

### 1.3 审查

- 5.05 V 判据高于 5 V 标称 1%，方向正确；300 ms 去抖合理。
- ⚠️ **`m_bUkzFltFixEnb`（"Fix Vdc Voltage Sampling"）可绕过 SMPS 检测强制置 `STATUS2_SMPSOK`**（`drvmontasks.cpp:754`，声明于 `drv.hpp:290`）。若该标志常置 1，真实 SMPS 故障会被掩盖，须确认仅为测试/调试钩子。

---

## 2. Umains 交流进线电压保护（三相机型）

### 2.1 参数定义（`param_manu.h`）

| 参数 | 偏移 | 定义行 | 物理意义 |
|---|---|---|---|
| `uiUmainsH` | 56 | `param_manu.h:117` | Umains 上限 [Vpk] |
| `uiPhaseLine` | 57 | `param_manu.h:118` | 相线数（3 = 三相） |
| `uiUmainsL` | 93 | `param_manu.h:142` | Umains 下限 [0.1Vpeak] |
| `uiUmains_sc` | 94 | `param_manu.h:144` | 测量标定 [0.1V] |

### 2.2 阈值赋值（两处，值相同）

**A. `InitConfigRelData()`（上电初始化）** `drvmonparascal.cpp:1357-1378`：

```cpp
// 三相：直接除 U_USR_SC，不乘 2/π（2/π 因子仅用于单相整流平均）
m_fUmainsLimL = (float)theParamManu.uiUmainsL / (float)U_USR_SC;   // :1367
m_fUmainsLimH = (float)theParamManu.uiUmainsH / (float)U_USR_SC;   // :1368
// 3×230V 降压型：× 0.63 (=1/√3×110%)
if ((uiMainsMon == UMAINS_OFF_DC_REDUCED) || (uiMainsMon == UMAINS_REDUCED)) {
    m_fUmainsLimL *= 0.63f;                                        // :1374
    m_fUmainsLimH *= 0.63f;                                        // :1375
    m_uiDeviceType = DEVICE_3PH_230V;
}
```

**B. `MainsMonScaling()`（主循环，自动检测后重算）** `drvmonparascal.cpp:3460-3488`：

```cpp
// 三相 :3466-3467 同 A；DEVICE_3PH_230V 时 ×0.63 :3486-3487
m_fUmainsLimL = (float)theParamManu.uiUmainsL / (float)U_USR_SC;   // :3466
m_fUmainsLimH = (float)theParamManu.uiUmainsH / (float)U_USR_SC;   // :3467
```

### 2.3 运行时判断（`drvmontasks.cpp`，1ms 任务）

**三相幅值/频率解算（PLL）**：`drvmontasks.cpp:863-922`（`uiPhaseLine==3` 分支）。
- `m_fUmainsMag` = 线电压幅值（未滤波），`m_fUmainsMagFlt` = 一阶滤波值（0.75/0.25，:909）。
- `m_fUmainsFqFol` = PLL 频率 PT1 滤波值（:921）。

**频率限值**：`drvmontasks.cpp:995-996`
```cpp
UMAINS_FREQLIML_F = 50.0f * 0.85f / FREQ_SC;   // 42.5 Hz 下限
UMAINS_FREQLIMH_F = 60.0f * 1.15f / FREQ_SC;   // 69.0 Hz 上限
```

**三相"电压 OK"总条件**：`drvmontasks.cpp:998-1006`
```cpp
(theParamManu.uiPhaseLine == 3) &&
 (fabsf(m_fUmainsFqFol) > UMAINS_FREQLIML_F) &&   // :1001 频率 > 42.5 Hz
 (fabsf(m_fUmainsFqFol) < UMAINS_FREQLIMH_F) &&   // :1002 频率 < 69 Hz
 (m_fUmainsMag > m_fUmainsLimL) &&                // :1003 幅值 > 下限（刻意用未滤波值）
 ((m_fUmainsMagFlt < m_fUmainsLimH) ||            // :1005 上限仅在满足条件时检查
   (!(uiPowerFeatures & POWER_FEATURE_BIT_MMAINS)) ||
   (m_uiDeviceType == DEVICE_3PH_480V))           // ← 3×480V 机型完全旁路上限检查
```

> 说明：单相机的滞回比较 `m_fUmainsUx vs ±m_fUmainsLimL`（`drvmontasks.cpp:947,953`）和
> 整流平均比较（`:999`）**仅用于 `uiPhaseLine==1`**，三相机型不经过这两处。

**计数与报错**：`drvmontasks.cpp:1009-1104`
- OK：`m_iUmainsOkCnt--`（:1011）；连续 OK 使 `m_iUmainsCnt` 降至 0（:1046-1049），并置 `m_bUmainsSettled=TRUE`（:1049）。
- 不 OK：仅在 `m_bUmainsSettled` 后累计错误（:1056-1062）。
- 广播：`m_iUmainsCnt<=0` → 清 `STATUS_UMAINS`（:1083）；`>=i_UmainsWait && settled` → 置 `STATUS_UMAINS`（:1098）并在状态 5/6/7/8 发 `ERR_DRV_UMAINS`。

### 2.4 ⚠️ 关键：Umains 监控被强制关闭

```cpp
// drvmontasks.cpp:859-861
//  mains monitoring is forced to switche off temperarily by XY,  wait for power cpu logic ready
//  to new cpu
theParamUser.uiMainsMon = UMAINS_OFF_DC_STANDARD;
```

- 1ms 任务每次执行都**强制**把 `uiMainsMon` 写成 `UMAINS_OFF_DC_STANDARD`（"监控关/直流母线耦合"）。
- 后果：错误管理段（`drvmontasks.cpp:1071-1084`）第一条 `(uiMainsMon == UMAINS_OFF_DC_STANDARD)` 恒真 → **`STATUS_UMAINS` 永远被清、`ERR_DRV_UMAINS` 永不触发**。
- 即：**当前固件里交流侧 Umains 保护（欠压/过压/频率）整体失效**，仅剩 DC bus 保护在工作。须在"power CPU 逻辑就绪"后移除此行。

---

## 3. DC bus 过压 / 欠压 / 制动斩波

### 3.1 参数定义（`param_manu.h`）

| 参数 | 偏移 | 定义行 | 物理意义 |
|---|---|---|---|
| `uiUkzmax` | 28 | `param_manu.h:97` | 过压关断限值 [0.1V] |
| `uiUkzbal_l` | 35 | `param_manu.h:104` | 制动斩波关断电平 [0.1V] |
| `uiUkzbal_h` | 36 | `param_manu.h:105` | 制动斩波开通电平 [0.1V] |
| `uiUkzmin` | 37 | `param_manu.h:106` | 欠压关断限值 [0.1V] |
| `uiUkzmin_stop` | 38 | `param_manu.h:107` | 欠压急停限值 [0.1V] |
| `uiUkzminReduced` | 124 | （struct 尾部） | 降压（3×230V）欠压关断 |
| `uiUkzmin_stopReduced` | 125 | （struct 尾部） | 降压（3×230V）欠压急停 |

### 3.2 阈值赋值

**过压** `drvmonparascal.cpp:1459-1481`：
```cpp
// 三相恒定走 else 分支（:1470-1480）
m_fUkzMax    = (float)uiUkzmax / (float)U_USR_SC;              // :1479
m_fUkzMaxDly = m_fUkzMax - (float)(10 * U_SI_USR) / U_USR_SC;  // :1481 = 上限 -10V
```

**欠压** `drvmonparascal.cpp:1487-1503`（`MainsMonScaling()` 内 `:3464-3495` 为同逻辑副本）：
```cpp
if (UMAINS_OFF_DC_REDUCED / UMAINS_REDUCED) {              // 3×230V 降压
    m_fUkzMin   = uiUkzminReduced     / U_USR_SC;          // :1493
    m_fUkzQstop = uiUkzmin_stopReduced/ U_USR_SC;          // :1494
} else {                                                   // 3×380/480V
    m_fUkzMin   = uiUkzmin     / U_USR_SC;                 // :1501
    m_fUkzQstop = uiUkzmin_stop/ U_USR_SC;                 // :1503
}
```

**制动斩波电平** `drvmonparascal.cpp:220-231`：
```cpp
if ((uiUkzbal_h - uiUkzbal_l) == 1) {                    // "旧 BLE"：差值恒 0.1V
    m_uiUkzbalL = uiUkzbal_l;
    m_uiUkzbalH = m_uiUkzbalL + (10 * U_SI_USR);          // :224 = L + 10V
} else {
    m_uiUkzbalH = uiUkzbal_h;                             // 新 BLE：差值 > 0.1V，原样取用
    m_uiUkzbalL = uiUkzbal_l;
}
// 浮点换算 :1602-1603
m_fUkzBalH = m_uiUkzbalH / U_USR_SC;
m_fUkzBalL = m_uiUkzbalL / U_USR_SC;
```

### 3.3 运行时判断（`drvmontasks.cpp`，1ms 任务）

**欠压 + 急停**：`drvmontasks.cpp:1197-1244`
```cpp
constexpr float VOLTDROPPHYLIMIT_F = 60.0f / (float)U_SC;  // :1197 = 60 V/ms
if (fUkzFlt_smp < m_fUkzMin) {                            // :1199 欠压关断
    STATUS_DCLOWVOLT 置位;
    if (使能且 |dV/dt| < 60V/ms)  ERR_DRV_DCLOWVOLT;        // :1212
    else                          ERR_SYSTEM_STACK;        // :1216 电压骤降 → 系统故障
}
else if (fUkzFlt_smp < m_fUkzQstop && !suppressed) {       // :1226 欠压急停
    if (|dV/dt| < 60V/ms)  ERR_DRV_DCLOWQUICKS;            // :1236
    else                   ERR_SYSTEM_STACK;
}
```

**过压 + 延迟过压**：`drvmontasks.cpp:1486-1500`
```cpp
if ((fUkzFlt_smp > m_fUkzMax) || m_bUkzOvrVoltage) {       // :1486
    ERR_DRV_DCOVERVOLT; STATUS_DCOVERVOLT 置位;            // :1490-1491
} else if (fUkzFlt_smp > m_fUkzMaxDly) {                   // :1494 介于 Dly 与 Max 之间
    m_uiUkzMaxDlyCnt++;
    if (m_uiUkzMaxDlyCnt >= 10000)  m_bUkzOvrVoltage=true; // :1497-1498 连续 10s → 升级报错
}
```

**制动斩波开通/关断**（250us 任务）：`drvmontasks.cpp:615-650`
```cpp
f_UkzSwitchThreshold = m_fUkzBalL;                          // :618 基值 = 关断电平
if (m_fLoadFactRes > 0) f_UkzSwitchThreshold += (m_fUkzBalH - m_fUkzBalL)*loadFact; // :621 自适应
if (UkzFlt < threshold || I2t超限) → 斩波关断 (BALLAST_OFF)  // :623-630
else → 斩波开通 (BALLAST_ON)                                 // :646
```

**DC bus 稳定判定**：`drvmontasks.cpp:1441-1478`（|ΔUkz| < 7V 时置 `STATUS_UKZSTABLE`）。

**继电器联动**：`drvmontasks.cpp:1516-1578`
- 断开：`STATUS_DCLOWVOLT`（使能已关）或 `状态4/5 且 STATUS_UMAINS`（:1521）→ `DCBUS_RELAY_OPEN`（:1536）。
- 闭合：`!(DCLOWVOLT|UMAINS) && STATUS_UKZSTABLE` 持续 50ms（:1578-1608）。

---

## 4. BLE 电压参数对照（OD 映射 = 7000 + 偏移）

| 参数 | 偏移 | BLE 索引 | 220V 官方值 | 380V（LXM18H）值 | 物理值(380V) |
|---|---|---|---|---|---|
| `uiUkzmax` | 28 | 7028 | 4200 | **8000** | 800 V |
| `uiUkzbal_l` | 35 | 7035 | 3900 | **7600** | 760 V |
| `uiUkzbal_h` | 36 | 7036 | 3901 | **7601** | 760.1 V → 见 §5.4 |
| `uiUkzmin` | 37 | 7037 | 1300 | **3500** | 350 V |
| `uiUkzmin_stop` | 38 | 7038 | 1400 | **3600** | 360 V |
| `uiUmainsH` | 56 | 7056 | 5000 | **5000** | 500 Vpk |
| `uiPhaseLine` | 57 | 7057 | 3 | **3** | 三相 |
| `uiUmainsL` | 93 | 7093 | 1880 | **1880** | 188 Vpk |
| `uiUmains_sc` | 94 | 7094 | 4590 | **4590** | 标定 |
| `uiUkzminReduced` | 124 | 7124 | 550 | **1500** | 150 V（3×230V 用） |
| `uiUkzmin_stopReduced` | 125 | 7125 | 600 | **1600** | 160 V（3×230V 用） |

**引用文件**：
- 380V：`Tools/BLE/BLE_LXM18H/03_LXM18_380V_26A_RS01.ble:80-91,104-107`
- 220V：`Tools/BLE/BLE_Offical/03_LXM18_220V_20A_RS01.ble:80-91,104-107`
- 默认值表：`src/LXM16D_PLUS/prog/_Prd015/BLE_C/BLE_03_Struct_DConfig.c:134-142`

---

## 5. 阈值设计合理性审查

### 5.1 🔴 F1 — Umains 监控被硬编码关闭（当前固件）

`drvmontasks.cpp:861` 每 1ms 强制 `uiMainsMon = UMAINS_OFF_DC_STANDARD`，导致交流侧全部电压/频率保护失效（见 §2.4）。
**结论**：三相机的欠压/过压/缺相检测目前**只有 DC bus 一条防线**。发布前必须移除该行或按"power CPU 就绪"条件恢复。

### 5.2 🔴 F2 — `uiUmainsL = 1880`（188 Vpk）远低于设计意图

- 代码注释自述的意图（`drvmonparascal.cpp:1358-1361`）：`230V 相电压 → 线电压峰值 230×√6 ≈ 563V × 45% ≈ 253.5V`，即 `uiUmainsL` 应 ≈ **2535**。
- 实际 BLE 写入 **1880 = 188 Vpk**，对应：
  - 380V 线电压峰值 537V → **35%**；
  - 480V 线电压峰值 679V → **28%**。
- 且 220V 与 380V 两个系列都写 1880，未按电网等级区分。
**结论**：三相欠压检测阈值约为标称峰值的 28%~35%，远松于注释声明的 45%；直流侧欠压（350V ≈ 65%）会先于交流侧动作，Umains 欠压实际形同虚设。建议按电网等级重新核定（380V 建议 ≈ 45%×537 ≈ 242 Vpk）。

### 5.3 🟡 F3 — `uiUmainsH = 5000`（500 Vpk）对 3×480V 机型被完全旁路

`drvmontasks.cpp:1005` 中 `(m_uiDeviceType == DEVICE_3PH_480V)` 使上限检查恒真（旁路）。
- 注释理由：480V 设备实际峰值 750Vpk，500Vpk 限值太低（`drvmontasks.cpp:981-987` 注释）。
- 叠加 380V 线电压峰值 537V > 500V，即便不旁路也会误报。
**结论**：该参数对 3×380/480V 机型是"死参数"，交流过压完全无保护（仅靠 DC bus 过压 800V 兜底）。可接受，但应在文档明示"3×480V 无交流过压保护"。

### 5.4 🟡 F4 — 制动斩波 BLE 值 7600/7601 触发 "+10V" 历史兼容逻辑

`drvmonparascal.cpp:220-225`：当 `uiUkzbal_h - uiUkzbal_l == 1`（即 0.1V 差），固件判定为"旧 BLE 数据"，强制 `m_uiUkzbalH = m_uiUkzbalL + 10V`。
- BLE 写 7600/7601 → 实际斩波开通电平 = **770 V**、关断 = **760 V**（10V 迟滞）。
- 若设计意图就是 10V 迟滞，BLE 值 7601 具有误导性；若意图是 0.1V 迟滞，则固件已改写之。
**结论**：需确认斩波迟滞的工程意图并在 DES04/BLE 备注中写明"7600/7601 经固件 → 760/770V"。

### 5.5 🟢 F5 — DC bus 欠压阈值方向正确，但耐受窗较大

- 排序正确：急停 360V > 关断 350V，电压下跌时先急停后关断（`drvmontasks.cpp:1199 vs 1226`）。
- 350V / 537V ≈ **65%** 标称母线；等效进线 ≈ 247Vrms（380V 的 65%）。
**结论**：在 Umains 保护失效（F1）的情况下，DC bus 欠压是唯一有效欠压防线，350V 门槛偏松，建议结合进线电压允许范围（如 380V ±10%）重新评估是否收紧。

### 5.6 🟢 F6 — 文档/文件间阈值不一致

| 项目 | 来源 A | 来源 B | 不一致点 |
|---|---|---|---|
| 220V 制动斩波 | DES04 硬件输入 `DES04_hardware_inputs.md:87`（4300/4301） | 官方 220V BLE `Tools/BLE/BLE_Offical/...:90-91`（**3900/3901**） | 相差 400V |
| 220V 过压 | 早期记录（4500） | 官方 220V BLE `:84`（**4200**） | 相差 300V |
| 380V 欠压 | Schneider 原始 `Tools/BLE/Schneider/...:81`（**3300**） | LXM18H 更新（**3500**，DES04） | 相差 200V |

**结论**：`uiUkzmax`、`uiUkzbal`、`uiUkzmin` 在不同来源间存在分歧，需以 DES04 §6.1 设计输入为准统一，并同步更新 BLE 与文档。

### 5.7 🟡 F7 — `m_bUkzFltFixEnb` 旁路 SMPS 检测

`drvmontasks.cpp:754` 允许 `m_bUkzFltFixEnb` 强制 `STATUS2_SMPSOK`，可掩盖真实 SMPS 故障（§1.3）。须确认其为调试/工厂测试专用，量产禁用。

---

## 6. 结论与建议清单

1. 🔴 发布前移除/条件化 `drvmontasks.cpp:861` 的强制关闭，恢复 Umains 监控。
2. 🔴 重新核定 `uiUmainsL`（当前 1880 过松，建议 380V 用 ≈ 2420 [0.1V]）。
3. 🟡 明确 3×480V 无交流过压保护（`uiUmainsH` 旁路）的设计决策并落档。
4. 🟡 澄清制动斩波 7600/7601 → 760/770V 的意图，避免 BLE 值误导。
5. 🟢 统一 220V/380V 的 `uiUkzmax/uiUkzbal/uiUkzmin` 三处阈值来源（以 DES04 为准）。
6. 🟡 确认 `m_bUkzFltFixEnb` 为测试专用、量产禁用。

---

### 附：主要引用代码位置速查

| 主题 | 文件 | 行号 |
|---|---|---|
| SMPS P5M 5.05V/300ms 检测 | `hwladc_C31x.cpp` | 211-225 |
| SMPS 阈值宏 | `hwl_ADC.h` | 23-37 |
| SMPSOK 置位/清位 | `drvmontasks.cpp` | 753-766 |
| Umains 强制关闭（🔴） | `drvmontasks.cpp` | 859-861 |
| 三相 PLL 幅值/频率 | `drvmontasks.cpp` | 863-922 |
| 频率限值 42.5/69Hz | `drvmontasks.cpp` | 995-996 |
| 三相 OK 总条件 | `drvmontasks.cpp` | 998-1006 |
| Umains 计数/广播 | `drvmontasks.cpp` | 1009-1104 |
| Umains 阈值赋值（初始化） | `drvmonparascal.cpp` | 1357-1378 |
| Umains 阈值赋值（主循环） | `drvmonparascal.cpp` | 3460-3488 |
| DC 过压阈值 | `drvmonparascal.cpp` | 1459-1481 |
| DC 欠压阈值 | `drvmonparascal.cpp` | 1487-1503 |
| 制动斩波电平（+10V 逻辑） | `drvmonparascal.cpp` | 220-231, 1602-1603 |
| DC 欠压/急停判断 | `drvmontasks.cpp` | 1197-1244 |
| DC 过压/延迟过压判断 | `drvmontasks.cpp` | 1486-1500 |
| 制动斩波开关 | `drvmontasks.cpp` | 615-650 |
| 继电器开/合联动 | `drvmontasks.cpp` | 1516-1608 |