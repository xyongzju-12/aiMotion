# 编程规范 Review 规则

本规则集主要用于 `standards` lane。格式工具与静态分析结果只有在实际执行并覆盖 changed
files 时才有判定力；正则扫描仅用于定位候选代码。

| ID | 等级 | 检查要求 | 判定方式 |
|---|---|---|---|
| `STD-001` | MUST | 修改的 C/C++ 文件符合仓库根 `.clang-format` | 对每个修改文件运行 `clang-format --style=file --dry-run --Werror` |
| `STD-002` | MUST | Header 同时使用 `#pragma once` 和唯一 include guard；include 分组保持团队顺序 | 文件级检查，并确认 guard 唯一 |
| `STD-003` | MUST | 类、成员、局部变量、常量和函数遵循团队命名及统一缩写 | 声明与使用点人工确认；词法扫描不可独立 PASS |
| `STD-004` | MUST | 新增/改变的 public API 含 `@brief`、方向明确的 `@param`、`@pre`、`@note`，并说明单位/时序 | API 声明和 Doxygen 块对照 |
| `STD-005` | MUST | 不使用运行期动态内存：`new/delete/malloc/calloc/realloc/free` | 新增行候选扫描后检查宏、注释和调用上下文 |
| `STD-006` | MUST | 不使用 exception、RTTI 或动态多态：`try/catch/throw/dynamic_cast/typeid/virtual` | 新增行候选扫描后确认语义 |
| `STD-007` | MUST | 不引入 `std::function`、capturing lambda 或递归 | 候选扫描加最小调用图检查 |
| `STD-008` | MUST | 不新增 mutable global state；存储期、初始化顺序和 single-writer 必须明确 | 定义、linkage 与全部写点 |
| `STD-009` | MUST | ISR 保持短且非阻塞；不得调用 mutex、delay、动态分配或不可界定时延操作 | ISR call chain 和被调函数副作用 |
| `STD-010` | MUST | 适用的 MISRA Mandatory/Required 与 Coverity 证据完整；deviation 可追溯 | 流水线报告、规则集、工具版本、SHA 和批准记录 |
| `STD-011` | MUST | 新行为有边界/回归测试；涉及 safety boundary 的修改保留独立 safety route | 测试映射、执行结果与 `SAFETY_REVIEW_REQUIRED` |

## 格式优先级

`.clang-format` 是格式唯一权威。若文字示例和实际 formatter 输出不同，以实际配置输出为准。
不得把未运行 formatter、cppcheck、Coverity、编译或测试解释为 PASS。

## 命名与文档边界

- 命名规则只适用于新增/修改符号；不要求无关旧代码批量改名。
- 外部协议、芯片寄存器、生成代码或第三方 API 的固定名称可以保留，但需说明来源。
- Doxygen 必须解释契约、单位、前置条件和实时约束，复述函数名不能视为有效文档。
- 规则命中若只存在于注释、字符串、测试夹具或禁用分支，不可直接形成产品缺陷 finding。