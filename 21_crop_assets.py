#!/usr/bin/env python3
"""
crop_assets.py — 把 Nano Banana 生成的「素材表」(網格排列) 切成單張 PNG，
並把「與格子邊緣相連的背景」轉成透明，方便貼進 SVG。

需求：Python 3.8+、Pillow、numpy
    pip install pillow numpy

用法範例：
  # S1 角色姿勢表 (3 欄 x 2 列)
  python 21_crop_assets.py S1_角色姿勢表.png --cols 3 --rows 2 \
      --names gate_neutral,gate_point,gate_magnify,gate_buffer,gate_wire,gate_cheer

  # S2 隱喻插圖表 (3 欄 x 2 列)
  python 21_crop_assets.py S2_隱喻插圖表.png --cols 3 --rows 2 \
      --names meta_A,meta_B,meta_C,meta_D,meta_E,meta_chip

  # S3 主視覺 (不切格、不去背，只複製並改名)
  python 21_crop_assets.py S3_主視覺.png --cols 1 --rows 1 --names hero --keep-bg

參數：
  --out DIR          輸出資料夾 (預設 assets)
  --thresh N         背景色容許差 (0-255，預設 40；背景沒去乾淨就調大，角色被吃掉就調小)
  --pad N            裁切後四周保留的透明邊 (像素，預設 16)
  --square           輸出補成正方形 (預設開啟；用 --no-square 關閉)
  --erase-br WxH     先把整張圖右下角 W x H 像素塗成背景色 (用來去除浮水印)，例如 --erase-br 120x120
  --keep-bg          不去背 (S3 主視覺用)
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

MAGIC = (255, 0, 255)


def erase_bottom_right(img, spec):
    w, h = (int(v) for v in spec.lower().split("x"))
    W, H = img.size
    # 取左上角像素當背景色
    bg = img.convert("RGB").getpixel((5, 5))
    draw = ImageDraw.Draw(img)
    draw.rectangle([W - w, H - h, W, H], fill=bg)
    return img


def make_transparent(cell, thresh):
    rgb = cell.convert("RGB")
    w, h = rgb.size
    # 從四個角與四邊中點做 flood fill，只移除與邊緣相連的背景
    seeds = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1),
             (w // 2, 0), (w // 2, h - 1), (0, h // 2), (w - 1, h // 2)]
    for xy in seeds:
        if rgb.getpixel(xy) != MAGIC:
            ImageDraw.floodfill(rgb, xy, MAGIC, thresh=thresh)
    arr = np.array(rgb.convert("RGBA"))
    mask = (arr[:, :, 0] == 255) & (arr[:, :, 1] == 0) & (arr[:, :, 2] == 255)
    arr[mask] = (0, 0, 0, 0)
    return Image.fromarray(arr, "RGBA")


def trim_and_pad(img, pad, square):
    bbox = img.getbbox()
    if bbox is None:
        return None
    img = img.crop(bbox)
    w, h = img.size
    side_w, side_h = (max(w, h),) * 2 if square else (w, h)
    canvas = Image.new("RGBA", (side_w + 2 * pad, side_h + 2 * pad), (0, 0, 0, 0))
    canvas.paste(img, (pad + (side_w - w) // 2, pad + (side_h - h) // 2), img)
    return canvas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet")
    ap.add_argument("--cols", type=int, required=True)
    ap.add_argument("--rows", type=int, required=True)
    ap.add_argument("--names", required=True)
    ap.add_argument("--out", default="assets")
    ap.add_argument("--thresh", type=int, default=40)
    ap.add_argument("--pad", type=int, default=16)
    ap.add_argument("--no-square", dest="square", action="store_false")
    ap.add_argument("--erase-br", default=None)
    ap.add_argument("--keep-bg", action="store_true")
    args = ap.parse_args()

    names = [n.strip() for n in args.names.split(",") if n.strip()]
    if len(names) != args.cols * args.rows:
        sys.exit(f"names 數量 ({len(names)}) 必須等於 cols*rows ({args.cols * args.rows})")

    os.makedirs(args.out, exist_ok=True)
    sheet = Image.open(args.sheet).convert("RGB")
    if args.erase_br:
        sheet = erase_bottom_right(sheet, args.erase_br)

    W, H = sheet.size
    cw, ch = W / args.cols, H / args.rows
    i = 0
    for r in range(args.rows):
        for c in range(args.cols):
            box = (round(c * cw), round(r * ch), round((c + 1) * cw), round((r + 1) * ch))
            cell = sheet.crop(box)
            if args.keep_bg:
                out = cell.convert("RGB")
            else:
                out = trim_and_pad(make_transparent(cell, args.thresh), args.pad, args.square)
                if out is None:
                    print(f"[警告] {names[i]}：整格都被判為背景，請調小 --thresh")
                    i += 1
                    continue
            path = os.path.join(args.out, names[i] + ".png")
            out.save(path)
            print(f"[完成] {path}  {out.size[0]}x{out.size[1]}")
            i += 1


if __name__ == "__main__":
    main()
