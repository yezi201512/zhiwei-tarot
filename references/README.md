# 知微资料库

> 资料登记版本：0.6  
> 登记日期：2026-08-10

本目录保存“知微”塔罗知识库来源、Prompt 历史与设计说明。这里的文件都不是运行时 Prompt；应用实际使用的唯一真源位于项目顶层 `prompts/`。

## 目录约定

~~~text
references/
├─ README.md
├─ SOURCE_CATALOG.md
├─ SOURCE_CATALOG.json
├─ INGESTION_POLICY.md
├─ prompt-history/       # 仅追溯，不进入运行时
│  ├─ original-custom-gpt.md
│  ├─ REVIEW.md
│  └─ PROMPT_SPEC-v0.2.md
├─ prompt-design/        # 当前设计说明，不进入运行时
│  ├─ PROMPT_SPEC.md
│  ├─ PERSONA_ARCHITECTURE.md
│  └─ personas/
│     └─ INFJ_DESIGN.md
├─ source-pdfs/          # 本地私有原始 PDF，不进入 Git
├─ source-texts/         # 本地私有原始文本，不进入 Git
├─ extracted-raw/        # 带页码或行号的原始文本、OCR 结果，不进入 Git
├─ extracted/            # 逐源提取记录：每份资料的牌义与解牌方法，本地保存，不进入 Git
└─ compared/             # 并排比对结果：各资料的一致、互补与冲突，本地保存，不进入 Git
~~~

`source-pdfs` 与 `source-texts` 中的文件只作为本地知识整理来源，不会被网页客户端访问，也不会随部署包发布。应用最终使用的是经过核对、改写并带来源位置的结构化牌库，而不是把整本资料直接交给模型。

## Prompt 入口

- 想了解应用实际会发送什么：从 `../prompts/README.md` 和 `../prompts/manifest.json` 开始。
- 想了解为什么这样设计：从 `prompt-design/PROMPT_SPEC.md` 开始。
- 想查看 INFJ 的理论提炼和专项评测：打开 `prompt-design/personas/INFJ_DESIGN.md`。
- 想追溯用户原稿和迁移判断：查看 `prompt-history/`。

历史和设计文档可以引用运行时文件，但不得复制完整运行时 Prompt。这样每一条实际指令只有一个可修改位置。

## 当前状态

- 已收到并校验 7 份 PDF 与 1 份 TXT，共 8 份资料。
- 已原样归档用户的自定义 GPT 提示词，并把历史、设计与运行时 Prompt 分为三层。
- 已建立 `prompts/manifest.json` 单一装配入口，核心、四个阶段任务与 `zhiwei-infj-v1` 只按需加载。
- 5 份 PDF 与 `manuale.txt` 可以直接提取主要文字。
- 《塔羅終極指南》完整列出 78 张伟特体系牌义，但 243 页均为扫描图像，需要 OCR 后才能结构化提取。
- `manuale.txt` 实为 GB18030 编码的中文《塔罗葵花宝典》选编文本；可识别 70 个牌张条目，其中 16 个明确标为“部分”，缺少权杖与宝剑的 8 张宫廷牌。
- 《直觉式塔罗》第 15—100 页缺少可提取文本，若后续确有需要再 OCR。
- 《直觉式塔罗》属于托特体系取向，只作为解读方法参考，不进入伟特牌义基线。
- 《78度的智慧（英豪译）》是由多个译文选段组成的合集；含少量小阿尔克纳，但并未完整覆盖 78 张，应按“限定条目来源”处理。
- 每份资料的角色、优先级、哈希与限制见 `SOURCE_CATALOG.md`。
- 具体提取与冲突处理规则见 `INGESTION_POLICY.md`。

## 授权与发布边界

用户已将这些文件提供给本项目使用。正式公开或商业部署前，仍应逐份归档授权主体、许可范围以及是否允许制作衍生数据库。无论授权状态如何，默认不向最终用户提供原始 PDF 或大段原文。
