# AI转岗方向匹配器-搞一神

一个面向零 AI 经验、跨专业求职者的轻量转岗工具。它通过简历或短访谈提炼可迁移经历，匹配 3 个 AI 相关方向，并在具备浏览器控制能力时读取 BOSS 直聘职位，核验后给出 3–5 个岗位和一份可视化 HTML 报告。

由 `@搞一神` 研发。

## 功能

- 简历 PDF/DOCX/图片或轻量语音访谈；
- 从过往经历提炼可迁移能力；
- 生成主攻、相邻、探索 3 个方向；
- 优先使用 Codex 内置浏览器访问 BOSS 直聘；
- 搜索结果页异常时使用 BOSS 同源只读接口继续搜索；
- 按城市、经验、薪资、全职和销售属性过滤；
- 核验岗位详情后再生成 3–5 个 BOSS 直聘链接；
- 输出自包含 HTML，保留头像和可点击职位链接。

## 安装

将仓库文件夹放到 Codex Skills 目录：

```text
Windows: C:\Users\<用户名>\.codex\skills\ai-career-transition-coach
macOS/Linux: ~/.codex/skills/ai-career-transition-coach
```

然后重新打开 Codex 对话，输入：

```text
$ai-career-transition-coach
开始
```

## 运行要求

- Codex 或具备等价浏览器标签控制能力的环境；
- 可以读取当前登录态下的 BOSS 页面；
- Python 3，用于生成 HTML 报告；
- 首次使用或新浏览器会话需要手动完成一次 BOSS 登录。

公开页面只能用于发现和交叉核验岗位，最终按钮链接必须为 `zhipin.com`。

## 环境兼容性

本包主要针对 Codex IAB / Browser Use 验证。WorkBuddy 需要有同等的浏览器会话、DOM/正文读取和本地 Python 执行能力，否则不能保证一键自动化。详细说明见 `references/runtime-compatibility.md`。

## 目录结构

```text
SKILL.md
agents/openai.yaml
assets/avatar.png
references/
scripts/render_report.py
```

## 生成报告

```bash
python scripts/render_report.py input.json output.html
```

输入格式见 `references/report-schema.md`。

## 边界

- 只读取职位信息，不自动投递、不私信招聘方；
- 不绕过登录、验证码或平台访问控制；
- 不承诺岗位长期有效、录用或薪资结果；
- 岗位信息以 BOSS 直聘实时页面为准。

## 版本

Codex stable · 2026-12-16
