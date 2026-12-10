# 知微运行时 Prompt 包

> 包版本：0.2.0  
> 唯一入口：`manifest.json`

本目录是应用实际发送给模型的 Prompt 唯一真源。`references/` 中的历史、审阅和设计文档不得在运行时加载。

## 文件结构

~~~text
prompts/
├─ README.md
├─ manifest.json
├─ core/
│  └─ system.md
├─ tasks/
│  ├─ route-question.md
│  ├─ refine-question.md
│  ├─ interpret-reading.md
│  └─ handle-follow-up.md
├─ schemas/
│  ├─ route-question.v1.json
│  ├─ refine-question.v1.json
│  ├─ interpret-reading.v1.json
│  └─ handle-follow-up.v1.json
└─ personas/
   └─ infj.md
~~~

## 装配规则

PromptBuilder 只能从 `manifest.json` 中解析允许的文件，按以下顺序装配：

~~~text
核心规则
→ 当前人格（仅在该任务需要时）
→ 当前阶段任务
→ 本次运行时上下文
→ 当前结构化输出 Schema
~~~

| 任务 | 核心 | 人格 | 任务片段 | 运行时数据 | Schema |
|---|---:|---:|---:|---:|---:|
| `route_question` | 是 | 否 | 是 | 问题、安全状态 | 是 |
| `refine_question` | 是 | 是 | 是 | 问题、背景、安全状态 | 是 |
| `interpret_reading` | 是 | 是 | 是 | 问题、牌阵、牌面、相关知识 | 是 |
| `handle_follow_up` | 是 | 是 | 是 | 原牌阵、追问、已有补牌、安全状态 | 是 |

客户端只能提交受支持的 `taskId` 和 `personaId`，不能提交文件路径、覆盖系统 Prompt 或直接注入人格文本。

## 输出 Schema

每个任务在 `manifest.json` 中登记一个 `schemaId` 和 `schemaPath`，文件名与 `schemaId` 相同。`schemas/` 是输出字段的唯一定义位置；应用代码中的类型和校验器从这些文件生成或加载，不另行定义字段。

文件只使用结构化输出严格模式接受的 JSON Schema 子集：

- 根节点是对象；每个对象都设置 `additionalProperties: false`，并把全部属性列入 `required`。
- 可以为空的字段用 `["string", "null"]` 表示，不用省略属性表示。
- 不使用 `if`／`then`／`else`、`allOf`、`not`，也不使用 `$schema`、`$id`、`title`。

Schema 表达不了的规则由服务端在收到结果后校验，不通过即按失败处理并重试，不重新抽牌：

- `cardReadings` 中的 `cardId`、`position`、`orientation` 必须与输入 `cards` 逐项一致，不多不少。
- `handle_follow_up` 中，`answer` 只在 `answer_existing` 时非空，`clarifierQuestion` 与 `clarifierPurpose` 只在 `draw_clarifier` 时非空。
- `refine_question` 中，`status` 为 `ready` 时 `normalizedQuestion` 非空，为 `needs_clarification` 时 `clarifyingQuestions` 至少一项。

改动字段含义或增删字段时新建 `*.v2.json` 并更新清单，不覆盖已有版本；已保存的占卜结果仍按其记录的 Schema 版本读取。

## 哪些内容不属于本目录

- 原自定义 GPT Prompt 和修改历史。
- 为什么采用某条规则的论证。
- MBTI／荣格功能理论说明。
- 牌库全文、用户问题、抽牌结果和 API Key。
- UI 文案、额度规则、随机算法和页面状态。

这些内容分别属于 `references/`、运行时上下文或应用领域层。

## 修改规则

1. 同一行为规则只在一个运行时文件中定义；设计文档使用链接，不复制整段 Prompt。
2. 修改文件内容时同步提升 `manifest.json` 中对应版本。
3. 保存占卜结果时记录 bundle、core、task、persona、schema 和 knowledge 版本。
4. 修改后运行共用客观性评测及相关任务／人格专项评测。
5. 评测未通过时回滚版本，不直接覆盖已产生结果所记录的旧版本。

当前原型只提供 `zhiwei-infj-v1`。新增人格必须先进入清单并通过校验，不能仅在界面中增加一个名称。
