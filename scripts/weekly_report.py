"""
每周五自动抓取 GitHub 上本周最火的 10 个 Agent Skill 项目，生成报告并发送邮件。

改进点：
- 搜索最近 14 天创建的项目（避免漏掉上周创建、本周爆火的）
- 同时按「话题标签(topic)」和「关键词」搜索，覆盖面更广
- 带纯文本版邮件，兼容所有邮件客户端
- GitHub Token 未配置时给出友好提示
- 移动端也能正常阅读邮件
"""
import requests
import smtplib
import os
import sys
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta

# ====================  从 GitHub Secrets 读取 ====================
QQ_EMAIL = os.environ["QQ_EMAIL"]
QQ_AUTH_CODE = os.environ["QQ_AUTH_CODE"]
RECIPIENT_EMAIL = os.environ["RECIPIENT_EMAIL"]
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")


def _api_headers():
    """拼装请求头，有 Token 能用更多次数"""
    h = {
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "WeeklyAgentSkillReport/2.0",
    }
    if GITHUB_TOKEN:
        h["Authorization"] = f"token {GITHUB_TOKEN}"
    return h


def search_github_trending():
    """
    从多个角度搜索 Agent Skill 项目，去重后按星数排名。
    搜索策略：
      1) 按 GitHub 话题标签搜 —— topic:skill, topic:agent, topic:claude-code …
      2) 按仓库名 / 描述搜 —— "agent skill", "claude-code skill" …
      3) 时间窗口为最近 14 天，兼顾「本周创建」和「上周创建、本周走红」
    """
    lookback_days = 14
    since = (datetime.now() - timedelta(days=lookback_days)).strftime("%Y-%m-%d")

    # ---- 话题标签维度 ----
    topic_queries = [
        f"topic:skill+topic:agent+created:>={since}",
        f"topic:claude-code+topic:skill+created:>={since}",
        f"topic:ai-agent+topic:skill+created:>={since}",
        f"topic:agent-skills+created:>={since}",
        f"topic:cursor+topic:skill+created:>={since}",
    ]

    # ---- 关键词维度 ----
    keyword_queries = [
        f'"agent skill"+in:readme+created:>={since}',
        f'"agent skills"+in:readme+created:>={since}',
        f'"claude code"+skill+in:readme+created:>={since}',
        f'"awesome"+skill+agent+in:name,description+created:>={since}',
        f'skill+agent+in:topics+created:>={since}',
    ]

    all_queries = topic_queries + keyword_queries
    seen = {}  # 用 id 去重

    for query in all_queries:
        params = {
            "q": query,
            "sort": "stars",
            "order": "desc",
            "per_page": 30,
        }
        try:
            resp = requests.get(
                "https://api.github.com/search/repositories",
                headers=_api_headers(),
                params=params,
                timeout=30,
            )
            if resp.status_code == 403 and "rate limit" in resp.text.lower():
                print("⚠️  GitHub API 频率限制，建议在 GitHub Secrets 中配置 GITHUB_TOKEN")
                break
            if resp.status_code != 200:
                print(f"⚠️  搜索状态码 {resp.status_code}，跳过: {query[:50]}")
                continue

            for item in resp.json().get("items", []):
                rid = item["id"]
                if rid in seen:
                    continue
                seen[rid] = {
                    "name": item["full_name"],
                    "url": item["html_url"],
                    "stars": item["stargazers_count"],
                    "description": (item.get("description") or "").strip(),
                    "language": item.get("language") or "未知",
                    "topics": item.get("topics", []),
                    "created_at": item["created_at"],
                    "homepage": item.get("homepage") or "",
                    "open_issues": item.get("open_issues_count", 0),
                }
        except requests.RequestException as e:
            print(f"网络错误 ({query[:40]}…): {e}")
            continue

    # 按星数降序，取前 10
    ranked = sorted(seen.values(), key=lambda r: r["stars"], reverse=True)
    return ranked[:10]


# ====================  邮件内容生成  ====================


