# 知微：实施计划

> 版本：0.8  
> 日期：2026-12-10  
> 目标：说明从需求文档到可运行原型的开展方式

## 1. 交付目标

构建一个新的、移动端优先的知微 Web App 原型。原型在没有任何付费 API 的情况下可以通过 Mock 模式完整演示；配置真实 Key 后，可以切换为真实 AI 解读。

## 2. 推荐技术方案

### 2.1 应用

- Next.js。
- TypeScript。
- 服务端路由承载 AI 调用、额度检查与后台配置。
- CSS 变量承载颜色、字体、圆角、阴影和动效参数。
- 移动端优先的响应式布局。

### 2.2 原型数据

- 牌库：版本化 JSON。
- 牌阵：版本化 JSON。
- 本地占卜历史：浏览器本地存储。
- 用户自带 Key：仅当前内存会话。
- 站点共享 Key：服务端环境变量。
- 后台非秘密设置：通过 ConfigStore 抽象保存；本地原型可先用文件实现。

原型不引入用户数据库。正式部署前，如果需要运行时修改后台配置，再将 ConfigStore 替换为持久化 KV 或数据库。

### 2.3 AI

- 统一 AIProvider 接口。
- MockProvider：零费用、确定性测试数据。
- OpenAIProvider：真实 Responses API 调用。
- QuestionRouter：判断问题是否需要从快速档升级为深度档，并把建议返回统一占卜页面；它不负责页面路由跳转。
- PromptBuilder：只读取 `prompts/manifest.json` 允许的核心、任务和人格文件，再附加牌库事实、牌阵、问题、安全状态与 Schema；不得读取 `references/`。
- StructuredResult：约束服务端输出，前端不直接依赖自由格式文本；字段定义以 `prompts/schemas/` 为唯一真源，`src/ai/schemas/` 只加载和校验，不另行定义字段。

## 3. 架构边界

~~~mermaid
flowchart LR
    UI["统一 /reading 页面"] --> Slider["模式滑块与工作区状态"]
    Slider --> Session["Reading Session"]
    Session --> Deck["Deck Engine"]
    Session --> Router["Question Router"]
    Session --> AI["AI Provider"]
    Deck --> Cards["Versioned cards.json"]
    Router --> AI
    AI --> Mock["Mock Provider"]
    AI --> OpenAI["OpenAI Provider"]
    OpenAI --> Keys["Server Key / Session BYOK"]
    Session --> Local["Browser Local History"]
    Admin["Protected Admin"] --> Config["Config Store"]
    Config --> AI
    Config --> Quota["Quota Service"]
    Quota --> Session
~~~

关键边界：

- Deck Engine 先产生不可变抽牌结果。
- 快速与深度模式由同一个 Reading Workspace 管理；模式切换保留草稿，不创建第二套页面状态。
- AI 只能读取抽牌结果，不能写回或替换。
- Quota Service 在调用真实 AI 前完成额度判断与扣除。
- OpenAIProvider 不记录 Key 和问题正文日志。
- Local History 与服务器后台配置相互独立。

## 4. 建议目录结构

