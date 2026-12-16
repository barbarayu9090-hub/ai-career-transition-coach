# 可视化报告输入格式

使用 `scripts/render_report.py` 生成单页 HTML。脚本只接受结构化 JSON，避免手工拼接 HTML 导致链接、转义或移动端布局出错。

## 命令

```bash
python scripts/render_report.py input.json output.html
```

优先把最终报告保存到当前项目的 `outputs/ai-career-report.html`。输入 JSON 可以放在 `work/`，不要向用户展示中间 JSON。

## JSON 结构

```json
{
  "generated_at": "2026-12-06",
  "positioning": {
      "headline": "对你来说，AI 出海产品运营是一条更短的切入点",
    "summary": "你的 Vibe Coding 作品、自媒体输出和产品运营经历已经覆盖目标岗位最重要的三项任务。"
  },
  "directions": [
    {
      "tier": "主攻方向",
      "title": "AI 出海产品运营",
      "fit": "高",
      "reason": "已有 AI 产品使用、内容运营和海外产品语境相关证据。",
      "search_terms": ["AI出海", "AI产品运营", "海外运营"],
      "threshold": "需要能说明产品使用场景、用户反馈和运营指标。"
    },
    {
      "tier": "相邻方向",
      "title": "AI 内容与增长",
      "fit": "中高",
      "reason": "自媒体持续输出证明选题、表达和用户沟通能力。",
      "search_terms": ["AI内容运营", "AIGC运营", "增长运营"],
      "threshold": "部分岗位偏批量内容生产，需要辨别成长空间。"
    },
    {
      "tier": "探索方向",
      "title": "AI 应用交付",
      "fit": "中",
      "reason": "网页和 Skill 作品能证明需求拆解与原型落地。",
      "search_terms": ["AI实施", "AI应用专员", "解决方案顾问"],
      "threshold": "需要补足对客户流程、验收和技术边界的表达。"
    }
  ],
  "jobs": [
    {
      "title": "AI 产品运营",
      "company": "示例公司",
      "city": "杭州",
      "salary": "10–15K",
      "source": "BOSS直聘",
      "compliance": "exact",
      "compliance_note": "完全符合",
      "reason": "岗位强调 AI 工具使用、内容运营和用户反馈，与现有经历直接对应。",
      "risk": "需确认是否包含产品策略工作，而不是只做内容发布。",
      "verification": "交付前已打开岗位页，职位与公司信息一致",
      "url": "https://www.zhipin.com/"
    }
  ],
  "fallback_note": null
}
```

## 字段约束

- `directions` 必须正好 3 个。
- `jobs` 为 0–5 个。没有职位时传空数组，并在 `fallback_note` 说明原因。
- `jobs[].source` 必须为 `BOSS直聘`，`jobs[].url` 必须是 `zhipin.com` 链接。脚本会拒绝猎聘、智联等外部链接。
- `compliance` 只允许 `exact`（5 星）、`related`（3 星）、`relaxed`（2 星）或 `unavailable`（0 星）。
- `tier` 建议使用“主攻方向”“相邻方向”“探索方向”。
- `url` 必须填 BOSS 页面中真实可见的 `zhipin.com` 职位链接，不能为空，也不能使用猎聘等替代平台。
- `verification` 必填，写实际核验方式；未打开或无法交叉核验的岗位不要进入 `jobs`。
- 不把账号名、手机号、Cookie、登录凭证或任何私密消息写入 JSON。

## 报告呈现

- 标题：固定显示“你的 AI 转岗 / 从这里开始”，在第二行右侧放置绿色小字 `@搞一神 研发`，不要另起一行放在标题上方。
- 首屏右侧自动嵌入 `assets/avatar.png` 圆形头像；脚本会把图片转成 data URI，保证报告单独分享时头像仍能显示。
- 第一段：转型定位。
- 第二段：三个方向卡，含匹配度、理由、搜索词和门槛。
- 第三段：职位卡，含达标状态、匹配理由、风险和可点击链接。
- 页脚：再次显示 `@搞一神`，并注明职位链接均来自 BOSS 直聘、职位信息以实时页面为准。
- 主标题固定为“你的 AI 转岗从这里开始”，首屏文案使用第二人称和自然口语，不使用职业咨询腔。
- 色系固定为白色、柔和绿色和浅黄色；`01/02/03`、星级和匹配度使用浅黄色，不使用棕色、红色或珊瑚色。
