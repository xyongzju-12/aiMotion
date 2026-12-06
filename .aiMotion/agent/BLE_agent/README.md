# BLE Agent — LXM18 系列 BLE 参数文件生成机制

> 本目录是 LXM18 系列伺服驱动器 **BLE（生产参数写入文件）** 的领域知识库与生成资产。
> 职责范围：理解 BLE 文件的生成机制，为各产品线（LXM18E / LXM18H / LXM18HE …）
> 生成与固件 `src/` 参数一一对应的 `.ble` 生产文件。

## 1. 什么是 BLE 文件

`.ble` 文件是产线（FCT / PR913 测试软件）使用的**参数写入脚本**：通过 CANopen 对象字典
(Object Dictionary) 逐条 `write` 命令，把制造参数写入驱动器 EEPROM。格式为纯文本：

```text
# command index subindex value  comments          parameter name
write 7107 6 0x0001            # uiPowerType      offset:107
```

每一行 `write <index> <subindex> <value>` 的含义：

| 字段 | 说明 |
|---|---|
| index | CANopen 对象索引。参数类对象 = `7000 + 结构体偏移`（16-bit 单位）；对象 1 = 厂商/设备/型号/EAN 字符串；对象 4 = 系统命令（factory settings / MSTORE） |
| subindex | 6 = 制造参数区；5 = CPU 识别区（01 文件）；对象 1 的子索引 = 各字符串字段 |
| value | 十进制或 `0x` 十六进制 |

## 2. 四类文件（每台驱动器依次写入）

| 文件 | 生成源（Excel 宏） | 写入内容 | 固件对应 |
|---|---|---|---|
| `01_DCX3C31800.00_RS62.BLE` | `01_DeviceTemperature.xlsm` | 控制器板识别（cpu.uiType/Revision/Features）、CPU 温度模型、控制器侧校准限值 | `BLE_01_Struct_DTemp.c` |
| `02_LXM18<X><YY><NN>M<N>X.ble` | `02_DeviceNames.xlsm` | **每个商业型号一个文件**：厂商名、设备名、型号名（P/N）、EAN 码 | `BLE_02_Struct_DName.c` |
| `03_LXM18_220V_<A>A_RS01.ble` 等 | `03_DeviceConfigs.xlsm` | **每个功率级一个文件**：功率级全部 93 个参数（电流、热模型、母线电压、制动、校准、老化测试、编码器） | `BLE_03_Struct_DConfig.c` |
| `04_LXM18DeviceDefaultCalibration.ble` | `04_DeviceCalib.xlsm` | 出厂默认校准（Iu/Iv/Vdc 增益、模拟量、SinCos 遗留值） | `BLE_04_Struct_DCalib.c` |

生成链：**Excel `.xlsm`（VBA 宏）→ `.ble` 文本 → 产线工具 → 驱动器 OD → 固件 `theParamManu` 结构体**。

> OD 索引区段规则（经验证）：
> - `7000 + offset`：UINT16/INT16 制造参数（01/03/04 文件常规区）
> - `7500 + offset`：INT32 参数区 —— 04 文件中 `lAnalogIn0_offset1`（offset 202）实际写
>   `7702`，即 7500+202；`verify_ble.py` 已按此处理
> - 对象 1：厂商/设备/型号/EAN 字符串（02 文件）
> - 对象 4：命令（`4 2 1` factory settings、`4 3 x` 保存 EEPROM）

## 3. 固件侧对应关系（`src/LXM16D_PLUS`）

1. **结构体**：`src/LXM16D_PLUS/INCLUDE/param_manu.h` 中 `ParamManuStruct`（实例
   `theParamManu`）。每个成员注释给出 **offset**（16-bit 单位），
   `OD index = 7000 + offset`。例如：
   - `uiPowerType` offset 107 → `write 7107 6 …`
   - `uiImaxPeak4` offset 24 → `write 7024 6 …`
   - `uiEncoderType` offset 180 → `write 7180 6 …`
   - `uiEncBaud` offset 218 → `write 7218 6 …`（编码器波特率选择工具文件）
