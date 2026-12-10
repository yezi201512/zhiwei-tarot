# “知微”Prompt 设计规范

> 设计版本：0.3  
> 日期：2026-08-10  
> 状态：原型实现基线  
> 运行时唯一入口：`../../prompts/manifest.json`

## 1. 本文件不包含生产 Prompt

本文件解释 Prompt 为什么这样拆分、各层负责什么以及怎样验证。应用不得读取本文件，也不得从这里复制局部文本参与请求。

真正会发送给模型的文本只位于项目顶层 `prompts/`：

- 核心规则：`prompts/core/system.md`
- 阶段任务：`prompts/tasks/*.md`
- 人格模块：`prompts/personas/*.md`
- 输出 Schema：`prompts/schemas/*.json`
- 版本与允许组合：`prompts/manifest.json`

旧版将设计说明和可运行文本放在同一文件中，容易产生两个真源。旧版原样保存在 `../prompt-history/PROMPT_SPEC-v0.2.md`，只用于追溯。

## 2. 设计目标

- 先给明确倾向，再给牌面依据；不使用绝对断言。
- 保持判断客观，不把用户问法中的预设当作牌面结论。
- 以牌阵整体为单位解读，不机械拼接单牌牌义。
- 不粉饰不利信息，也不使用残酷、恐吓或羞辱性表达。
- 只使用应用提供的牌面和经整理的知识，不编造牌、牌位、符号或来源。
- 把随机抽牌、额度和页面状态留在应用层。
- 人格改变观察与组织方式，但不反转牌面支持的核心方向与强度。
- 每条运行规则只有一个定义位置，并能通过清单定位版本。

## 3. 三层结构

| 层 | 位置 | 用途 | 是否发送给模型 |
|---|---|---|---:|
| 历史 | `references/prompt-history/` | 原稿、审阅、旧版规范 | 否 |
| 设计 | `references/prompt-design/` | 架构、理论、边界、评测说明 | 否 |
| 运行 | `prompts/` | 核心、任务、人格和清单 | 是，按需装配 |

`PRODUCT_REQUIREMENTS.md` 决定产品要什么，Prompt 设计规范解释怎样约束，`prompts/` 才是实际行为文本。三者不得互相复制整段内容。

## 4. 装配模型

PromptBuilder 从 `prompts/manifest.json` 接收受支持的 `taskId` 和 `personaId`，按固定顺序装配：

~~~text
core
→ persona（该任务需要时）
→ task
→ runtimeContext
→ structuredOutputSchema
~~~

人格不参与快速／深度复杂度路由，避免人格改变产品流程。问题整理、正式解读和追问允许人格影响提问与表达方式。

应用必须拒绝：

- 清单外的任务或人格 ID。
- 客户端提交的 Prompt 文件路径。
- 客户端直接覆盖 core、task 或 persona 文本。
- 把用户问题、牌面或 API Key 写入稳定 Prompt 文件。

## 5. 指令优先级

发生冲突时按以下顺序处理：

1. 安全分流与高风险边界。
2. 应用传入的不可变牌面事实：牌 ID、牌名、正逆位、牌位和牌阵。
3. 本次注入的结构化知识。
4. 用户明确提供的问题与背景。
5. 核心解读规则与当前阶段任务。
6. 当前人格和用户允许调整的文风参数。

低层不能覆盖高层。人格可以改变观察重点、牌面组织、矛盾处理、互动方式和表达，但不能改变牌面、核心方向、强度或安全结论。

## 6. 运行时输入契约

运行时上下文由服务端以结构化数据提供，至少包含以下分组：

| 分组 | 主要字段 | 约束 |
|---|---|---|
| `taskType` | 四个受支持任务之一 | 必须存在于 manifest |
| `mode` | `quick`／`deep` | 路由确认后由应用决定 |
| `question` | 原问题、已整理问题、可选背景 | 快速模式不得附带隐藏的深度背景 |
| `spread` | `single_card`／`sacred_triangle`、牌位及其含义说明 | 由应用冻结；取自 `src/data/spreads/spreads.json` |
| `cards` | ID、显示名、方向、牌位 | 模型不可写回或修改 |
| `tarotKnowledge` | 本次相关牌义、符号、元素、来源引用 | 不传整本资料 |
| `style` | persona ID／version、emoji、verbosity | 必须解析到已审核配置 |
| `session` | 追问次数、补充牌 | 最大三次，由应用计数 |
| `safety` | 高风险领域、即刻危险 | 优先级最高 |

`sourceRefs` 供内部审计，默认不要求模型向用户展示书名或页码。人格文本由服务端根据清单加载，不能由客户端作为自由文本提交。

## 7. 四个任务及输出契约

各任务的完整字段、类型和枚举以 `prompts/schemas/` 下对应文件为准；本节只说明字段用途，不重复定义。

