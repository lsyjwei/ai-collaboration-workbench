#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""剧本扫描：中文拍摄稿/台本的场级与集级测量（定量扫描.py 是小说形的，剧本用这个）

用法:
  python _scripts/剧本扫描.py <文件或目录> [输出.tsv]

四种格式自动识别：
  A 长剧拍摄稿  `N. 时：X 景：地点（内/外）` ＋ `人：…` ＋ `△动作行` ＋ `人名：台词`
  B 短剧/漫剧台本  两级：集号（裸数字行或「第X集」）＋场号（`N、`）；动作为散文段落，台词 `人名：“…”`
  B1 只有场号    无集号时只出场表
  C 竖屏短剧/漫剧拍摄稿  场头 `集-场 日/夜 内/外 地点`（一行给两级号）＋ `▲动作行` ＋ `人名（状态）：台词`
                        ＋ `人物：`出行人表（算元数据）＋ `打戏设计：`导演提示（算动作行）
产出场表（场号/集/景/字数/动作行/台词行/对话字数比/首行）与集级表（每集场数/字数/台词行/对话比）。
字数按去空白字符计；对话比按台词内容字符／场正文计。
"""
import io, os, re, sys, statistics

HDR_A = re.compile(r'^(\d{1,2}(?:\s*加\s*\d+)?)[\.、]?\s*时[:：]\s*(\S*)\s*景[:：]\s*(.*)$')
HDR_C = re.compile(r'^(\d{1,3})-(\d{1,3})\s*(日|夜|晨|昏|黄昏|白天|傍晚)?\s*'
                   r'(内景?|外景?|内外)?[ \u3000]*(.*)$')
# 严格版：必须带时间字（日/夜…）。单集文件常常只有 1-2 个场头，用宽松版＋数量阈值会把它
# 误判成零标记；带时间字这一条本身就足以确认它是竖屏场头，出现一个就按 C 处理。
HDR_C_STRICT = re.compile(r'^(\d{1,3})-(\d{1,3})\s*(日|夜|晨|昏|黄昏|白天|傍晚)\s*'
                          r'(内景?|外景?|内外)?[ \u3000]*(.*)$')
SEQ_B = re.compile(r'^(\d{1,4})[、\.．]\s*(\S.*)?$')
BARE = re.compile(r'^(\d{1,4})$')
EP_TXT = re.compile(r'(第\s*\d+\s*集|EP\s*\d+)')
SPK = re.compile(r'^([\u4e00-\u9fa5A-Za-z0-9]{1,8}(?:（[^）]{1,14}）)?)[：:]\s*(.*)')
ACT_MARK = re.compile(r'^(动作|画面|镜头|旁白|字幕|OS|\u25b3|\u25b2|打戏设计|打戏|备注|提示|注意|场景说明)')
DROP = re.compile(r'^(===== \[page|《.{1,24}》(新)?第|《.{1,24}》\s*\d)')


def load(path):
    return io.open(path, encoding="utf-8", errors="replace").read()


def base_lines(text):
    out = []
    for l in text.split("\n"):
        l = l.strip().strip("\u3000").strip()
        if l and not DROP.match(l):
            out.append(l)
    return out


def reflow(lines):
    """PDF 硬回车并回上一条逻辑行（长剧稿行首符号可靠）。"""
    out = []
    for l in lines:
        new = (l[0] in "\u25b3\uff08" or l.startswith("字幕") or HDR_A.match(l)
               or SEQ_B.match(l) or BARE.match(l) or SPK.match(l) or ACT_MARK.match(l))
        if not out or new:
            out.append(l)
        else:
            out[-1] += l
    return out


def mk(no, t, sc, body, ep="", deleted=False, mode="A"):
    dia = [x for x in body if SPK.match(x) and not ACT_MARK.match(x)]
    sub = [x for x in body if x.startswith("字幕")]
    if mode in ("A", "C"):
        act = [x for x in body if x[0] in "\u25b3\u25b2" or ACT_MARK.match(x)]
    else:
        act = [x for x in body if x not in dia and x not in sub]
    chars = sum(len(x.replace(" ", "").replace("\u25b3", "").replace("\u25b2", "")) for x in body)
    dc = sum(len(SPK.match(x).group(2).replace("\u201c", "").replace("\u201d", "")
                 .strip()) for x in dia)
    return dict(no=no, t=t, sc=sc[:30], chars=chars, act=len(act), dia=len(dia),
                sub=len(sub), dia_pct=round(100.0 * dc / chars, 1) if chars else 0.0,
                deleted=deleted, ep=ep,
                first=(act[0] if act else (dia[0] if dia else (body[0] if body else "")))[:60])


def scenes_a(lines):
    la = [l for l in lines if not BARE.match(l)]          # PDF 页码残行
    la = reflow(la)
    idx = [i for i, l in enumerate(la) if HDR_A.match(l)]
    recs = []
    for k, i in enumerate(idx):
        j = idx[k + 1] if k + 1 < len(idx) else len(la)
        m = HDR_A.match(la[i])
        body, people = [], ""
        for l in la[i + 1:j]:
            if l[:2] in ("\u4eba\uff1a", "\u4eba:"):
                people += l[2:]
                continue
            body.append(l)
        recs.append(mk(m.group(1).replace(" ", ""), m.group(2), m.group(3), body,
                       deleted="删除" in (m.group(3) + people + " ".join(body))))
    return "A", recs


def scenes_b(lines):
    """台本：把 裸数字 / `N、` / 第X集 统一当作标记，按编号是否接续判它是「集」还是「场」。"""
    idx = [i for i, l in enumerate(lines) if BARE.match(l) or SEQ_B.match(l) or EP_TXT.search(l)]
    if not idx:
        return "B0", []
    recs, cur_ep, last_n = [], "", 0
    for k, i in enumerate(idx):
        j = idx[k + 1] if k + 1 < len(idx) else len(lines)
        line = lines[i]
        block = lines[i + 1:j]
        mb, me, ms = BARE.match(line), EP_TXT.search(line), SEQ_B.match(line)
        n = int(mb.group(1)) if mb else (int(re.sub(r'\D', '', me.group(1))) if me
                                         else int(ms.group(1)))
        head = (ms.group(2) or "").strip() if (ms and not mb and not me) else ""
        is_ep = bool(mb or me) or (ms and not head) or (head and n == last_n + 1 and not cur_ep)
        sc = re.split(r'人物[：:]', head)[0].rstrip("\u3002.")[:30]
        if is_ep:
            cur_ep = str(n)
            last_n = n
            recs.append(mk(str(n), "", sc, block, ep=cur_ep, mode="B",
                           deleted="删除" in head))
        else:
            if n == 1 or n <= last_n:                        # 编号重开＝新的一集
                cur_ep, last_n = str(n), n
            recs.append(mk(str(n), "", sc, block, ep=cur_ep, mode="B",
                           deleted="删除" in head))
    return "B", recs


def scenes_c(lines):
    """竖屏短剧/漫剧拍摄稿：场头 `集-场 日/夜 内/外 地点`，一行同时给集号和场号，
    所以不需要再猜"编号重开＝新一集"。动作行以 ▲/△ 起头，台词行 `人名（状态）：词`，
    `人物：`/`人 ` 是本场出行人表（算元数据，不计入动作），`打戏设计：` 是导演提示。"""
    idx = [i for i, l in enumerate(lines) if is_c_header(l)]
    if not idx:
        return "C0", []
    recs = []
    for k, i in enumerate(idx):
        j = idx[k + 1] if k + 1 < len(idx) else len(lines)
        m = HDR_C.match(lines[i])
        ep, sc_no, t, sc_in, place = (m.group(1), m.group(2), m.group(3) or "",
                                      m.group(4) or "", m.group(5).strip())
        body, people = [], ""
        for l in lines[i + 1:j]:
            if l[:2] in ("人物", "\u4eba\uff1a", "\u4eba:") or re.match(r"^人[\s\u3000]", l):
                people += l
                continue
            body.append(l)
        recs.append(mk("%s-%s" % (ep, sc_no), t, "%s %s" % (sc_in, place), body,
                       ep=ep, mode="C", deleted="删除" in (people + " ".join(body))))
    return "C", recs


def is_c_header(l):
    """竖屏场头判据：`集-场` 之后必须出现时间字或内外字。
    只写"12-3 宴会厅"（无时无景）的行不算场头，会被并进上一场的正文——
    这样"3-4岁的小孩"这类正文行不会被误切成新场，单集文件只有一两个场头时也能认出格式 C。
    两种词序都算：`60-2 夜 内 商务会客室` 与 `60-2 商务会客室 日 内`（后者实测存在，
    只按前一种词序判会漏掉一场，《无双》120 场会掉成 119）。"""
    m = HDR_C.match(l)
    if not m:
        return False
    if m.group(3) or m.group(4):
        return True
    tail = l[m.end(2):] if m.end(2) else l
    return bool(re.search(u"(日|夜|晨|昏|黄昏|白天|傍晚)", tail[:30])
                and re.search(u"(内|外)", tail[:30]))


def analyze(path):
    lines = base_lines(load(path))
    nc = len([l for l in lines if is_c_header(l)])
    na = len([l for l in lines if HDR_A.match(l)])
    nb = len([l for l in lines if SEQ_B.match(l)])
    if nc >= 1 and nc >= na and nc >= nb:
        return scenes_c(lines)
    if na >= 2 and (na >= nb):
        return scenes_a(lines)
    return scenes_b(lines)


def aggregate(rows, mode):
    live = [r for r in rows if not r["deleted"] and r["chars"] > 0]
    sizes = [r["chars"] for r in live]
    tot = sum(sizes)
    tdc = sum(r["chars"] * r["dia_pct"] / 100.0 for r in live)
    agg = dict(mode=mode, headers=len(rows), deleted=len([r for r in rows if r["deleted"]]),
               live=len(live), chars=tot, avg=round(tot / max(len(live), 1)),
               median=int(statistics.median(sizes)) if sizes else 0,
               tiny=len([s for s in sizes if s <= 100]),
               mid=len([s for s in sizes if 100 < s < 800]),
               big=len([s for s in sizes if s >= 800]),
               act=sum(r["act"] for r in rows), dia=sum(r["dia"] for r in rows),
               sub=sum(r["sub"] for r in rows),
               dia_pct=round(100 * tdc / tot, 1) if tot else 0.0)
    if mode in ("A", "C"):
        for key, tag in (("day", "\u65e5"), ("night", "\u591c")):
            rs = [r for r in live if r["t"].startswith(tag)]
            if rs:
                c = sum(r["chars"] for r in rs)
                d = sum(r["chars"] * r["dia_pct"] / 100.0 for r in rs)
                agg[key] = dict(n=len(rs), avg=round(c / len(rs)), chars=c,
                                dia_pct=round(100 * d / c, 1))
    eps = {}
    for r in live:
        if r.get("ep"):
            e = eps.setdefault(r["ep"], dict(n=0, chars=0, dia=0, act=0, dc=0))
            e["n"] += 1; e["chars"] += r["chars"]; e["dia"] += r["dia"]
            e["act"] += r["act"]; e["dc"] += r["chars"] * r["dia_pct"] / 100.0
    agg["episodes"] = {k: dict(n=v["n"], chars=v["chars"], avg=round(v["chars"] / v["n"]),
                               dia=v["dia"], act=v["act"],
                               dia_pct=round(100 * v["dc"] / v["chars"], 1))
                       for k, v in eps.items()}
    agg["sizes"] = sorted(sizes)
    return agg


def report(path, max_rows=200):
    mode, rows = analyze(path)
    agg = aggregate(rows, mode)
    b = ["### %s  [格式 %s]" % (os.path.basename(path), mode)]
    b.append("场号行=%d 删除=%d 有效场=%d 正文=%d字 场均=%d 中位=%d "
             "<=100字=%d 100-800=%d >=800字=%d" % (
                 agg["headers"], agg["deleted"], agg["live"], agg["chars"], agg["avg"],
                 agg["median"], agg["tiny"], agg["mid"], agg["big"]))
    b.append("动作行=%d 台词行=%d 字幕=%d 对话字数比=%.1f%%" % (
        agg["act"], agg["dia"], agg["sub"], agg["dia_pct"]))
    for k in ("day", "night"):
        if agg.get(k):
            t = agg[k]
            b.append("%s轨: n=%d 场均=%d 对话比=%.1f%% 合计=%d字" % (
                k, t["n"], t["avg"], t["dia_pct"], t["chars"]))
    eps = agg["episodes"]
    if eps:
        vs = list(eps.values())
        b.append("集数=%d 每集场数 中位=%d 均值=%.2f ｜ 每集字数 中位=%d 均值=%.0f ｜ "
                 "每集台词行 中位=%d ｜ 每集对话比 中位=%.1f%%" % (
                     len(vs),
                     int(statistics.median([v["n"] for v in vs])),
                     sum(v["n"] for v in vs) / len(vs),
                     int(statistics.median([v["chars"] for v in vs])),
                     sum(v["chars"] for v in vs) / len(vs),
                     int(statistics.median([v["dia"] for v in vs])),
                     statistics.median([v["dia_pct"] for v in vs])))
        b.append("\t".join(["集", "场", "字数", "台词行", "动作行", "对话比"]))
        for k, v in list(eps.items())[:max_rows]:
            b.append("\t".join(str(x) for x in [k, v["n"], v["chars"], v["dia"],
                        v["act"], v["dia_pct"]]))
    b.append("")
    b.append("\t".join(["#", "集", "时", "景", "字数", "动作", "台词", "字幕", "对话%", "删", "首行"]))
    for r in rows[:max_rows]:
        b.append("\t".join(str(x) for x in [r["no"], r["ep"], r["t"], r["sc"], r["chars"],
                    r["act"], r["dia"], r["sub"], r["dia_pct"], "Y" if r["deleted"] else "",
                    r["first"]]))
    b.append("\n场长升序(前40): %s" % agg["sizes"][:40])
    return "\n".join(b), agg


def main():
    if len(sys.argv) < 2:
        sys.stdout.write(__doc__ + "\n"); sys.exit(1)
    tgt = sys.argv[1]
    outp = sys.argv[2] if len(sys.argv) > 2 else "_scan_script_out.tsv"
    files = [tgt] if os.path.isfile(tgt) else sorted(
        os.path.join(tgt, f) for f in os.listdir(tgt) if f.endswith(".txt"))
    parts = []
    for f in files:
        try:
            parts.append(report(f)[0])
        except Exception as ex:                        # noqa: BLE001
            parts.append("### %s  解析失败: %r" % (os.path.basename(f), ex))
    io.open(outp, "w", encoding="utf-8").write("\n\n".join(parts))
    sys.stdout.write("written %s (%d files)\n" % (outp, len(files)))


if __name__ == "__main__":
    main()
