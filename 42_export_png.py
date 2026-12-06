#!/usr/bin/env python3
"""
42_export_png.py — 把資料夾中的 W*.svg 全部匯出成 2 倍解析度 PNG（放到 png/）。

- 自動讀取每個 SVG 根元素的 width / height，不需要手動填尺寸
- 檔名不限（W1_Poster.svg、W2_ProblemA.svg … 都可以），只要以 W 開頭、副檔名是 .svg
- 自動尋找 Chrome：
    1. 環境變數 CHROME
    2. Linux 的 google-chrome / chromium
    3. WSL 環境：Windows 上的 chrome.exe 或 msedge.exe（自動轉換成 Windows 路徑）

用法（在 SVG 與 assets/ 所在的資料夾執行）：
    python 42_export_png.py            # 匯出全部 W*.svg
    python 42_export_png.py W2_ProblemA.svg   # 只匯出指定檔案
    python 42_export_png.py --scale 3  # 改成 3 倍解析度
"""
import argparse
import glob
import os
import re
import shutil
import subprocess
import sys

WIN_CANDIDATES = [
    "/mnt/c/Program Files/Google/Chrome/Application/chrome.exe",
    "/mnt/c/Program Files (x86)/Google/Chrome/Application/chrome.exe",
    "/mnt/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
    "/mnt/c/Program Files/Microsoft/Edge/Application/msedge.exe",
]


def find_browser():
    env = os.environ.get("CHROME")
    if env and os.path.exists(env):
        return env, env.lower().endswith(".exe")
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        p = shutil.which(name)
        if p:
            return p, False
    for p in WIN_CANDIDATES:
        if os.path.exists(p):
            return p, True
    sys.exit("找不到 Chrome／Edge。請設定環境變數 CHROME 指向瀏覽器執行檔。")


def to_win(path):
    return subprocess.check_output(["wslpath", "-w", path], text=True).strip()


def svg_size(path):
    with open(path, encoding="utf-8") as f:
        head = f.read(4000)
    m = re.search(r"<svg\b[^>]*>", head, re.S)
    if not m:
        sys.exit(f"{path}：找不到 <svg> 根元素")
    tag = m.group(0)
    w = re.search(r'\bwidth="([\d.]+)', tag)
    h = re.search(r'\bheight="([\d.]+)', tag)
    if not (w and h):
        vb = re.search(r'viewBox="[\d.\-]+\s+[\d.\-]+\s+([\d.]+)\s+([\d.]+)"', tag)
        if not vb:
            sys.exit(f"{path}：根元素缺少 width/height 與 viewBox")
        return round(float(vb.group(1))), round(float(vb.group(2)))
    return round(float(w.group(1))), round(float(h.group(1)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--scale", type=float, default=2)
    ap.add_argument("--out", default="png")
    args = ap.parse_args()

    files = args.files or sorted(f for f in glob.glob("W*.svg"))
    if not files:
        sys.exit("目前資料夾沒有 W*.svg")
    browser, is_win = find_browser()
    print(f"使用瀏覽器：{browser}{'（Windows，自動轉換路徑）' if is_win else ''}")

    os.makedirs(args.out, exist_ok=True)
    profile = os.path.abspath(".chrome_export_profile")
    os.makedirs(profile, exist_ok=True)

    for f in files:
        w, h = svg_size(f)
        src = os.path.abspath(f)
        dst = os.path.abspath(os.path.join(args.out, os.path.splitext(os.path.basename(f))[0] + ".png"))
        if is_win:
            url = "file:///" + to_win(src).replace("\\", "/")
            shot, prof = to_win(dst), to_win(profile)
        else:
            url, shot, prof = "file://" + src, dst, profile
        cmd = [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars",
               f"--user-data-dir={prof}", f"--force-device-scale-factor={args.scale}",
               f"--window-size={w},{h}", f"--screenshot={shot}", url]
        if not is_win and hasattr(os, "geteuid") and os.geteuid() == 0:
            cmd.insert(1, "--no-sandbox")
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
        if os.path.exists(dst):
            print(f"[完成] {dst}  （SVG {w}×{h}，輸出 {round(w*args.scale)}×{round(h*args.scale)}）")
        else:
            print(f"[失敗] {f}：沒有產生 PNG")


if __name__ == "__main__":
    main()