def _rank_emoji(index):
    """前三名用奖牌，后面用数字"""
    return ["🥇", "🥈", "🥉"][index] if index < 3 else str(index + 1)


def build_mail_body(repos):
    """生成 HTML + 纯文本双版本的邮件内容"""
    today = datetime.now()
    date_range = f"{(today - timedelta(days=14)).strftime('%m/%d')} ~ {today.strftime('%m/%d')}"

    # ---------- 纯文本版 ----------
    text_lines = [
        f"📮 本周热门 Agent Skills Top {len(repos)}",
        f"统计周期: {date_range}",
        "",
    ]
    for i, r in enumerate(repos):
        text_lines.append(
            f"{_rank_emoji(i)}  {r['name']}  ⭐ {r['stars']}"
        )
        text_lines.append(f"   {r['description'][:80] or '暂无描述'}")
        text_lines.append(f"   {r['url']}")
        text_lines.append("")
    text_lines.append("—— 本邮件由 GitHub Actions 自动发送")

    # ---------- HTML 版 ----------
    rows = ""
    for i, r in enumerate(repos):
        desc = r["description"] or "暂无描述"
        lang = r["language"]
        topics_html = "".join(
            f'<span style="background:#ddf4ff;color:#0969da;padding:2px 8px;'
            f'border-radius:12px;font-size:12px;margin-right:4px;">{t}</span>'
            for t in r["topics"][:5]
        )
        homepage_html = ""
        if r["homepage"]:
            homepage_html = (
                f' <a href="{r["homepage"]}" style="font-size:12px;color:#0969da;">🌐 官网</a>'
            )

        rows += f"""
        <tr>
            <td style="width:40px;text-align:center;font-size:18px;vertical-align:top;padding-top:14px;">
                {_rank_emoji(i)}
            </td>
            <td style="padding:12px 0;">
                <a href="{r['url']}" style="font-size:15px;font-weight:bold;color:#0969da;text-decoration:none;"
                   target="_blank">{r['name']}</a>
                <span style="margin-left:6px;color:#bf8700;font-weight:bold;">⭐ {r['stars']:,}</span>
                {homepage_html}
                <br>
                <span style="color:#57606a;font-size:13px;">{desc}</span>
                <br>
                <span style="display:inline-block;margin-top:4px;">{topics_html}</span>
                <span style="color:#999;font-size:12px;margin-left:6px;">· {lang}</span>
                <span style="color:#999;font-size:12px;margin-left:6px;">· 创建 {r['created_at'][:10]}</span>
                <span style="color:#999;font-size:12px;margin-left:6px;">· {r['open_issues']} 个议题</span>
            </td>
        </tr>
        <tr><td colspan="2" style="border-bottom:1px solid #eee;"></td></tr>
        """

    html = f"""<!DOCTYPE html>
<html lang="zh">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:0;background:#f6f8fa;">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#f6f8fa;padding:20px 0;">
<tr><td align="center">
<table width="640" cellpadding="0" cellspacing="0"
       style="background:#fff;border-radius:8px;overflow:hidden;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Arial,sans-serif;">

    <!-- 头部 -->
    <tr>
        <td style="background:#24292f;padding:24px 28px;text-align:center;">
            <h1 style="color:#fff;margin:0;font-size:22px;">🤖 本周热门 Agent Skills</h1>
            <p style="color:#8b949e;margin:8px 0 0;font-size:14px;">
                统计周期: {date_range} ｜ 每周五上午 9:00 自动发送
            </p>
        </td>
    </tr>

    <!-- 正文 -->
    <tr>
        <td style="padding:20px 28px;">
            <p style="color:#57606a;font-size:14px;margin:0 0 16px;">
                以下是从 GitHub 上抓取的、最近两周内新出现的星数最高的 {len(repos)} 个 Agent Skill 项目。
                点击项目名称可查看详情。
            </p>
            <table width="100%" cellpadding="0" cellspacing="0">
                {rows}
            </table>
        </td>
    </tr>

    <!-- 页脚 -->
    <tr>
        <td style="border-top:1px solid #eee;padding:16px 28px;text-align:center;">
            <p style="color:#999;font-size:12px;margin:0;">
                📬 每周五自动发送 ｜ 由 GitHub Actions 驱动 ｜ 代码在
                <a href="https://github.com" style="color:#0969da;">GitHub</a> 开源
            </p>
        </td>
    </tr>
</table>
</td></tr>
</table>
</body>
</html>"""

    return text_lines, html


