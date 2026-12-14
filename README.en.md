[中文](README.md) | English

# Zhiwei (知微)

> See the pattern in the subtle details; read what lies ahead in the spread.

Zhiwei is a mobile-first AI tarot web app built on the 78-card Rider–Waite deck. It offers a quick mode (one card) and a deep mode (a three-card spread). The cards are drawn by the program, not by the AI. The AI only understands the question, lays out what the spread supports, and writes the reading. It cannot influence or change what was drawn.

The product is designed for Chinese-speaking users, and all project documents are written in Chinese.

## Status

**Planning stage (milestone M0). There is no application code yet.** The repository currently holds the product documents, the runtime prompt bundle, an ID table for the 78 cards, spread definitions, and scripts used to organize tarot source material. Milestones and current progress are in sections 3 and 10 of [`DEVELOPMENT_PROCESS.md`](DEVELOPMENT_PROCESS.md).

The planned stack is Next.js with TypeScript. Without any API key configured, the app is meant to run end to end in a mock mode.

## Documents

| To learn about | See |
|---|---|
| What the product does and does not do | [`PRODUCT_REQUIREMENTS.md`](PRODUCT_REQUIREMENTS.md) |
| Pages, state transitions and fixed UI copy | [`USER_FLOWS.md`](USER_FLOWS.md) |
| Technical approach, phases and acceptance criteria | [`IMPLEMENTATION_PLAN.md`](IMPLEMENTATION_PLAN.md) |
| How work proceeds, what counts as done, what is still missing | [`DEVELOPMENT_PROCESS.md`](DEVELOPMENT_PROCESS.md) |
| The prompts and output schemas actually sent to the model | [`prompts/`](prompts/README.md) |
| Prompt design notes, source catalog and ingestion policy | [`references/`](references/README.md) |

## Layout

~~~text
.
├─ PRODUCT_REQUIREMENTS.md   # product requirements
├─ USER_FLOWS.md             # pages and user flows
├─ IMPLEMENTATION_PLAN.md    # implementation plan
├─ DEVELOPMENT_PROCESS.md    # development process and gap register
├─ prompts/                  # runtime prompt bundle (single source of truth; entry point manifest.json)
├─ references/               # design notes, source catalog, ingestion policy (never loaded at runtime)
├─ src/data/
│  ├─ cards/card-index.json  # stable IDs, Chinese and English names, suits and numbers of the 78 cards (no meanings)
│  └─ spreads/spreads.json   # spreads and position definitions
└─ scripts/                  # source-processing scripts (Python 3.9+, standard library only)
~~~

## Contributing

Discussion of the product design and prompts is welcome in Issues. Commit conventions are in [`CONTRIBUTING.md`](CONTRIBUTING.md) (in Chinese). In short: branch from `master`, use Conventional Commits (`type: description`), and never commit API keys, text from tarot books, or card artwork owned by others.

## License

- Code and scripts (`scripts/`, and `src/` code once it exists): [MIT](LICENSE).
- Documents, prompts, schemas and data files (all `.md` files, `prompts/`, `src/data/`): [CC BY 4.0](LICENSE-DOCS). Please credit the source when you reuse them.

The product name 知微 (Zhiwei) is not covered by these licenses.

## Disclaimer

Tarot readings are for self-reflection and entertainment. They are not medical, legal, financial or psychological advice. The product's safety boundaries are set out in section 9 of [`PRODUCT_REQUIREMENTS.md`](PRODUCT_REQUIREMENTS.md).
