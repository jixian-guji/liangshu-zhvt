# -*- coding: utf-8 -*-
"""出预览图：从梁书三册成品中取代表性页面，渲染 PNG。"""
import io
import os
import re
import subprocess
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "预览")
os.makedirs(OUT, exist_ok=True)
HAN = re.compile(r"[\u4e00-\u9fff]")


def run(cmd):
    r = subprocess.run(cmd, capture_output=True)
    return r.stdout.decode("utf-8", "replace")


def pages(pdf):
    m = re.search(r"Pages:\s+(\d+)", run(["pdfinfo", pdf]))
    return int(m.group(1)) if m else 0


def text(pdf, p):
    return "".join(run(["pdftotext", "-f", str(p), "-l", str(p), pdf, "-"]).split())


def find(pdf, n, cond, lo=2, hi=None):
    for p in range(lo, (hi or n) + 1):
        if cond(text(pdf, p)):
            return p
    return None


def render(pdf, p, name, dpi=150):
    base = os.path.join(OUT, name)
    subprocess.run(["pdftoppm", "-f", str(p), "-l", str(p), "-r", str(dpi),
                    "-png", "-singlefile", pdf, base], capture_output=True)
    return base + ".png"


jobs = [
    ("liangshu_1_benjilie1.pdf", "册一 本紀列傳一"),
    ("liangshu_2_lie2.pdf", "册二 列傳二"),
    ("liangshu_3_lie3fulu.pdf", "册三 列傳三附錄"),
]

made = []
for pdf, label in jobs:
    if not os.path.exists(pdf):
        print("缺 %s" % pdf)
        continue
    n = pages(pdf)
    tag = os.path.splitext(pdf)[0]
    # 封面
    made.append((label + " 封面", render(pdf, 1, tag + "_01封面")))
    # 目录：前 10 页内题「目錄」者
    dp = find(pdf, n, lambda t: "目錄" in t, 2, 10)
    if dp:
        made.append((label + " 目录", render(pdf, dp, tag + "_02目录")))
    # 正文：取汉字最多的一页（在 20 页之后）
    best, bn = None, 0
    for p in range(20, min(n, 60) + 1):
        c = len(HAN.findall(text(pdf, p)))
        if c > bn:
            best, bn = p, c
    if best:
        made.append((label + " 正文", render(pdf, best, tag + "_03正文")))
    # 论赞：首个含「赞曰」的页（正文用字随底本为简体，勿写繁体「贊」）
    zp = find(pdf, n, lambda t: "史臣曰" in t or "姚察曰" in t or "赞曰" in t, 10)
    if zp:
        made.append((label + " 论赞", render(pdf, zp, tag + "_04论赞")))

# 附录《梁书序》页：册三首个含「臣巩等谨叙目录」的页
PDF3 = "liangshu_3_lie3fulu.pdf"
if os.path.exists(PDF3):
    n = pages(PDF3)
    bp = find(PDF3, n, lambda t: "臣巩等" in t or "梁书序" in t or "梁書序" in t, 20)
    if bp:
        made.append(("附录梁书序", render(PDF3, bp, "liangshu_3_lie3fulu_05附录梁书序")))

for label, p in made:
    print("%-14s %s" % (label, p))
print("共 %d 张，输出于 %s" % (len(made), OUT))
