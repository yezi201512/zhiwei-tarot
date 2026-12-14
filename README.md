# 知微

> 从细微处见脉络，从牌阵中看未来

知微是一个移动端优先的 AI 塔罗 Web App，使用伟特体系 78 张牌，支持快速问答（单张牌）和深度解读（三张牌）。抽牌结果由程序决定，AI 只负责理解问题、组织牌阵依据和生成解读，不能干预或更改抽牌结果。

## 项目状态

**规划阶段（M0），还没有应用代码。** 目前仓库里是产品文档、运行时 Prompt 包、78 张牌的 ID 表、牌阵数据，以及整理塔罗资料用的脚本。里程碑和当前进度见 [`DEVELOPMENT_PROCESS.md`](DEVELOPMENT_PROCESS.md) 第 3 节和第 10 节。

计划的技术方案是 Next.js + TypeScript，不配置任何 API Key 时以 Mock 模式完整演示。

## 文档导览

| 想了解 | 看这里 |
|---|---|
| 产品要做什么、不做什么 | [`PRODUCT_REQUIREMENTS.md`](PRODUCT_REQUIREMENTS.md) |
| 页面、状态转换和固定提示语 | [`USER_FLOWS.md`](USER_FLOWS.md) |
| 技术方案、阶段内容和验收 | [`IMPLEMENTATION_PLAN.md`](IMPLEMENTATION_PLAN.md) |
| 怎么推进、什么算完成、还缺什么 | [`DEVELOPMENT_PROCESS.md`](DEVELOPMENT_PROCESS.md) |
| 实际发送给模型的 Prompt 和输出 Schema | [`prompts/`](prompts/README.md) |
| Prompt 设计说明、资料登记与入库规则 | [`references/`](references/README.md) |

## 目录结构

~~~text
.
├─ PRODUCT_REQUIREMENTS.md   # 产品需求
├─ USER_FLOWS.md             # 页面与用户流程
├─ IMPLEMENTATION_PLAN.md    # 实施计划
├─ DEVELOPMENT_PROCESS.md    # 开发流程与缺口登记
├─ prompts/                  # 运行时 Prompt 包（唯一真源，入口 manifest.json）
├─ references/               # 设计说明、资料登记、入库规则（不在运行时加载）
├─ src/data/
│  ├─ cards/card-index.json  # 78 张牌的稳定 ID、中英文名、花色与编号（不含牌义）
│  └─ spreads/spreads.json   # 牌阵与牌位定义
└─ scripts/                  # 资料整理脚本（Python 3.9+，只用标准库）
~~~

## 不在仓库里的内容

牌义资料来自多本塔罗书籍，授权范围尚未逐份核实。按 [`references/INGESTION_POLICY.md`](references/INGESTION_POLICY.md) 第 5 节，以下内容只保存在项目负责人本地，由 `.gitignore` 排除：

- 原始 PDF、文本和抽取出的原文片段；
- 由这些资料改写的逐源提取记录（`references/extracted/`）和并排比对结果（`references/compared/`）。

所以 `scripts/` 下的脚本在一份新克隆的仓库里没有数据可处理。它们公开出来，是为了说明资料是怎样整理和校验的：

| 脚本 | 作用 |
|---|---|
| `validate_extracted.py` | 检查提取记录的字段、牌 ID、定位范围、与原文的连续重合上限和篇幅比例 |
| `merge_extracted.py` | 把分段提取的文件合并成正式文件，并列出未覆盖的牌 |
| `compare_sources.py` | 生成比对输入、校验并排比对结果、渲染可读视图 |

正式的牌库 `cards.json` 尚未生成。它由上述资料整理而成，在授权确认之前同样不会进入公开仓库（缺口 L5）。

## 参与

欢迎通过 Issue 讨论产品设计和 Prompt。提交约定见 [`CONTRIBUTING.md`](CONTRIBUTING.md)。

## 许可

- 代码和脚本（`scripts/` 及以后的 `src/` 代码）：[MIT](LICENSE)。
- 文档、Prompt、Schema 和数据文件（所有 `.md` 文件、`prompts/`、`src/data/`）：[CC BY 4.0](LICENSE-DOCS)。使用时请注明出处。

产品名称「知微」不在上述许可范围内。

## 免责声明

塔罗解读用于自我反思和娱乐，不构成医疗、法律、财务或心理方面的专业建议。产品的安全边界见 [`PRODUCT_REQUIREMENTS.md`](PRODUCT_REQUIREMENTS.md) 第 9 节。
