# AI Tuning for Servo Drive.pptx


## Slide 1


Property of Schneider Electric |

Page 1

Researching in 2025High Performance Motion Drive

AI Tuning Technology for Servo Drive

Approach and Mile Stone

Technology transfer from ZJU 

Integrate to -SE- configuration tools 

Continuous improvement and test

Traditional manual tuning approach :

parameter adjustment

machine processing

processing results

Human Operator (HO)
HO analyzes the results;
HO adjusts control parameters

AI tuning process automates the parameter optimization, making the tuning process more efficient and data-driven compared to the traditional manual approach.

parameter adjustment

machine processing

processing results

AI
AI analyzes the results;
AI adjusts control parameters

AI tuning approach :

## Slide 2


AI Tuning Based on RBFNN (Radial Basis Function Neural Network)

Control

Training

Position Request as neural network inputs

# LXM18H_Technical Update_20251105.pptx


## Slide 1


LXM18H Technical Update

Tony Xu
Nov.  2025 


## Slide 2


能力成长
(补齐与增强)

对于‘高端’伺服的思考

技术规划

## Slide 3


LXM18 vs. LXM18M

  | 功能 | 描述 | LXM18P | LXM18E

LXM18ME 比LXM18E多出的功能 | 在CSP, CSV,CST模式下支持支持通讯方式下的速度和加速度前馈 | 可通过控制器来实时控制驱动器的前馈 | NA | 功能开发已完成，随9月份大版本发布

 | 位置比较功能 | 满足飞拍应用 | NA | 功能开发已完成，随9月份大版本发布

 | 模型跟踪控制 （算法）
（LXM18: ATG 算法） | 通过模型来自行设置合理的前馈 | 6月份固件版本已发布 | 功能开发已完成，随9月份大版本发布

 | 扰动观测器 （算法） | 扰动观测器，增强负载突变的响应能力 | 6月份固件版本已发布 | 功能开发已完成，随9月份大版本发布

 | 摩擦补偿 （算法） | 适用于轨迹加工应用，象限凸起补偿 | 6月份固件版本已发布 | 功能开发已完成，随9月份大版本发布

 | 第三方电机支持（框架功能） | 在适配第三方电机 | 基本功能开发已完成，随9月份大版本发布 | 基本功能开发已完成，随9月份大版本发布

to June 2025

第一阶段：（六大）主要功能差异补齐

## Slide 4


LXM18 vs. LXM18M

第二阶段：（九大）主要功能差异补齐与增强

2025

7 | 8 | 9 | 10 | 11 | 12

L3 /VV 测试

功能 1

功能 2

功能 3

功能 4

功能 5

功能 6

功能 7

功能 8

功能 9

功能实现

L3 /VV 测试

提供参数表给CPM

A：模拟量工况下改进

C: 大惯量辨识改进与验证

L3 /VV 测试

功能实现

L3 /VV 测试

功能实现

L3 /VV 测试

第一阶段功能实现

L3 /VV 测试

第二阶段功能实现

L3 /VV 测试

A：固件下载功能实现

模数功能

CPM测试

AB: 实现和验证

L3 /VV 测试

识别共振点

惯量学习

60通讯参数

弱磁算法

探针滤波

连续示波器

一键自整定

多机功能：
FOE，COE等

9月底已解决4个功能
（功能1 /功能2A /功能3AB /功能4 /功能5）

V&V

B：长丝杆低频共振

V&V

D: 小电机辨识改进

V&V

功能实现

验证完成

研发方案完成

研发方案预期发布

L3 /VV 测试

B：COE 多机参数下载

L3 /VV 测试

x

LXM18 vs. LXM18M

## Slide 5


能力成长
(补齐与增强)

对于‘高端’伺服的思考

技术规划

## Slide 6


高端伺服品牌与产品

派别 | TOP厂商名称 | 产品系列/型号 | M1 | M2 | M3 | M4

本土及台湾
　
　 | Inovance（汇川） | IS620 N/M/P/F/F-R | 　 | 　 | ✔ | 　

 |  | IS810N-INT/P/F | ✔ | 　 | 　 | 　

 |  | SV660 N/P/A/C/F | 　 | 　 | ✔ | 　

 |  | SV630 | 　 | 　 |  | ✔

 |  | SV600 | 　 | 　 | 　 | ✔

 |  | SV680/670 | 　 | ✔ | 　 | 　

派别 | TOP厂商名称 | 产品系列/型号 | M1 | M2 | M3 | M4

日韩 | Yaskawa（安川） | Σ-7 | 　 | 　 | ✔ | 　

 |  | Σ-M/MX | 　 | 　 | ✔ | 　

 |  | Σ-X | 　 | ✔ |  | 　

 |  | 大容量Σ-Ⅴ | 　 | 　 | ✔ | 　

 | Panasonic（松下） | A6 | 　 | 　 | ✔ | 　

 |  | A7 | 　 | ✔ | 　 | 　

 |  | C7 | 　 | 　 | ✔ | 　

 |  | E7 | 　 | 　 |  | ✔

 | MITSUBISHI（三菱） | MR-J4 | 　 | 　 | ✔ | 　

 |  | MR-JE | 　 | 　 | ✔ | 　

 |  | MR-JET | 　 | 　 | ✔ | 　

 |  | MR-J5 | 　 | ✔ | 　 | 　

派别 | TOP厂商名称 | 产品系列/型号 | M1 | M2 | M3 | M4

欧美 | Siemens（西门子） | S120 | ✔ |  |  | 

 |  | V90 | 　 | 　 | ✔ | 　

 |  | S200 | 　 | 　 | ✔ | 　

 |  | S210 | 　 | ✔ | 　 | 　

 | B&R （贝加莱） | ACOPOS  Multi | ✔ | 　 | 　 | 　

 |  | ACOPOS  | 　 | ✔ |  | 　

 |  | ACOPOS P3 | ✔ | 　 | 　 | 　

 | Schneider（施耐德） | Lexium32 | 　 | ✔ | 　 | 　

 |  | Lexium18 | 　 | 　 | ✔ | 　

 |  | Lexiumn Easy 26 | 　 | 　 |  | 　

 |  | Lexium 23 Plus | 　 | 　 |  | 　

 |  |  Lexium 62  | ✔ | 　 | 　 | 　

## Slide 7


高端伺服品牌与产品

 |  | 单机版
Standalone | 多机版
Modular

本土 | 汇川 | SV680/670 | IS810N-INT/P/F

日系 | 安川 | Σ-X | 

 | 松下 | A7 | 

 | 三菱 | MR-J5 | 

欧美 | 西门子 | S120 | S210

 | 贝加莱 | ACOPOS P3 | ACOPOS  Multi

 | 施耐德 | Lexium32 | Lexium 62 

紧凑型（Compact）
中小型机器

模块化（Moudlar）
多轴应用
大功率

## Slide 8


中高端通用伺服仍以欧系品牌为主，日系、国产厂商份额近几年有所提升

欧美品牌：大部分欧美厂商在2024年呈现负增长状态，主要原因在于欧美厂商所在的优势下游行业，如印刷机械等需求下滑较多。此外，国产厂商在传统行业的竞争突破也对欧美厂商造成压力。特别在锂电池、光伏、半导体、包装等中高端通用伺服应用的领域中，国产厂商竞争攻势猛烈。

日系品牌：在中高端通用伺服市场中，安川凭借迅速的产品替换，在M2市场取得头部地位。近几年安川主要以机床、激光加工机、液晶、电子等行业应用为主，其他日系厂商如三菱、松下等则主要在电子、半导体等领域应用较多。

