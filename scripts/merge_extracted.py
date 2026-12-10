"""把 references/extracted/<sourceId>/_parts/*.json 合并成按分组存放的正式文件。

用法：
    python -I scripts/merge_extracted.py <sourceId>

牌义按 ID 表的顺序写入 major.json、wands.json、cups.json、swords.json、pentacles.json，
方法按分段文件名的顺序写入 methods.json。没有记录的分组不生成文件。
同一张牌或同一个方法 id 出现在多个分段里时报错并且不写任何文件。
最后列出这份资料没有覆盖到的牌。
"""
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GROUPS = ["major", "wands", "cups", "swords", "pentacles"]


def load(path):
    with io.open(path, encoding="utf-8") as f:
        return json.load(f)


def dump(path, data):
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 1
    source = sys.argv[1]
    folder = os.path.join(ROOT, "references", "extracted", source)
    parts_dir = os.path.join(folder, "_parts")
    index = load(os.path.join(ROOT, "src", "data", "cards", "card-index.json"))
    order = {c["id"]: i for i, c in enumerate(index["cards"])}
    group_of = {c["id"]: (c["suit"] or "major") for c in index["cards"]}
    name_of = {c["id"]: c["nameZh"] for c in index["cards"]}

    cards, methods, errors = {}, {}, []
    for name in sorted(n for n in os.listdir(parts_dir) if n.endswith(".json")):
        data = load(os.path.join(parts_dir, name))
        for c in data.get("cards", []):
            cid = c["cardId"]
            if cid in cards:
                errors.append(f"{cid} 同时出现在 {cards[cid][0]} 和 {name}")
            cards[cid] = (name, c)
        for m in data.get("methods", []):
            if m["id"] in methods:
                errors.append(f"方法 {m['id']} 同时出现在 {methods[m['id']][0]} 和 {name}")
            methods[m["id"]] = (name, m)
    if errors:
        for e in errors:
            print("错误:", e)
        return 1

    for group in GROUPS:
        records = sorted(
            (c for _, c in cards.values() if group_of[c["cardId"]] == group),
            key=lambda c: order[c["cardId"]],
        )
        if records:
            dump(os.path.join(folder, group + ".json"), {"sourceId": source, "group": group, "cards": records})
        print(f"{group}: {len(records)} 张")
    if methods:
        dump(os.path.join(folder, "methods.json"), {"sourceId": source, "methods": [m for _, m in methods.values()]})
    print(f"methods: {len(methods)} 条")
    missing = [name_of[cid] for cid in order if cid not in cards]
    print(f"未覆盖 {len(missing)} 张：" + "、".join(missing))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
