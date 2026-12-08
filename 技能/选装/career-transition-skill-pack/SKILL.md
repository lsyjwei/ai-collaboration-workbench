---
name: career-transition-skill-pack
description: >-
  Career Transition 全链路总 Skill 包（形态 C）：编排画像→获客→评估→工作台→简历/作品集/面试/打招呼。
  在用户说建立画像、安装采集扩展、收集 JD、导入本批 JD、搜公开岗、拉取 URL、评估本批、打开工作台、
  简历、作品集建议、面试包、打招呼语，或需要三仓安装/双通道导航时使用。
  本 Skill 只做口令编排与引用；契约与剧本在 career-transition-kit，通道 A 采集在 boss-jd-batch-tool（多平台演进中）。
---

# Career Transition · 总 Skill 包（形态 C）

> **角色**：口令编排与导航层 · **不**替代 Kit modes / 扩展实现  
> **闭环**：画像 → 获客（双通道）→ 评估 → 工作台 → 简历 / 作品集建议 / 面试 / 打招呼语

## 三仓职责

| 仓 | GitHub | 职责 |
|----|--------|------|
| **本包**（编排） | 随包附口令，公共获取方式见文末。 | 全链路口令、安装顺序、合规边界 |
| **Kit**（契约与剧本） | https://github.com/lsyjwei/career-transition-kit | profile · jobs-seed · modes · import · 评估/简历/面试 |
| **采集扩展**（通道 A） | https://github.com/lsyjwei/boss-jd-batch-tool | 多平台手动收集 JD → 统一 batch JSON（演进中；现名仍为 BOSS 工具） |

使用工具仓的公开目录结构定位项目。

## 前置（安装顺序）

1. **Fork / clone Kit** → `python scripts/init_workspace.py` → 校验 `profile.json`
2. **加载本 Skill**（Cursor Skills：指向本仓 `skill/`）
3. **（可选）安装采集扩展** → 详情页手动「收集」→ 导出 JSON 到 Kit `workspace/inbox/`
4. 通道 B 无需扩展：口述 / URL / 公开 ATS → Kit intake modes（落地后）

## 全链路口令

| 用户说 | 环节 | 委托 |
|--------|------|------|
| `建立画像` | 画像 / 方向 | Kit [`modes/profile-build.md`](https://github.com/lsyjwei/career-transition-kit) · 向导 |
| `安装采集扩展` / `收集 JD` | 通道 A · 多平台手动采集 | 扩展仓 README · 首波：BOSS / 智联 / 前程 / 猎聘 |
| `导入本批 JD` | inbox → jobs-seed（**人确认**） | Kit `import_jobs` / intake-guide（M7a） |
| `搜公开岗` / `拉取这个 URL` / `找某某公司` | 通道 B · 公开页 / ATS / URL / 口述 | Kit `intake-search` / `intake-extract`（M7b） |
| `评估本批` / `深评` / `定稿` | 综合评估 | Kit match / deep-eval / finalize modes |
| `打开工作台` / `更新投递进度` | 工作台 · 筛选与投递状态 | Kit 工作台模板（M7c；本地，无私有样例数据） |
| `简历 {job-id}` | 按岗简历 | Kit `modes/resume-gen.md`（M8） |
| `作品集建议` | 对照 gaps / 证据 | Kit `modes/portfolio-advice.md`（M8+） |
| `面试包` / `打招呼语 {job-id}` | 面试话术 + 招呼 | Kit interview-pack + greeting 模板（M9） |

口令与 Kit 内嵌 Skill 重叠时：**以 Kit `modes/*.md` 为准**；本包负责路由与双通道说明。

## 双通道摘要

- **通道 A**：用户在已打开/已登录的国内求职站详情页手动点「收集」→ 扩展导出统一 JSON（含 `platform`）→ 导入 Kit。禁止未授权爬取与官方私有 API。
- **通道 B**：官网/招聘页 · 公开 ATS（Greenhouse / Lever / 飞书等）· 用户给 URL · 口述公司/职位由 AI 搜候选再确认。仅公开页。

两条通道归一：`normalize` → `workspace/jobs-seed` → 评估 / 工作台 / 产出。

## 写回与合规门禁

- 导入、评岗写回、定稿清单：**必须人确认**后再写入用户 workspace
- 真实 `jobs-seed`、个人投递记录、简历原文：**不得**进入本仓或任何公开 Release
- 通道 A 仅前端抽取用户当前页；通道 B 仅公开 HTML/URL
- 不打平台私有 API、不做自动翻页刷库

## 与 Kit 使用态 Skill 的关系

- Kit 仓内 `skill/career-transition/SKILL.md`：评岗闭环细口令（Match / 深评 / 简历等）
- **本包**：全链路入口 + 双通道获客导航 + 三仓安装顺序
- 用户可只装 Kit Skill；装本包时优先用上表路由，再下钻 Kit modes

## 附加资源

- [公开的编排技能和安装说明](https://github.com/lsyjwei/career-transition-skill-pack)
- Kit：https://github.com/lsyjwei/career-transition-kit
- 扩展：https://github.com/lsyjwei/boss-jd-batch-tool