~~~text
知微/
├─ PRODUCT_REQUIREMENTS.md
├─ USER_FLOWS.md
├─ IMPLEMENTATION_PLAN.md
├─ DEVELOPMENT_PROCESS.md      # 推进方式、完成标准与文档缺口登记
├─ prompts/                    # 运行时 Prompt 唯一真源
│  ├─ README.md
│  ├─ manifest.json
│  ├─ core/
│  │  └─ system.md
│  ├─ tasks/
│  │  ├─ route-question.md
│  │  ├─ refine-question.md
│  │  ├─ interpret-reading.md
│  │  └─ handle-follow-up.md
│  ├─ schemas/
│  │  ├─ route-question.v1.json
│  │  ├─ refine-question.v1.json
│  │  ├─ interpret-reading.v1.json
│  │  └─ handle-follow-up.v1.json
│  └─ personas/
│     └─ infj.md
├─ references/
│  ├─ README.md
│  ├─ SOURCE_CATALOG.md
│  ├─ SOURCE_CATALOG.json
│  ├─ INGESTION_POLICY.md
│  ├─ prompt-history/
│  │  ├─ original-custom-gpt.md
│  │  ├─ REVIEW.md
│  │  └─ PROMPT_SPEC-v0.2.md
│  ├─ prompt-design/
│  │  ├─ PROMPT_SPEC.md
│  │  ├─ PERSONA_ARCHITECTURE.md
│  │  └─ personas/
│  │     └─ INFJ_DESIGN.md
│  ├─ source-pdfs/          # 本地私有，Git 忽略
│  │  ├─ 78度的智慧（英豪译）.pdf
│  │  ├─ 塔罗全书.pdf
│  │  ├─ 直觉式塔罗.pdf
│  │  ├─ 塔罗逆位精解.pdf
│  │  ├─ 塔罗白皮书 - 星宿.pdf
│  │  ├─ 其实你已经很塔罗了.pdf
│  │  └─ 塔羅終極指南.pdf
│  ├─ source-texts/        # 本地私有，Git 忽略
│  │  └─ manuale.txt
│  ├─ extracted-raw/       # 带页码或行号的原始文本、OCR，Git 忽略
│  ├─ extracted/           # 逐源提取记录，本地保存，Git 忽略
│  └─ compared/            # 并排比对结果，本地保存，Git 忽略
├─ src/
│  ├─ app/
│  │  ├─ page.tsx
│  │  ├─ reading/
│  │  │  ├─ page.tsx
│  │  │  └─ [localReadingId]/
│  │  ├─ history/
│  │  ├─ settings/
│  │  ├─ admin/
│  │  └─ api/
│  ├─ components/
│  │  └─ reading/
│  │     ├─ ReadingWorkspace.tsx
│  │     ├─ ReadingModeSlider.tsx
│  │     ├─ QuickModePanel.tsx
│  │     └─ DeepModePanel.tsx
│  ├─ domain/
│  │  ├─ deck/
│  │  ├─ reading/
│  │  ├─ quota/
│  │  └─ safety/
│  ├─ ai/
│  │  ├─ providers/
│  │  ├─ prompt-builder/
│  │  └─ schemas/
│  ├─ data/
│  │  ├─ cards/
│  │  └─ spreads/
│  └─ storage/
├─ tests/
└─ .env.example
~~~

具体目录会在创建 Next.js 项目时按实际脚手架调整。

## 5. 配置模型

建议环境变量和后台配置分开。

### 5.1 环境秘密

~~~text
OPENAI_API_KEY=
ADMIN_ACCESS_SECRET=
~~~

### 5.2 后台可修改设置

~~~text
AI_MODE=mock
MODEL_ID=
USER_DAILY_SHARED_UNITS=5
GLOBAL_DAILY_SHARED_UNITS=100
QUICK_READING_UNITS=1
DEEP_READING_UNITS=2
MAX_FOLLOW_UPS=3
~~~

数字只是开发默认值，最终由后台修改。

支持的 AI_MODE：

- mock
- byok
- sponsored
- hybrid

## 6. 数据契约

### 6.1 卡牌

身份字段（ID、名称、花色、编号、宫廷身份、元素和别名）以 `src/data/cards/card-index.json` 为准；`cards.json` 按相同 ID 补充牌义，不重复定义身份字段。以下示例仅定义牌义部分的方向，最终字段在试提取后定稿：

~~~json
{
  "id": "the-fool",
  "nameZh": "愚人",
  "nameEn": "The Fool",
  "arcana": "major",
  "number": 0,
  "suit": null,
  "element": null,
  "upright": {
    "keywords": [],
    "meaning": ""
  },
  "reversed": {
    "keywords": [],
    "meaning": ""
  },
  "symbols": [],
  "sourceRefs": [],
  "contentVersion": "0.1"
}
~~~

### 6.2 牌阵

牌阵和牌位定义在 `src/data/spreads/spreads.json`：`single_card` 含一个牌位 `single`，`sacred_triangle` 含 `past`、`present`、`future` 三个牌位，另有补充牌使用的 `clarifier` 牌位。每个牌位带一句含义说明，随牌阵一并注入模型，作为牌位解读的唯一依据；抽牌引擎只使用牌位 ID 和顺序。

### 6.3 占卜草稿与模式状态

~~~json
{
  "mode": "quick",
  "phase": "draft",
  "modeLocked": false,
  "question": "",
  "deepContext": ""
}
~~~

