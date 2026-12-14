# 参与知微

感谢关注。项目处于规划阶段，最有帮助的是对产品设计、用户流程和 Prompt 的讨论。改动之前，请先开一个 Issue 说明想法。

## 工作方式

完整规则见 [`DEVELOPMENT_PROCESS.md`](DEVELOPMENT_PROCESS.md)，要点如下：

- **规则先进文档，再进代码。** 发现文档没写或写错的地方，先改文档。
- **每条规则只有一个出处。** 各文档的分工见 `DEVELOPMENT_PROCESS.md` 第 1 节，其他地方用链接引用，不复制。
- **Prompt 只改 `prompts/`。** 它是运行时 Prompt 的唯一真源，版本规则见 [`prompts/README.md`](prompts/README.md)。

## 分支与提交

- 主分支是 `master`。每项工作从主分支开短分支，命名为 `类型/简述`，例如 `feat/deck-engine`、`docs/quota-refund`。
- 提交信息使用[约定式提交](https://www.conventionalcommits.org/zh-hans/)格式，标题为 `类型: 描述`，类型取 `feat`、`fix`、`docs`、`test`、`refactor`、`chore`，描述和正文用中文。例如：

  ~~~text
  docs: 补充追问流程的额度扣减规则
  ~~~

## 不要提交的内容

- API Key、`.env` 文件或任何密钥。
- 塔罗书籍的原文、扫描页、截图，或逐句改写的牌义。牌义资料的来源和改写要求见 [`references/INGESTION_POLICY.md`](references/INGESTION_POLICY.md)，授权未核实的资料不进入公开仓库。
- 他人拥有版权的牌面图像。

## 许可

提交到本仓库的代码按 [MIT](LICENSE) 授权，文档、Prompt 和数据文件按 [CC BY 4.0](LICENSE-DOCS) 授权。提交即表示你同意按这两种许可发布自己的贡献。
