# LXM18HE BLE 生成准备包

> 新项目 **LXM18HE**（Lexium 18 High-performance + EtherCAT + STO）的 BLE 生产文件生成准备。
> 本文件基于 `input/LXM18H_DES04.html`（MKT05 审阅版）与 LXM18E 参考实现，
> 列出：机型清单、功率级映射、可从规格书推导的参数值、以及尚缺的硬件输入。
> 生成机制与校验工具见上级目录 `../README.md` 与 `../verify_ble.py`。

## 1. 产品命名规则（DES04 §3.1）

`LXM18` + `H`(High Performance) + `E`(EtherCAT) + `S`(Integrated STO) + `Uxx`(功率) + `M3/N4`(电网) + `X`(无内置 EMC 滤波器)

| 段 | 含义 |
|---|---|
| U02/U04/U07 | 200W / 400W / 750W，**1/3~220 Vac** |
| U10…U75 | 1kW…7.5kW，**3~380 Vac** |

## 2. 机型清单与功率级映射（DES04 §6.1.4）

| # | 商业型号 | 额定功率 | 额定/最大电流 [A] | 电网 | 03 功率级文件建议 |
|---|---|---|---|---|---|
| 1 | `LXM18HESU02M3X` | 200 W | 1.45 / 5.25 | 1/3~220 | 新（与现有 220V_2A 电流不同） |
| 2 | `LXM18HESU04M3X` | 400 W | 2.6 / 9.35 | 1/3~220 | 新（≠ 220V_3A） |
| 3 | `LXM18HESU07M3X` | 750 W | 4.7 / 16.76 | 1/3~220 | 新（≠ 220V_6A） |
| 4 | `LXM18HESU10N4X` | 1 kW | 3.6 / 11 | 3~380 | 新 |
| 5 | `LXM18HESU15N4X` | 1.5 kW | 5.4 / 16.2 | 3~380 | **可复用 `380V_5A` 数据**（5.4/16.2 完全一致） |
| 6 | `LXM18HESU20N4X` | 2 kW | 8.4 / 25.2 | 3~380 | 新 |
| 7 | `LXM18HESU30N4X` | 3 kW | 12 / 36 | 3~380 | **可复用 `380V_12A` 数据**（12/36 完全一致） |
| 8 | `LXM18HESU50N4X` | 5 kW | 17 / 42.5 | 3~380 | 新 |
| 9 | `LXM18HESU60N4X` | 6 kW | 21 / 55 | 3~380 | 新 |
| 10 | `LXM18HESU75N4X` | 7.5 kW | 27 / 70 | 3~380 | 新（现有 `380V_26A` 为 26/65，需更新） |

共 10 个商业型号 → 02 文件 ×10；03 功率级文件：2 个可复用、8 个需新建。

## 3. 从 DES04 可直接推导的参数值

### 3.1 峰值/额定电流参数（公式 `ROUND(I[A] × √2 × 100, 0)`，单位 0.01 A）

| 型号 | `uiInomPeak4/8` (7025/7063) | `uiImaxPeak4/8` (7024/7062) |
|---|---|---|
| HESU02 | 205 | 742 |
| HESU04 | 368 | 1322 |
| HESU07 | 665 | 2370 |
| HESU10 | 509 | 1556 |
| HESU15 | 764 | 2291 |
| HESU20 | 1188 | 3564 |
| HESU30 | 1697 | 5091 |
| HESU50 | 2404 | 6010 |
| HESU60 | 2970 | 7778 |
| HESU75 | 3818 | 9899 |

> 派生（沿用 03 生成表公式）：`Reduced` 系列（7129/7130/7131/7132）= 同值；
> `iBinIcont` = 额定×10、`iBinIpeak` = 最大×10（单位 0.1 A，7111/7112）。
> 16 kHz 列（7105/7104/7133/7134）与 `uiI2tps_dt`(5000) 沿用 E 系列惯例，待功率组确认。

### 3.2 直流母线 / 制动参数（DES04 §6.1.6 / §6.1.8）

| 参数 | 220V 机型（02/04/07） | 380V 机型（10…75） | 现有 E/LXM18H 参考 |
|---|---|---|---|
| `uiUkzmin` (7037) | 1300 (130 V) | 3500 (350 V) | E:1300 / 380V 旧文件:3300 → HE 按 DES04=3500 |
| `uiUkzmin_stop` (7038) | 1400 | 3600 | 380V 旧文件:1400 → HE 按 DES04=3600 |
| `uiUkzmax` (7028) | **4500** (450 V，注意 E 系列是 4200) | 8000 (800 V) | 380V 文件:8000 ✓ |
| `uiUkzbal_l/h` (7035/7036) | **4300/4301** (430 V) | 7600/7601 (760 V) | 380V 文件:7600 ✓ |
| `uiBal_Pnom` (7060) | 50 W (02/04/07) | 80 W (10/15/20/30)；100 W (50/60/75) | 内制动连续功率 |
| `uiPhaseLine` (7057) | **待定**（支持 1/3 相输入，缺相检测行为需决策） | 3 | E 系列 1 相=1、3 相=3 |
| 外部制动电阻 | 27 Ω (100/200/400 W) | 72 Ω (100/200/400 W) | 映射 `uiBalExt_Pmax`/`uiBalResMin` 待功率组 |