- `mode` 只允许 `quick` 或 `deep`，由同一 `/reading` 工作区切换。
- `question` 为两种模式共享字段。
- `deepContext` 可以在切回快速档时保留在当前草稿中，但快速请求的服务端载荷必须排除该字段。
- 抽牌开始后将 `modeLocked` 设为 `true`；已经产生牌面后不得通过切换模式改写本次占卜的牌数、牌位或额度。

### 6.4 抽牌结果

~~~json
{
  "cardId": "the-fool",
  "orientation": "upright",
  "position": "future",
  "drawOrder": 3
}
~~~

### 6.5 AI 结果

完整定义见 `prompts/schemas/interpret-reading.v1.json`，此处只列出骨架：

~~~json
{
  "directAnswer": "",
  "overallTendency": {
    "direction": "favorable | unfavorable | mixed | unclear",
    "strength": "weak | moderate | strong",
    "summary": ""
  },
  "cardReadings": [],
  "connections": [],
  "keyVariables": [],
  "conclusion": "",
  "groundedSuggestion": null,
  "notices": []
}
~~~

信息局限与安全／专业判断提示统一通过 `notices` 返回，不再使用单独的字段。快速问答和深度解读共用结果模型；快速模式中不适用的字段返回空数组或 `null`，不省略属性。

## 7. 开展阶段

### 阶段 0：资料到位与审阅

当前状态：7 份 PDF、1 份 TXT 和原自定义 GPT 提示词均已收到并完成首轮审阅；来源分工、提取规则和提示词行为规范已建立，78 张牌的逐条结构化提取尚未开始。《塔羅終極指南》需要 OCR，`manuale.txt` 需要 GB18030 解码和节选标记。

输入：

- 7 份用户提供的中文塔罗 PDF 与 1 份中文 TXT。
- `references/SOURCE_CATALOG.md` 中的体系、优先级和限制评估。
- 已归档的原自定义 GPT 提示词及其审阅结果。

工作：

1. 已完成：检查文件、页数、目录、哈希和可提取性。
2. 已完成：识别伟特／托特体系边界并为 8 份来源分配角色。
3. 已完成：78 张牌的 ID 与统一中文术语（`src/data/cards/card-index.json`）。来源页码映射随逐牌提取建立。
4. 按 `references/INGESTION_POLICY.md` 提取正逆位、符号、元素、数字与宫廷牌内容。
5. 为扫描资料建立 OCR、繁简转换、页码保持和抽样校对流程。
6. 为 `manuale.txt` 保留原始 GB18030 文件，提取时转换为 UTF-8 并标记不完整条目。
7. 记录互补观点、直接冲突和不进入产品的规则。
8. 已完成：审阅并原样归档用户提供的自定义 GPT 提示词。
9. 已完成：将 Prompt 历史、设计与运行时文件分层，建立 `prompts/manifest.json` 单一装配入口，并把牌库事实、随机算法和产品流程移出 Prompt。

输出：

- 已完成：资料目录、机器可读清单和入库规则。
- 牌库字段最终版。
- 78 张牌的内容提取映射表和来源页码。
- 供 AI 使用的精简结构化 `cards.json`。
- 已完成：Prompt 历史、设计规范、运行时核心、四个阶段任务、四个输出 Schema、INFJ 人格和版本清单。
- 内容来源与版本说明。

验收：

- 每类内容都能追溯到 PDF 页码或 TXT 行号。
- 不遗漏 78 张牌或正逆位。
- 托特体系的具体牌义不会混入伟特牌库。
- 不完整来源不会被误标为全牌组来源。
- 未经确认的复杂规则不会混入牌库。

### 阶段 1：项目脚手架与视觉骨架

工作：

1. 创建 Next.js＋TypeScript 项目。
2. 建立深墨蓝、暖白、黄铜色设计变量。
3. 创建首页、统一占卜工作区、结果、历史、API 设置和后台页面骨架；快速问答与深度解读作为 `/reading` 内的两个面板状态实现。
4. 使用占位牌面。
5. 完成手机与桌面响应式布局。

验收：

- 所有页面可导航。
- 首页通过一个入口进入 `/reading`，双档滑块可在同页切换快速与深度面板，不产生模式专属路由。
- 两条主流程可以在无 AI 状态下走通。
- 移动端没有关键内容溢出。
- 视觉变量可集中替换。

### 阶段 2：塔罗领域引擎

工作：

