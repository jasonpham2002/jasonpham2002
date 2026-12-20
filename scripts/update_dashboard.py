#!/usr/bin/env python3
"""Fetches live GitHub commit timing & language stats and renders assets/dashboard.svg in ocean blue."""
import html
import json
import os
import urllib.request
from datetime import datetime, timedelta, timezone

USERNAME = os.environ.get("USERNAME", "jasonpham2002")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
TZ_OFFSET_HOURS = -6  # America/Chicago (Dallas, TX)


def gh_get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "ocean-dashboard"})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_metrics():
    hourly = [0] * 24
    daily_counts = [0] * 7  # Sun=0 .. Sat=6
    lang_bytes = {}

    repos = gh_get(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner&sort=updated")
    for repo in repos:
        if repo.get("fork"):
            continue
        langs_url = repo.get("languages_url")
        if langs_url:
            try:
                for k, v in gh_get(langs_url).items():
                    lang_bytes[k] = lang_bytes.get(k, 0) + v
            except Exception:
                pass
        commits_url = f"https://api.github.com/repos/{USERNAME}/{repo['name']}/commits?author={USERNAME}&per_page=50"
        try:
            for c in gh_get(commits_url):
                date_str = c.get("commit", {}).get("author", {}).get("date")
                if not date_str:
                    continue
                dt = datetime.fromisoformat(date_str.replace("Z", "+00:00")) + timedelta(hours=TZ_OFFSET_HOURS)
                hourly[dt.hour] += 1
                day_idx = (dt.weekday() + 1) % 7  # Python Mon=0 -> Sun=0
                daily_counts[day_idx] += 1
        except Exception:
            pass

    day_names = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    daily = list(zip(day_names, daily_counts))

    total_b = sum(lang_bytes.values()) or 1
    top_langs = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)[:5]
    langs = [(k, max(1, round(v * 100 / total_b))) for k, v in top_langs]
    return hourly, daily, langs


def ocean_bar_color(ratio):
    if ratio >= 0.78:
        return "#0284c7"
    if ratio >= 0.52:
        return "#0ea5e9"
    if ratio >= 0.28:
        return "#38bdf8"
    return "#bae6fd"


