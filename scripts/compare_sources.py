"""并排比对：生成比对输入、校验比对结果、渲染给人看的视图。

用法：
    python -I scripts/compare_sources.py bundle <输出目录>
        把提取记录按比对分块写成带引用标签的文本，供比对者逐条引用。
    python -I scripts/compare_sources.py check [文件 ...]
        校验 references/compared/ 下的比对结果。不给文件时检查全部，
        并要求 78 张牌齐全、全部方法都被引用过；给了文件时只检查这些文件
        涉及的牌，以及这些方法文件所属领域的方法。
    python -I scripts/compare_sources.py merge
        把 references/compared/cards/_parts/ 下逐张写的条目并入按分组存放的正式文件。
    python -I scripts/compare_sources.py render
        由比对结果生成 references/compared/views/ 下的 Markdown 视图。

参与比对的资料列在 references/compared/sources.json。格式说明见
references/compared/README.md。退出码 0 表示通过，1 表示有错误。
"""
import glob
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXTRACTED = os.path.join(ROOT, "references", "extracted")
COMPARED = os.path.join(ROOT, "references", "compared")
GROUPS = ["major", "wands", "cups", "swords", "pentacles"]
CARD_FIELDS = ["core", "upright", "reversed", "contexts", "correspondences",
               "imagery", "relations", "distinctive"]
ASPECTS = ["core", "upright", "reversed", "contexts", "correspondences",
           "imagery", "relations", "other"]
ASPECT_ZH = {"core": "核心", "upright": "正位", "reversed": "逆位", "contexts": "情境",
             "correspondences": "对应关系", "imagery": "牌面", "relations": "与其他牌",
             "other": "其他"}
FIELD_ZH = {"core": "核心", "upright": "正位", "reversed": "逆位", "contexts": "情境",
            "correspondences": "对应", "imagery": "牌面", "relations": "关联",
            "distinctive": "特有"}
CONTEXT_FACETS = ["relationship", "work", "study", "money", "health", "person",
                  "travel", "legal", "home", "friendship", "event", "timeline",
                  "spiritual", "other"]
CORR_FACETS = ["element", "astrology", "number", "hebrewLetter", "figures", "other"]
FACET_ZH = {"relationship": "感情", "work": "工作", "study": "学业", "money": "金钱",
            "health": "健康", "person": "人物", "travel": "旅行", "legal": "官司",
            "home": "家庭", "friendship": "友情", "event": "事件", "timeline": "时态",
            "spiritual": "灵性", "other": "其他", "element": "元素", "astrology": "占星",
            "number": "数字", "hebrewLetter": "希伯来字母", "figures": "人物原型"}
CONFLICT_KINDS = ["opposite", "correspondence", "exclusive", "other"]
KIND_ZH = {"opposite": "方向相反", "correspondence": "对应不同",
           "exclusive": "条件或判断互斥", "other": "其他不相容"}
EXCLUDE_REASONS = ["extractor-note", "cross-reference", "not-a-claim"]
DOMAINS = ["meaning-theory", "deck-structure", "major-arcana", "suits-elements",
           "numerology", "court-cards", "reversals", "combinations", "spreads",
           "question", "timing", "reading-process", "practice", "other"]
DOMAIN_ZH = {"meaning-theory": "牌义理论", "deck-structure": "牌组结构",
             "major-arcana": "大阿尔克纳", "suits-elements": "花色与元素",
             "numerology": "数字", "court-cards": "宫廷牌", "reversals": "逆位理论",
             "combinations": "牌与牌的组合", "spreads": "牌阵", "question": "提问",
             "timing": "时间判断", "reading-process": "解读流程", "practice": "练习",
             "other": "其他"}
REF_RE = re.compile(r"^([a-z0-9-]+)(?:/([a-z0-9-]+))?(?::([A-Za-z0-9.]+))?$")


def relname(path):
    try:
        return os.path.relpath(path, ROOT)
    except ValueError:
        return path