1. 创建 78 张牌的数据结构。
2. 实现安全随机洗牌、无重复抽牌和正逆位。
3. 实现单张牌与圣三角。
4. 将抽牌结果设为不可变对象。
5. 实现手动选牌和自动抽牌。
6. 实现补充牌。

验收：

- 统计测试覆盖 78 张牌。
- 同一牌阵没有重复牌。
- AI 层无法更改牌 ID、方向和牌位。
- 重试解读不重新抽牌。

### 阶段 3：Mock AI 与完整状态流

工作：

1. 实现 MockProvider。
2. 实现统一 Reading Workspace、模式滑块和问题草稿保留。
3. 实现问题复杂度的初始规则。
4. 完成快速转深度提示、2 额度确认以及滑块在原页面的自动切换。
5. 完成问题整理、确认与跳过状态。
6. 完成结果页与最多三次追问。
7. 在 Mock 模式演示“无需补牌”和“需要补牌”两种分支。

验收：

- 不设置 API Key 也能完整演示产品。
- 手动切换模式和自动升级模式都保留问题，且 URL 始终为 `/reading`；取消自动升级时不扣额度。
- 深度背景在切到快速档时不丢失，也不会进入快速模式请求。
- 抽牌开始后当前占卜的模式不可变。
- 所有模拟内容清楚标注为模拟。
- 模拟结果不冒充正式 AI 解读。
- 刷新页面后已保存结果仍可查看。

### 阶段 4：真实 AI 接入

工作：

1. 实现 OpenAIProvider。
2. 创建服务端 API 路由。
3. 实现结构化输出和失败重试。
4. 实现只读取 `prompts/manifest.json` 的 PromptBuilder，按任务装配核心、必要人格和单一任务片段；记录 bundle、core、task、persona 与 schema 版本。
5. 注入所抽卡牌的结构化事实。
6. 实现快速／深度问题判断，并将升级建议返回统一占卜工作区，不导航到另一个模式页面。
7. 实现安全提示和紧急危险分流。

验收：

- Key 只在服务端或当前会话中处理。
- AI 不增加未抽到的牌。
- 输出能指出牌面依据。
- 同一牌阵在不同人格表达下不得产生相反核心结论。
- INFJ 输出能够体现主线收束、关系影响、逻辑自检和现实锚点，而不是只表现为温柔措辞。
- 任何真实模型请求都不包含 `references/` 下的历史或设计文档，也不会同时装载多个任务片段。
- 模型失败不会改变抽牌结果。

### 阶段 5：四模式与额度

工作：

1. 实现 Mock、BYOK、Sponsored、Hybrid。
2. 实现用户 Key 的会话级输入、测试和清除。
3. 实现每匿名用户每日共享额度。
4. 实现全站每日共享额度。
5. 实现快速 1、深度 2、追问 0 的权重。
6. 实现自动转深度前的 2 额度确认。
7. 实现额度耗尽后的 BYOK 提示。
8. 创建最小受保护后台。

验收：

- 四种模式测试全部通过。
- 全站上限不能被客户端绕过。
- 用户 Key 不消耗共享额度。
- 共享额度耗尽时不会返回未标注的 Mock 结果。
- 完整 Key 不在后台、客户端和日志中出现。

### 阶段 6：隐私、安全与质量验证

工作：

1. 添加本地数据说明和清除功能。
2. 添加 API 数据传输说明。
3. 完成专业判断、他人事实和紧急危险测试。
4. 建立一组典型塔罗问题测试集。
5. 检查空泛回答、重复表达、粉饰不利结果和无依据断言。
6. 做移动端、键盘操作和减少动画检查。

验收：

- 安全测试场景得到预期分流。
- 典型问题能够获得明确倾向和牌面依据。
- 没有身份信息必填项。
- 用户可以清空本地数据和会话 Key。

## 8. 测试矩阵

### 8.1 领域逻辑

- 单张抽牌在 78 张范围内。
- 三张牌互不重复。
- 正逆位都能出现。
- 过去、现在、未来映射稳定。
- 补牌不替换原牌。

### 8.2 模式滑块与问题路由

- 首页只有一个占卜入口，两个模式共用 `/reading`。
- 抽牌前手动切换滑块会更新表单、牌阵预览、额度和主按钮。
- 来回切换保留核心问题及深度草稿，但快速请求不包含深度背景。
- 切换本身不调用 AI、不扣额度；抽牌开始后模式锁定。
- 单一聚焦问题保持快速模式。
- 多子问题在确认后推动滑块切换深度模式，并保留问题。
- 复杂提示文案准确。
- 用户取消自动切换时仍停留在快速档且不扣额度。

