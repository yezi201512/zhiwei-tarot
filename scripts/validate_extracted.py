"""校验 references/extracted/<sourceId>/ 下的逐源提取记录。

用法：
    python -I scripts/validate_extracted.py <sourceId> [--max-ratio 0.45] [相对路径 ...]

不给路径时检查该资料目录下的全部 *.json（不含 _parts/）。
每个文件可以含 cards 数组、methods 数组，或两者都有。
检查内容：JSON 可解析、字段齐全、牌 ID 合法、定位在资料范围内、同一文件内没有重复记录，
以及提取文字与原始文本的连续重合不超过上限（防止照抄）。
文件名是 major / wands / cups / swords / pentacles 时，还检查牌是否属于该分组。
每次都会报告提取文字占原文的比例；给了 --max-ratio 时，单条记录的文字量超过
它所定位的那段原文的这个比例就算错误（只适合一条记录独占一段原文的资料）。
退出码 0 表示通过，1 表示有错误。
"""
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARD_FIELDS = {
    "cardId", "sourceName", "locator", "completeness", "imagery", "core",
    "upright", "reversed", "contexts", "correspondences", "relations", "distinctive",
}
METHOD_FIELDS = {"id", "domain", "title", "locator", "summary", "points"}
DOMAINS = {
    "meaning-theory", "deck-structure", "major-arcana", "suits-elements", "numerology",
    "court-cards", "reversals", "combinations", "spreads", "question", "timing",
    "reading-process", "practice", "other",
}
GROUPS = {"major", "wands", "cups", "swords", "pentacles"}
MAX_OVERLAP = 24  # 提取文字与原文连续重合的字数上限


def load(path):
    with io.open(path, encoding="utf-8") as f:
        return json.load(f)


def strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for v in node.values():
            yield from strings(v)
    elif isinstance(node, list):
        for v in node:
            yield from strings(v)


SKIP_KEYS = {"cardId", "id", "domain", "type", "completeness"}


def content(node):
    """记录里实际写下的文字，不含 ID 和枚举值。"""
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for k, v in node.items():
            if k not in SKIP_KEYS:
                yield from content(v)
    elif isinstance(node, list):
        for v in node:
            yield from content(v)


def squash(text):
    return re.sub(r"[\s　]+", "", text)


def load_raw(source):
    path = os.path.join(ROOT, "references", "extracted-raw", source + ".txt")
    with io.open(path, encoding="utf-8") as f:
        text = f.read()
    pages = re.findall(r"^=== PAGE (\d+) ===$", text, re.M)
    limits = ("page", int(pages[-1])) if pages else ("line", text.count("\n") + 1)
    if pages:
        chunks = re.split(r"^=== PAGE \d+ ===$", text, flags=re.M)[1:]
        sizes = {int(n): len(squash(c)) for n, c in zip(pages, chunks)}
    else:
        sizes = {i + 1: len(squash(l.split("|", 1)[-1])) for i, l in enumerate(text.splitlines())}
    raw = squash(re.sub(r"^(=== PAGE \d+ ===|\d{4}\| ?)", "", text, flags=re.M))
    width = MAX_OVERLAP + 1
    grams = {raw[i:i + width] for i in range(len(raw) - width + 1)}
    return limits, raw, grams, sizes


def copied_run(text, raw, grams):
    """返回 text 中超过上限、在原文里连续出现的第一段文字；没有则返回空串。"""
    width = MAX_OVERLAP + 1
    for i in range(len(text) - width + 1):
        if text[i:i + width] in grams:
            j = i + width
            while j < len(text) and text[i:j + 1] in raw:
                j += 1
            return text[i:j]
    return ""


