#!/usr/bin/env python3
"""Render a self-contained, mobile-friendly AI career transition report."""

from __future__ import annotations

import argparse
import base64
import html
import json
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlparse


BRAND = "@搞一神"
PRODUCT = "AI转岗方向匹配器-搞一神"
AVATAR_PATH = Path(__file__).resolve().parent.parent / "assets" / "avatar.png"
ALLOWED_COMPLIANCE = {"exact", "related", "relaxed", "unavailable"}


def text(value: object, *, required: bool = False, field: str = "field") -> str:
    raw = "" if value is None else str(value).strip()
    if required and not raw:
        raise ValueError(f"{field} 不能为空")
    return html.escape(raw).replace("\n", "<br>")


def attr(value: object) -> str:
    return html.escape(str(value), quote=True)


def boss_job_url(value: object) -> str:
    raw = "" if value is None else str(value).strip()
    if not raw:
        raise ValueError("最终职位必须提供 BOSS 直聘链接")
    parsed = urlparse(raw)
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in {"http", "https"} or not (host == "zhipin.com" or host.endswith(".zhipin.com")):
        raise ValueError(f"最终职位链接必须是 BOSS 直聘 zhipin.com 链接: {raw}")
    return attr(raw)


def star_rating(stars: int, label: str) -> str:
    stars = max(0, min(5, stars))
    star_html = "".join(
        f'<span class="star{" is-filled" if index < stars else ""}">★</span>'
        for index in range(5)
    )
    return (
        f'<span class="match-rating" aria-label="匹配度：{attr(label)}，{stars} 星">'
        f'<span class="stars" aria-hidden="true">{star_html}</span>'
        f'<span class="match-label">{text(label)}</span>'
        "</span>"
    )


def direction_stars(fit: str) -> int:
    if fit == "高":
        return 5
    if fit == "中高":
        return 3
    if fit == "中":
        return 2
    if fit == "中低":
        return 1
    return 1