def render_svg(hourly, daily, langs):
    max_h = max(hourly) or 1
    hourly_svg = []
    base_y = 166.0
    for hr, cnt in enumerate(hourly):
        x = 42 + hr * 36.2
        hourly_svg.append(f'    <text x="{x:.1f}" y="{base_y + 18:.1f}" text-anchor="middle" class="lbl">{hr:02d}</text>')
        if cnt > 0:
            r = cnt / max_h
            bh = max(12.0, r * 84.0)
            by = base_y - bh
            hourly_svg.append(f'    <rect x="{x - 6:.1f}" y="{by:.1f}" width="12" height="{bh:.1f}" rx="6" fill="{ocean_bar_color(r)}" />')
            hourly_svg.append(f'    <text x="{x:.1f}" y="{by - 6:.1f}" text-anchor="middle" class="cnt">{cnt}</text>')

    max_d = max(v for _, v in daily) or 1
    daily_svg = []
    d_base_y = 334.0
    for idx_d, (day, cnt) in enumerate(daily):
        x = 64 + idx_d * 54.0
        daily_svg.append(f'    <text x="{x:.1f}" y="{d_base_y + 18:.1f}" text-anchor="middle" class="lbl">{day}</text>')
        if cnt > 0:
            r = cnt / max_d
            bh = max(12.0, r * 78.0)
            by = d_base_y - bh
            daily_svg.append(f'    <rect x="{x - 6.5:.1f}" y="{by:.1f}" width="13" height="{bh:.1f}" rx="6.5" fill="{ocean_bar_color(r)}" />')
            daily_svg.append(f'    <text x="{x:.1f}" y="{by - 6:.1f}" text-anchor="middle" class="cnt">{cnt}</text>')

    lang_colors = ["#0284c7", "#0ea5e9", "#38bdf8", "#7dd3fc", "#bae6fd"]
    lang_svg = []
    for idx_l, (lname, pct) in enumerate(langs):
        y = 258 + idx_l * 22
        bw = max(6.0, (pct / 100.0) * 240.0)
        col = lang_colors[idx_l % len(lang_colors)]
        lang_svg.append(f'    <text x="590" y="{y + 10}" text-anchor="end" class="lbl">{html.escape(lname)}</text>')
        lang_svg.append(f'    <rect x="602.0" y="{y}" width="{bw:.1f}" height="12" rx="6" fill="{col}" />')
        lang_svg.append(f'    <text x="{602.0 + bw + 8:.1f}" y="{y + 10}" class="cnt">{pct}%</text>')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 452" width="920" height="452" role="img" aria-label="Jason Pham Coding Habits and 2026 Highlights Ocean Dashboard">
  <defs>
    <style>
      .sans {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Helvetica, Arial, sans-serif; }}
      .mono {{ font-family: "JetBrains Mono", "Fira Code", "SF Mono", Menlo, Consolas, monospace; }}
      .title {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; font-size: 15px; font-weight: 600; fill: #38bdf8; }}
      .sub   {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; font-size: 13.5px; font-weight: 500; fill: #38bdf8; }}
      .lbl   {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; font-size: 11px; fill: #64748b; }}
      .cnt   {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; font-size: 10.5px; fill: #94a3b8; }}
    </style>
    <linearGradient id="dash-top" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#0284c7" stop-opacity="0.2" />
      <stop offset="50%" stop-color="#38bdf8" stop-opacity="0.9" />
      <stop offset="100%" stop-color="#f8fafc" stop-opacity="0.3" />
    </linearGradient>
  </defs>

  <rect x="1" y="1" width="918" height="450" rx="14" ry="14" fill="#06090f" stroke="#1e3a5f" stroke-width="1.2" />
  <rect x="1" y="1" width="918" height="2" rx="1" fill="url(#dash-top)" />

  <g transform="translate(26, 34)">
    <path d="M 0,4 C 4,-5 12,-5 16,1 C 13,-1 10,0 9,4 C 13,1 19,1 23,4" fill="none" stroke="#38bdf8" stroke-width="1.8" stroke-linecap="round" />
    <text x="32" y="4" class="title">Coding habits and recent activity</text>
  </g>

  <text x="460" y="64" text-anchor="middle" class="sub">Commit activity per time of the day</text>
  <g>
{chr(10).join(hourly_svg)}
  </g>

  <text x="226" y="226" text-anchor="middle" class="sub">Commit activity per day</text>
  <g>
{chr(10).join(daily_svg)}
  </g>

  <text x="688" y="226" text-anchor="middle" class="sub">Language activity</text>
  <g>
{chr(10).join(lang_svg)}
  </g>

  <line x1="26" y1="368" x2="894" y2="368" stroke="#1e3a5f" stroke-width="1" opacity="0.65" />
  <g transform="translate(26, 382)">
    <text x="0" y="12" class="mono" font-size="11.5" font-weight="700" fill="#38bdf8">2026 HIGHLIGHTS</text>
    <g transform="translate(0, 22)">
      <circle cx="5" cy="8" r="3.5" fill="#38bdf8" />
      <text x="16" y="12" class="sans" font-size="12" font-weight="600" fill="#f8fafc">HackUTD '26 · 2nd Place (Goldman Sachs)</text>
      <text x="16" y="28" class="sans" font-size="11" fill="#94a3b8">LoanWick: AI commercial loan review and collateral portal</text>

      <circle cx="385" cy="8" r="3.5" fill="#7dd3fc" />
      <text x="396" y="12" class="sans" font-size="12" font-weight="600" fill="#f8fafc">First Open-Source Contrib</text>
      <text x="396" y="28" class="mono" font-size="11" fill="#bae6fd">pandas-dev/pandas</text>

      <circle cx="622" cy="8" r="3.5" fill="#f8fafc" />
      <text x="633" y="12" class="sans" font-size="12" font-weight="600" fill="#f8fafc">First Internship · FlyRankAI</text>
      <text x="633" y="28" class="mono" font-size="11" fill="#38bdf8">Machine Learning Intern</text>
    </g>
  </g>
</svg>
'''


if __name__ == "__main__":
    hourly, daily, langs = fetch_metrics()
    if sum(hourly) > 0 and langs:
        svg = render_svg(hourly, daily, langs)
        with open("assets/dashboard.svg", "w", encoding="utf-8") as f:
            f.write(svg)
        print("Updated assets/dashboard.svg with live GitHub metrics.")
    else:
        print("No public commit data returned; keeping existing assets/dashboard.svg.")
