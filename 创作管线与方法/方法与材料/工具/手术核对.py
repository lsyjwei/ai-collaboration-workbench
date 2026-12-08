#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""手术核对：机械检查"去 AI 味"手术件是否真的零删除（v3，单工具五路信号）。

用法:
  python _scripts/手术核对.py            # 核对 手术记录/ 全部件
  python _scripts/手术核对.py 09         # 只核对编号 09 开头的件
  python _scripts/手术核对.py 09 --miss  # 附带把嫌疑数字/引文摊到 缺失清单-09.md

四路信号（红线来自 方法论/E-去AI味.md）：
  字数比   = 改后全文非空白字符 / 原文非空白字符        <0.85 不合格，<0.95 疑删
  表格落回 = 原文每个表格行的单元格文本能否在改后全文找到（≥60% 单元格算落回）
             行转散文是正当的去 AI 手段，所以只查信息不查行数；表格比仅作提示
  数字覆盖 = 原文数字串有多少仍在改后全文里（已剔除 `### 2.1` 这类小节编号）
  引文覆盖 = 原文 「」/“”/『』 内 ≥4 字引文有多少仍在（按去标点后的字串比）
  小节名   = 原文标题字面还有多少能在改后全文找到——**只当抽查清单，不进判定**
  结构     = 症状 / 改后全文 / 对照 / 零删除 / 出处 五段是否齐

