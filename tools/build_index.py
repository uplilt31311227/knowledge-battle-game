"""掃描 題庫/ 產生 題庫/README.md 課次索引。用法：uv run --no-project python tools/build_index.py"""
import csv
import glob
import os

from bank_common import ROOT

ORDER = ["7上", "7下", "8上", "8下", "9上", "9下", "第一冊", "第二冊", "第三冊", "第四冊", "第五冊"]
KINDS = ["字音字形", "國學課文"]


def count(p):
    return len(list(csv.reader(open(p, encoding="utf-8-sig")))) - 2 if os.path.exists(p) else 0


out, total, lessons = [], dict.fromkeys(KINDS, 0), 0
for stage in ("國中", "高中"):
    out.append(f"\n## {stage}\n")
    for vol in ORDER:
        d = os.path.join(ROOT, stage, vol)
        if not os.path.isdir(d):
            continue
        names = sorted({os.path.basename(p)[:-9] for k in KINDS for p in glob.glob(f"{d}/*-{k}.csv")})
        out += [f"\n### {vol}（{len(names)} 課）\n", "| 課次 | 字音字形 | 國學常識＋課文 |", "|---|---|---|"]
        lessons += len(names)
        for n in names:
            cells = []
            for k in KINDS:
                c = count(f"{d}/{n}-{k}.csv")
                total[k] += c
                cells.append(f"[{c} 題](<{stage}/{vol}/{n}-{k}.csv>)" if c else "—")
            out.append(f"| {n} | {cells[0]} | {cells[1]} |")
head = f"""# 課堂快速 PK 題庫（依課次）

國高中國文 {lessons} 課（翰林版課次），每課兩個獨立檔案，共 {sum(total.values())} 題：

- `課次-字音字形.csv`：每課 20 題（字音 10、字形 6、找錯字 4），共 {total['字音字形']} 題。
- `課次-國學課文.csv`：每課 12 題（國學常識 5、課文內容 7），共 {total['國學課文']} 題。

用法：在遊戲首頁按「選擇檔案」，直接上傳該課的 CSV。三種題型已經穿插排好，選「依檔案順序」或「隨機」都可以。

讀音以教育部 88 年《國語一字多音審訂表》為準；文言通假音依課本。本頁由 `tools/build_index.py` 產生，請勿手改。
"""
open(os.path.join(ROOT, "README.md"), "w", encoding="utf8", newline="\n").write(head + "\n".join(out) + "\n")
print(lessons, "課", total)
