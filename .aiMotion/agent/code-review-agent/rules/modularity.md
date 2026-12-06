# 模块化 Review 规则

本规则集用于 `architecture` 和 `design-and-logic` lane。模块化结论必须基于变更后的接口、
调用关系、状态转换和执行上下文，不允许仅凭文件名或目录结构判断。

| ID | 等级 | 检查要求 | 最低证据 |
|---|---|---|---|
| `MOD-001` | MUST | 新控制模块遵循头/源文件分离和团队参考骨架；公开接口最小化 | 新文件、构建入口、`ModuleName.hpp/.cpp` 对照 |
| `MOD-002` | MUST | 生命周期保持 `Init -> Start -> Calculate -> Stop`；非法顺序被状态守卫拒绝 | 状态变量、每个入口和错误路径 |
| `MOD-003` | MUST | A-class 参数每周期读取且不锁存；B-class 仅在重新 Init 后生效，并标注生效时机 | 参数定义、绑定、Init/Calculate 数据流 |
| `MOD-004` | MUST | `ConfigParam`/`InputVar` 的绑定接口与 `OutputVar` 的只读访问边界保持清晰；外部不能任意写内部输出 | 可见性、getter、写入引用搜索 |
| `MOD-005` | MUST | `Calculate()` 在控制运算前完成所有绑定指针/输入有效性检查，失败路径不产生旧输出或部分副作用 | 函数入口、早退、输出复位行为 |
| `MOD-006` | MUST | ISR、任务或多核共享数据具有明确 writer/reader、`volatile`/原子性策略和必要 memory barrier | 执行上下文、共享变量、屏障位置 |
| `MOD-007` | MUST | 每个状态/资源只有明确 owner；Init、Stop、fault/reset 路径定义一致，不留下跨周期陈旧状态 | 所有写点、复位点、生命周期和故障路径 |
| `MOD-008` | MUST | 依赖方向、生成代码边界和构建配置一致；接口变化同步更新所有受影响 caller/target | include/call impact chain、工程文件、生成源输入 |

## Review 顺序

1. 从 functional group 和 changed symbols 确定模块职责。
2. 追踪最小 caller/callee 链，确认接口输入、输出和副作用。
3. 绘制或列出生命周期和异常/复位状态转换。
4. 对每个共享变量列出 writer、reader、执行上下文和同步机制。
5. 检查构建/生成边界，确认源码、声明和工程配置属于同一版本。

以下内容不能单独证明模块合规：类名看起来正确、存在 `Init()` 函数、变量声明为
`volatile`、或 unchanged caller 能编译。必须验证实际调用顺序与数据流。