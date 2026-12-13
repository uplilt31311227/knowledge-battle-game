"""題庫共用：輸出路徑與 8 欄 CSV 格式（遊戲只吃這個格式，見 README「題庫檔案格式」）。"""
import csv
import os
import random

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "題庫")
VOLUMES = {"1": "第一冊", "2": "第二冊", "3": "第三冊", "4": "第四冊", "5": "第五冊", "補": "第一冊"}
HEADER = ["Question #", "Question Text", "Answer 1", "Answer 2", "Answer 3", "Answer 4", "Time Limit", "Correct Answer(s)"]


RENAME = {"9上-04-蘇東坡突圍": "9上-04-黃州突圍"}      # 115 學年課本篇名


def show(folder):
    return RENAME.get(folder, folder)


def lesson_paths(stage, folder, kind):
    vol = folder.split("-")[0]
    return os.path.join(ROOT, stage, VOLUMES.get(vol, vol), f"{show(folder)}-{kind}.csv")


def write_csv(path, title, rows, seconds):
    """rows：(題目, 正解, [三個誘答])。正解位置在整份檔案中平均分布。"""
    rng = random.Random(os.path.basename(path))
    slots = [i % 4 for i in range(len(rows))]
    rng.shuffle(slots)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow([title + "（前兩列為標題列會被略過）"] + [""] * 7)
        w.writerow(HEADER)
        for n, ((q, ans, wrong), slot) in enumerate(zip(rows, slots), 1):
            opts = list(wrong)
            rng.shuffle(opts)
            opts.insert(slot, ans)
            assert len(set(opts)) == 4 and all(opts), (path, q, opts)
            w.writerow([n, q, *opts, seconds, slot + 1])