### 3.3 其他已定项

- PWM：DES04 = **8/16 kHz 可调** → `uiDefpwm`(7031) = **8**，16 kHz 电流降额列待功率组确认
- 编码器：BiSS-C / EnDAT2.2，多圈，≥23 bit → `uiEncoderType`(7180) = **8**（ENC_BISS_ROT）；
  波特率 10 MHz（MKT05）→ 波特率选择工具写 `7218 6 …`（`uiEncBaud`）
- 电机温度传感器：PTC（<900 Ω / >2000 Ω 超温）→ `uiT_ntc_hs`(7039) 相关处理待确认
- 风扇：≤400 W 无风扇；>750 W 有风扇 → `uiTfan`(7103) 按机型待定

## 4. 尚缺的硬件输入（阻塞 03 文件生成）

> 📎 **完整清单见 [`DES04_hardware_inputs.md`](DES04_hardware_inputs.md)** —— 按 5 类
> （电流定义 / ΣΔ 采样电阻 / 制动电阻 / 功率模块+死区+热模型 / IGBT 温度检测）列出
> 每项对应 BLE index、DES04 落点与要提供的内容，可直接交硬件组完善 DES04。
> 下方为旧版简表，保留 `uiPowerType`、burn-in、02 文件等非硬件侧事项。

以下参数无法从 DES04 推导，需功率/硬件组提供（对应 E 系列由 Excel `Data` 表按功率模块型号给出）：

1. **`uiPowerType` / `uiPowerTypeCfg`（7107/7096）**：HE 功率级的代码分配。
   `module.h` 现有 0x0001…0x0023 已占满语义；新功率级需 Owner 决策
   （新增 `POW_*` 宏 + `hwlSuperVision.cpp` 的 `POW_TYPE_BLE` 校验范围 + 各
   `switch(uiPowerType)` 行为点）。
2. **功率模块型号与热模型**：`uiThR12/R3/Tau3/R4/Tau4`(7084…7088)、
   `uiThPlos2/4/8/16`(7179/7089/7090/7106)、`uiChipTempMax`(7137)、`uiThRHsNTC`(7023)、
   `uiTab_ths[8]`/`uiTab_uhs[8]`(7040…7055) —— 每功率级一组，来自热测试报告。
3. **IGBT 死区** `uiDeadband`(7058)（E 系列 1000/2000/2100/2200/3000 ns 按模块）。
4. **电流/母线采样缩放**：`uiIu_usr_sc`(7032)、`uiUkz_usr_sc`(7034)、
   `uiUmainsL/Sc/H`(7093/7094/7056)。
   > 注：本平台 `hwladc_C31x.cpp::init()` 会用采样电阻/分压**重算并回写**
   > `uiIu_usr_sc`、`uiUkz_usr_sc`（`Save to eeprom`），故 BLE 03 文件中这两个值是占位；
   > 真正决定量程的是各功率级的 `m_uiSDSampleR`。
5. **制动参数**：`uiBal_res`(7061)、`uiBalExt_Pmax`(7059)、`uiBalResMin`(7095)、
   `uiI2tbal_dt`(7030)、`uiUkzbal_l/h` 的钳位确认。
6. **老化（burn-in）限值**：`iIcalib`(7148)、`uiIuScaleMin/Max`(7150/7151)、
   `uiBinIcheckFact`(7171)、`uiBinTLEmax`(7116) 等（可由 `uiIu_usr_sc`×0.95/1.05 派生部分）。
7. **02 文件所需**：
   - **设备名字符串**：按既有命名规则（LXM18E→`"Lexium 18E      "`、
     LXM16D/LXM18P→`"Lexium 16       "`）推导，HE 为 **`"Lexium 18H      "`**
     （16 字符）。编码：`0x4C657869`(Lexi) `0x756D2031`(um 1) `0x38482020`(8H  ) `0x20202020`(    )。
     **最终以 MKT 产品名为准（待签字确认）。**
   - **EAN-13 码**：仓库内（DES04 §3.1 及所有文件）**均无**，需 MKT/PLM 提供。
     来源与 E 系列一致（`02_DeviceNames.xlsm` 的 DeviceNames 表）。待填表：

     | P/N | EAN-13（待 MKT 提供） |
     |---|---|
     | `LXM18HESU02M3X` | ? |
     | `LXM18HESU04M3X` | ? |
     | `LXM18HESU07M3X` | ? |
     | `LXM18HESU10N4X` | ? |
     | `LXM18HESU15N4X` | ? |
     | `LXM18HESU20N4X` | ? |
     | `LXM18HESU30N4X` | ? |
     | `LXM18HESU50N4X` | ? |
     | `LXM18HESU60N4X` | ? |
     | `LXM18HESU75N4X` | ? |
8. `uiPowerDataRev`(7108)/文件修订号 RSxx 流程。

## 5. 固件侧同步改动清单

