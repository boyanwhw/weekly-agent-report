# CLAUDE.md

## 项目简介
每周五早上 9:00（北京时间），通过 GitHub Actions 自动从 GitHub 搜索最近 14 天内最火的 10 个 AI Agent Skill 项目，生成 HTML 邮件报告，通过 QQ 邮箱发送给订阅者。

## 文件结构
- `.github/workflows/weekly-report.yml` — 定时触发 + 手动触发的工作流
- `scripts/weekly_report.py` — 核心脚本：搜索 GitHub API → 去重排名 → 发邮件
- `README.md` — 新手上手指南

## 技术栈
- Python 3.12
- GitHub REST API（搜索仓库）
- QQ 邮箱 SMTP（smtp.qq.com:465 SSL）
- GitHub Actions（ubuntu-latest）

## 搜索策略
用 10 组关键词（话题标签 + 关键词双维度）搜索 GitHub，去重后按星数降序取前 10：
- 话题维度：`topic:skill + topic:agent`、`topic:claude-code`、`topic:ai-agent` 等
- 关键词维度：在 readme/name/description 中搜索 "agent skill"、"claude code skill" 等

## 必需配置（GitHub Secrets）
- `QQ_EMAIL` — 发件 QQ 邮箱地址
- `QQ_AUTH_CODE` — QQ 邮箱 SMTP 授权码（非 QQ 密码）
- `RECIPIENT_EMAIL` — 收件邮箱

## 手动触发
仓库 Actions 页面 → "每周热门 Agent Skills 报告" → Run workflow