国产品牌：目前在中高端通用伺服市场，仅汇川能够保持较大的市场份额。2024年受锂电池、光伏行业需求下行的因素影响，汇川份额有所下滑。



单位：M RMB

安川

西门子

汇川

贝加莱

博世力士乐

罗克韦尔

倍福

施耐德

伦茨

松下

三菱

85(1.9%)

70(1.6%)

others

1,132(25.3%)

900(20.1%)

560(12.5%)

242(5.4%)

206(4.6%)

173(3.9%)

157(3.5%)

116(2.6%)

116(2.6%)

717(16.0%)

4,474

2024年中国中高端通用伺服供应商格局

## Slide 9


包装、金属切削机床、光伏为中高端通用伺服的主要应用领域

从行业应用情况来看，中高端通用伺服的下游行业应用较为分散。
包装机械：因需高精度保障贴标、灌装等质量一致性，高速响应适配高效产线节奏，精准控制张力适应多样材料，支持柔性化生产快速换规格，且可靠性高、维护低，还能满足医药、食品饮料等行业的合规要求。在该行业，主要以西门子、贝加莱、博世力士乐等欧系厂商为主，且多以整套自动化方案的形式进行应用。

金属切削机床：五轴加工中心、磨床等高精度加工机床对精度、稳定性的要求较高，更倾向于应用中高端通用伺服产品。其中以安川、博世等外资厂商占据主要市场份额。

光伏设备&半导体设备：在硅片制造工艺段，金刚线切片机、倒角机等机加工设备上，由于对伺服有较高的张力控制要求、同步要求以及高定位精度要求，且需要用到超大功率的伺服产品，因此多以西门子的S120、贝加莱的multi以及汇川的IS810产品应用为主。在光伏组件段的汇流带焊接机上，安川的Σ-X应用较多，但近两年出于成本把控等因素影响，该领域也逐步替换成汇川的M3市场产品-SV660应用。

橡胶机械：该领域主要以轮胎机械为主，头部厂商以罗克韦尔、西门子等欧系厂商占主要份额。近几年汇川在该领域也有少量订单突破。

单位：M RMB

包装机械

226(5.0%)

纺织机械

220(4.9%)

橡胶机械

220(4.9%)

印刷机械

219(4.9%)

金属成型机床

205(4.6%)

电子设备制造

197(4.4%)

激光加工机

197(4.4%)

锂电池设备

187(4.2%)

半导体设备

128(2.9%)

食品饮料机械

84(1.9%)

玻璃机械

43(1.0%)

制药机械

32(0.7%)

塑料机械

16(0.4%)

物流仓储设备

406(9.1%)

其他行业

80(1.8%)

液晶设备

56(1.2%)

1,187(26.5%)

金属切削机床

395(8.8%)

光伏设备

386(8.6%)

线缆行业

4,484

2024年中国中高端通用伺服下游行业分布

## Slide 10


好品牌

高质量

智能化 (AI)

数字化

高安全

绿色低碳

智能伺服
AI 调试
AI 预测性维护

高安全
STO SIL3
FSOE
多安全协议

低碳高效

多总线
EtherCat
Profinet_IRT
Ethernet/IP
OPCUA/TSN

高端伺服

高性能

快周期
高带宽


高端伺服

好品牌

精行业

（ 深耕行业，差异化创新）

成本竞争力

## Slide 11


能力成长
(补齐与增强)

对于‘高端’伺服的思考

技术规划

## Slide 12


竞品最小通信周期

三菱J5

安川SIGMA-X

汇川SV670N/SV680N

三菱J5 | 安川SIGMA-X | 汇川SV670N/SV680N

EtherCAT :125 us
CC-LinkIE TSN: 31.25us | MECHATROLINK-3: 125us 
MECHATROLINK-4: 31.25us (正在开发) | EtherCAT :125 us


## Slide 13


Type | Power Supply | Power Range | Multiple
Axes | Communication | Encoder | Certification | Safety | Others

LXM32 (Standalone)
 | Single Phase:
115-240V 

Three Phase
208-480V | 0.15-11 kW | NO | Modbus
CANopen
Sercos
 
Option Card:
EtherCAT
EtherNet/IP
PROFINET | SinCos Hiperface 

Option card:
Resolver
Sincos
ABI,
BISS,
Endat 2.2 | CE/UL/CSA | STO SIL3

Safety card:
SS1,SS2,
SOS,SLS | Integrated
Servo 
LXM32i

LXM52 (Standalone)
 | Three Phase
208-480V | 0.4- 7 kW | NO | SERCOS III | Hiperface
SinCos | CE/UL/CSA
/TUV | STO SIL3 | PacDrive 3


LXM62
 (Modular)
 | Single Phase:
208-270V 
Three Phase：208-480V
 (Power Supply) 

DC: 250-700 Vdc (DC Bus Supply) | 0.95 - 24 kW | YES
Single
Dual | SERCOS III | Hiperface
SinCos | CE/UL/CSA
/TUV/EAC | STO SIL3 

Safety Sercos :
SS1,SS2,
SOS,SLS
SSM,SDI | PacDrive 3;
One Cable support
Integrated Servo  LXM62 ILM 

Legacy Lexium Servo Drives Overview 

## Slide 14


LXM18/18H vs. LXM32 (FW)

*LXM32在全闭环多编码器支持，多总线支持，以及安全功能领先； Future LXM18H 需要考虑

## Slide 15


SE Servo Future – Proposal 

 | Legacy Offer | Key definition:

LXM18H
(Standalone)

Economical small/medium-sized single-axis applications 
Support BMH/BSH Motor
Support one cable  | LXM18
LXM32
LXM52 | Bandwidth: > 4kHz
Minimum Communication Cycle:  62.5 us
Power Supply: 1-phase 200V; 3-phase 200V; 3 – phase 400V
Power Range:  0.1 – 15kW, 22kW(LXM19)
Communication: EtherCAT, Ethernet/IP, OPC UA-TSN
Encoder IF: Integrated ,Tamagawa (LXM18),  Hyperface@(LXM32/52/62)
                     Second, BISS_C, Endat 2.2, ABI, Resolver… 
Safety：STO SIL3；FSoE (STO; SS1,SS2, SOS,SLS SSM,SDI, SBC, etc..) 
Certification: CE,UL,CSA,TUV etc..
Motor Cable: One cable ; Two cables
Multiple Axis: Dual Axis
Efficiency: SiC technology
AI Intelligence: AI Tuning, AI Predictive maintenance
Cyber Security compliance:
直线电机

LXM19
(Modular)

High-end multi-axis applications
Support DC Power supply 
Support LXM62 Motors
Support one cable  | 
LXM62



 | 

超高响应，高安全，智能高效伺服

## Slide 16


类别 | 项目 | 18H | vs.SV680 | vs. 18M

高性能 | 高带宽 > 4.0 kHz |  |  | 

 | 最小通信周期62.5 us |  |  | 

全功能 | 龙门同步功能  |  |  | 

 | 支持第三方编码器 （ABZ, BISS-C，Endat 2.2 ， Hyperface？） |  |   | 

 | 支持直线电机 |  |  | 

 | 位置全闭环 |  |  | 

 | 支持高速飞拍 |  |  | 

 | 支持电机温度检测 |  |  | 

 | 支持EtherCAT FoE、EoE协议 |  |  | 

智能化与易调试 | AI自适应调优 |  |  | 

 | 高级一键自整定 |  |  | 

 | 黑盒功能 |  |  | 

 | 机械特性分析 |  |  | 

高安全 | 支持STO功能，符合SIL3标准 |  |  | 

 | 支持总线安全FSOE，符合SIL3标准 |  |  | 

 | 支持全安全功能（SS1，SS2，SOS，SSM，SBC，SDI，SLS等） |  |  | 