| 文件 | 改动 |
|---|---|
| `src/LXM16D_PLUS/INCLUDE/module.h` | 新增 HE 功率级 `POW_*` 定义 |
| `src/LXM16D_PLUS/prog/_Prd015/BLE_C/BLE_03_Struct_DConfig.c` | 新增 8 个 `BLE_03_ParamValue_<HE>W[]`（若复用代码则注明） |
| `BLE_02_Struct_DName.c`（按需） | 新增 10 个 P/N 的 `BLE_02_ParamValue_LXM18HE…[]` |
| `hwlSuperVision.cpp` 等 | 校验新 `uiPowerType` 范围 / 行为开关 |
| `02_DeviceNames.xlsm` / `03_DeviceConfigs.xlsm`（Tools 副本） | 加 10 行机型 / 10 列功率级 |

## 6. 生成与验收流程（待输入齐套后执行）

1. 填齐 §4 输入 → 更新 `03_DeviceConfigs.xlsm`（或直接生成）→ 产出
   `03_LXM18HE_*.ble` 至本目录 `BLE_Offical/`；
2. `02_DeviceNames.xlsm` 加机型行 → 产出 `02_LXM18HESU*.ble` ×10；
3. `01_…BLE` / `04_…ble` 直接复用 E 系列（控制器板与校准默认一致时）；
4. 固件 struct 同步后运行校验：
   `py ..\verify_ble.py BLE_Offical --src C:\Workspace\LXM18H_Local`
   要求 **全 PASS**；
5. 与 LXM18H 380V 已有数据（`Tools/BLE/BLE_LXM18H`）交叉复核 1.5kW / 3kW 复用项。

## 6.1 03 功率级草稿（已生成，待硬件输入）

`gen_ble_03_he.py` 依据 DES04 + 讨论结果生成 10 个 **DRAFT** 文件（`BLE_Offical/`），
原则：**只写可推导的值，未知参数写成 `# TODO(待硬件输入)` 注释行，绝不伪造数值**。

| 文件 | 状态 | 已写参数 | TODO |
|---|---|---|---|
| `03_LXM18HE_1500W_RS01.ble` | 复用 `380V_5A` | 91 | 2（`uiPowerType`/`Cfg`） |
| `03_LXM18HE_3000W_RS01.ble` | 复用 `380V_12A` | 91 | 2（`uiPowerType`/`Cfg`） |
| `03_LXM18HE_7500W_RS01.ble` | 复用 `380V_26A`（26→27A） | 91 | 2（`uiPowerType`/`Cfg`） |
| `03_LXM18HE_{200,400,750,1000,2000,5000,6000}W_RS01.ble` | 新建 | 23–24 | 69–70 |

已填值：峰值/额定电流（含 Reduced）、`uiI2tps_dt`、`uiDefpwm=8`、母线限值（220V 1300/1400/4500/4300，
380V 3500/3600/8000/7600）、`uiBal_Pnom`、`uiEncoderType=8`、`uiPhaseLine=3`(380V)、
`iBinIcont/peak`、`iBinSpeedMin/Max`、`uiPowerDataRev`/`uiPowerFeatures`。
待硬件输入（TODO）：热模型、`uiDeadband`、16kHz 降额、采样缩放、制动细节、
110V 降额、`uiPnom*`、老化限值、以及 `uiPowerType` 代码（Owner 决策）。

重跑：`py gen_ble_03_he.py`（读取 E 系列模板与 `Tools/BLE/BLE_LXM18H` 复用源）。
⚠️ 草稿文件仅作结构模板，**未填齐 TODO 前不得用于产线**；`verify_ble.py` 会因缺少
写命令而 FAIL（这是预期的）。

## 6.2 Excel 数据库（`BLE_Database/`）

`BLE_Database/03_LXM18H_DeviceConfigs.xlsm`（VBA 宏保留）的 `Data` 表已按同一套
推导逻辑改写为 10 个 HE 功率级列（E..N）：表头=功率/电网/额定/最大电流，
派生参数填数值，未知参数填 `TBD`，`uiPowerType`/`Cfg` 为 `TBD`（Owner 决策），
输出路径写在 `Data!B6`。重跑：`py update_03_xlsm.py`（复用 `gen_ble_03_he.py`）。
其余 3 个 xlsm（01/02/04）暂未改，02 待 EAN 到位后更新。

## 7. 目录规划

```text
BLE_LXM18HE/
├── README.md                 ← 本文件（准备包）
├── gen_ble_03_he.py          ← 03 功率级生成器（DRAFT）
├── input/
│   └── LXM18H_DES04.html     ← 硬件规格书（MKT05 审阅版，输入源）
└── BLE_Offical/              ← 生成输出目录（03 草稿已生成；02 待 EAN）
    ├── 03_LXM18HE_{200..7500}W_RS01.ble ×10（DRAFT）
    ├── 02_LXM18HESU{02,04,07}M3X.ble / {10,15,20,30,50,60,75}N4X.ble ×10（待 EAN）
    ├── 01_…BLE（复用）
    └── 04_…ble（复用）
```