结果写 `方法论/E-去AI味/手术核对结果.tsv`（UTF-8，避开 GBK 控制台）。
假阳性来源已知：改写换词（字面不同、信息未丢）、数字改成中文数目字。
所以判定语只写"需人工核对"，不写"判定删了"；真删过一次（01 件的英文列），
靠的是人工比对，机器只负责把嫌疑行摊开——机器判"通过"不等于免检。
"""
import io
import os
import re
import sys

SRC_DIR = os.environ.get("WRITING_SOURCE_DIR", "待检查原稿")
SUR_DIR = os.environ.get("WRITING_REVIEW_DIR", "审稿记录")
OUT = os.environ.get("WRITING_CHECK_REPORT", "修订核对结果.tsv")
SECTIONS = [u"症状", u"改后全文", u"对照", u"零删除", u"出处"]
WR_FAIL, WR_SUSPECT = 0.85, 0.95
RET_FAIL, COV_FAIL = 0.70, 0.80
HEAD_FAIL = 0.90


def norm(s):
    return re.sub(u"[^0-9A-Za-z\u4e00-\u9fff]", u"", s)


def deindex(s):
    """去掉 `### 2.1 标题` 的小节编号——手术件常把深编号改成无编号标题，
    这类数字不是信息，算进覆盖率会把人引向假阳性。"""
    return re.sub(u"(?m)^#{1,6}\\s*\\d+(?:\\.\\d+)*[\\.、]?\\s+", u"##### ", s)


def rows(text):
    out = []
    for l in text.split("\n"):
        s = l.strip()
        if not s.startswith(u"|") or re.match(u"^\\|[\\s:\\-|]+\\|$", s):
            continue
        cells = [c.strip() for c in s.strip(u"|").split(u"|")]
        cells = [c for c in cells if len(norm(c)) >= 3]
        if cells:
            out.append((s, cells))
    return out


def deindex_cols(s):
    """表格首列若是裸整数（`| 11 | 打破读者思维惯性 |`），那是行序号不是信息——
    11 件的数字覆盖就是被 `11`／`13` 两个序号拖到 0.90 的。带单位的信息数字
    （1500 字、8k–1w、5:1:4）不会命中这条；纯数字单元格另有落回率兜着
    （`rows()` 里 "1500" 长度够，照样要求落回）。"""
    return re.sub(u"(?m)^\\|\\s*\\d{1,3}\\s*(?=\\|)", u"| ###", s)


def keys(s):
    s = deindex_cols(deindex(s))
    nums = set(x for x in re.findall(u"\\d+(?:\\.\\d+)?%?", s)
               if len(x) >= 2 or x.endswith(u"%"))
    quotes = set(q for q in re.findall(
        u"[\u300c\u201c\u300e]([^\u300d\u201d\u300f]{4,40})[\u300d\u201d\u300f]", s)
        if not re.match(u"^[\\s|:\\-]+$", q))
    return nums, quotes


def headings(text):
    """小节名也是内容。15 件首查表格落回率 1.00，却把 14 个栏位名整批弄丢了——
    它们只活在被我改名的标题里，表格与引文两路信号都抓不到。
    去编号后的标题字面必须在改后全文出现（嵌回句首也算）。"""
    out = []
    for l in text.split(u"\n"):
        m = re.match(u"^(#{2,6})\\s*(.+)$", l.strip())
        if not m:
            continue
        s = re.sub(u"^(?:[0-9]+[.、]|[一二三四五六七八九十]+、)\\s*", u"", m.group(2)).strip()
        s = re.sub(u"^[0-9]+\\.[0-9]+[.、]?\\s*", u"", s).strip()
        if len(norm(s)) >= 3:
            out.append(s)
    return out


def find_source(surgery_text, fname):
    m = re.search(u"《([^》]{1,40})》", surgery_text)
    cands = [m.group(1)] if m else []
    cands.append(re.sub(u"^\\d+-", u"", fname[:-3]))
    for c in cands:
        for suffix in (u".md", u".txt", u""):
            p = os.path.join(SRC_DIR, c + suffix)
            if os.path.isfile(p):
                return p
    return None


def after_body(t):
    """取"二、改后全文"整段。不能用裸的"三、"作终止锚——正文里可能有原作者自己的
    三级编号，会在第一个内层标题处截断（这条曾经把 09 件误判成只剩 41%）。"""
    lines = t.split("\n")
    start, level = None, 0
    for i, l in enumerate(lines):
        m = re.match(u"^(#{1,6})\\s*二、\\s*改后全文", l.strip())
        if m:
            start, level = i + 1, len(m.group(1))
            break
    if start is None:
        m = re.search(u"(?s)二、改后全文.*?\\n(.*)", t)
        return m.group(1) if m else u""
    stop = re.compile(u"(改前|对照|零删除|出处|下一步)")
    for j in range(start, len(lines)):
        s = lines[j].strip()
        m = re.match(u"^(#{1,%d})\\s+(?:[三四五六七八九十]、)?(.*)$" % level, s)
        if m and stop.search(m.group(2)) and not m.group(2).startswith(u"改后全文"):
            return u"\n".join(lines[start:j])
    return u"\n".join(lines[start:])


def judge(f, t, want_miss=False):
    src = find_source(t, f)
    if not src:
        return None
    full_raw = io.open(src, encoding=u"utf-8").read()
    body_raw = after_body(t)
    body, nbody = body_raw, norm(body_raw)
    a = len(norm(full_raw))
    b = len(nbody)
    ra = rows(full_raw)
    rb = len(rows(body_raw))
    kept = 0
    sus_rows = []
    for raw, cells in ra:
        hit = sum(1 for c in cells if norm(c) in nbody)
        if hit >= max(1, int(len(cells) * 0.6 + 0.5)):
            kept += 1
        else:
            sus_rows.append(raw)
    na, nq = keys(full_raw)
    ha = headings(full_raw)
    miss_h = sorted(set(x for x in ha if norm(x) not in nbody))
    # 数字串也要过 norm：正文里 "2.5 万字" 去掉标点后是 "25万字"，
    # 拿原样的 "2.5" 去比必然落空（这条曾把 09 件误报成只覆盖 36%）。
    miss_n = sorted(x for x in na if norm(x) not in nbody)
    miss_q = sorted(x for x in nq if norm(x) not in nbody)
    sec = sum(1 for s in SECTIONS if s in t)
    wr = round(b / a, 2) if a else 0
    ret = round(kept / len(ra), 2) if ra else 1.0
    cov_n = 1.0 if not na else round((len(na) - len(miss_n)) / len(na), 2)
    cov_q = 1.0 if not nq else round((len(nq) - len(miss_q)) / len(nq), 2)
    cov_h = 1.0 if not ha else round((len(set(ha)) - len(miss_h)) / len(set(ha)), 2)
    v = []
    if wr < WR_FAIL:
        v.append(u"不合格：只剩 %d%%" % round(wr * 100))
    elif wr < WR_SUSPECT:
        v.append(u"疑删内容：剩 %d%%" % round(wr * 100))
    if ra and ret < RET_FAIL:
        v.append(u"表格落回 %.2f，%d 行需人工核对" % (ret, len(sus_rows)))
    if len(na) >= 8 and cov_n < COV_FAIL:
        v.append(u"数字覆盖低 %d/%d" % (len(na) - len(miss_n), len(na)))
    if len(nq) >= 5 and cov_q < COV_FAIL:
        v.append(u"引文覆盖低 %d/%d" % (len(nq) - len(miss_q), len(nq)))
    # 小节名只列进 --miss 当抽查清单，不进判定：首跑 19/19 全报警，因为"把标签式
    # 标题改成完整句"正是手术要做的事（06 件的"规则 1：三回合才最终破解"改成
    # "三回合才叫一波三折"，信息在、字面必然变）。字面丢了不等于信息丢了。
    if sec < 5:
        v.append(u"缺段 %d/5" % sec)
    if rb < len(ra) and ret >= RET_FAIL:
        v.append(u"表转散文 %d→%d 行（信息已落回，合规）" % (len(ra), rb))
    miss = None
    if want_miss:
        miss = [u"## %s（原文 %s）" % (f, src),
                u"字数比 %.2f｜表格落回 %.2f｜数字覆盖 %.2f｜引文覆盖 %.2f" % (wr, ret, cov_n, cov_q),
                u"\n### 缺失数字 %d 个\n" % len(miss_n)]
        ctx = [l.strip() for l in full_raw.split(u"\n") if l.strip()]
        for x in miss_n:
            where = next((l for l in ctx if x in l), u"")
            miss.append(u"- %s ← %s" % (x, where[:120]))
        miss.append(u"\n### 字面缺失引文 %d 条\n" % len(miss_q))
        for x in miss_q:
            where = next((l for l in ctx if x in l), u"")
            miss.append(u"- 「%s」 ← %s" % (x[:40], where[:120]))
        miss.append(u"\n### 未落回的表格行 %d 条\n" % len(sus_rows))
        miss.extend(u"- %s" % r[:150] for r in sus_rows)
        miss.append(u"\n### 丢失的小节名 %d 条\n" % len(miss_h))
        miss.extend(u"- %s" % h[:100] for h in miss_h)
    return dict(name=f, a=a, b=b, wr=wr, tr=round(rb / len(ra), 2) if ra else 1.0,
                ret=ret, cov_n=cov_n, cov_q=cov_q, cov_h=cov_h, na=len(na), nq=len(nq), sec=sec,
                verdict=u"；".join(v) or u"通过（仍建议抽查 3 行）",
                bad=any(u"人工" in x or u"疑删" in x or u"不合格" in x or u"低" in x
                        or u"缺段" in x for x in v),
                miss=miss)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith(u"--")]
    only = args[0] if args else u""
    head = u"件\t原文\t改后\t字数比\t表格比\t落回率\t数字\t引文\t小节名\t五段\t判定"
    lines, bad, missed = [head], [], []
    for f in sorted(os.listdir(SUR_DIR)):
        if not f.endswith(u".md") or (only and not f.startswith(only)):
            continue
        t = io.open(os.path.join(SUR_DIR, f), encoding=u"utf-8").read()
        r = judge(f, t, want_miss=(u"--miss" in sys.argv))
        if not r:
            lines.append(u"%s\t—\t—\t—\t—\t—\t—\t—\t—\t—\t无原文可对照" % f)
            continue
        if r["bad"]:
            bad.append(f)
        if r["miss"]:
            p = u"方法论/E-去AI味/缺失清单-%s.md" % f.split(u"-")[0]
            io.open(p, u"w", encoding=u"utf-8").write(u"\n".join(r["miss"]) + u"\n")
            missed.append(p)
        lines.append(u"%s\t%d\t%d\t%.2f\t%.2f\t%.2f\t%.2f\t%.2f\t%.2f\t%d/5\t%s" % (
            r["name"], r["a"], r["b"], r["wr"], r["tr"], r["ret"],
            r["cov_n"], r["cov_q"], r["cov_h"], r["sec"], r["verdict"]))
    io.open(OUT, u"w", encoding=u"utf-8").write(u"\n".join(lines) + u"\n")
    sys.stdout.write("checked %d ; need_manual %d ; missfiles %d ; tsv written\n"
                     % (len(lines) - 1, len(bad), len(missed)))


if __name__ == u"__main__":
    main()
