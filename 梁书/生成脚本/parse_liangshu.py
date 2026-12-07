# -*- coding: utf-8 -*-
r"""《梁书》底本解析器
底本：梁书_底本.txt（殆知阁点校本白文）

结构（56 卷 + 附录）：
  卷首目录   L4..L59「卷一 本纪第一」共 56 行（无篇名）
  L60        「附录 梁书序」（宋·曾巩撰，底本附于卷末）
  正文篇名行 本纪第一 武帝上 / 列传第一 太祖张皇后…（部类＋序数＋全角空格＋篇名）
  空篇名卷   列传第十五/十七/三十五：篇名行后紧跟 1–2 行「多全角空格＋人名」名单
  正文段     2 个全角空格缩进，含句读标点

卷次：本纪 1–6 / 列传 7–56；附录作 57。
"""
import re
import json
import os

W = os.path.dirname(os.path.abspath(__file__))
os.chdir(W)

SRC = "梁书_底本.txt"

RE_HEAD = re.compile(r"^(本纪|列传)第([一二三四五六七八九十百]+)[\s\u3000]*(.*?)\s*$")
RE_TOC = re.compile(r"^(卷[一二三四五六七八九十百]+)\s+(本纪|列传)第([一二三四五六七八九十百]+)\s*$")

CN = {"〇": 0, "零": 0, "一": 1, "二": 2, "三": 3, "四": 4,
      "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
D = "零一二三四五六七八九"


def cn2int(s):
    total, num = 0, 0
    for ch in s:
        if ch in CN:
            num = CN[ch]
        elif ch == "十":
            total += (num if num else 1) * 10
            num = 0
        elif ch == "百":
            total += (num if num else 1) * 100
            num = 0
    return total + num


def cn_str(n):
    if n < 10:
        return D[n]
    if n < 20:
        return "十" + (D[n % 10] if n % 10 else "")
    if n < 100:
        return D[n // 10] + "十" + (D[n % 10] if n % 10 else "")
    r = n % 100
    return "一百" + (("零" + D[r]) if r < 10 and r else
                     (D[r // 10] + "十" + (D[r % 10] if r % 10 else "") if r else ""))


def is_name_list(l):
    """名单行：起首全角空格、无句读、含全角空格分隔的人名（长度短）。
    底本缩进不统一（2–9 格），不能只看缩进深度。"""
    lead = len(l) - len(l.lstrip("\u3000"))
    return (lead >= 2 and "\u3000" in l
            and not re.search(r"[，。、；：？！]", l)
            and len(l.strip()) <= 120)


def parse():
    lines = open(SRC, encoding="utf-8-sig").read().splitlines()

    # ① 卷首目录（56 行）
    toc = []
    for l in lines[:65]:
        m = RE_TOC.match(l.strip())
        if m:
            toc.append((m.group(1), m.group(2), m.group(3)))
    assert len(toc) == 56, "目录行数 %d ≠ 56" % len(toc)

    # ② 正文篇名行（跳过目录区），空篇名的名单行并入 head
    marks = []
    for i, l in enumerate(lines):
        if i < 61:
            continue
        m = RE_HEAD.match(l.strip())
        if m:
            head = m.group(3).strip()
            k = i + 1
            while k < len(lines) and is_name_list(lines[k]):
                head += "\u3000" + lines[k].strip()
                k += 1
            marks.append((i, m.group(1), m.group(2), head, l.strip()))
    assert len(marks) == 56, "正文篇名行数 %d ≠ 56" % len(marks)

    # 附录标题行索引：卷56 正文须截于此行之前，否则《梁书序》正文被并入侯景传
    ai = next(i for i, l in enumerate(lines) if l.strip().startswith("列传附录"))

    # ③ 逐卷切分
    OFF = {"本纪": 0, "列传": 6}
    vols = []
    for k, (li, bu, ordn, head, raw) in enumerate(marks):
        end = marks[k + 1][0] if k + 1 < len(marks) else ai
        paras = [l.strip() for l in lines[li + 1:end]
                 if l.strip() and not is_name_list(l)
                 and not l.strip().startswith("列传附录")]
        no = OFF[bu] + cn2int(ordn)
        juanstr, tbu, tord = toc[no - 1]
        assert tbu == bu and cn2int(tord) == cn2int(ordn), (no, bu, ordn, toc[no - 1])
        short = re.split(r"[\u3000（）○，、]", head, 1)[0].strip()
        if len(short) > 7:
            short = short[:7]
        vols.append({
            "no": no, "bu": bu, "ord": ordn,
            "title": bu + "第" + ordn,
            "head": head, "short": short,
            "juanstr": juanstr, "paras": paras,
        })

    # ④ 附录《梁书序》（宋·曾巩）
    ai = next(i for i, l in enumerate(lines) if l.strip().startswith("列传附录"))
    apar = [l.strip() for l in lines[ai + 1:] if l.strip()]
    vols.append({
        "no": 57, "bu": "附录", "ord": "一",
        "title": "附录", "head": "梁书序", "short": "梁书序",
        "juanstr": "附录", "paras": apar,
    })
    vols.sort(key=lambda v: v["no"])
    return vols


if __name__ == "__main__":
    vols = parse()
    from collections import Counter
    print("卷数", len(vols), "| 部类", dict(Counter(v["bu"] for v in vols)))
    nos = [v["no"] for v in vols]
    print("卷次范围", min(nos), "-", max(nos), "| 连续", nos == list(range(1, 58)))
    bad = [v for v in vols if not v["head"] or not v["paras"]]
    print("篇题或正文为空", len(bad), [(v["no"], v["head"][:20]) for v in bad[:5]])
    han = sum(len(re.findall(r"[\u4e00-\u9fff]", "".join(v["paras"]))) for v in vols)
    print("正文汉字", han)
    for no in (1, 6, 7, 21, 23, 41, 56, 57):
        v = next(x for x in vols if x["no"] == no)
        print("  卷%-2d %-4s 篇题=%-22s 段数=%3d 汉字=%6d"
              % (no, v["bu"], v["head"][:20], len(v["paras"]),
                 len(re.findall(r"[\u4e00-\u9fff]", "".join(v["paras"])))))
    # 分册字数平衡
    for lo, hi in [(1, 20), (21, 40), (41, 57)]:
        n = sum(len(re.findall(r"[\u4e00-\u9fff]", "".join(v["paras"])))
                for v in vols if lo <= v["no"] <= hi)
        print("册卷%d-%d 汉字 %d" % (lo, hi, n))
    L = sorted([(len(v["head"]), v["no"], v["head"][:30]) for v in vols], reverse=True)
    print("最长篇题 top5", L[:5])
    json.dump(vols, open("vols.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("已写 vols.json")
