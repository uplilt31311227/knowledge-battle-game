"""由 tools/bank_src/國學課文/*.json 產生每課一份「國學常識＋課文內容」快問快答 CSV（12 題）。

用法：uv run --no-project python tools/build_guoxue_bank.py [--check] [課次資料夾名…]
--check 只做機檢、不寫檔。有任何錯誤時不輸出該課並以非零結束。
"""
import glob
import json
import os
import re
import sys

from bank_common import lesson_paths, show, write_csv

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bank_src", "國學課文")
MAX_Q, MAX_OPT = 30, 12
PUNCT = re.compile(r"[「」『』〈〉《》，、。？！：；·\s]")


def check(name, items):
    errs = []
    if len(items) != 12 or sum(i.get("k") == "國學" for i in items) != 5 or sum(i.get("k") == "課文" for i in items) != 7:
        errs.append("須為國學 5 題＋課文 7 題")
    longest = 0
    stems = [PUNCT.sub("", i["q"]) for i in items]
    if len(set(stems)) != len(stems):
        errs.append("題幹重複")
    for n, i in enumerate(items, 1):
        q, a, w = i["q"], i["a"], i["w"]
        opts = [a, *w]
        if len(q) > MAX_Q:
            errs.append(f"{n} 題幹 {len(q)} 字 > {MAX_Q}：{q}")
        if len(w) != 3 or len(set(opts)) != 4 or not all(opts):
            errs.append(f"{n} 選項須為四個不重複：{opts}")
        for o in opts:
            if len(o) > MAX_OPT:
                errs.append(f"{n} 選項 {len(o)} 字 > {MAX_OPT}：{o}")
            if re.search("以上皆|皆是|皆非", o):
                errs.append(f"{n} 不用『以上皆是／非』：{o}")
        if max(map(len, opts)) - min(map(len, opts)) > 5:
            errs.append(f"{n} 選項長短差超過 5 字：{opts}")
        if len(a) > max(map(len, w)):
            longest += 1
        if PUNCT.sub("", a) in stems[n - 1]:
            errs.append(f"{n} 題幹直接出現答案：{q} → {a}")
        for m, s in enumerate(stems, 1):
            if m != n and len(PUNCT.sub("", a)) >= 3 and PUNCT.sub("", a) in s:
                errs.append(f"{n} 的答案「{a}」印在第 {m} 題題幹")
        if not i.get("e"):
            errs.append(f"{n} 缺 e（解析／依據）")
    if longest > 4:
        errs.append(f"正解獨長 {longest} 題（上限 4）")
    return errs


def interleave(items):
    """國學與課文穿插，兩類都保持撰寫順序（先易後難）。"""
    g = [i for i in items if i["k"] == "國學"]
    t = [i for i in items if i["k"] == "課文"]
    out = []
    while g or t:
        if t:
            out.append(t.pop(0))
        if g:
            out.append(g.pop(0))
    return out


def main():
    only_check = "--check" in sys.argv
    want = [a for a in sys.argv[1:] if not a.startswith("--")]
    bad = done = 0
    for p in sorted(glob.glob(SRC + "/*.json")):
        name = os.path.basename(p)[:-5]
        if want and name not in want:
            continue
        items = json.load(open(p, encoding="utf8"))
        errs = check(name, items)
        done += 1
        if errs:
            bad += 1
            print(f"✗ {name}")
            for e in errs:
                print("   ", e)
            continue
        if not only_check:
            stage = "國中" if name[0] in "789" else "高中"
            rows = [(f"【{i['k']}】{i['q']}", i["a"], i["w"]) for i in interleave(items)]
            write_csv(lesson_paths(stage, name, "國學課文"), f"{show(name)} 國學課文", rows, 20)
    print(f"檢查 {done} 課，{bad} 課有錯")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
