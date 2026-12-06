#!/usr/bin/env python3
"""
41_collage.py — 產生一致性證據拼貼圖（先執行 42_export_png.py 產生 png/）。
檔名不限：依編號前綴 W1_ … W7_ 自動尋找 png/ 中的檔案。
在 SVG 所在資料夾執行：python 41_collage.py
"""
import glob
import sys

from PIL import Image

BG = (247, 244, 236)


def find(prefix):
    hits = [f for f in sorted(glob.glob(f"png/{prefix}_*.png")) if "preview" not in f.lower()]
    if not hits:
        sys.exit(f"png/ 中找不到 {prefix}_*.png，請先執行 python 42_export_png.py")
    return hits[0]


def row(prefixes, h, out, gap=40):
    ims = [Image.open(find(p)).convert("RGB") for p in prefixes]
    ims = [im.resize((int(im.width * h / im.height), h), Image.LANCZOS) for im in ims]
    W = sum(i.width for i in ims) + gap * (len(ims) + 1)
    c = Image.new("RGB", (W, h + 2 * gap), BG)
    x = gap
    for i in ims:
        c.paste(i, (x, gap))
        x += i.width + gap
    c.save(out)
    print("[完成]", out, c.size)


row(["W2", "W4", "W5", "W6", "W7"], 900, "png/collage_cards.png")
row(["W1", "W3", "W2"], 1000, "png/collage_formats.png")
