---
name: git-commit-protocol
description: >-
  Git 提交详细协议。仅在用户明确要求 commit 时使用。触发词：git commit、提交、创建提交。

---

# Git Commit 协议

仅在用户**明确要求** commit 时执行。

## 步骤

1. 并行执行：`git status`、`git diff`、`git log -1 --format='%an %ae'`
2. 分析变更，起草 1–2 句 commit message（说明 why）
3. 不提交含密钥的文件（.env、credentials 等），发现则警告
4. 顺序：`git add` 相关文件 → `git commit -m "单行说明"` → `git status` 验证（Windows PowerShell 禁止 bash heredoc）
5. **不 push**，除非用户明确要求

## Amend 规则

仅当：用户明确授权修改该提交。

Hook 失败：**不要 amend**，修问题后新建 commit。

## 禁止

- 不更新 git config
- 不用 `-i` 交互命令
- 不用 `--no-verify` 除非用户要求
- 不对 main/master force push
