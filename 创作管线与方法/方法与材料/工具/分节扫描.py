#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""分节扫描：把一篇小说按标题切节，逐节跑 定量扫描.scan()，输出逐节表＋形状汇总。

用法：
  python _scripts/分节扫描.py <正文.md|.txt> [--split REGEX] [--skip-top N] [--tsv 输出路径]

默认切节正则 `(?m)^##\\s+`（markdown 二级标题）；鲁迅《伤逝》那种用"一、二、三"分节的老文本
传 `--split "(?m)^一、|(?m)^二、"` 之类，或先把分节标记改成标题再跑。

为什么需要它：`定量扫描.py` 只量整篇，而 D3 的打回项**全是节级的**（首节不得大于中位节长、
对话比按场型判、主题句要落在短句比最高的那一拍）。整篇平均数会把它们全抹平。

输出（数字全为去空白字符口径，来自 定量扫描.py）：逐节
  节名 chars paras sents avg_sent short_ratio long_ratio dialog_ratio dialog_lines fatigue_per_k
外加三行汇总：**合计**、**节均**、**中位节长**，以及 **节间比**（最长节／最短节，D3 锁 ≤1.6）
和 **首节倍数**（首节字数／中位，>1.2 即开头过重）。
结果只往 stdout 打 ASCII 与数字，中文写成 UTF-8 文件（这台机器控制台是 GBK）。
"""
import io, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import 定量扫描 as Q

COLS = ["chars", "paras", "sents", "avg_sent", "short_ratio", "long_ratio",
        "dialog_ratio", "dialog_lines", "fatigue_per_k"]


def main():
    args = [a for a in sys.argv[1:]]
    if not args:
        sys.stdout.write(__doc__.encode("utf-8", "ignore").decode("utf-8"))
        return 1
    src = args[0]
    split = u"(?m)^##\\s+"
    if "--split" in args:
        split = args[args.index("--split") + 1]
    skip = int(args[args.index("--skip-top") + 1]) if "--skip-top" in args else 1
    tsv = args[args.index("--tsv") + 1] if "--tsv" in args else None

    raw = io.open(src, encoding="utf-8", errors="ignore").read()
    # 前 skip 行是文件头的说明块（标题＋引用），不参与正文
    lines = raw.split("\n")
    body = "\n".join(lines[skip:]) if skip else raw
    chunks = [c.strip() for c in re.split(split, body) if c.strip()]
    if not chunks:
        chunks = [body.strip()]

    rows = []
    for c in chunks:
        # 去 markdown 标题符号但留标题文字（"一"这种节号是正文的一部分）
        c = re.sub(u"(?m)^#{1,6}\\s*", u"", c)
        head, sep, rest = c.partition(u"\n")
        name = head.strip()
        rows.append((name, Q.scan(rest if sep else c, name)))

    out = [u"节\t" + u"\t".join(COLS)]
    for name, d in rows:
        out.append(u"%s\t%s" % (name, u"\t".join(str(d[k]) for k in COLS)))
    prose = u"\n".join(d and c for c, d in [])  # placeholder
    whole = Q.scan(re.sub(u"(?m)^#{1,6}\\s*", u"", body), u"合计")
    xs = sorted(d["chars"] for _, d in rows)
    med = xs[len(xs) // 2] if len(xs) % 2 else (xs[len(xs) // 2 - 1] + xs[len(xs) // 2]) / 2.0
    out.append(u"合计\t%s" % u"\t".join(str(whole[k]) for k in COLS))
    out.append(u"节数\t%d" % len(rows))
    out.append(u"节均\t%.0f" % (sum(xs) / float(len(xs))))
    out.append(u"中位节长\t%.0f" % med)
    out.append(u"节间比\t%.2f" % (max(xs) / float(min(xs))))
    out.append(u"首节倍数\t%.2f" % (rows[0][1]["chars"] / med))

    txt = u"\n".join(out) + u"\n"
    if tsv:
        io.open(tsv, "w", encoding="utf-8").write(txt)
    else:
        io.open(src + u".分节实测.tsv", "w", encoding="utf-8").write(txt)

    # 控制台只打 ASCII 摘要，避免 GBK 崩
    sys.stdout.write("sections=%d total=%d median=%d spread=%.2f first_x=%.2f\n" % (
        len(rows), whole["chars"], med, max(xs) / float(min(xs)),
        rows[0][1]["chars"] / med))
    return 0


if __name__ == "__main__":
    sys.exit(main())
