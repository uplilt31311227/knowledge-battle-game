"""由「品牌經營」repo 已覆核的字音字形資料，產生每課一份快問快答 CSV（20 題）。

用法：uv run --no-project --with pypinyin python tools/build_zixing_bank.py <品牌經營 repo 路徑>

每課組成：字音 10、字形 6、改錯 4。讀音依 88 年《國語一字多音審訂表》；
誘答若是該字的另一個讀音（審訂表或現行字典任一收錄）一律排除。
"""
import collections
import glob
import json
import os
import random
import re
import sys

from pypinyin import Style, pinyin

from bank_common import lesson_paths, show, write_csv

BRAND = sys.argv[1].replace("\\", "/")
HANDOUT = BRAND + "/src/teaching/templates/handout/"
DATA88 = BRAND + "/tools/shending88/data/"
N_SOUND, N_SHAPE, N_FIX = 10, 6, 4
TONES = "ˊˇˋ"
SKIP = {("8上-02-古詩選", "脈"), ("3-05-散戲", "楞")}   # 課本讀音與 88 年審訂表不同，不出題
BAN = {("嗜", "噬")}      # （正解, 誘答）：誘答代入也勉強說得通
SWAP = [("ㄓ", "ㄗ"), ("ㄔ", "ㄘ"), ("ㄕ", "ㄙ"), ("ㄋ", "ㄌ"), ("ㄈ", "ㄏ"), ("ㄅ", "ㄆ"), ("ㄉ", "ㄊ"),
        ("ㄍ", "ㄎ"), ("ㄐ", "ㄑ"), ("ㄑ", "ㄒ"), ("ㄓ", "ㄔ"), ("ㄗ", "ㄘ"), ("ㄣ", "ㄥ"), ("ㄢ", "ㄤ"),
        ("ㄛ", "ㄨㄛ"), ("ㄟ", "ㄞ"), ("ㄡ", "ㄠ"), ("ㄜ", "ㄛ"), ("ㄝ", "ㄚ"), ("ㄧ", "ㄩ"), ("ㄨ", "ㄩ"), ("ㄜ", "ㄚ"), ("ㄧㄠ", "ㄠ"), ("ㄨㄟ", "ㄟ")]

readings = collections.defaultdict(set)      # 字 → 所有合法讀音
for row in json.load(open(DATA88 + "table88.json", encoding="utf8")):
    readings[row["char"]] |= {r["zy"] for r in row["readings"]}
for zy, chars in json.load(open(DATA88 + "app88.json", encoding="utf8")).items():
    for ch in chars:
        readings[ch].add(zy)


def base(zy):
    return zy.strip("˙ˊˇˋ")


def tone(zy):
    return zy[-1] if zy[-1] in TONES else ""


REAL = {z for s in readings.values() for z in s}          # 實際存在的音節（含聲調）
REAL_BASE = {base(z) for z in REAL}


def legal(ch):
    """審訂表＋現行字典（pypinyin 多音）的所有讀音。"""
    extra = {z for z in pinyin(ch, style=Style.BOPOMOFO, heteronym=True)[0]}
    return readings[ch] | extra


def swaps(b):
    out = []
    for x, y in SWAP:
        for p, q in ((x, y), (y, x)):
            if p in b:
                c = b.replace(p, q, 1)
                if c != b and c in REAL_BASE:
                    out.append(c)
    return out


def sound_options(ch, ans, kin, rng):
    """誘答來源依序：形近字讀音（受偏旁誤導）、聲調錯、聲母韻母混淆。"""
    ban = legal(ch) | {ans}
    b, t = base(ans), tone(ans)
    near = [z for z in kin if z not in ban and base(z)]
    tones = [b + x for x in ("", "ˊ", "ˇ", "ˋ") if b + x not in ban]
    conf = [c + t for c in swaps(b) if c + t not in ban]
    for lst in (near, tones, conf):
        rng.shuffle(lst)
    # 真實存在的音節優先，避免一眼看出是假音
    tones.sort(key=lambda z: z not in REAL)
    conf.sort(key=lambda z: z not in REAL)
    picked = []
    for z in near[:1] + tones[:1] + conf[:1] + tones[1:2] + near[1:] + conf[1:] + tones[2:]:
        if z not in picked:
            picked.append(z)
        if len(picked) == 3:
            return picked
    return None      # 多音字排除後不夠三個，換下一個字


def plain(s):
    return re.sub(r"<[^>]+>", "", s).strip()


LESSONS = []
for mod, stage in (("國中成語字形練習", "國中"), ("高中成語字形練習", "高中")):
    for p in sorted(glob.glob(HANDOUT + mod + "/*/zixing.json")):
        folder = os.path.basename(os.path.dirname(p))
        LESSONS.append((stage, folder, json.load(open(p, encoding="utf8"))))