def check_locator(loc, limits, where, errors):
    kind, top = limits
    if not isinstance(loc, dict) or loc.get("type") != kind:
        errors.append(f"{where}: locator.type 应为 {kind}")
        return
    a, b = loc.get("from"), loc.get("to")
    if not (isinstance(a, int) and isinstance(b, int) and 1 <= a <= b <= top):
        errors.append(f"{where}: locator 起止 {a}–{b} 不在 1–{top} 范围内")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    argv = sys.argv[1:]
    max_ratio = None
    if "--max-ratio" in argv:
        i = argv.index("--max-ratio")
        max_ratio = float(argv[i + 1])
        del argv[i:i + 2]
    source = argv[0]
    folder = os.path.join(ROOT, "references", "extracted", source)
    index = load(os.path.join(ROOT, "src", "data", "cards", "card-index.json"))
    group_of = {c["id"]: (c["suit"] or "major") for c in index["cards"]}
    limits, raw, grams, sizes = load_raw(source)

    names = argv[1:] or sorted(n for n in os.listdir(folder) if n.endswith(".json"))
    errors, cards_total, methods_total, written = [], 0, 0, 0
    for name in names:
        try:
            data = load(os.path.join(folder, name))
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{name}: 无法读取或解析：{exc}")
            continue
        if data.get("sourceId") != source:
            errors.append(f"{name}: sourceId 应为 {source}")
        cards, methods = data.get("cards", []), data.get("methods", [])
        if not isinstance(cards, list) or not isinstance(methods, list):
            errors.append(f"{name}: cards 与 methods 必须是数组")
            continue
        group = os.path.basename(name)[:-5]
        seen = set()
        for c in cards:
            cid = c.get("cardId")
            where = f"{name}#{cid}"
            if set(c) != CARD_FIELDS:
                diff = sorted(set(c) ^ CARD_FIELDS)
                errors.append(f"{where}: 字段与规定不一致，差异 {diff}")
            if cid not in group_of:
                errors.append(f"{where}: cardId 不在 ID 表中")
            elif group in GROUPS and group_of[cid] != group:
                errors.append(f"{where}: 这张牌属于 {group_of[cid]}.json")
            if cid in seen:
                errors.append(f"{where}: 同一张牌出现多条记录")
            seen.add(cid)
            if c.get("completeness") not in ("full", "partial", "mention"):
                errors.append(f"{where}: completeness 取值无效")
            check_locator(c.get("locator"), limits, where, errors)
        ids = set()
        for m in methods:
            mid = m.get("id")
            where = f"{name}#{mid}"
            missing = METHOD_FIELDS - set(m)
            extra = set(m) - METHOD_FIELDS - {"spread"}
            if missing or extra:
                errors.append(f"{where}: 缺少字段 {sorted(missing)}，多出字段 {sorted(extra)}")
            if not isinstance(mid, str) or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", mid):
                errors.append(f"{where}: id 应为小写字母、数字和连字符")
            if m.get("domain") not in DOMAINS:
                errors.append(f"{where}: domain 不在允许的取值内")
            if mid in ids:
                errors.append(f"{where}: id 重复")
            ids.add(mid)
            check_locator(m.get("locator"), limits, where, errors)
        for r in cards + methods:
            where = f"{name}#{r.get('cardId') or r.get('id')}"
            for s in strings(r):
                hit = copied_run(squash(s), raw, grams)
                if hit:
                    errors.append(f"{where}: 与原文连续重合 {len(hit)} 字（上限 {MAX_OVERLAP}）：{hit[:40]}")
            size = sum(len(squash(s)) for s in content(r))
            written += size
            loc = r.get("locator") or {}
            if max_ratio and isinstance(loc.get("from"), int) and isinstance(loc.get("to"), int):
                span = sum(sizes.get(n, 0) for n in range(loc["from"], loc["to"] + 1))
                if span and size > 200 and size > span * max_ratio:
                    errors.append(f"{where}: 记录 {size} 字，占所定位原文 {span} 字的 {size * 100 // span}%（上限 {int(max_ratio * 100)}%）")
        cards_total += len(cards)
        methods_total += len(methods)

    print(f"{source}: {len(names)} 个文件，{cards_total} 条牌义，{methods_total} 条方法；"
          f"提取 {written} 字，原文 {len(raw)} 字，占 {written * 100 // len(raw)}%")
    for e in errors:
        print("  错误:", e)
    print("通过" if not errors else f"共 {len(errors)} 处错误")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