def build_empty_body():
    """本周无数据时的邮件内容"""
    today = datetime.now()
    week = (today - timedelta(days=7)).strftime("%Y/%m/%d")
    now = today.strftime("%Y/%m/%d")

    text = [
        "📭 本周暂无新上榜的 Agent Skill 项目",
        f"时间范围: {week} ~ {now}",
        "下周再看！",
    ]

    html = f"""<!DOCTYPE html>
<html lang="zh">
<head><meta charset="utf-8"></head>
<body style="margin:0;padding:0;background:#f6f8fa;">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#f6f8fa;padding:40px 0;">
<tr><td align="center">
<table width="500" cellpadding="0" cellspacing="0"
       style="background:#fff;border-radius:8px;overflow:hidden;font-family:-apple-system,Arial,sans-serif;text-align:center;">
    <tr><td style="padding:40px 28px;">
        <p style="font-size:48px;margin:0;">📭</p>
        <h2 style="color:#24292f;margin:12px 0;">本周暂无新上榜项目</h2>
        <p style="color:#57606a;">时间范围: {week} ~ {now}</p>
        <p style="color:#57606a;">近期没有找到新的热门 Agent Skill 仓库，下周再看看吧。</p>
    </td></tr>
</table>
</td></tr>
</table>
</body>
</html>"""

    return text, html


# ====================  邮件发送  ====================


def send_email(text_lines, html_content):
    """通过 QQ 邮箱 SMTP 发送（HTML + 纯文本双版本）"""
    subject = f"🤖 本周热门 Agent Skills ({datetime.now().strftime('%m/%d')})"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = QQ_EMAIL
    msg["To"] = RECIPIENT_EMAIL
    msg["Message-ID"] = f"<weekly-skills-{datetime.now().strftime('%Y%m%d')}@github-actions>"

    # 纯文本在前（老旧邮件客户端优先展示），HTML 在后
    msg.attach(MIMEText("\n".join(text_lines), "plain", "utf-8"))
    msg.attach(MIMEText(html_content, "html", "utf-8"))

    try:
        with smtplib.SMTP_SSL("smtp.qq.com", 465, timeout=30) as server:
            server.login(QQ_EMAIL, QQ_AUTH_CODE)
            server.sendmail(QQ_EMAIL, [RECIPIENT_EMAIL], msg.as_string())
        print(f"✅ 邮件发送成功 → {RECIPIENT_EMAIL}")
    except smtplib.SMTPAuthenticationError:
        print("❌ QQ 邮箱登录失败！请检查 QQ_AUTH_CODE（授权码，不是 QQ 密码）是否正确")
        sys.exit(1)
    except smtplib.SMTPException as e:
        print(f"❌ 邮件发送失败: {e}")
        sys.exit(1)


# ====================  主流程  ====================


def main():
    print("🔍 开始搜索 GitHub 热门 Agent Skill …")
    print(f"   Token 状态: {'已配置 ✅' if GITHUB_TOKEN else '未配置，API 次数受限 ⚠️'}")

    repos = search_github_trending()

    if not repos:
        print("⚠️  本期无数据")
        txt, html = build_empty_body()
        send_email(txt, html)
        return

    print(f"\n📊 本期上榜 {len(repos)} 个项目:\n")
    for i, r in enumerate(repos):
        print(f"  {_rank_emoji(i)}  {r['name']:<45s} ⭐{r['stars']:>6,}")

    txt, html = build_mail_body(repos)
    send_email(txt, html)
    print("\n🎉 完成！")


if __name__ == "__main__":
    main()