by_zy = collections.defaultdict(list)     # 讀音 → 全題庫出現過的字，供同音誘答
known = collections.Counter()             # 講義點名過的易錯字
freq = collections.Counter()
for _, _, d in LESSONS:
    for g in d["shape"] + d["homo"]:
        for r in g["rows"]:
            by_zy[r["py"]].append(r["zi"])
            known[r["zi"]] += 1
    for r in d["sound"]:
        by_zy[r["py"]].append(r["zi"])
        known[r["zi"]] += 1
    for f in d["exam"]["fix"]:
        freq.update(f["sent"])


def build(folder, d):
    rng = random.Random(folder)
    ex = d["exam"]
    groups = [[(r["zi"], r["py"]) for r in g["rows"]] for g in d["shape"] + d["homo"]]
    shape_groups = [[(r["zi"], r["py"]) for r in g["rows"]] for g in d["shape"]]

    fixes = [f for f in ex["fix"] if f["sent"].count(f["wrong"]) == 1]
    fixes = sorted(fixes, key=lambda f: len(f["sent"]))[:N_FIX]
    used = {c for f in fixes for c in (f["wrong"], f["right"])}

    shapes = [x for x in ex["fill_shape"] if len(x["ans"]) == 1]
    shapes.sort(key=lambda x: (x["ans"] in used, len(x["word"])))
    shapes = shapes[:N_SHAPE]
    used |= {x["ans"] for x in shapes}

    cand, seen = [], set()
    for word, zy in [(plain(x["word"]), x["ans"]) for x in ex["fill_sound"]] + \
                    [(plain(x["word"]), x["py"]) for x in d["sound"]]:
        m = re.findall(r"「(.)」", word)
        if len(m) != 1 or word.count("「") != 1 or " " in zy or len(word) > 14:
            continue
        if m[0] in seen or (folder, m[0]) in SKIP:
            continue
        seen.add(m[0])
        cand.append((m[0], word, zy))
    # 字音題會印出國字，避開同卷字形／改錯的答案字，以免送分
    cand.sort(key=lambda c: c[0] in used)

    out = []
    for ch, word, zy in cand:
        if len(out) == N_SOUND:
            break
        if readings[ch] and zy not in readings[ch]:
            print(f"  ⚠ {folder} {word} {zy} 不在審訂表 {readings[ch]}（通假音可，其餘請查）")
        kin = sorted({z for g in shape_groups if ch in [c for c, _ in g] for c, z in g if c != ch})
        opts = sound_options(ch, zy, kin, rng)
        if opts:
            out.append(("字音", f"【字音】{word}", zy, opts))
    for x in shapes:
        zy = re.search(r"「([^」]+)」", x["word"])[1]
        kin = [c for g in groups if x["ans"] in [c for c, _ in g] for c, _ in g]
        rest = [c for c in by_zy[zy]] + [c for t in ("", "ˊ", "ˇ", "ˋ") for c in by_zy[base(zy) + t]]
        rng.shuffle(kin)
        opts = []
        for c in kin + rest + [c for c, _ in sum(groups, [])]:
            if c != x["ans"] and c not in opts and (x["ans"], c) not in BAN:
                opts.append(c)
            if len(opts) == 3:
                break
        out.append(("字形", f"【字形】{plain(x['word'])}", x["ans"], opts))
    for f in fixes:
        s = plain(f["sent"])
        pool = [c for c in dict.fromkeys(s) if "一" <= c <= "鿿" and c != f["wrong"] and s.count(c) == 1]
        pool.sort(key=lambda c: (-min(known[c], 1), freq[c]))
        out.append(("改錯", f"【找錯字】{s}", f["wrong"], pool[:3]))

    # 三種題型穿插，節奏才不會單調
    kinds = {k: [o for o in out if o[0] == k] for k in ("字音", "字形", "改錯")}
    for v in kinds.values():
        rng.shuffle(v)
    order = []
    while any(kinds.values()):
        for k in ("字音", "字形", "字音", "改錯"):
            if kinds[k]:
                order.append(kinds[k].pop())
    return [(q, a, opts) for _, q, a, opts in order]


total = 0
for stage, folder, d in LESSONS:
    rows = build(folder, d)
    if len(rows) != N_SOUND + N_SHAPE + N_FIX:
        print(f"  ⚠ {folder} 只有 {len(rows)} 題")
    write_csv(lesson_paths(stage, folder, "字音字形"), f"{show(folder)} 字音字形", rows, 15)
    total += len(rows)
print(f"{len(LESSONS)} 課，{total} 題")
