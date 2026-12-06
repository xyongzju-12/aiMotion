# C/C++ 语法与语义边界

本规则集用于 `standards` 与 `design-and-logic` lane。语言边界不仅检查“能否编译”，还检查
目标编译器、隐式转换、未定义行为和实时确定性。

| ID | 等级 | 检查要求 | 关键边界 |
|---|---|---|---|
| `SYN-001` | MUST | C 使用 C11，C++ 使用 C++17；产品目标和测试目标的语言选项一致 | 编译命令、工程配置、编译器版本 |
| `SYN-002` | MUST | 不使用 C++20+ `concept/requires/coroutine/module` 等未验证语法 | 新增行候选扫描并由目标编译确认 |
| `SYN-003` | MUST | C++ 空指针使用 `nullptr`，禁止以 `NULL` 或整数 `0` 表示 pointer null | 类型上下文与 overload 行为 |
| `SYN-004` | MUST | 禁止 C-style cast 和 `reinterpret_cast`；转换必须显式且保持范围/符号语义 | 源/目标类型、对齐、别名和截断风险 |
| `SYN-005` | MUST | `if/while/for` 控制表达式为 boolean 语义，不依赖整数、指针或浮点隐式转 bool | 表达式静态类型和比较边界 |
| `SYN-006` | MUST | auto/local 在读取前初始化；不得返回 local 的 pointer/reference；所有返回路径定义一致 | def-use、生命周期和错误路径 |
| `SYN-007` | MUST | 数组下标和 pointer 访问前有范围证明；pointer arithmetic 仅用于同一数组对象 | 长度来源、边界值、循环上下界 |
| `SYN-008` | MUST | 除法前验证 divisor；浮点路径处理 overflow、Inf/NaN 和物理量合法范围 | 极值、零、非有限输入和单位 |
| `SYN-009` | MUST | signed/unsigned、宽度、enum 和 bool 转换不丢失范围或改变比较语义 | 两端类型、整型提升、narrowing |
| `SYN-010` | MUST | 禁止 `<stdarg.h>` 可变参数；宏/条件编译不得隐藏类型检查或形成配置特有的无效路径 | 展开结果、所有产品配置、括号与副作用 |
| `SYN-011` | MUST | 禁止魔法数字（Magic Number）——具有业务/物理/算法含义的数值必须用 `#define`、`constexpr` 或具名 `enum` 定义，名称应表达其物理含义或单位 | 可读性、变更可追溯性 |

**常见场景与豁免**：

| 类型 | 违规 | 合规 | 豁免 |
|---|---|---|---|
| 数组大小/循环边界 | `buf[256]` | `buf[kBufferSize]` | — |
| 时间/延迟 | `vTaskDelay(100)` | `vTaskDelay(kPollInterval_ms)` | — |
| 物理阈值/掩码 | `if (v > 420)` | `if (v > kVbusOvp_V)` | — |
| 状态/模式 ID | `if (m == 3)` | `if (m == kModeFOC)` | — |
| 初始化/步长/布尔 | — | — | `0`, `1`, `-1`（错误返回）|
| 数学折半 | — | — | `N / 2` |
| 已定义硬件地址 | — | — | 芯片头文件中的 `#define` |

**审查要点**：出现在条件/循环/物理量/协议字段中、或同一值出现在多处时，标记 `SYN-011`。第三方库不检查。

## 判定注意事项

- 候选词出现在注释、字符串、标识符片段或第三方/生成代码中时，不构成自动违规。
- 编译成功不能证明无 undefined behavior、data race、溢出或边界错误。
- 对硬件寄存器、序列化或 ABI 的低层转换若确有必要，必须有明确接口封装和批准的 deviation；
  Agent 不得自行批准 `reinterpret_cast` 例外。
- `volatile` 不提供原子性或跨核内存顺序；必须结合平台同步契约判断。
- 浮点检查需要依据实际单位和物理范围，不能用任意 epsilon 替代需求。