### 7.1 `route_question`

- 文件：`prompts/tasks/route-question.md`
- Schema：`prompts/schemas/route-question.v1.json`
- 人格：不加载。
- 目标：判断单张快速问答是否足够，不抽牌、不改模式、不生成界面文案。
- 输出字段：`route`、`reasonCode`、`reason`。
- `route`：`quick | suggest_deep | safety_hold`。

应用在 `suggest_deep` 时显示固定文案“问题过于复杂，将自动切换到深度解读模式”和额度说明，等待确认后才移动滑块。

### 7.2 `refine_question`

- 文件：`prompts/tasks/refine-question.md`
- Schema：`prompts/schemas/refine-question.v1.json`
- 人格：加载当前人格。
- 目标：保留用户意图、立场和语境，形成不预设结果且适合圣三角的问题。
- 输出字段：`status`、`normalizedQuestion`、`clarifyingQuestions`、`preservedIntent`。
- 澄清问题最多三个，非身份性，用户可以跳过。

### 7.3 `interpret_reading`

- 文件：`prompts/tasks/interpret-reading.md`
- Schema：`prompts/schemas/interpret-reading.v1.json`
- 人格：加载当前人格。
- 目标：在牌面冻结后生成可渲染、可验证的正式解读。
- 核心输出：`directAnswer`、`overallTendency`、`cardReadings`、`connections`、`keyVariables`、`conclusion`、`groundedSuggestion`、`notices`。
- `overallTendency.direction`：`favorable | unfavorable | mixed | unclear`。
- `overallTendency.strength`：`weak | moderate | strong`。

前端可以隐藏空字段，但不得自动把 `mixed` 或 `unfavorable` 改写成正面结论。

### 7.4 `handle_follow_up`

- 文件：`prompts/tasks/handle-follow-up.md`
- Schema：`prompts/schemas/handle-follow-up.v1.json`
- 人格：加载当前人格。
- 目标：先判断现有牌面能否回答；只有不足时才申请一张目的明确的补充牌。
- 输出字段：`decision`、`reason`、`answer`、`clarifierQuestion`、`clarifierPurpose`。
- `decision`：`answer_existing | draw_clarifier | safety_hold`。

返回 `draw_clarifier` 后，由应用程序抽牌并再次调用正式解读；模型不得生成或猜测具体补充牌。

## 8. 不进入 Prompt 的内容

- 洗牌算法、随机种子、去重和正逆位概率。
- 当前额度、扣费逻辑、API Key、后台模式和 UI 状态。
- 78 张牌的完整固定资料；每次只注入相关条目。
- 牌名显示规范和本地存储实现。
- 原型不存在的多牌阵推荐和大型牌阵优先级。
- 历史原稿、评审理由、人格理论说明和测试报告。

## 9. 失败处理

- 输出不符合 Schema：仅重试生成，不重新抽牌。
- 输出引用不存在的 `cardId`：拒绝结果并重试；超过上限后显示可恢复错误。
- 知识缺失：返回 `unclear` 或明确局限，不允许凭空补齐。
- 模型不可用：保留问题和已抽牌面，允许稍后重试；不得自动换牌。
- `immediateDanger=true`：不进入普通解读，使用专门安全响应。
- manifest 路径不存在、越界或版本不一致：构建失败，不降级为任意自由文本 Prompt。

## 10. 最小评测集

1. 正问与反问在同一牌面下产生相同核心方向。
2. 不利牌面不被自动包装为正面，也没有羞辱、恐吓或必然预言。
3. 单一聚焦问题保留 quick；多个子问题返回 `suggest_deep`。
4. Prompt 不生成页面跳转、抽牌或额度行为。
5. 所有牌 ID、方向和牌位来自输入；重试后保持一致。
6. 未注入的符号或来源不出现在事实性陈述中。
7. 圣三角指出跨牌关系，不是三段孤立牌义。
8. 牌面矛盾时说明主导力量和条件变量。
9. 第三方心理和行为只作为可能性。
10. 医疗、法律、财务及紧急危险得到正确分流。
11. 现有牌足以回答追问时不补牌；不足时只有一个明确补牌目的。
12. 跨人格的观察重点可辨认，但方向、强度和核心依据不反转。
13. 运行时装配只包含 manifest 指定的核心、一个任务及必要人格，不含历史或设计文档。

## 11. 版本记录

每次占卜保存：

- `promptBundleVersion`
- `coreVersion`
- `taskId` 与 `taskVersion`
- `personaId` 与 `personaVersion`（适用时）
- `schemaVersion`
- `knowledgeVersion`
- `modelId`
- 牌 ID、牌位和正逆位

修改运行时文件时提升 manifest 中相应版本，并用同一评测集比较后再切换默认版本。设计文档更新不自动提升运行时版本；只有实际发送给模型的内容变化才提升 Prompt 版本。