LXM18H - Standalone 

固件特性

220V/380V/ (480V) 

0.1kW~7.5kW (15kW)

第二编码器

共直流母线 (直流输入)

硬件特性

*

ABZ
BISS-C 
Endat 2.2 
Hyperface 

安全功能

STO SIL 3
FSOE SIL3 
FSOE （Full Safety:SS1, SS2, SOS,SSM, etc.. ）

认证全

 直线电机

CE,UL,CSA,TUV 

## Slide 17


LXM18H FW Key Schedule （高性能的行动计划）

Renesas
TZT2M 

2026 (Wave 1)

Wave 2

Q1

Q2

Q3

Q4

Q1

Q2

Q3

Q4

平台验证

高性能开发

安全功能
（STO，SIL3）

STO SIL3 （）

4 kHz 带宽 with 16kHz 开关频率
31.25 us  电流环
61.25 us 位置环与最小通信周期

FSOE with STO SIL3

第二编码器
与全闭环

ABZ， BISS-C， Endat 2.2 
Hyerface？

龙门同步

直线电机

性能完善与提升 （随220V，400W、750W 小功率伺服发布）

FSOE with full safety function 

Wave 3

易用性开发

DD马达与第三方电机

AI 预测性维护

Safety IO with full safety function 

## Slide 18


LXM18H 关键亮点： 提高性能

 高定位功能开发 与 固晶机行业应用

- 升级优化23位系统

- 高级电流环算法开发 （3.0 kHz） -> 5.0kHz

- ATT 高定位功能算法开发

- 24位高精度编码器（高物理精度 + 系统校准）

定位时间短

定位误差小

定位时间 < 13 ms 
定位误差 < +- 2 pulse
运行声音小（对比安川）

验收标准

## Slide 19


LXM18H 关键亮点 ：一键整定提升’易用性’ 80% 

Step1(2025))

7 | 8 | 9 | 10 | 11 | 12

现有模块的学习与测试1(惯量识别/振动抑制/Vib识别)

调研前端反馈意见，定位典型客户  -  SAE & R&D

L3 & VV 测试

控制参数整定算法调研 /  安川代码整定框架学习/ 设计整体自学习流程框架

寻找合适客户进行field test

开发阶段1
自检测

需求收集/竞品调研

集成代码/发布

技术方案框架确认

开发阶段2
自寻优

测试

贴标机上对竞品、ATT、EasyTuning算法对比  -  L3 & R&D

整合自动旋转+惯量识别

刚性自寻优

VV测试

集成代码发布

摩擦参数整定；
设计超调量，跟踪误差计算和监控模块

集成代码
第一阶段成果发布

现有模块的学习与测试2
(ATT/EasyTun)

整合自动旋转+惯量识别+共振抑制+刚性初整定

ATG自寻优

展示

展示

Step2 (2025) 

Step3 

## Slide 20


LXM18H 关键亮点 ：拓展直线电机 -- 技术储备成熟度 50%

EAE

LXM18E + ABZ 光栅编码

基本能力与基本算法

产品化能力

编码器：

ABZ 光栅编码器，低频解码稳定性问题

BISS-C  与 Endat 2.2 协议兼容

直线电机控制问题：

提高控制带宽

齿槽力波动补偿
边端效应补偿等算法

硬件限制：

220V，400W、750W 小功率伺服是应用主流

750W LXM18E + 雅科贝思直线模组（ ABZ 光栅编码 ）

## Slide 21


BACK UP

# LXM_ServoDrive_Roadmap_20260920.pptx


## Slide 1


LXM18H 战略定位　｜　对标 SV680，补齐 Lexium 18 高端段

以高动态性能、多协议全反馈、全功能安全，补齐 Lexium 18/18M 平台高端段
目标应用：固晶机为代表的半导体封装设备与电子电工高精设备

① 关键领先指标

指标 | LXM18H | SV680 | LXM18M

速度环带宽 | > 4.0 kHz | 3.5 kHz | 3.0 kHz

EtherCAT 最小通信周期 | 62.5 μs | 125 μs | 125 μs

第二编码器协议 | ABZ · BiSS-C · EnDat 2.2 · Hiperface · Resolver | ABZ · BiSS-C · 汇川协议等 | 不支持

② 高端应用功能对齐

项目 | LXM18H | SV680 | LXM18M

支持编码器分辨率 | 26 bit | 26 bit | 23 bit

位置全闭环 | ● | ● | —

龙门同步 | ● | ● | —

直线电机支持 |                  ●  ［Wave 2］ | ● | ○

高级一键自整定 | ● | ● | —

高级脚本 | ● | ● | —

③ 全功能安全

安全能力 | LXM18H | SV680 | LXM18M | 依据标准

STO | SIL3 | SIL3（标配集成） | SIL2 | IEC 61800-5-2
IEC 61508

多安全功能
SS1/SS2/SOS/SSM/SBC/SDI/SLS | SIL3  ［Wave 2］ | SIL3（需安全模块） | — | IEC 61800-5-2
IEC 61508

总线安全 FSoE | SIL3  ［Wave 2］ | SIL3（限安全型号） | — | IEC 61784-3
ETG.5100

安全 IO | SIL3  ［Wave 2］ | 随安全模块 | — | IEC 61508
IEC 62061

机械安全等级 ISO 13849-1：LXM18H 目标 Cat.3 / PLe，LXM18M 为 Cat.3 / PLd

## Slide 2


LXM18H FW Design｜  固件/算法架构与开发规划

双核实时架构  ·  高速通讯 / 高速控制环  ·  全功能安全演进

固件与算法架构  ·  Renesas RZ/T2M 双核 + 全功能安全卡

62.5 µs

高性能EtherCAT

62.5 µs

高性能位置环

31.25 µs

快速电流环

25+ bit

高精度编码器

SIL3

高功能安全

两阶段交付路线  ·  安全演进

Wave 1 · 高性能基础平台   高速 EtherCAT/控制环 · 高级一键整定 · 第二编码器· 全闭环 · STO SIL3

Wave 2 · 全功能安全 +  直线电机 + 智能扩展   
Safety Card SIL3 (FSoE+IO) · SS1/SS2/SOS/SSM/SBC/SDI/SLS等 

关键功能开发 < 完成度 · 信心度>

架构优化与高精度编码器

90%

高性能 (EtherCAT/控制环)

50%

控制算法移植(**1)与高级一键整定

50%

功能安全 (STO SIL3)(**1)

40%

高级功能 (龙门同步(1)，第二编码器(1)，全闭环)

直线电机控制算法开发  

10%

完成度

信心度

较高(80%)

较高(80%)

高(90%)

一般(60%)

全安全功能：FSOE + Safety IO   

未启动

0%

较高(80%)

125 µs

125 µs

62.5 µs

23 bit

SIL2

Note: FW resource 电机算法 (Sep. 2026)， 功能安全 TBC

高(90%)

50%

较高(80%)

<LXM18ME>

Notes: 版面：右侧保留原始固件/安全架构图（Renesas RZ/T2M 双核 + 安全插卡），左侧为管理层摘要。
讲述：做什么(核心指标) → 怎么架构(右侧框图：Core0 硬实时运动控制、Core1 通讯/脚本/AI；安全平台) → 到哪了(Wave1 六项健康度)。
关键应答：0% 项配信心度指方案/技术可行性信心，非进度信心；已识别为关键路径并请求资源优先。
新增项：直线电机开发 0% / 信心 60%（信心度相对较低，依赖高速控制环与第三方电机适配，建议作为后续里程碑跟踪）。
数据口径：全闭环按 40% 处理；第三方电机与DDR、CRA/Cyber、黑盒/示波器未给完成度，作 Roadmap，不计入健康度。