2. **编译期默认值**：`src/LXM16D_PLUS/prog/_Prd015/BLE_C/BLE_0x_Struct_*.c`
   定义 `BLE_0x_ParamOffset[]`（偏移表）与 `BLE_0x_ParamValue[...]`（默认值表，
   03 按功率级分表：`BLE_03_ParamValue_100W[] … _5000W[]`）。
   **BLE 文件写入值必须与这些默认值一致** —— 本目录的 `verify_ble.py` 专门做此交叉校验。
3. **功率级标识**：`src/LXM16D_PLUS/INCLUDE/module.h` 定义 `POW_*`（= `uiPowerType`
   取值）。固件在 `drvcurrctrltasks.cpp`、`hwlpowerfail.cpp`、`hwladc_C31x.cpp`、
   `hwlSuperVision.cpp`、`drvmonparascal.cpp` 等处以 `uiPowerType` 选择行为
   （3 相缺相检测、PWM 占空比监视、ADC 档位等）。
4. **运行期校验**：`hwlSuperVision.cpp` — 若硬件 PIC 上报 `POW_TYPE_BLE`(0x0030)，
   则校验 BLE 写入的 `uiPowerType` 属于允许范围；否则 `ERR_POWCOM_IDENT_MISMATCH`。

## 4. 02 文件（设备名）的字符串编码规则

对象 1 的子索引 → `ParamManuStruct` 偏移（16-bit 单位）：

| 子索引 | 字段 | 偏移 | 内容 |
|---|---|---|---|
| 30…34 | `MAND.VENDOR1…5` | 0,2,4,6,8 | `"Schneider Electric  "`（固定，20 字符 = 5×UINT32） |
| 18…21 | `MAND.PNAME1…4` | 140,142,144,146 | 设备名，按系列：LXM18E → `"Lexium 18E       "`；LXM16D → `"Lexium 16       "` |
| 35…38 | `MAND.MNAME1…4` | 10,12,14,16 | 型号名 = P/N（不足 16 字符补空格） |
| 43…46 | `MAND.PRODUCTCODE1…4` | 160,162,164,166 | EAN-13（不足 16 字符补空格） |

写入值 = 字符串按大端每 4 字符一组的 ASCII 十六进制，如 `"LXM1"` → `0x4C584D31`。

## 5. 03 文件（功率级配置）的取值规则

`03_DeviceConfigs.xlsm` 的 `Data` 表：**每列一个功率级**，行 = 参数名 / index / subindex，
值多为公式。关键公式：

- 峰值/额定电流：`uiImaxPeak* = ROUND(Ipeak[A] × √2 × 100, 0)`、
  `uiInomPeak* = ROUND(Icont[A] × √2 × 100, 0)`（单位 0.01 A）
- 老化电流：`iBinIcont = Icont×10`、`iBinIpeak = Ipeak×10`（单位 0.1 A）
- 校准限值：`uiIuScaleMin = ROUND(uiIu_usr_sc × 0.95)`、`Max = ×1.05`
- `uiPowerType` / `uiPowerTypeCfg` = `0x00` + 驱动标识（200W 特例 `0x1002`）；
  `uiPowerDataRev` = 修订索引（文件 RSxx）

文件末尾固定：`write 4 2 1`（factory settings）+ `write 4 3 1`（保存 EEPROM）。

**220V 系列功率级 ↔ 文件名 ↔ 固件类映射**（E 系列官方集）：

