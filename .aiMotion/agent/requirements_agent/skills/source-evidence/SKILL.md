---
name: source-evidence
description: "查证固件产品现状、竞品资料、论文或历史决策时使用。按授权检索代码、共享目录、Microsoft 365、邮件、Teams 与会议纪要，提供可定位证据及检索缺口。"
---

# 取证与产品上下文

适用于确定事实、补证、资料更新和历史追溯。只需改写已给定文本时无需启动检索。

1. 记录目标产品、版本、运行模式、任务、时间窗、允许的资料范围。先查仓库已有术语、别名、参数号和关联工单。对不明确的范围，先处理已授权资料。
2. 读取[本地取证](references/local-repository-research.md)。发现企业来源时，按[企业检索](references/enterprise-mcp-research.md)逐项查询相关资料。不得用“本地已有答案”跳过用户要求的历史追溯。区分无连接、无权限、部分覆盖、已查无结果与已核原件。
3. 按任务加载[竞品比较](references/competitive-research.md)或[论文研判](references/literature-research.md)。公开查询只使用可公开术语。不要把内部片段交给外部模型。
4. 用[证据规则](references/evidence-evaluation.md)登记来源与反证，按[产品上下文](references/product-context-analysis.md)恢复现状。无法获取原件时标记待核，不把摘要当成批准。
5. 输出[上下文](../../templates/product-context.md)、[证据表](../../templates/evidence-register.md)和对下一阶段有用的缺口。映射到 session 的 review.evidence、register 和 coverage。没有有效事实时保留接入回执，无需伪造 JSON 评审包。

示例。发现一封“同意实现”的邮件，继续查相同范围的决策记录、版本交付与实际代码。邮件只有提议，结论保留为讨论；存在正式决定也需另查是否交付。