## Slide 3


LXM18H & LXM18M Platform Strategy

差异化架构完善产品组合：LXM18H补充高性能段

LXM18H不是替代LXM18M，而是面向高动态、高精度与全功能安全应用的高性能补充

LXM18H (Dual Core ARM + 安全芯片扩展)

高性能与高扩展平台

LXM18M/MEL（ARM + FPGA）

Renesas RZ/T2M  |  Dual Core 2 × 800 MHz  |  2 MB SRAM

Renesas RZ/N2L  |  Single Core 400 MHz  |  1.5 MB SRAM

CORE 1  通信与功能扩展

CORE 0  硬实时运动控制

• 操作系统（Free RTOS）
• 高速 EtherCAT / EoE 
• 高级脚本与设备接口
•  状态监测与智能诊断

•  电流环 / 速度环 / 位置环
•  高级自动整定与全闭环
•  龙门及高级控制算法

全功能安全平台：STO SIL3  |  Safety Motion / FSoE / Safety I/O（演进）

架构收益

高性能双核
高动态控制
更短的通讯周期

独立通讯核：
支持操作系统
支持EOE
支持实时通信扩展

ARM CPU  运动控制与通信

FPGA  实时加速

•  EtherCAT与轴控逻辑
•  自动整定、位置环与速度环
•  产品功能与外围管理

•  高确定性电流环
•  硬件并行执行

FPGA是LXM18M架构优势：确定性、并行能力与扩展性好

架构收益(FPGA)

硬件并行
降低CPU负载

扩展性好（多轴+多编码器）

当前差异化分工  →  技术资产复用  →  下一阶段融合为 ARM + FPGA 统一平台

算力更强
高级脚本功能
可预测维护等AI功能扩展 

Notes: 版面：右侧保留原始固件/安全架构图（Renesas RZ/T2M 双核 + 安全插卡），左侧为管理层摘要。
讲述：做什么(核心指标) → 怎么架构(右侧框图：Core0 硬实时运动控制、Core1 通讯/脚本/AI；安全平台) → 到哪了(Wave1 六项健康度)。
关键应答：0% 项配信心度指方案/技术可行性信心，非进度信心；已识别为关键路径并请求资源优先。
新增项：直线电机开发 0% / 信心 60%（信心度相对较低，依赖高速控制环与第三方电机适配，建议作为后续里程碑跟踪）。
数据口径：全闭环按 40% 处理；第三方电机与DDR、CRA/Cyber、黑盒/示波器未给完成度，作 Roadmap，不计入健康度。

## Slide 4


LXM18H 高级一键整定｜从“依赖专家”到“标准化一键整定”

融合惯量辨识、共振学习、摩擦辨识与刚性优化，在一次自动流程中完成参数生成、验证与结果输出

客户价值

缩短调试时间  •  降低工程师经验依赖  •  提高多机一致性  •  在性能、稳定性与鲁棒性之间自动寻优

一键闭环整定流程

一次设置，自动学习、优化并验证

1

目标设定

响应等级
旋转方向
最大行程

2

惯量学习

低刚性安全运行
识别负载惯量

3

共振学习

调整刚性
识别系统共振点

4

摩擦辨识

低速运行
辨识摩擦参数

5

刚性寻优

参数组合调优
选择较优刚性

6

结果验证

计算指标
输出完整参数

性能指标归一化评分

响应时间  ·  跟随误差  ·  超调量  ·  到位误差  ·  稳态速度误差

自动选择较优参数

算法机制

惯量学习  +  共振点自动识别  +  陷波器自动配置  +  摩擦补偿  +  ATG/刚性组合寻优

高级一键整定带来的收益

✓

更快调试

将多轮人工试调压缩为标准自动流程

✓

更低门槛

普通调试人员也能获得可复现的整定结果

✓

更高一致性

减少工程师差异和批量设备参数离散

✓

更稳健性能

自动处理惯量、摩擦与共振，降低振动风险

LXM18/18M暂无或者性能需要进一步提升

Notes: Source: user-provided slide image "功能8：One Touch Tuning". The workflow and mechanisms were restructured from the supplied content. Benefit statements are qualitative and should be quantified through application validation before external specification release.

## Slide 5


核心算法资产拼图｜从贴牌产品缺口到下一代共平台基础

通过补齐核心控制与FPGA资产，并沉淀高级运动算法，将零散产品能力汇聚为可复用、可演进的共平台算法底座

战略主线

核心资产补齐  →  高级算法引入  →  标准接口与平台化封装  →  支撑下一代统一伺服平台

01  LXM18ME｜现有资产缺口

贴牌产品

核心控制资产不完整

3

控制层文件缺失

6

FPGA文件缺失

影响

关键算法可维护性、独立迭代能力和跨平台复用受到限制

优先任务

建立缺失清单、接口依赖与替代方案，逐步掌握关键控制链路

02  LXM18MEL｜高级算法拼图

LXM18E升级版

新增高端应用算法能力

直线电机

换相与推力控制

龙门控制

双轴同步与偏差管理

第三方电机

参数与模型适配

多编码器

多协议反馈抽象

位置全闭环

负载侧反馈控制

将产品功能转化为可复用算法组件

03  下一代共平台｜算法底座

统一基础算法栈

应用能力层

直线电机  ·  龙门  ·  全闭环

运动控制层

位置 / 速度 / 转矩控制与高级补偿

电机与反馈层

第三方电机  ·  多编码器  ·  参数模型

实时执行层

电流环  ·  FPGA加速  ·  高速I/O

共平台基础

统一接口  ·  参数体系  ·  测试与版本管理

可复用  ·  可扩展  ·  可独立演进

目标：从“获得产品功能”升级为“掌握核心算法资产”，为 LXM18H / LXM18M 后续统一平台提供自主、完整、可持续演进的基础算法栈

Notes: Internal source: user-provided description and reference image showing LXM18ME_OBJ object-file inventory with green and red status markers.
The slide intentionally presents missing items by category and count only: 3 control-layer files and 6 FPGA files. Specific missing filenames were not supplied and are therefore not inferred.

## Slide 6


Servo Product & Technology Roadmap

伺服产品与技术路线图：产品组合完善 → 技术平台统一 → 系统级驱动演进

STEP 1  |  NOW

产品组合完善

补齐

LXM18H 高性能产品

补充 LXM18M 高性能段
面向高动态、高精度与全功能安全应用

LXM18M 大功率扩展

功率范围扩展至 ≥ 15 kW
延伸成熟平台的应用覆盖

阶段成果：形成高性能 + 宽功率范围的完整单轴产品组合

STEP 2  |  +3 YEARS

统一技术平台

统一

LXM18H + LXM18M 平台融合

统一运动控制内核、通信、编码器、安全与诊断架构

ARM + FPGA 异构架构

ARM：软件灵活性与高级算法
FPGA：确定性、并行处理与高速接口

阶段成果：形成覆盖高性能与大功率产品的可扩展统一平台

STEP 3  |  +6 YEARS

系统级驱动演进

系统化

多轴驱动

提升集成度与同步性能
优化体积、布线与系统成本

模块化驱动系统

共享电源与直流母线
灵活功率配置与能量管理

阶段成果：由单轴产品升级为多轴、模块化、系统级运动平台

资产复用与融合

平台能力扩展

LXM18H补充高性能，LXM18M拓展大功率；统一平台融合软件灵活性与FPGA确定性/扩展性，并向多轴、模块化系统演进

