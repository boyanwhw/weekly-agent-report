# 📮 每周 Agent Skills 热门榜单

每周五早上 9 点，自动从 GitHub 抓取最近两周内最火的 10 个 **Agent Skill** 项目，生成报告发送到你的 QQ 邮箱。

---

## 🚀 第一次配置（只需 3 分钟，之后就不用管了）

### 第 1 步：上传到 GitHub

在 GitHub 点 **New repository** 新建仓库（名字随意，比如 `weekly-agent-report`），把整个文件夹传上去。

> 不知道怎么传？直接在 GitHub 网页上点 **uploading an existing file**，把文件拖进去就行。

### 第 2 步：获取 QQ 邮箱授权码

1. 打开 QQ 邮箱网页版 → [mail.qq.com](https://mail.qq.com)
2. 点左上角 **设置** → 切换到 **账户** 标签
3. 往下翻到 **POP3/IMAP/SMTP/Exchange/CardDAV/CalDAV 服务**
4. 把 **SMTP 服务** 开关打开
5. 按提示发送短信验证，QQ 会弹出一个 **授权码**（一长串字母）
6. 🔑 **把这个授权码复制下来存好**（不是 QQ 密码！）

### 第 3 步：在 GitHub 配置 3 个密码变量

进入仓库页面 → **Settings** → **Secrets and variables** → **Actions** → 点绿按钮 **New repository secret**，依次添加：

| 名称 | 值 |
|------|-----|
| `QQ_EMAIL` | 你的 QQ 邮箱地址（如 `123456789@qq.com`） |
| `QQ_AUTH_CODE` | 第 2 步拿到的授权码 |
| `RECIPIENT_EMAIL` | 收报告的邮箱（可以写跟上面一样的） |

> `GITHUB_TOKEN` 不用手动填，GitHub Actions 会自动提供。

### 第 4 步：手动触发测试

1. 进入仓库的 **Actions** 标签页
2. 左边列表点 **每周热门 Agent Skills 报告**
3. 点 **Run workflow** 下拉 → 再点 **Run workflow** 确认
4. 等大约 30 秒，出现绿色 ✅ 就说明成功了
5. 检查邮箱，看看有没有收到一封标题带 🤖 的邮件

---

## 🔍 搜索逻辑

同时用 **话题标签 + 关键词** 两种方式搜索：

- **话题标签搜索**: `topic:skill + topic:agent`、`topic:claude-code` 等
- **关键词搜索**: 在简介/说明文档中搜索 "agent skill"、"claude code" 等

覆盖 Claude Code、Cursor、Codex、OpenCode 等所有主流 AI 编程工具的 Skill 项目。

---

## ⏰ 定时规则

- 每周五 **北京时间上午 9:00** 自动运行
- 搜索最近 **14 天**内新出现的项目
- 按星数（⭐）排名，取前 10

---

## 🐛 收不到邮件？

1. 检查 Actions 页面是否运行成功（绿色✅还是红色❌）
2. 点进红色的运行记录，看看哪一步报错了
3. 常见原因：授权码填错了（注意是授权码不是 QQ 密码）、邮箱地址拼错了