| 文件名 | 功率 | 连续/峰值电流 [A] | `uiPowerType` | 固件数组 |
|---|---|---|---|---|
| `03_LXM18_220V_1A_RS01.ble` | 100W | 1.2 / 3.9 | 0x0001 | `_100W` |
| `03_LXM18_220V_2A_RS01.ble` | 200W | 1.8 / 5.9 | 0x1002 | `_200W` |
| `03_LXM18_220V_3A_RS01.ble` | 400W | 2.8 / 9.6 | 0x0002 | `_400W` |
| `03_LXM18_220V_6A_RS01.ble` | 750W | 5.1 / 17.3 | 0x0003 | `_750W` |
| `03_LXM18_220V_8A_RS01.ble` | 1kW | 7.6 / 22.8 | 0x0004 | `_1000W` |
| `03_LXM18_220V_10A_RS01.ble` | 1.5kW | 9.5 / 29.2 | 0x0005 | `_1500W` |
| `03_LXM18_220V_15A_RS01.ble` | 2kW | 18.5 / 42 | 0x0006 | `_2000W` |
| `03_LXM18_220V_20A_RS01.ble` | 3kW | 19.6 / 56 | 0x0007 | `_3000W` |

LXM18H 380V 工程文件（`Tools/BLE/BLE_LXM18H`）为手工变体：
`380V_5A`（1.5kW，5.4/16.2A）、`380V_12A`（3kW，12/36A）、`380V_26A`（7.5kW，26/65A），
复用 `uiPowerType` 0x0005/0x0007/0x0008 但热模型/母线/制动参数按 380V 平台改写。

## 6. BLE_Offical 目录结构

```text
.aiMotion/agent/BLE_agent/
├── README.md                        ← 本文（生成机制）
├── verify_ble.py                    ← 校验工具：.ble ↔ src 固件参数交叉核对
├── BLE_LXM18E/                      ← LXM18E（已量产参考）
│   ├── Schneider/Scriptingpath/     ← 4 个 Excel 宏生成器（VBA 源）
│   └── BLE_Offical/                 ← 官方 .ble 文件集（26 个，见 §7）
└── BLE_LXM18HE/                     ← LXM18HE（新项目，准备中）
    ├── input/LXM18H_DES04.html      ← 硬件规格书（MKT05 审阅版）
    └── README.md                    ← HE 生成准备：机型映射 / 已推导值 / 缺口清单
```

## 7. LXM18E 官方文件清单（已校验与 `src` 一致）

`BLE_LXM18E/BLE_Offical/` 共 26 个文件：

- `01_DCX3C31800.00_RS62.BLE`（控制器板）
- 02 设备名 ×16：`LXM18ENU{01,02,04,07,10,15}M2X`、`LXM18ENU{20,30}M3X`、
  `LXM18ESU{01,02,04,07,10,15}M2X`、`LXM18ESU{20,30}M3X`
- 03 功率级 ×8：`220V_{1,2,3,6,8,10,15,20}A_RS01`
- `04_LXM18DeviceDefaultCalibration.ble`（校准默认值）

校验方式：运行 `py verify_ble.py BLE_LXM18E/BLE_Offical` —— 逐行解析每个文件，
与 `src/LXM16D_PLUS/prog/_Prd015/BLE_C/BLE_0x_Struct_*.c` 的偏移表 + 默认值表比对。
**实测 2026-08-18：26/26 PASS**（03 功率级文件与固件默认值逐值一致；02 文件字符串
解码后与厂商名/型号名/EAN/设备名一致）。

## 8. 生成流程（新增一个功率级 / 新机型）

1. **硬件输入齐套**：功率模块型号、连续/峰值电流、热模型（R12/R3/τ3/R4/τ4/Plos）、
   IGBT 死区、电流/母线采样缩放、母线电压限值、制动电阻参数、老化参数、编码器类型。
2. 固件侧：`module.h` 增加 `POW_*` 定义（如需）、`BLE_03_Struct_DConfig.c` 增加
   `BLE_03_ParamValue_<NN>W[]`；Excel `03_DeviceConfigs.xlsm` 增加对应列。
3. 宏生成 `.ble` 或由脚本生成，放入 `BLE_Offical/`。
4. `verify_ble.py` 全绿后方可交付产线。
5. 新商业机型：在 `02_DeviceNames.xlsm` 的 `DeviceNames` 表加一行
   （P/N、EAN、Designation、Size、Family），宏自动生成对应 02 文件。