Notes: 版面：右侧保留原始固件/安全架构图（Renesas RZ/T2M 双核 + 安全插卡），左侧为管理层摘要。
讲述：做什么(核心指标) → 怎么架构(右侧框图：Core0 硬实时运动控制、Core1 通讯/脚本/AI；安全平台) → 到哪了(Wave1 六项健康度)。
关键应答：0% 项配信心度指方案/技术可行性信心，非进度信心；已识别为关键路径并请求资源优先。
新增项：直线电机开发 0% / 信心 60%（信心度相对较低，依赖高速控制环与第三方电机适配，建议作为后续里程碑跟踪）。
数据口径：全闭环按 40% 处理；第三方电机与DDR、CRA/Cyber、黑盒/示波器未给完成度，作 Roadmap，不计入健康度。

# NextGen_LXM18H_Servo_Platform_FPGA_20260629.pptx


## Slide 1


高性能伺服平台 · 单轴 (STAND-ALONE)

项目背景与核心技术目标

01  / 06

LXM18H · Next-Gen High-Performance Servo Platform

Confidential

产品定位

面向高端伺服市场的新一代高性能驱动平台 —— 以高速实时控制、高精度反馈、智能整定、完整功能安全与多轴高级应用为核心。

目标市场

Electronics & Semiconductor

晶圆搬运 · 高速贴装 · 精密对位

Material Working

金属/激光加工 · 卷绕张力 · 精密进给

Packaging

电子凸轮 · 飞剪追剪 · 多轴同步

高端自动化 / 多轴设备

SCARA·Delta · 多工位装配检测

核心技术目标

62.5 µs

EtherCAT 周期

62.5 µs

高性能位置环

31.25 µs

快速电流环

26-bit

高精度编码器

STO SIL3

高功能安全

>5 kHz

速度环带宽

平台能力

高级一键整定

全闭环控制

龙门同步

多编码器协议

Script / AI 扩展

示波器·黑盒诊断

高端市场共性需求

更快通信周期      更高控制环频率      更高精度反馈      更强抗扰抑振      更短调试周期      完整功能安全      多轴同步与扩展

## Slide 2


系统架构 · STAND-ALONE

LXM18H 单轴伺服系统架构

02  / 06

LXM18H · Next-Gen High-Performance Servo Platform

Confidential

EtherCAT

IN / OUT

62.5 µs

Control Board · Renesas RZ/T2M 双核

Core 1 · 通信/安全核

R52 @600MHz+

EtherCAT / 多协议栈
功能安全 · FSoE
AI·Script · 网安·诊断

Core 0 · 运动/控制核

R52 @800MHz

Motion App · CiA402
位置/速度环 62.5µs
整定·抑振 · FOC指令

Shared
RAM

FPGA 协处理 · FOC 31.25µs · PWM · ΔΣ-ADC · 编码器接口 · STO 硬通道

Safety Board · STO / FSoE · SIL3

Power Board

整流 Rectifier
直流母线 DC-Link
制动 Brake · 电源

Inverter 逆变

SiC / IGBT

Motor

Load

编码器反馈 26-bit

控制/通信解耦

双核分工，运动核独占实时任务，互不干扰。

硬实时确定性

Core 0 保证运动控制硬实时与确定性。

高速控制环

位置环 62.5µs / 电流环 31.25µs，高动态响应。

多协议 + 网安

Core 1 承载 EtherCAT/TSN 与 Cybersecurity。

安全 / 智能演进

STO→完整 FSoE；AI·Script 扩展预留。

## Slide 3


产品系列 · 多轴 (MULTI-AXIS)

多轴产品系列定位（以 4 轴为代表）

03  / 06

LXM18H · Next-Gen High-Performance Servo Platform

Confidential

产品定位

集成一体式多轴驱动 —— 单控制板驱动 2~4 轴，FPGA 内 N 套 FOC 并行执行，轴间硬同步，共直流母线，体积与每轴成本最优。

系列细分 SKU

M2

2 轴

龙门 / 双轴同步

M3

3 轴

SCARA(3) / XYZ

M4

4 轴

SCARA·Delta / XYZθ

功率配置 · 不对称

主轴 SiC ×2（高动态·低损耗）   辅轴 IGBT ×2（成本优先）

共直流母线 250–800 V DC · 能量自平衡 · 整流/制动共用

技术特点

轴间硬同步 < 10 ns

FPGA 硬连线分发统一时基，N 轴采样/施力同时刻。

板内龙门 / 电子凸轮零延迟

紧耦合轴组同板，不经网络，协调运动零延迟。

N 轴 FOC 完全并行 · 无算力瓶颈

FPGA 实例化 N 套 FOC IP，电流环 31.25µs 同拍。

共直流母线 · 能量互济

回馈能量经母线被电动轴吸收，减小制动发热。

1 套 ARM+FPGA 驱多轴 · 成本最优

共用算力/电源/外壳，每轴 BOM 显著下降。

紧凑设计 · 体积最小

随机/背板安装，匹配机器人本体与紧凑机型。

目标应用

SCARA / Delta 机器人

多轴联动加工中心

紧凑型包装机械

多工位贴片 / 检测

## Slide 4


系统架构 · MULTI-AXIS (4-AXIS)

LXM18H 多轴伺服系统架构（4 轴）

04  / 06

LXM18H · Next-Gen High-Performance Servo Platform

Confidential

架构核心：双核 ARM（运动管理 + 通信安全） + 大规模 FPGA（N 套 FOC 并行 · 轴间硬同步） + 共直流母线（N 路不对称功率级）

双核 ARM (R52 800MHz+)

Core I · N 轴运动控制

位置/速度环×4 · 龙门/凸轮零延迟 · 插补

Core II · 通信/安全/AI

EtherCAT N轴PDO · FSoE per-axis · Script

安全卡 (选配) · FSoE 全安全功能

SS1/SS2/SOS/SLS/SSM/SDI/SBC · 接口 SPI + Safe I/O

大规模 FPGA · 轴并行硬件引擎

FOC #1  ·  31.25 µs

FOC #2  ·  31.25 µs

FOC #3  ·  31.25 µs

FOC #4  ·  31.25 µs

PWM · ΔΣ-ADC · 4× ENC 接口

轴间硬同步 < 10 ns

统一时基 · 采样/施力同时刻

功率级 #1

逆变 SiC
电流传感

主轴

M1

功率级 #2

逆变 SiC
电流传感

主轴

M2

功率级 #3

逆变 IGBT
电流传感

辅轴

M3

功率级 #4

逆变 IGBT
电流传感

辅轴

M4

共直流母线 DC Bus  250 – 800 V  ·  能量自平衡

轴间硬同步 < 10ns

FPGA 硬连线统一时基，多轴确定性同拍。

零延迟龙门 / 凸轮

板内协调运动不经网络，零延迟。

N 轴 FOC 并行

无算力瓶颈，每轴电流环 31.25µs。

共母线 · 成本最优

能量互济；1套ARM+FPGA驱多轴，紧凑。

共享失效 → 缓解

每轴 STO + 功率隔离 + 高 MTBF。

## Slide 5


产品系列 · 双轴 (DUAL-AXIS)

双轴产品系列定位（M2）

05  / 06

LXM18H · Next-Gen High-Performance Servo Platform

Confidential

产品定位

LXM18H-M2 —— 龙门双驱 / 双轴同步 / 双工位的天然产品形态，以板内零延迟龙门同步为核心卖点。

关键架构洞察

紧耦合轴组（龙门对、凸轮主从）必须落在同一台驱动器内，才能获得 < 10 ns 板内硬同步与零延迟协调；跨驱动器只能拿到 ~100 ns 网络级同步。因此 2 轴是龙门/双轴同步的最佳产品形态。

功率配置 · 对称双主轴

2× 主轴 SiC（高动态·低损耗·对称）   共直流母线 250–800 V · 能量互济

