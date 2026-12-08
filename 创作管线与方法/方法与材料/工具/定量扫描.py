#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""定量扫描 · 小说文本层指标（借鉴 novel-deconstruct 的指标口径，自实现）

用途：给 DECODE 的"结构测量"步提供**文本层量化**，并为 D2/D3 的体量参数标定基线。
指标：字符数／段落数／句数／平均句长／短句比(<=10字)／长句比(>=40字)／对话比／了密度／
      6 类疲劳词命中／「让」字密度／段落均长／章内空行节奏。
用法：python 定量扫描.py <文件或目录> [--json out.json]
"""
import io, os, re, sys, json, glob

FATIGUE = {
    "不禁": 0, "顿时": 0, "瞬间": 0, "仿佛": 0, "似乎": 0, "缓缓": 0,
}
T2 = ["显然", "似乎", "仿佛", "好像", "顿时", "不禁", "随即", "立刻", "缓缓", "轻轻"]

SENT = re.compile(r"[。！？…；]+")
QUOTE = re.compile(u"[“\"「『]([^”\"」』]{1,400})[”\"」』]")   # 「」+『』：早期白话文用外双引号
CHAP = re.compile(r"^\s*(第[0-9一二三四五六七八九十百千]+章|[0-9]{1,4}[、.．])")

def load(path):
    return io.open(path, encoding="utf-8", errors="ignore").read()

def strip_ws(t):
    return re.sub(r"[ \t　\r\n]+", "", t)

def scan(text, name=""):
    body = re.sub(r"^\s*#[^\n]*\n", "", text)          # 去 markdown 标题行
    paras = [p.strip() for p in re.split(r"\n\s*\n|\n", body) if p.strip()]
    sents = [s.strip() for s in SENT.split(re.sub(r"\s+", "", body))
             # 台词以 ！” 收尾时，切句会留下只有引号的碎片——它会被当成一个"句长 1 的句子"，
             # 把短句比抬高、平均句长压低（《伤逝》复验时抓到，见 学习库/小说/伤逝-短篇拆解.md §1）。
             if re.search(r"[0-9A-Za-z\u4e00-\u9fff]", s.strip())]
    n = len(strip_ws(body))
    lens = [len(s) for s in sents]
    dials = QUOTE.findall(body)
    dial_chars = sum(len(strip_ws(d)) for d in dials)
    freq = {w: body.count(w) for w in T2}
    le = body.count("让")
    return {
        "name": name,
        "chars": n,
        "paras": len(paras),
        "sents": len(sents),
        "avg_sent": round(sum(lens) / max(len(lens), 1), 1),
        "short_ratio": round(sum(1 for x in lens if x <= 10) / max(len(lens), 1), 3),
        "long_ratio": round(sum(1 for x in lens if x >= 40) / max(len(lens), 1), 3),
        "avg_para": round(n / max(len(paras), 1), 1),
        "dialog_ratio": round(dial_chars / max(n, 1), 3),
        "dialog_lines": len(dials),
        "liao_per_k": round(body.count("了") / max(n, 1) * 1000, 2),
        "rang_per_k": round(le / max(n, 1) * 1000, 2),
        "fatigue": {k: v for k, v in freq.items() if v},
        "fatigue_per_k": round(sum(freq.values()) / max(n, 1) * 1000, 2),
        "chapters": sum(1 for p in paras if CHAP.match(p)),
    }

def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    target = sys.argv[1]
    out = None
    if "--json" in sys.argv:
        out = sys.argv[sys.argv.index("--json") + 1]
    files = []
    if os.path.isdir(target):
        files = sorted(glob.glob(os.path.join(target, "*.txt")))[:40]
    else:
        files = [target]
    rows = [scan(load(f), os.path.basename(f)) for f in files]
    if len(rows) > 1:
        agg = scan("".join(load(f) for f in files), "AGGREGATE")
        rows.append(agg)
    cols = ["name","chars","paras","sents","avg_sent","short_ratio","long_ratio","avg_para","dialog_ratio","liao_per_k","rang_per_k","fatigue_per_k","chapters"]
    print("\t".join(cols))
    for r in rows:
        print("\t".join(str(r.get(c)) for c in cols))
    for r in rows:
        if r["fatigue"]:
            print("fatigue[{}]: {}".format(r["name"], r["fatigue"]))
    if out:
        io.open(out, "w", encoding="utf-8").write(json.dumps(rows, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
