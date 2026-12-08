#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""镜表测量：量漫剧/动画分镜台本（md 或 tsv 表）的镜数与两项对话比。

用法:
  python _scripts/镜表测量.py <台本.md> [集号...]
  python _scripts/镜表测量.py 学习库/剧本/漫剧台本-无双-第1至2集.md

口径（两个都要报，不许混比）：
  台本口径 = 台词列汉字数 / (画面内容列汉字数 + 台词列汉字数)
  底稿口径 = 底稿正文里台词字数比（由 `剧本扫描.py` 的场表给，本脚本不重算）
按首列镜号里的集号分组；行首形如 `| 1-20a |` 的补拍镜（带字母）也算一镜。

这台机器是 GBK 控制台：结果写 UTF-8 文件 + 末尾只输出 ASCII 计数。
"""
import io
import os
import re
import sys

CJK = re.compile(u"[\u4e00-\u9fff]")


def cjk(s):
    return len(CJK.findall(s))


def cells(line):
    return [c.strip() for c in line.strip().strip(u"|").split(u"|")]


def main():
    if len(sys.argv) < 2:
        sys.stdout.write(__doc__ + "\n")
        return 1
    path = sys.argv[1]
    only = sys.argv[2:]
    rows = []
    for line in io.open(path, encoding="utf-8").read().split("\n"):
        s = line.strip()
        if not s.startswith(u"|"):
            continue
        cs = cells(s)
        if len(cs) < 5 or re.match(u"^[\\s:\\-|]+$", s):
            continue
        m = re.match(r"^(\d+)[-–](\d+)", cs[0])
        if not m:
            continue
        rows.append((m.group(1), cs[0], cjk(cs[3]), cjk(cs[4])))
    eps = {}
    for ep, no, pic, say in rows:
        if only and ep not in only:
            continue
        e = eps.setdefault(ep, dict(shots=0, pic=0, say=0))
        e["shots"] += 1
        e["pic"] += pic
        e["say"] += say
    out = [u"# 镜表测量 · %s" % os.path.basename(path), u""]
    out.append(u"| 集 | 镜数 | 画面汉字 | 台词汉字 | 台本口径对话比 | 每镜汉字 |")
    out.append(u"|---|---|---|---|---|---|")
    tot = dict(shots=0, pic=0, say=0)
    for ep in sorted(eps, key=lambda x: int(x)):
        e = eps[ep]
        tot["shots"] += e["shots"]
        tot["pic"] += e["pic"]
        tot["say"] += e["say"]
        out.append(u"| %s | %d | %d | %d | %.1f%% | %.1f |" % (
            ep, e["shots"], e["pic"], e["say"],
            100.0 * e["say"] / max(e["pic"] + e["say"], 1),
            (e["pic"] + e["say"]) / max(e["shots"], 1)))
    out.append(u"| **合计** | **%d** | %d | %d | **%.1f%%** | **%.1f** |" % (
        tot["shots"], tot["pic"], tot["say"],
        100.0 * tot["say"] / max(tot["pic"] + tot["say"], 1),
        (tot["pic"] + tot["say"]) / max(tot["shots"], 1)))
    dst = os.path.splitext(path)[0] + u"-镜表测量.md"
    io.open(dst, "w", encoding="utf-8").write(u"\n".join(out) + u"\n")
    sys.stdout.write("shots=%d eps=%d written\n" % (tot["shots"], len(eps)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