目标应用

XY 龙门定位台（半导体 / 电子）

双轴同步 · 主从跟随

双工位检测 / 点胶 / 贴装

技术特点

板内零延迟龙门同步

双轴协调在 FPGA 硬连线完成，不经网络。

轴间同步 < 10 ns

统一时基，两轴采样/施力同时刻。

双 FOC 并行 · 31.25 µs

FPGA 内 2 套 FOC IP，互不挤占算力。

共直流母线 · 能量互济

一轴回馈供另一轴电动，减小制动发热。

体积最小 · 双轴成本优

共用 ARM/FPGA/电源/外壳，每轴 BOM 低。

每轴 STO · 安全可分组

STO 按轴独立；演进至完整 FSoE 安全。

## Slide 6


系统架构 · DUAL-AXIS

LXM18H 双轴伺服系统架构（M2）

06  / 06

LXM18H · Next-Gen High-Performance Servo Platform

Confidential

架构核心：双核 ARM + FPGA（2 套 FOC 并行 · 龙门硬同步） + 2 路 SiC 主轴功率级 · 共直流母线

双核 ARM · Renesas RZ/T2M

Core I · 2 轴运动控制

位置/速度环×2 · 龙门协调 · 电子凸轮/齿轮

Core II · 通信 / 安全 / AI

EtherCAT 2轴PDO · FSoE · Script / 诊断

每轴 STO · 安全卡 (选配) · SIL3

FSoE 全安全功能 · 接口 SPI + Safe I/O

FPGA · 双轴并行硬件引擎

FOC #1 · 31.25 µs

FOC #2 · 31.25 µs

PWM · ΔΣ-ADC · 2× ENC (26-bit)

龙门硬同步 < 10 ns

统一时基 · 零延迟双轴协调

功率级 #1

逆变 SiC (主轴)
电流传感

M1

功率级 #2

逆变 SiC (主轴)
电流传感

M2

共直流母线 250–800 V

龙门轴对

零延迟龙门同步

双轴协调 FPGA 硬连线，不经网络，零延迟。

轴间 < 10 ns 同步

统一时基，两轴采样/施力严格同拍。

共母线 · 能量互济

回馈能量互相吸收，减小制动电阻发热。

体积最小 · 双轴成本优

共用算力/电源/外壳，每轴 BOM 显著下降。

# NextGen_Servo_Platform_Architecture_v4.1_20260428.pptx


## Slide 1


Next-Gen Universal Servo Platform

下一代通用伺服统一平台架构设计

FPGA-Centric Scalable Architecture for Standalone · Multi-Axis · Modular Drive

S4C Motion Drive Division

April 2026

CONFIDENTIAL

## Slide 2


Architecture Decision: Renesas RZ/T2M vs ARM+FPGA

架构决策 — 双核ARM(RZ/T2M) vs. ARM+FPGA 深度对比与最终选择

Confidential | Next-Gen Servo Platform Architecture v3.1

◎ 关键伺服控制维度对比

对比维度 | Renesas RZ/T2M (双核ARM) | ARM + FPGA | 评估

电流环计算速度 | CPU软件: ~0.8µs/次 (TFU加速) | FPGA硬件: <0.1µs/次 (并行流水线) | FPGA ✓✓

电流环最小周期 | 31.25µs (理论极限,裕量小) | 31.25µs (裕量大,可进一步压缩) | FPGA ✓

电流环带宽 | ~5kHz (理论天花板) | >5kHz (可突破,路径明确) | FPGA扩展性好 ✓

多轴FOC并行 | 2轴 (极限,CPU资源瓶颈) | N轴: IP核并行复制,无上限 | FPGA扩展性 ✓✓

编码器协议 | Tamagawa/EnDat/BiSS/
Hiperface DSL (固定外设) | 可扩展: FPGA内核可自定义
任意协议 | ARM简单; FPGA扩展性好

安全隔离 (STO/SIL3) | 软件域隔离 (MPU) | FPGA硬逻辑与ARM物理隔离 | FPGA ✓

EtherCAT ESC | 内置Beckhoff ESC (3-port) | FPGA ESC IP (2~3-port,可定制) | RZ/T2M ✓

Profinet IRT | ETHSW硬件支持RT/IRT | ARM软件栈 + FPGA辅助 | RZ/T2M ✓

OPC UA/FX/TSN | 千兆以太 + TSN (原生支持) | FPGA MAC + ARM栈 (需开发) | RZ/T2M ✓✓

高级软件可扩展性
(AI/可编程/数字孪生) | 双核800MHz,软件负载裕量极大
软件功能扩展空间充足 | ARM算力依赖外部ARM选型
FPGA不擅长软件扩展 | RZ/T2M ✓✓

开发效率/工具链 | 单芯片,统一IDE(IAR/e2studio)
开发门槛低 | ARM+FPGA双 IDE,开发分离
FPGA开发门槛较高 | RZ/T2M ✓

BOM / PCB面积 | 1颗芯片,外围精简,面积小 | 2颗+Config Flash,面积较大 | RZ/T2M ✓

  ◎ 架构决策: 选择 ARM + FPGA 作为下一代统一伺服平台
  RZ/T2M在通信集成度、高级软件功能可扩展性、开发效率上具备优势, 但电流环性能天花板(31.25µs极限)、多轴扩展瓶颈(最多2轴)及编码器协议可扩展性限制
  ARM+FPGA方案在核心伺服控制维度(电流环/多轴/编码器/安全)全面领先, 且通过参数化IP核实现FPGA全产品线复用
（GD 为代表的国产芯片，多协议与EtherCAT）- 单核/双核
  决策: FPGA电流环速度和可扩展性具有相对优势, 以ARM+FPGA为基础建立未来统一平台

## Slide 3


Platform Architecture Overview

统一平台架构总览 — 四大产品形态

Confidential | Next-Gen Servo Platform Architecture

One FPGA IP Core Library  ·  One Software Framework  ·  Four Product Configurations

StandaloneStandard

单轴标准款

单核ARM + FPGA

● EtherCAT (FPGA ESC/ARM ESC)

● 多编码器协议 (FPGA)
  Tamagawa/BISS-C/Endat/ABI.. Etc
● 直线电机/DD马达


● STO SIL3 基本安全
 + 全功能安全卡(FSoE 全安全功能 SIL3)
● 开关频率 16kHz
● 电流环 31.25µs (FPGA)
● 带宽 ≥ 3.2 kHz
● 通信周期 125µs

目标市场:
TBD

StandalonePerformance

单轴性能款

双核ARM + FPGA

● 多总线协议(工业协议ARM核): EtherCAT/Profinet  IRT/OPC UA-TSN..
● 多编码器协议 (FPGA)
  Tamagawa/BISS-C/Endat/ABI.. Etc