def avatar_data_uri() -> str:
    if not AVATAR_PATH.exists():
        return ""
    encoded = base64.b64encode(AVATAR_PATH.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def load_report(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"找不到输入文件: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON 格式错误: {exc}") from exc

    if not isinstance(data, dict):
        raise ValueError("报告根节点必须是 JSON 对象")
    positioning = data.get("positioning")
    directions = data.get("directions")
    jobs = data.get("jobs", [])

    if not isinstance(positioning, dict):
        raise ValueError("positioning 必须是对象")
    if not isinstance(directions, list) or len(directions) != 3:
        raise ValueError("directions 必须正好包含 3 个方向")
    if not isinstance(jobs, list) or len(jobs) > 5:
        raise ValueError("jobs 必须是数组，且最多 5 个职位")

    text(positioning.get("headline"), required=True, field="positioning.headline")
    text(positioning.get("summary"), required=True, field="positioning.summary")

    for index, direction in enumerate(directions, start=1):
        if not isinstance(direction, dict):
            raise ValueError(f"directions[{index}] 必须是对象")
        for key in ("tier", "title", "fit", "reason", "threshold"):
            text(direction.get(key), required=True, field=f"directions[{index}].{key}")
        terms = direction.get("search_terms")
        if not isinstance(terms, list) or not terms or not all(str(item).strip() for item in terms):
            raise ValueError(f"directions[{index}].search_terms 必须是非空字符串数组")

    for index, job in enumerate(jobs, start=1):
        if not isinstance(job, dict):
            raise ValueError(f"jobs[{index}] 必须是对象")
        for key in ("title", "city", "salary", "source", "reason", "risk", "verification"):
            text(job.get(key), required=True, field=f"jobs[{index}].{key}")
        if str(job.get("source")).strip() != "BOSS直聘":
            raise ValueError(f"jobs[{index}].source 必须是 BOSS直聘")
        compliance = str(job.get("compliance", "exact"))
        if compliance not in ALLOWED_COMPLIANCE:
            raise ValueError(f"jobs[{index}].compliance 只能是 {sorted(ALLOWED_COMPLIANCE)}")
        boss_job_url(job.get("url"))

    return data


def render_directions(directions: list[dict]) -> str:
    cards = []
    for index, direction in enumerate(directions, start=1):
        terms = "".join(
            f'<span class="term">{text(item)}</span>' for item in direction["search_terms"]
        )
        cards.append(
            f"""
            <article class="direction-card">
              <div class="card-kicker">
                <span class="direction-index">{index:02d}</span>
                <span class="tier-pill">{text(direction['tier'])}</span>
                {star_rating(direction_stars(str(direction['fit'])), f"匹配度 {direction['fit']}")}
              </div>
              <h3>{text(direction['title'])}</h3>
              <p class="card-copy">{text(direction['reason'])}</p>
              <div class="card-block">
                <span class="block-label">🔎 BOSS 搜索词</span>
                <div class="terms">{terms}</div>
              </div>
              <div class="threshold">
                <span class="block-label">🚧 主要门槛</span>
                <p>{text(direction['threshold'])}</p>
              </div>
            </article>
            """
        )
    return "".join(cards)


def render_jobs(jobs: list[dict], fallback_note: str | None) -> str:
    if not jobs:
        note = text(fallback_note) if fallback_note else "当前没有足够可靠的职位数据。"
        return f"""
        <div class="empty-state">
          <span class="empty-label">暂无具体职位</span>
          <h3>先把方向看清，再补充 BOSS 页面</h3>
          <p>{note}</p>
        </div>
        """

    cards = []
    badge_map = {
        "exact": ("完全符合", "badge-exact", 5),
        "related": ("较符合", "badge-related", 3),
        "relaxed": ("放宽后可选", "badge-relaxed", 2),
        "unavailable": ("信息不足", "badge-muted", 0),
    }
    for index, job in enumerate(jobs, start=1):
        compliance = str(job.get("compliance", "exact"))
        default_badge, _, stars = badge_map[compliance]
        company = text(job.get("company")) if job.get("company") else "公司未展示"
        url = boss_job_url(job.get("url"))
        if url:
            action = (
                f'<a class="job-link" href="{url}" target="_blank" rel="noopener noreferrer">'
                '查看 BOSS 职位 <span aria-hidden="true">↗</span></a>'
            )
        else:
            action = '<span class="job-link job-link-disabled">请在 BOSS 中搜索该职位</span>'

        cards.append(
            f"""
            <article class="job-card">
              <div class="job-number">{index:02d}</div>
              <div class="job-main">
                <div class="job-topline">
                  <div>
                    <h3>{text(job['title'])}</h3>
                    <p class="company">{company}</p>
                  </div>
                  {star_rating(stars, job.get('compliance_note') or default_badge)}
                </div>
                <div class="job-meta">
                  <span>{text(job['city'])}</span>
                  <span>{text(job['salary'])}</span>
                  <span class="source-tag">{text(job['source'])}</span>
                </div>
                <div class="job-verification"><span aria-hidden="true">✓</span> {text(job['verification'])}</div>
                <div class="job-detail-grid">
                  <div>
                    <span class="block-label">💡 为什么适合你</span>
                    <p>{text(job['reason'])}</p>
                  </div>
                  <div>
                    <span class="block-label">⚠️ 主要风险</span>
                    <p>{text(job['risk'])}</p>
                  </div>
                </div>
                <div class="job-action">{action}</div>
              </div>
            </article>
            """
        )
    return "".join(cards)


def render_html(data: dict) -> str:
    generated_at = text(data.get("generated_at") or date.today().isoformat())
    headline = text(data["positioning"]["headline"])
    summary = text(data["positioning"]["summary"])
    directions_html = render_directions(data["directions"])
    jobs_html = render_jobs(data.get("jobs", []), data.get("fallback_note"))
    avatar_src = avatar_data_uri()
    avatar_html = (
        f'<div class="hero-avatar"><img src="{avatar_src}" alt="@搞一神头像"></div>'
        if avatar_src
        else ""
    )

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light">
  <title>{PRODUCT}｜{BRAND}</title>
  <style>
    :root {{
      --ink: #1f241f;
      --muted: #6b7068;
      --green: #4b7a66;
      --green-deep: #365e4e;
      --green-soft: #e8efeb;
      --yellow: #d8ae35;
      --yellow-light: #e4bd4f;
      --yellow-pale: #ffe9a8;
      --yellow-soft: #fff7db;
      --paper: #ffffff;
      --wash: #f4f6f2;
      --line: #e0e5df;
      --shadow: 0 12px 32px rgba(31, 36, 31, 0.08);
    }}

    * {{ box-sizing: border-box; }}
    html {{ scroll-behavior: smooth; }}
    body {{
      margin: 0;
      color: var(--ink);
      background: var(--wash);
      font-family: "Noto Sans SC", "PingFang SC", "Microsoft YaHei", sans-serif;
      line-height: 1.65;
      -webkit-font-smoothing: antialiased;
    }}
    a {{ color: inherit; }}
    ::selection {{ background: var(--yellow-soft); color: var(--ink); }}

    .hero {{
      background: var(--paper);
      border-bottom: 1px solid var(--line);
    }}
    .hero-inner {{
      width: min(1080px, calc(100% - 40px));
      margin: 0 auto;
      padding: 54px 0 44px;
    }}
    .hero-head {{
      display: grid;
      grid-template-columns: minmax(0, 1fr) 132px;
      gap: 36px;
      align-items: center;
    }}
    .eyebrow {{
      margin: 0 0 14px;
      color: var(--yellow);
      font-size: 13px;
      font-weight: 800;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }}
    h1 {{
      margin: 0;
      max-width: 900px;
      font-size: 48px;
      line-height: 1.14;
      letter-spacing: 0;
      font-weight: 850;
    }}
    .headline-line {{ display: block; }}
    .hero-brand {{
      display: inline-block;
      margin-left: 18px;
      color: var(--green);
      font-size: 16px;
      font-weight: 750;
      letter-spacing: 0;
      white-space: nowrap;
      vertical-align: 8px;
    }}
    .hero-avatar {{
      width: 132px;
      height: 132px;
      border-radius: 50%;
      padding: 4px;
      background: var(--green-soft);
      box-shadow: 0 12px 28px rgba(31, 36, 31, 0.12);
    }}
    .hero-avatar img {{
      display: block;
      width: 100%;
      height: 100%;
      border-radius: 50%;
      object-fit: cover;
    }}
    .hero-copy {{
      margin: 20px 0 0;
      max-width: 780px;
      color: var(--muted);
      font-size: 17px;
    }}
    .hero-note {{
      max-width: 720px;
      margin-top: 28px;
      border-left: 3px solid var(--green);
      padding: 2px 0 2px 18px;
      color: var(--muted);
      font-size: 14px;
    }}
    .hero-note strong {{ display: block; color: var(--ink); font-size: 16px; margin-bottom: 4px; }}

    main {{ overflow: hidden; }}
    .section {{ padding: 54px 0; }}
    .section-light {{ background: var(--paper); }}
    .section-wash {{ background: var(--wash); }}
    .section-inner {{ width: min(1080px, calc(100% - 40px)); margin: 0 auto; }}
    .section-heading {{
      display: grid;
      grid-template-columns: 52px minmax(0, 1fr);
      gap: 18px;
      margin-bottom: 28px;
      align-items: start;
    }}
    .section-index {{
      display: inline-flex;
      width: 44px;
      height: 44px;
      border-radius: 8px;
      align-items: center;
      justify-content: center;
      background: var(--green);
      color: var(--yellow-pale);
      font-size: 13px;
      font-weight: 800;
    }}
    .section-heading h2 {{ margin: 0; font-size: 27px; line-height: 1.25; letter-spacing: 0; }}
    .section-heading p {{ margin: 6px 0 0; color: var(--muted); font-size: 14px; }}

    .positioning-panel {{
      background: var(--green);
      color: #fff;
      border-radius: 8px;
      padding: 38px 40px;
      box-shadow: var(--shadow);
    }}
    .positioning-panel .eyebrow {{ color: var(--yellow-pale); }}
    .positioning-panel h3 {{
      margin: 0;
      max-width: 850px;
      font-size: 32px;
      line-height: 1.3;
      letter-spacing: 0;
    }}
    .positioning-panel p {{
      margin: 18px 0 0;
      max-width: 880px;
      color: rgba(255, 255, 255, 0.8);
      font-size: 16px;
    }}

    .direction-grid {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 18px;
    }}
    .direction-card, .job-card {{
      background: var(--paper);
      border: 1px solid var(--line);
      border-radius: 8px;
      box-shadow: 0 6px 20px rgba(23, 34, 31, 0.05);
    }}
    .direction-card {{ padding: 24px; min-height: 360px; }}
    .card-kicker {{ display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-bottom: 20px; }}
    .direction-index {{ color: var(--yellow); font-size: 20px; font-weight: 850; margin-right: 4px; }}
    .tier-pill {{
      display: inline-flex;
      align-items: center;
      min-height: 26px;
      border-radius: 999px;
      padding: 3px 10px;
      font-size: 12px;
      font-weight: 750;
      white-space: nowrap;
    }}
    .tier-pill {{ background: var(--green-soft); color: var(--green); }}
    .match-rating {{
      display: inline-flex;
      align-items: center;
      flex-wrap: wrap;
      gap: 6px;
      min-height: 26px;
      border-radius: 999px;
      padding: 3px 10px;
      background: var(--yellow-soft);
      color: var(--green);
      font-size: 12px;
      font-weight: 750;
    }}
    .stars {{ display: inline-flex; gap: 1px; letter-spacing: 0; white-space: nowrap; }}
    .star {{ color: #d9d8cf; font-size: 13px; line-height: 1; }}
    .star.is-filled {{ color: var(--yellow-light); }}
    .match-label {{ white-space: nowrap; }}
    .direction-card h3, .job-card h3 {{ margin: 0; font-size: 22px; line-height: 1.35; letter-spacing: 0; }}
    .card-copy {{ color: var(--muted); font-size: 14px; margin: 12px 0 0; }}
    .card-block {{ margin-top: 22px; }}
    .block-label {{
      display: block;
      color: var(--muted);
      font-size: 12px;
      font-weight: 800;
      letter-spacing: 0.04em;
      margin-bottom: 7px;
    }}
    .terms {{ display: flex; flex-wrap: wrap; gap: 6px; }}
    .term {{
      display: inline-flex;
      border: 1px solid var(--line);
      background: #f8faf9;
      border-radius: 6px;
      padding: 4px 8px;
      font-size: 12px;
      color: var(--ink);
    }}
    .threshold {{ border-top: 1px solid var(--line); margin-top: 22px; padding-top: 16px; }}
    .threshold p {{ margin: 0; color: var(--muted); font-size: 13px; }}

    .jobs-stack {{ display: grid; gap: 16px; }}
    .job-card {{ display: grid; grid-template-columns: 64px minmax(0, 1fr); overflow: hidden; }}
    .job-number {{
      display: flex;
      justify-content: center;
      padding-top: 28px;
      background: var(--yellow-soft);
      color: var(--yellow);
      font-size: 13px;
      font-weight: 850;
    }}
    .job-main {{ padding: 24px 26px 24px 24px; min-width: 0; }}
    .job-topline {{ display: flex; justify-content: space-between; gap: 18px; align-items: flex-start; min-width: 0; }}
    .job-topline > div {{ min-width: 0; }}
    .company {{ margin: 4px 0 0; color: var(--muted); font-size: 14px; }}
    .job-meta {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 14px; }}
    .job-meta span {{
      display: inline-flex;
      padding: 3px 9px;
      border-radius: 5px;
      background: #f4f6f5;
      color: var(--muted);
      font-size: 12px;
      font-weight: 650;
    }}
    .job-meta .source-tag {{
      background: var(--green-soft);
      color: var(--green);
      font-weight: 800;
    }}
    .job-verification {{
      display: flex;
      align-items: flex-start;
      gap: 6px;
      margin-top: 10px;
      color: var(--green);
      font-size: 12px;
      font-weight: 650;
      overflow-wrap: anywhere;
    }}
    .job-detail-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 24px;
      border-top: 1px solid var(--line);
      margin-top: 18px;
      padding-top: 18px;
    }}
    .job-detail-grid p {{ margin: 0; color: var(--muted); font-size: 14px; overflow-wrap: anywhere; }}
    .job-action {{ margin-top: 18px; }}
    .job-link {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      min-height: 40px;
      padding: 8px 14px;
      border-radius: 6px;
      background: var(--green);
      color: #fff;
      text-decoration: none;
      font-size: 13px;
      font-weight: 750;
    }}
    .job-link:hover {{ background: var(--green-deep); }}
    .job-link-disabled {{ background: #e8ecea; color: #68726e; }}
    .empty-state {{
      background: var(--paper);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 32px;
    }}
    .empty-label {{ color: var(--green); font-size: 13px; font-weight: 800; }}
    .empty-state h3 {{ margin: 8px 0 0; font-size: 22px; }}
    .empty-state p {{ margin: 10px 0 0; color: var(--muted); max-width: 720px; }}

    footer {{ background: var(--ink); color: #fff; padding: 30px 0; }}
    .footer-inner {{
      width: min(1080px, calc(100% - 40px));
      margin: 0 auto;
      display: flex;
      justify-content: space-between;
      gap: 24px;
      align-items: center;
      font-size: 12px;
    }}
    .footer-brand {{ font-size: 15px; font-weight: 850; }}
    .footer-note {{ color: rgba(255, 255, 255, 0.66); text-align: right; }}

    @media (max-width: 840px) {{
      .hero-inner {{ padding: 42px 0 34px; }}
      h1 {{ font-size: 38px; }}
      .direction-grid {{ grid-template-columns: 1fr; }}
      .direction-card {{ min-height: auto; }}
    }}
    @media (max-width: 620px) {{
      .hero-inner, .section-inner, .footer-inner {{ width: min(100% - 28px, 1080px); }}
      h1 {{ font-size: 31px; }}
      .hero-head {{ grid-template-columns: minmax(0, 1fr) 78px; gap: 12px; }}
      .hero-avatar {{ width: 78px; height: 78px; padding: 3px; }}
      .hero-brand {{ margin-left: 7px; font-size: 11px; vertical-align: 4px; }}
      .hero-copy {{ font-size: 15px; }}
      .section {{ padding: 38px 0; }}
      .section-heading {{ grid-template-columns: 42px minmax(0, 1fr); gap: 12px; }}
      .section-index {{ width: 38px; height: 38px; }}
      .section-heading h2 {{ font-size: 23px; }}
      .positioning-panel {{ padding: 26px 22px; }}
      .positioning-panel h3 {{ font-size: 25px; }}
      .direction-card {{ padding: 22px; }}
      .job-card {{ grid-template-columns: 44px minmax(0, 1fr); }}
      .job-number {{ padding-top: 24px; font-size: 12px; }}
      .job-main {{ padding: 22px 18px; }}
      .job-topline {{ flex-direction: column; gap: 10px; }}
      .match-rating {{ width: 100%; border-radius: 8px; align-items: flex-start; }}
      .match-label {{ white-space: normal; overflow-wrap: anywhere; }}
      .job-detail-grid {{ grid-template-columns: 1fr; gap: 16px; }}
      .job-link {{ width: 100%; }}
      .footer-inner {{ align-items: flex-start; flex-direction: column; }}
      .footer-note {{ text-align: left; }}
    }}
    @media print {{
      body {{ background: #fff; }}
      .section {{ padding: 28px 0; break-inside: avoid; }}
      .direction-card, .job-card, .positioning-panel {{ box-shadow: none; break-inside: avoid; }}
      .job-link {{ print-color-adjust: exact; -webkit-print-color-adjust: exact; }}
    }}
  </style>
</head>
<body>
  <header class="hero">
    <div class="hero-inner">
      <div class="hero-head">
        <h1>
          <span class="headline-line">你的 AI 转岗</span>
          <span class="headline-line">从这里开始<span class="hero-brand">{BRAND} 研发</span></span>
        </h1>
        {avatar_html}
      </div>
      <p class="hero-copy">帮你从已经做过的事出发，找到更适合你的 AI 方向，再看看有哪些岗位值得先了解。</p>
      <div class="hero-note">
        <strong>不用从零重做一份职业</strong>
        你已经走过的路，也可能正好是进入 AI 的起点。
      </div>
    </div>
  </header>

  <main>
    <section class="section section-light" id="positioning">
      <div class="section-inner">
        <div class="section-heading">
          <span class="section-index">01</span>
          <div>
            <h2>适合你的切入路径</h2>
            <p>先找到最短的那条路，再决定下一步。</p>
          </div>
        </div>
        <div class="positioning-panel">
          <p class="eyebrow">Your shortest path</p>
          <h3>{headline}</h3>
          <p>{summary}</p>
        </div>
      </div>
    </section>

    <section class="section section-wash" id="directions">
      <div class="section-inner">
        <div class="section-heading">
          <span class="section-index">02</span>
          <div>
            <h2>你的三个可切入方向</h2>
            <p>主攻、相邻、探索，先看清优先级，不用一次选死。</p>
          </div>
        </div>
        <div class="direction-grid">{directions_html}</div>
      </div>
    </section>

    <section class="section section-light" id="jobs">
      <div class="section-inner">
        <div class="section-heading">
          <span class="section-index">03</span>
          <div>
            <h2>值得你先看看的岗位</h2>
            <p>最多 5 个，匹配越高，越值得先了解。</p>
          </div>
        </div>
        <div class="jobs-stack">{jobs_html}</div>
      </div>
    </section>
  </main>

  <footer>
    <div class="footer-inner">
      <div>
        <div class="footer-brand">{BRAND}</div>
        <div>{PRODUCT} · 生成于 {generated_at}</div>
      </div>
      <div class="footer-note">职位链接均来自 BOSS 直聘，职位信息以实时页面为准。<br>本报告用于方向参考，不代表录用或薪资承诺。</div>
    </div>
  </footer>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Render AI career transition HTML report")
    parser.add_argument("input", type=Path, help="input JSON file")
    parser.add_argument("output", type=Path, help="output HTML file")
    args = parser.parse_args()

    try:
        report = load_report(args.input)
        output_html = render_html(report)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output_html, encoding="utf-8")
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(args.output.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