def load(path):
    with io.open(path, encoding="utf-8") as f:
        return json.load(f)


def dump_text(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


# ---------------------------------------------------------------- 数据载入

class Data:
    def __init__(self):
        cfg = load(os.path.join(COMPARED, "sources.json"))
        self.sources = [s["sourceId"] for s in cfg["sources"]]
        self.src = {s["sourceId"]: s for s in cfg["sources"]}
        index = load(os.path.join(ROOT, "src", "data", "cards", "card-index.json"))
        self.cards = index["cards"]
        self.card = {c["id"]: c for c in self.cards}
        self.group_of = {c["id"]: (c["suit"] or "major") for c in self.cards}
        self.records = {}   # (sourceId, cardId) -> record
        self.methods = {}   # (sourceId, methodId) -> record
        for s in self.sources:
            for g in GROUPS:
                p = os.path.join(EXTRACTED, s, g + ".json")
                if os.path.exists(p):
                    for r in load(p)["cards"]:
                        self.records[(s, r["cardId"])] = r
            p = os.path.join(EXTRACTED, s, "methods.json")
            if os.path.exists(p):
                for m in load(p)["methods"]:
                    self.methods[(s, m["id"])] = m
        self.uncompared = sorted(
            d for d in os.listdir(EXTRACTED)
            if os.path.isdir(os.path.join(EXTRACTED, d)) and d not in self.src
            and not d.startswith("_"))

    def alias(self, s):
        return self.src[s]["alias"] if s in self.src else s

    def sources_for(self, card_id):
        return [s for s in self.sources if (s, card_id) in self.records]

    def unpolarized(self, s, card_id):
        return self.group_of[card_id] in self.src.get(s, {}).get("unpolarizedGroups", [])


def leaves(node, prefix=""):
    """记录里每个非空字符串的路径（列表下标从 1 起）。"""
    if isinstance(node, str):
        if node.strip():
            yield prefix, node
    elif isinstance(node, dict):
        for k, v in node.items():
            if k == "order":
                continue
            yield from leaves(v, prefix + "." + k if prefix else k)
    elif isinstance(node, list):
        for i, v in enumerate(node, 1):
            yield from leaves(v, prefix + "." + str(i) if prefix else str(i))


def card_leaves(rec):
    for f in CARD_FIELDS:
        yield from leaves(rec.get(f), f)


def method_leaves(m):
    for f in ("summary", "points", "spread"):
        if f in m:
            yield from leaves(m[f], f)


def resolve(node, path):
    if not path:
        return node
    for seg in path.split("."):
        if isinstance(node, list) and seg.isdigit():
            i = int(seg) - 1
            if not 0 <= i < len(node):
                return None
            node = node[i]
        elif isinstance(node, dict) and seg in node:
            node = node[seg]
        else:
            return None
    return node


def nonempty(v):
    return bool(v) and (not isinstance(v, str) or bool(v.strip()))


def covers(ref_path, leaf_path):
    return not ref_path or leaf_path == ref_path or leaf_path.startswith(ref_path + ".")


# ---------------------------------------------------------------- 引用

class Ref:
    def __init__(self, text, card_id=None):
        self.text = text
        m = REF_RE.match(text) if isinstance(text, str) else None
        self.ok = bool(m)
        if not m:
            return
        self.source, self.method, self.path = m.group(1), m.group(2), m.group(3) or ""
        self.card = card_id

    def target(self, data):
        if not self.ok:
            return None
        if self.method:
            m = data.methods.get((self.source, self.method))
            return None if m is None else resolve(m, self.path)
        if self.card is None or not self.path:
            return None
        rec = data.records.get((self.source, self.card))
        if rec is None or self.path.split(".")[0] not in CARD_FIELDS:
            return None
        return resolve(rec, self.path)


def item_refs(item):
    if "positions" in item:
        for p in item.get("positions") or []:
            yield from p.get("refs") or []
    else:
        yield from item.get("refs") or []


# ---------------------------------------------------------------- 校验

class Checker:
    def __init__(self, data):
        self.data = data
        self.errors = []
        self.warnings = []
        self.covered_cards = {}    # (src, card) -> set(ref_path)
        self.covered_methods = {}  # (src, method) -> set(ref_path)

    def err(self, where, msg):
        self.errors.append(f"{where}: {msg}")

    def warn(self, where, msg):
        self.warnings.append(f"{where}: {msg}")

    def check_ref(self, where, raw, card_id, allowed_sources, allow_method, allow_card):
        r = Ref(raw, card_id if allow_card else None)
        if not r.ok:
            self.err(where, f"引用格式不对：{raw!r}")
            return None
        if r.source not in self.data.src:
            self.err(where, f"不是参与比对的资料：{raw}")
            return None
        if allowed_sources is not None and r.source not in allowed_sources:
            self.err(where, f"资料不在 sourcesCompared 里：{raw}")
            return None
        if r.method and not allow_method:
            self.err(where, f"这里只能引用牌义记录：{raw}")
            return None
        if not r.method and not allow_card:
            self.err(where, f"这里只能引用方法记录（来源/方法id）：{raw}")
            return None
        if not nonempty(r.target(self.data)):
            self.err(where, f"引用指不到有内容的字段：{raw}")
            return None
        if r.method:
            self.covered_methods.setdefault((r.source, r.method), set()).add(r.path)
        else:
            self.covered_cards.setdefault((r.source, card_id), set()).add(r.path)
        return r

    def check_items(self, where, block, card_id, allowed, allow_method, allow_card, facets):
        if not isinstance(block, dict):
            self.err(where, "应为对象，含 agreements、complements、conflicts")
            return
        for k in block:
            if k not in ("agreements", "complements", "conflicts"):
                self.err(where, f"未知的键 {k}")
        for kind in ("agreements", "complements", "conflicts"):
            items = block.get(kind, [])
            if not isinstance(items, list):
                self.err(where, f"{kind} 应为数组")
                continue
            for i, it in enumerate(items, 1):
                w = f"{where}.{kind}[{i}]"
                if not isinstance(it, dict) or not isinstance(it.get("claim"), str) \
                        or not it["claim"].strip():
                    self.err(w, "缺少 claim")
                    continue
                if facets is not None:
                    if it.get("facet") not in facets:
                        self.err(w, f"facet 应为 {'/'.join(facets)} 之一，实际 {it.get('facet')!r}")
                srcs = set()
                if kind == "conflicts":
                    if it.get("kind") not in CONFLICT_KINDS:
                        self.err(w, f"kind 应为 {'/'.join(CONFLICT_KINDS)} 之一")
                    pos = it.get("positions")
                    if not isinstance(pos, list) or len(pos) < 2:
                        self.err(w, "冲突至少要有两个立场")
                        continue
                    for j, p in enumerate(pos, 1):
                        if not isinstance(p, dict) or not str(p.get("stance", "")).strip():
                            self.err(f"{w}.positions[{j}]", "缺少 stance")
                            continue
                        if not p.get("refs"):
                            self.err(f"{w}.positions[{j}]", "缺少 refs")
                        for raw in p.get("refs") or []:
                            r = self.check_ref(w, raw, card_id, allowed, allow_method, allow_card)
                            if r:
                                srcs.add(r.source)
                    if len(srcs) < 2:
                        self.err(w, "冲突的各立场来自同一份资料；资料内部的矛盾请记在 flags")
                else:
                    if not it.get("refs"):
                        self.err(w, "缺少 refs")
                        continue
                    for raw in it["refs"]:
                        r = self.check_ref(w, raw, card_id, allowed, allow_method, allow_card)
                        if r:
                            srcs.add(r.source)
                    if kind == "agreements" and len(srcs) < 2:
                        self.err(w, "「一致」至少要有两份资料")
                    if kind == "complements" and len(srcs) > 1:
                        self.err(w, "「互补」只能来自一份资料；多份资料都说的请放进 agreements")

    def check_excluded(self, where, entries, card_id, allowed, allow_method, allow_card):
        for i, e in enumerate(entries or [], 1):
            w = f"{where}.excluded[{i}]"
            if not isinstance(e, dict) or e.get("reason") not in EXCLUDE_REASONS:
                self.err(w, f"reason 应为 {'/'.join(EXCLUDE_REASONS)} 之一")
                continue
            self.check_ref(w, e.get("ref"), card_id, allowed, allow_method, allow_card)

    def check_flags(self, where, flags, card_id, allowed, allow_method, allow_card):
        for i, fl in enumerate(flags or [], 1):
            w = f"{where}.flags[{i}]"
            if not isinstance(fl, dict) or not str(fl.get("note", "")).strip() or not fl.get("refs"):
                self.err(w, "flags 每条需要 refs 和 note")
                continue
            for raw in fl["refs"]:
                r = Ref(raw, card_id if allow_card else None)
                if not r.ok or not nonempty(r.target(self.data)):
                    self.err(w, f"引用指不到有内容的字段：{raw!r}")

    def check_card_file(self, path):
        rel = relname(path)
        doc = load(path)
        seen = []
        for e in doc.get("entries", []):
            cid = e.get("cardId")
            w = f"{rel} · {cid}"
            if cid not in self.data.card:
                self.err(w, "不是 ID 表里的牌")
                continue
            seen.append(cid)
            expected = self.data.sources_for(cid)
            got = e.get("sourcesCompared")
            if not isinstance(got, list) or set(got) != set(expected):
                missing = sorted(set(expected) - set(got or []))
                extra = sorted(set(got or []) - set(expected))
                self.err(w, f"sourcesCompared 与有记录的资料不符（缺 {missing}，多 {extra}）")
                got = [s for s in (got or []) if s in expected]
            aspects = e.get("aspects", {})
            for a in aspects:
                if a not in ASPECTS:
                    self.err(w, f"未知的方面 {a}")
                    continue
                facets = CONTEXT_FACETS if a == "contexts" else \
                    CORR_FACETS if a == "correspondences" else None
                self.check_items(f"{w} · {a}", aspects[a], cid, got, False, True, facets)
            self.check_excluded(w, e.get("excluded"), cid, got, False, True)
            self.check_flags(w, e.get("flags"), cid, got, False, True)
        return seen

    def check_method_file(self, path):
        rel = relname(path)
        doc = load(path)
        dom = doc.get("domain")
        if dom not in DOMAINS:
            self.err(rel, f"domain 不对：{dom!r}")
        allowed = doc.get("sourcesCompared")
        if not isinstance(allowed, list) or set(allowed) != set(self.data.sources):
            self.err(rel, "sourcesCompared 应列出全部参与比对的资料")
            allowed = self.data.sources
        for i, t in enumerate(doc.get("topics", []), 1):
            w = f"{rel} · topics[{i}] {t.get('topic', '')}"
            if not str(t.get("topic", "")).strip():
                self.err(w, "缺少 topic")
            for raw in t.get("members", []) or []:
                r = Ref(raw)
                if not r.ok or not r.method or r.path or (r.source, r.method) not in self.data.methods:
                    self.err(w, f"members 应为整条方法引用（来源/方法id）：{raw!r}")
            self.check_items(w, {k: t[k] for k in ("agreements", "complements", "conflicts") if k in t},
                             None, allowed, True, False, None)
        self.check_excluded(rel, doc.get("excluded"), None, allowed, True, False)
        self.check_flags(rel, doc.get("flags"), None, allowed, True, False)
        return dom

    def coverage(self, card_ids, domains):
        for cid in card_ids:
            for s in self.data.sources_for(cid):
                paths = self.covered_cards.get((s, cid), set())
                for lp, _ in card_leaves(self.data.records[(s, cid)]):
                    if not any(covers(p, lp) for p in paths):
                        self.err(f"{cid}", f"{s}:{lp} 没有被任何说法或 excluded 引用")
        for (s, mid), m in self.data.methods.items():
            if m["domain"] not in domains:
                continue
            paths = self.covered_methods.get((s, mid), set())
            for lp, _ in method_leaves(m):
                if not any(covers(p, lp) for p in paths):
                    self.err(f"方法 {s}/{mid}（{m['domain']}）", f"{lp} 没有被任何说法或 excluded 引用")


def card_files():
    return sorted(glob.glob(os.path.join(COMPARED, "cards", "*.json")))


def method_files():
    return sorted(glob.glob(os.path.join(COMPARED, "methods", "*.json")))


def cmd_check(paths):
    data = Data()
    ck = Checker(data)
    full = not paths
    if full:
        paths = card_files() + method_files()
    cards, domains = [], set()
    for p in paths:
        p = os.path.abspath(p)
        try:
            if os.sep + "methods" + os.sep in p:
                domains.add(ck.check_method_file(p))
            else:
                cards += ck.check_card_file(p)
        except (ValueError, OSError) as e:
            ck.err(relname(p), f"无法读取：{e}")
    dup = sorted({c for c in cards if cards.count(c) > 1})
    for c in dup:
        ck.err(c, "在比对结果里出现了不止一次")
    if full:
        for c in data.cards:
            if c["id"] not in cards:
                ck.err(c["id"], "没有比对条目")
        domains = set(DOMAINS)
    ck.coverage(sorted(set(cards)), domains)
    for d in data.uncompared:
        ck.warn(d, "references/extracted/ 下有这份资料，但还没有加入 sources.json 参与比对")
    for w in ck.warnings:
        print("提醒  " + w)
    for e in ck.errors:
        print("错误  " + e)
    print(f"检查 {len(paths)} 个文件、{len(set(cards))} 张牌、领域 {sorted(domains) if not full else '全部'}；"
          f"错误 {len(ck.errors)} 处。")
    return 1 if ck.errors else 0


# ---------------------------------------------------------------- 输入块

CARD_CHUNKS = {
    "major-a": lambda c: c["arcana"] == "major" and c["number"] <= 10,
    "major-b": lambda c: c["arcana"] == "major" and c["number"] > 10,
    "wands": lambda c: c["suit"] == "wands",
    "cups": lambda c: c["suit"] == "cups",
    "swords": lambda c: c["suit"] == "swords",
    "pentacles": lambda c: c["suit"] == "pentacles",
}


def card_title(data, cid):
    c = data.card[cid]
    return f"{c['nameZh']}（{c['nameEn']}，{cid}）"


def record_lines(data, s, cid, with_ref=True):
    rec = data.records[(s, cid)]
    head = f"#### {data.alias(s)}（{s}）· {rec['completeness']} · 资料称「{rec['sourceName']}」"
    if data.unpolarized(s, cid):
        head += " · 小牌不分正逆位"
    out = [head]
    for lp, text in card_leaves(rec):
        out.append(f"- `{s}:{lp}` {text}" if with_ref else f"- {FIELD_ZH[lp.split('.')[0]]} {text}")
    return out


def cmd_bundle(outdir):
    data = Data()
    os.makedirs(outdir, exist_ok=True)
    for name, pred in CARD_CHUNKS.items():
        lines = []
        for c in data.cards:
            if not pred(c):
                continue
            lines.append(f"## {card_title(data, c['id'])}")
            srcs = data.sources_for(c["id"])
            lines.append("有记录的资料：" + "、".join(srcs))
            for s in srcs:
                lines += record_lines(data, s, c["id"])
            lines.append("")
        dump_text(os.path.join(outdir, f"cards-{name}.md"), "\n".join(lines) + "\n")
    for d in DOMAINS:
        lines = []
        for (s, mid), m in data.methods.items():
            if m["domain"] != d:
                continue
            lines.append(f"## `{s}/{mid}` {data.alias(s)} · {m['title']}")
            for lp, text in method_leaves(m):
                lines.append(f"- `{s}/{mid}:{lp}` {text}")
            lines.append("")
        if lines:
            dump_text(os.path.join(outdir, f"methods-{d}.md"), "\n".join(lines) + "\n")
    for f in sorted(os.listdir(outdir)):
        print(f, os.path.getsize(os.path.join(outdir, f)))
    return 0


# ---------------------------------------------------------------- 渲染

def ref_label(data, raw, card_id=None):
    r = Ref(raw, card_id)
    if not r.ok:
        return raw
    if r.method:
        return f"{data.alias(r.source)} {r.method}" + (f" {r.path}" if r.path else "")
    tag = f"{data.alias(r.source)} {FIELD_ZH.get(r.path.split('.')[0], '')}{r.path[len(r.path.split('.')[0]):]}"
    if card_id and data.unpolarized(r.source, card_id) and r.path.startswith("upright"):
        tag += "（不分正逆）"
    v = r.target(data)
    if isinstance(v, str) and v.startswith("整理者评注"):
        tag += "（整理者评注）"
    return tag


def ref_text(data, raw, card_id=None):
    v = Ref(raw, card_id).target(data)
    if isinstance(v, str):
        return v
    return "；".join(t for _, t in leaves(v)) if v is not None else "（指不到）"


def render_items(data, block, card_id, facet=False):
    out = []
    for it in block.get("agreements", []):
        f = f"〔{FACET_ZH.get(it.get('facet'), it.get('facet'))}〕" if facet and it.get("facet") else ""
        srcs = "；".join(ref_label(data, r, card_id) for r in it["refs"])
        out.append(f"- 一致{f}：{it['claim']}　〔{srcs}〕" + (f"　注：{it['note']}" if it.get("note") else ""))
    for it in block.get("complements", []):
        f = f"〔{FACET_ZH.get(it.get('facet'), it.get('facet'))}〕" if facet and it.get("facet") else ""
        srcs = "；".join(ref_label(data, r, card_id) for r in it["refs"])
        out.append(f"- 互补{f}：{it['claim']}　〔{srcs}〕" + (f"　注：{it['note']}" if it.get("note") else ""))
    for it in block.get("conflicts", []):
        f = f"〔{FACET_ZH.get(it.get('facet'), it.get('facet'))}〕" if facet and it.get("facet") else ""
        out.append(f"- **冲突**{f}（{KIND_ZH.get(it.get('kind'), it.get('kind'))}）：{it['claim']}"
                   + (f"　注：{it['note']}" if it.get("note") else ""))
        for p in it["positions"]:
            srcs = "；".join(ref_label(data, r, card_id) for r in p["refs"])
            texts = " / ".join(ref_text(data, r, card_id) for r in p["refs"])
            out.append(f"    - {p['stance']}　〔{srcs}〕")
            out.append(f"      > {texts}")
    return out


def coverage_cell(data, s, cid):
    rec = data.records.get((s, cid))
    if rec is None:
        return "—"
    up = len([x for x in rec["upright"] if x.strip()])
    rv = len([x for x in rec["reversed"] if x.strip()])
    cell = {"full": "完整", "partial": "节选", "mention": "提及"}[rec["completeness"]]
    pol = f"正{up}" if data.unpolarized(s, cid) else f"正{up}/逆{rv}"
    if data.unpolarized(s, cid):
        pol = f"不分正逆{up}"
    return f"{cell} {pol}"


def cmd_render():
    data = Data()
    vdir = os.path.join(COMPARED, "views")
    conflicts = []
    stats = {}
    flags_all = []
    for path in card_files():
        doc = load(path)
        name = os.path.splitext(os.path.basename(path))[0]
        lines = [f"# 单牌并排比对 · {name}", "",
                 "由 `scripts/compare_sources.py render` 从 `references/compared/cards/"
                 f"{name}.json` 生成，不要手工编辑。来源简称见 `references/compared/README.md`。", ""]
        for e in doc["entries"]:
            cid = e["cardId"]
            lines.append(f"## {card_title(data, cid)}")
            lines.append("")
            lines.append("| " + " | ".join(data.alias(s) for s in data.sources) + " |")
            lines.append("|" + "---|" * len(data.sources))
            lines.append("| " + " | ".join(coverage_cell(data, s, cid) for s in data.sources) + " |")
            lines.append("")
            if e.get("note"):
                lines += [f"说明：{e['note']}", ""]
            st = stats.setdefault(cid, [0, 0, 0])
            for a in ASPECTS:
                block = e.get("aspects", {}).get(a)
                if not block or not any(block.get(k) for k in ("agreements", "complements", "conflicts")):
                    continue
                st[0] += len(block.get("agreements", []))
                st[1] += len(block.get("complements", []))
                st[2] += len(block.get("conflicts", []))
                lines.append(f"**{ASPECT_ZH[a]}**")
                lines.append("")
                lines += render_items(data, block, cid, facet=a in ("contexts", "correspondences"))
                lines.append("")
                for it in block.get("conflicts", []):
                    conflicts.append((name, cid, a, it))
            if e.get("flags"):
                lines.append("**记录存疑**")
                lines.append("")
                for fl in e["flags"]:
                    lines.append(f"- {fl['note']}　〔{'；'.join(ref_label(data, r, cid) for r in fl['refs'])}〕")
                    flags_all.append((card_title(data, cid), fl, cid))
                lines.append("")
            lines.append("<details><summary>各份资料的提取记录</summary>")
            lines.append("")
            for s in data.sources_for(cid):
                lines += record_lines(data, s, cid)
            lines += ["", "</details>", ""]
        dump_text(os.path.join(vdir, f"cards-{name}.md"), "\n".join(lines))

    # 方法
    mlines = ["# 解牌方法并排比对", "",
              "由 `scripts/compare_sources.py render` 从 `references/compared/methods/*.json` 生成，不要手工编辑。", ""]
    for path in method_files():
        doc = load(path)
        d = doc["domain"]
        mlines += [f"## {DOMAIN_ZH[d]}（{d}）", ""]
        if doc.get("note"):
            mlines += [doc["note"], ""]
        for t in doc.get("topics", []):
            mlines += [f"### {t['topic']}", ""]
            if t.get("members"):
                mlines.append("涉及：" + "；".join(ref_label(data, r) + "「" + data.methods[(Ref(r).source, Ref(r).method)]["title"] + "」"
                                                for r in t["members"]))
                mlines.append("")
            if t.get("note"):
                mlines += [t["note"], ""]
            mlines += render_items(data, t, None)
            mlines.append("")
            for it in t.get("conflicts", []):
                conflicts.append(("methods", d, t["topic"], it))
        for fl in doc.get("flags", []):
            flags_all.append((DOMAIN_ZH[d], fl, None))
    dump_text(os.path.join(vdir, "methods.md"), "\n".join(mlines))

    # 冲突索引
    clines = ["# 冲突索引", "", "全部被判为「冲突」的条目，由脚本汇总。给负责人的分析见 `references/compared/SUMMARY.md`。", ""]
    for name, key, a, it in conflicts:
        title = card_title(data, key) + " · " + ASPECT_ZH[a] if name != "methods" else f"{DOMAIN_ZH[key]} · {a}"
        cid = key if name != "methods" else None
        clines.append(f"## {title}")
        clines.append("")
        clines += render_items(data, {"conflicts": [it]}, cid, facet=True)
        clines.append("")
    dump_text(os.path.join(vdir, "conflicts.md"), "\n".join(clines))

    # 存疑记录
    flines = ["# 比对中发现的存疑记录", "", "比对时发现的提取记录本身的问题，记录未改动。", ""]
    for where, fl, cid in flags_all:
        flines.append(f"- {where}：{fl['note']}")
        for r in fl["refs"]:
            flines.append(f"    - {ref_label(data, r, cid)}：{ref_text(data, r, cid)}")
    dump_text(os.path.join(vdir, "flags.md"), "\n".join(flines) + "\n")

    # 覆盖总表
    olines = ["# 覆盖总表", "",
              "每格是这份资料对这张牌的完整程度和正逆位要点条数；右侧是比对得出的一致、互补、冲突条数。", "",
              "| 牌 | " + " | ".join(data.alias(s) for s in data.sources) + " | 一致 | 互补 | 冲突 |",
              "|---|" + "---|" * (len(data.sources) + 3)]
    for c in data.cards:
        st = stats.get(c["id"], ["", "", ""])
        olines.append(f"| {c['nameZh']} | " + " | ".join(coverage_cell(data, s, c["id"]) for s in data.sources)
                      + f" | {st[0]} | {st[1]} | {st[2]} |")
    dump_text(os.path.join(vdir, "coverage.md"), "\n".join(olines) + "\n")

    # 对应关系并排（直接取提取记录的 correspondences，不经比对者归类）
    keys = []
    for (s, cid), rec in data.records.items():
        for k in rec["correspondences"]:
            if k not in keys:
                keys.append(k)
    rlines = ["# 对应关系并排", "",
              "直接列出各份资料提取记录里的 `correspondences`，未经归类，便于核对元素、占星、数字等对应。"
              "没有写对应关系的资料不列。", ""]
    for k in keys:
        rlines += [f"## {FACET_ZH.get(k, k)}（{k}）", "", "| 牌 | 资料 | 说法 |", "|---|---|---|"]
        for c in data.cards:
            for s in data.sources:
                rec = data.records.get((s, c["id"]))
                v = rec and rec["correspondences"].get(k)
                if v:
                    rlines.append(f"| {c['nameZh']} | {data.alias(s)} | {v.replace('|', '／')} |")
        rlines.append("")
    dump_text(os.path.join(vdir, "correspondences.md"), "\n".join(rlines))
    print(f"已生成 views/：冲突 {len(conflicts)} 条，存疑 {len(flags_all)} 条。")
    return 0


def cmd_merge():
    """把 cards/_parts/*.json 的条目按 ID 表顺序并入 cards/<分组>.json，成功后删除 _parts/。"""
    data = Data()
    pdir = os.path.join(COMPARED, "cards", "_parts")
    parts = sorted(glob.glob(os.path.join(pdir, "*.json")))
    entries = {}
    for p in parts + card_files():
        for e in load(p).get("entries", []):
            if e["cardId"] in entries and p in parts:
                print(f"错误  {e['cardId']} 在多个文件里出现：{relname(p)}")
                return 1
            entries.setdefault(e["cardId"], e)
    for g in GROUPS:
        out = [entries[c["id"]] for c in data.cards if data.group_of[c["id"]] == g and c["id"] in entries]
        if out:
            path = os.path.join(COMPARED, "cards", g + ".json")
            dump_text(path, json.dumps({"group": g, "entries": out}, ensure_ascii=False, indent=2) + "\n")
            print(f"{g}.json：{len(out)} 张")
    for p in parts:
        os.remove(p)
    if os.path.isdir(pdir) and not os.listdir(pdir):
        os.rmdir(pdir)
    return 0


def main(argv):
    if not argv:
        print(__doc__)
        return 1
    if argv[0] == "merge":
        return cmd_merge()
    if argv[0] == "bundle" and len(argv) == 2:
        return cmd_bundle(argv[1])
    if argv[0] == "check":
        return cmd_check(argv[1:])
    if argv[0] == "render":
        return cmd_render()
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