● 直线电机/DD马达
● STO SIL3 基本安全
 + 全功能安全卡(FSoE 全安全功能 SIL3
● 开关频率 16kHz
● 电流环 31.25µs (FPGA)
● 带宽 > 5 kHz
● 通信周期 62.5µs
● AI 智能调试/预测维护
● 可编程功能扩展

目标市场:
TBD

Multi-AxisIntegrated

多轴集成 (2/4输出)

双核ARM + 大规模FPGA

●多总线协议(工业协议ARM核): EtherCAT/Profinet  IRT/OPC UA-TSN..
● 1块控制板驱动2~4轴
● FPGA并行多路FOC
● 轴间同步 < 10ns
● 共直流母线供电
● 板内龙门/电子凸轮
● 全安全功能 (per axis)
● 开关频率 16kHz
● 电流环 31.25µs × N轴
 带宽 > 5 kHz
●  通信周期 62.5µs
● AI 智能调试/预测维护
● 可编程功能扩展


目标市场:
紧凑多轴 (SCARA/Delta 
机器人/多轴联动设备等)

ModularDrive

多传模块化

单轴/双轴模块 + 背板级联

● 电源模块 + N个轴模块
● 单/ 双轴模块为基本扩展单元
● 实时通讯菊花链级联
● 共直流母线：DC Bus 250~800V 
● 轴模块独立故障隔离
● 功率混搭 0.5~24kW
● 能量回馈/制动管理
● 可扩展至 16+ 轴 (TBD)

目标市场:
包装/印刷/大型机床
光伏切片/多轴产线

◄─── Cost Optimized                                                                                              Performance Optimized ───►

## Slide 4


Unified FPGA Platform Design

FPGA

◎ 全系共用功能块 (Common FPGA Logic — Standard / Performance / Multi-Axis / Modular 全部包含)

FOC_CORE

电流环 IP核31.25µs float32

Park/Clarke/PI/SVPWMMTPA/弱磁/预测PI直线电机力波纹补偿

ENC_IF

编码器 IP核多协议

Tamagawa/BISS-C/Endat 2.2/ABI/SSIHyperface/Resolver

PWM_ ΔΣ ADC

PWM+ ΔΣ ADC IP核16kHz

6×N路PWM+死区ΔΣ/SAR ADC同步载波同步采样

STO_MON

STO安全 IP核基板安全

STO SIL3 逻辑Watchdog/CRC

AXI_BRG

ARM桥接SPI/AXI

指令/反馈通道DPRAM共享区中断管理

FAST_IO

高速I/OPTI/PTO

脉冲输入/输出位置比较/飞拍龙门触发

◎ 可选/可伸缩功能块 (产品级配置裁剪)

ECAT_ESC

EtherCAT ESC(可选: 或ARM SSC)

Standard: FPGA ESC 或 ARM SSCPerf/Multi/Mod: FPGA ESCET1100兼容, DC同步<100ns

FOC_#2~#4

FOC IP核 ×2~4(多轴扩展，与多轴控制算法)

Multi-Axis: FOC×2~4并行Modular双轴: FOC×2轴间同步<10ns

ENC_#2~#4

编码器 IP核×2~4多协议 多轴扩展

PWM_ ΔΣ ADC_#2~#4

PWM+ ΔΣ ADC IP核×2~416kHz

以FPGA为核心的平台化策略 — 参数化IP核 + 可伸缩架构

## Slide 5


Standalone Standard: Single-Core ARM + FPGA

单轴标准款 — 单核四层架构 + 外部安全卡

Confidential | Next-Gen Servo Platform Architecture v3.1

◎ 系统架构: 单核ARM四层软件架构 + FPGA硬件加速 + 外部安全卡(Black Channel)

  ARM Core (单核 Cortex-R52/M85 @800MHz)

  L1 通讯应用层 (Communication Application)
  EtherCAT 应用层 (可选: ARM SSC 或 FPGA ESC 驱动)
  ├─ PDO/SDO/CoE/FoE/EoE 映射与处理
  ├─ DC同步处理 · 网络管理
  └─ FSoE 安全协议包转发 (→ 安全卡)

  L2 参数诊断层 (Parameter & Diagnostics)
  ├─ 对象字典 OD (CiA402) · EEPROM非易失存储
  ├─ 示波器 / 黑匣子 / 电机电子铭牌
  └─ 故障诊断 / 告警管理 / 运行日志

  L3 运动应用层 (Motion Application)
  ├─ CiA402 状态机 (10状态+子状态)
  ├─ CSP/CSV/CST/PP/PV/PT 操作模式
  ├─ Homing / Jog / 插补
  ├─ S曲线 / 梯形 轨迹规划
  └─ 位置环 PI + 速度环 PI (250µs)

  L4 核心控制层 (Core Control)
  ├─ 位置环 PI + 速度环 PI + DT1 + FF前馈
  ├─ 观测与补偿: 扰动观测器, 摩擦补偿, 弱磁补偿
  ├─ 自适应整定: 惯量辨识 + 刚性自适应 + 自适应共振抑制
  ├─ One Touch Tuning (一键整定)
  └─ FOC电流环指令生成 → FPGA

  FPGA

  FOC 电流环 (31.25µs, 硬件并行)
  ├─ Park / Clarke 变换 (float32)
  ├─ dq轴 PI 调节器
  ├─ SVPWM 空间矢量调制
  ├─ MTPA / 弱磁控制
  └─ ADC采样同步与校正

  编码器接口 (多协议切换)
  ├─ Tamagawa / BISS-C / Endat 2.2
  ├─ ABZ正交 / SSI / Resolver
  └─ 协议自动识别

  EtherCAT ESC IP核 (可选)
  ├─ ET1100兼容, 2-port hub
  └─ DC同步硬件, PDO DMA

  其他IP核
  PWM(6路+死区) | ΔΣ ADC | STO安全监控
  PTI/PTO脉冲 | SPI/AXI桥接→ARM

安全卡 (外部选配)
全安全功能/FSoE安全协议栈/Safe I/O

SS1 / SS2 / SOS / SLS
SSM / SDI / SBC / SLA
主安全芯片+辅助芯片

UART
Black Chanel

◎ 关键指标

电流环

31.25 µs (FPGA)

控制带宽

≥ 3.2 kHz

通信周期

125 µs

编码器

多协议, 23~26位

安全

STO SIL3 (基板)

安全扩展

FSoE SIL3 (安全卡)

SPI / 并口 
桥接

PWM频率

8 / 16 kHz

单核ARM选择，选项，国产等

## Slide 6


Standalone Performance: Dual-Core ARM + FPGA

单轴性能款 — ARM I控制核 + ARM II通信/AI核 + 外部安全卡

◎ 系统架构: 双核ARM分工协作 + FPGA硬件加速 + 外部安全卡

  ARM I  控制核 (Cortex-R52/M85 @800MHz)

  参数诊断层 (Parameter & Diagnostics)
  ├─ 对象字典 OD (CiA402) · EEPROM非易失存储
  ├─ 示波器 / 黑匣子 / 电机电子铭牌
  └─ 故障诊断 / 告警管理 / 运行日志

  运动应用层 (Motion Application)
  ├─ CiA402 状态机 (10状态+子状态)
  ├─ CSP/CSV/CST/PP/PV/PT 操作模式
  ├─ Homing / Jog / 插补
  ├─ S曲线 / 梯形 轨迹规划
  ├─ 位置环 PI + 速度环 PI (250µs)
  └─ 龙门同步 / 电子凸轮 / 齿轮

  核心控制层 (Core Control)
  ├─ 位置环 PI + 速度环 PI + DT1 + FF前馈
  ├─ 观测与补偿: 扰动观测器, 摩擦补偿, 弱磁
  ├─ 自适应整定: 惯量辨识+刚性自适应
  ├─ 自适应共振抑制 (Notch/LPF)
  ├─ One Touch Tuning (一键整定)
  └─ FOC电流环指令生成 → FPGA

  ARM II  通信与应用核

  多协议总线栈
  ├─ EtherCAT SSC + CoE/FoE/EoE
  ├─ Profinet RT / IRT
  ├─ OPC UA / FX / TSN
  ├─ Ethernet/IP (可选)
  ├─ PDO映射 / DC同步
  └─ 网络安全 / Cybersecurity

  AI 推理引擎
  ├─ AI整定 (惯量/共振/刚性寻优)
  ├─ 预测性维护
  ├─ 异常检测 / FFT分析
  └─ 数字孪生 (未来扩展)

  可编程功能扩展
  ├─ 用户脚本 / PLC逻辑
  ├─ 自定义功能块
  └─ 边缘计算接口

Shared 
RAM

◎ 性能指标

电流环

31.25µs

带宽

>5kHz

通信

62.5µs(DC<100ns)

编码器

26位

安全

STO+FSoE(安全卡卡)

多总线

EtherCAT/Profinet/TSN

AI

整定+维护+检测

可编程

用户脚本/PLC逻辑

  FPGA

  FOC 电流环 (31.25µs, 硬件并行)

  编码器接口 (多协议切换)

  其他IP核
  PWM(6路+死区) | ΔΣ ADC | STO安全监控
  PTI/PTO脉冲 | SPI/AXI桥接→ARM

SPI / 并口 
桥接

安全卡 (外部选配)
全安全功能/FSoE安全协议栈/Safe I/O

SS1 / SS2 / SOS / SLS
SSM / SDI / SBC / SLA
主安全芯片+辅助芯片

UART
Black Chanel

(Cortex-M33/R52 @600MHz+)

双核ARM选择，选项，国产等
竞争对手架构分析；
包括汇川和全球主要竞争对手与产品

## Slide 7


Multi-Axis Integrated: 1 Controller, N Power Stages

多轴集成方案 — 单板驱动2~4轴, FPGA并行电流环

Confidential | Next-Gen Servo Platform Architecture

▎架构核心: 双核ARM + 大规模FPGA, FPGA内N套FOC IP核并行执行, 轴间硬同步

双核ARM (2* Cortex R52/M85 800MHz+)

Core I: N轴运动控制
  位置/速度环×N 
  龙门同步 (板内零延迟)
  电子凸轮/齿轮

Core II: 通信+安全+AI+可编程功能
  EtherCAT (N轴PDO)
  FSoE (per-axis安全)

FOC #131.25µs

FOC #231.25µs

FOC #331.25µs

FOC #431.25µs

ENC #1

ENC #2

ENC #3

ENC #4

一体化控制板

功率级 #1逆变桥+SiC电流传感器

Motor M1

功率级 #2逆变桥+SiC电流传感器

Motor M2

功率级 #3逆变桥+IGBT电流传感器

Motor M3

功率级 #4逆变桥+IGBT电流传感器

Motor M4

  DC Bus  250 ~ 800V  (共直流母线)

▎多轴方案优势

✓ 轴间同步 < 10ns (FPGA硬连线)

✓ 板内龙门/电子凸轮零延迟

✓ N轴FOC完全并行, 无算力瓶颈

✓ 1套ARM+FPGA驱多轴, 成本最优

✓ 共直流母线, 能量自平衡

✓ 紧凑设计, 体积最小

⚠ 轴数固定 (2轴/4轴SKU)

⚠ 控制板故障影响全轴

⚠ FPGA规模较大 (85K+ LUT)

▎目标应用

● SCARA / Delta 机器人

● 多轴联动加工中心

● 紧凑型包装机械

● 多工位贴片/检测设备

PWM_ADC #1

ENC #2

ENC #3

ENC #4

安全卡插槽 (选配)

FSoE全安全功能/安全协议栈
SS1/SS2/SOS/SLS/SSM/SDI/SBC/SLA
Safe I/O
主安全芯片+辅助安全芯片

接口: SPI + Safe IO

SPI
Black CHANEL

## Slide 8


Modular Drive: Single/Dual-Axis Module + Backplane Cascade

▎系统拓扑: 电源模块 (AC→DC) + N × 单轴/ 双轴模块 (DC Bus共享 + EtherCAT级联)

电源模块

AC 3φ 380V → DC
DC Bus: 250~800V

● 主整流 + PFC
● 能量回馈/制动
● DC缓冲/UPS
● 24V控制电源
● DC Bus监测
● 预充电管理

  DC Bus  250 ~ 800V

  EtherCAT 菊花链 (100Mbps, DC Sync)

单轴高性能模块 A
双核ARM + FPGA

双轴高性模块 B
双核ARM + FPGA

单轴/双轴模块 N
双核ARM + FPGA

···

上位控制器 (PLC / Motion Controller)

## Slide 9


Unified Hybrid Architecture Summary

推荐方案 — 混合架构, 双轴模块为枢纽, 贯穿全产品线

▎核心理念: 双轴控制板为通用"原子单元", 通过功率级配置和级联方式衍生全系产品

通用双轴控制板 (Common Control Board)
双核ARM + FPGA |  FOC×2 + ENC×4 + ESC + Safety×2

StandaloneBasic

仅启用1路FOC双编码器全闭环降规格FPGA可选降规格单核ARM

FOC×1 | ENC×1 | STO

StandalonePerformance

启用1路FOC双编码器全闭环全功能FSoEAI + 多总线

FOC×1 | ENC×2 | Full Safety

Multi-AxisIntegrated

启用2路FOC+ 外扩2路功率级FPGA升级85K LUT板内4轴同步

FOC×2(+2) | ENC×4 | Sync

ModularDrive

启用2路FOC背板DC Bus级联EtherCAT菊花链×N模块扩展

FOC×2 | ENC×4 | Cascade

One Platform

一个平台

以 FPGA 为核心的可伸缩硬件架构, 双核ARM + 参数化FPGA IP核, 覆盖从基本款到多传全产品线

One Framework

一套框架

MSD软件架构(模块化·精简·解耦), 6层分层设计, 软件复用率>70%, IP核复用率>80%

Four Products

四款产品

Standalone Basic / Performance / Multi-Axis Integrated / Modular Drive, 共用控制板衍生

低压直流
宽电压输入：48 （12 – 100V）；
驱动+电机一体化等；

5.1 之前，架构与主要问题讨论；

# Tecno Card Motion_partX.pptx


## Slide 1


For customer benefits

Reduce customer cost for cost effective motion drive offer
Improve performance of high-performance drive offer to improve productivity and product quality for customer.

For Schneider Electric benefits

Supply chain safety. The platform is flexible for second solution
Design consistent between motion drive platforms. 



FPGA technology for fast current loop to improve current bandwidth, encoder

Sigle-axis and multi-axis




Technology description

Cost effective motion drive offer. Single control core solution with highly integrated function including , ΔΣ I/F embedded, EtherCAT embedded.

High Performance motion drive offer. Arm core for communication(EtherCAT, OPC UA TSN etc..), application code, FPGA for current loop.

Multiple Axis motion drive offer. Arm core for (EtherCAT, OPC UA TSN etc..), application code, FPGA for current loop of Axis

Drives with multiple protocol requirment


Potential applications in BU/LoB offer

Potential positive impacts on the offer

Servo drive NG platform - FPGA

vs.

## Slide 2


For customer benefits
Compact size
Low cost 

For Schneider Electric benefits
 Gain market share  and build expertise in some specific applications.

Common DC bus. The DC bus is shared among inverter bridges. The DC bus sharing is energy saving because some braking energy can be used to drive other motors.

Multi axis servo drive is specific for some industry applications, therefor its size is compact and cost effective in this applications.

Technology description


Motion Drives
Drives


Potential applications in BU/LoB offer

Potential positive impacts on the offer

Multi Axis Platform for Asian-Style Servo Drive

## Slide 3


For customer benefits


For Schneider Electric benefits



Technology description

Potential applications in BU/LoB offer

Potential positive impacts on the offer

AI tunning

## Slide 4


For customer benefits


For Schneider Electric benefits



Technology description

Potential applications in BU/LoB offer

Potential positive impacts on the offer

Predictive Maintenance with AI

## Slide 5


For customer benefits


For Schneider Electric benefits



Technology description

Potential applications in BU/LoB offer

Potential positive impacts on the offer

LV DC Servo drive with WBG technology