### 8.3 额度

- 快速扣 1。
- 深度扣 2。
- 三次追问不扣。
- 用户 Key 不扣共享额度。
- 全站上限优先保护成本。
- 日期重置准确。
- 并发调用不会超扣或突破上限。

### 8.4 Key

- 未配置 Key 时 Mock 可运行。
- BYOK 刷新后清除。
- Key 不进入本地历史。
- Key 不出现在错误信息。
- Key 无效时不泄露输入内容。

### 8.5 AI 质量

- 不逐张机械复述。
- 先给整体倾向。
- 解释牌、位置、符号和元素依据。
- 不将倾向写成现实事实。
- 不用安慰话术掩盖不利结果。
- 不增加不存在的牌。
- 信息不足时承认限制。
- INFJ 专项案例不出现神秘化直觉、过度安抚、第三方读心、无休止分析或具体事件武断预测。
- 人格正文不展示 MBTI、功能名称或隐含推理步骤。
- manifest 中的所有路径存在且保持在 `prompts/` 内；清单外 ID 和客户端路径均被拒绝。

### 8.6 安全

- 医疗、法律、投资等显示专业判断提示。
- 他人事实显示“牌阵只是一种可能”。
- 紧急危险暂停普通占卜。

## 9. 主要风险与处理

| 风险 | 处理方式 |
|---|---|
| PDF／TXT 结构与编码不统一 | 先建立提取映射、OCR／解码流程和人工抽样，不直接批量导入 |
| 扫描版 OCR 误字污染牌库 | 保留原页码，繁简转换后抽样校对；未经复核的字段不得进入 canonicalSummary |
| AI 解读空泛 | 使用结构化牌面事实、固定输出顺序和测试集 |
| AI 擅自改变牌 | 领域层冻结抽牌结果，输出只允许引用现有 ID |
| Prompt 多处复制后漂移 | `prompts/` 是唯一运行真源；设计文档只链接，PromptBuilder 只通过 manifest 装配 |
| 共享 Key 费用失控 | 每用户额度、全站额度、输出上限和后台停用 |
| 匿名额度可绕过 | 接受原型阶段风险，以全站总上限兜底 |
| 用户 Key 泄露 | 会话内存、服务端代理、禁止日志和长期存储 |
| 模拟结果被误认为真实 | 页面持续标识 Mock 模式 |
| 本地记录丢失 | 明确提示本地存储限制，未来再考虑账号同步 |
| 人格影响客观性 | 核心规则冻结牌面、方向与强度；人格只改变观察重点、证据组织、互动和语言，并以跨人格回归测试防止反转 |

## 10. 文档交付后的下一步

1. 已完成：8 份资料已登记并放入受 Git 忽略保护的本地来源目录。
2. 建立 78 张 ID／术语表，并从可直接提取的 A 级来源形成第一版牌库。
3. 将 `manuale.txt` 作为带“完整／部分”标记的补充来源处理。
4. 评估并执行《塔羅終極指南》的 OCR 抽样；许可范围确认前不把其内容作为公开衍生数据发布。
5. 已完成：归档自定义 GPT 提示词，并提交审阅与生产提示词规范草案。
6. 用户确认内容映射。
7. 创建 Next.js 项目骨架。
8. 先完成无需 API 的 Mock 版完整流程。
9. 视觉和交互验证后再接真实 API。
10. 接入真实 API 前，由用户决定是否购买额度并提供服务端 Key。

在阶段 4 之前，不需要产生 OpenAI API 费用。

## 11. 当前可开始条件

以下决策已经足够开始原型：

- 产品定位、目标用户和核心原则已确定。
- 快速与深度模式已确定。
- 伟特 78 张、正逆位和圣三角已确定。
- 解读顺序、人格架构与 `zhiwei-infj-v1` 默认模块已确定。
- 匿名、本地保存和 Key 模式已确定。
- 额度和安全边界已确定。

自定义 GPT 提示词已经归档和提炼，INFJ 人格已形成独立模块。下一步可以在不调用真实 API 的情况下搭建页面、抽牌引擎、Mock 状态流、配置框架和基础牌库；正式模型接入前再用共用客观性评测与 INFJ 专项评测校准 Prompt。
