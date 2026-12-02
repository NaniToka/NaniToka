#!/usr/bin/env python3
"""Generate unified Aura-styled profile cards from GitHub's public API and contribution calendar."""

import html
import json
import os
import re
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

USER = "NaniToka"
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets"
TODAY = datetime.now(timezone.utc).date()
TOKENS = list(dict.fromkeys(t for t in (os.environ.get("STATS_TOKEN"), os.environ.get("GITHUB_TOKEN")) if t))
LANG_COLORS = {
    "Python": "#5594c8",
    "TypeScript": "#4b8cd2",
    "HTML": "#e55b38",
    "JavaScript": "#f1e05a",
    "C": "#8f8f8f",
    "CSS": "#663399",
    "C++": "#f34b7d",
    "Java": "#b07219",
    "Shell": "#89e051",
    "Dockerfile": "#384d54",
    "Jupyter Notebook": "#da5b0b",
}
FALLBACK_LANG_PALETTE = ["#58a6ff", "#a371f7", "#2ad5ef", "#43d55c", "#f1e05a", "#8b949e"]
LEVEL_OPACITIES = {0: ("#e6edf3", "0.07"), 1: ("#58a6ff", "0.34"), 2: ("#58a6ff", "0.55"), 3: ("#58a6ff", "0.78"), 4: ("#58a6ff", "1")}
DAY_PATTERN = re.compile(
    r'<td\b[^>]*data-date="(?P<day>\d{4}-\d{2}-\d{2})"[^>]*data-level="(?P<level>\d)"[^>]*>\s*</td>'
    r'\s*<tool-tip\b[^>]*>(?P<label>[^<]+)</tool-tip>',
    re.S,
)


def fetch(url, api=False):
    attempts = TOKENS + [None] if api else [None]
    errors = []
    for token in attempts:
        command = [
            "curl", "-L", "-sS", "--fail", "--max-time", "45",
            "-H", "User-Agent: NaniToka-profile-stats", url,
        ]
        if api:
            command[1:1] = ["-H", "Accept: application/vnd.github+json"]
        if token:
            command[1:1] = ["-H", f"Authorization: Bearer {token}"]
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode == 0:
            return result.stdout
        errors.append(result.stderr.strip())
    raise RuntimeError(f"Unable to fetch {url}: {'; '.join(errors)}")


def fetch_json(url):
    return json.loads(fetch(url, api=True))


def contribution_data():
    source = fetch(f"https://github.com/users/{USER}/contributions")
    plain = html.unescape(re.sub(r"<[^>]+>", " ", source))
    plain = re.sub(r"\s+", " ", plain)
    total_match = re.search(r"([\d,]+) contributions in the last year", plain)
    if not total_match:
        raise RuntimeError("GitHub contribution total was not found")
    total = int(total_match.group(1).replace(",", ""))

    days = {}
    levels = {}
    for match in DAY_PATTERN.finditer(source):
        day = datetime.strptime(match.group("day"), "%Y-%m-%d").date()
        if day > TODAY:
            continue
        label = match.group("label")
        if label.startswith("No contributions"):
            count = 0
        else:
            count_match = re.match(r"([\d,]+) contributions? on", label)
            if not count_match:
                raise RuntimeError(f"Unexpected contribution label: {label}")
            count = int(count_match.group(1).replace(",", ""))
        days[day] = count
        levels[day] = int(match.group("level"))

    if not days or sum(days.values()) != total:
        raise RuntimeError(
            f"Contribution calendar mismatch: header={total}, days={sum(days.values())}"
        )
    return total, days, levels


def streaks(days):
    longest = (0, None, None)
    run = 0
    start = None
    for day in sorted(days):
        if days[day] > 0:
            if run == 0:
                start = day
            run += 1
            if run > longest[0]:
                longest = (run, start, day)
        else:
            run = 0

    cursor = TODAY if days.get(TODAY, 0) > 0 else TODAY - timedelta(days=1)
    end = cursor
    current = 0
    while days.get(cursor, 0) > 0:
        current += 1
        cursor -= timedelta(days=1)
    current_start = end - timedelta(days=current - 1) if current else None
    return (current, current_start, end if current else None), longest


def fmt_short(day):
    return day.strftime("%b %d, '%y") if day else "No active streak"


def aura_shell(card_id, height, aria_label, body, rings=False, extra_defs="", extra_css=""):
    """Wrap card content in the shared Aura dark glass background, orbs, and rounded borders."""
    ry0 = round(height * 0.46)
    ry1 = round(height * 0.42)
    ry2 = round(height * 0.34)
    cy0 = round(height * 0.18)
    cy1 = round(height * 0.22)
    cy2 = round(height * 0.88)
    cy3 = round(height * 0.78)
    ring_markup = ""
    if rings:
        ring_markup = """
    <circle class="ring-p" cx="760" cy="60" r="18" fill="none" stroke="#e6edf3" stroke-opacity="0.34"/>
    <circle class="ring-p" cx="760" cy="60" r="32" fill="none" stroke="#e6edf3" stroke-opacity="0.20"/>
    <circle cx="792" cy="60" r="3.5" fill="#58a6ff"/>"""
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="860" height="{height}" viewBox="0 0 860 {height}" role="img" aria-label="{html.escape(aria_label)}">
  <defs>
    <linearGradient id="{card_id}-bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0d1117"/>
      <stop offset="54%" stop-color="#161b22"/>
      <stop offset="100%" stop-color="#0d1117"/>
    </linearGradient>
    <radialGradient id="{card_id}-orb-0" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#58a6ff" stop-opacity="0.72"/>
      <stop offset="58%" stop-color="#58a6ff" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="#58a6ff" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="{card_id}-orb-1" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#39d353" stop-opacity="0.5"/>
      <stop offset="58%" stop-color="#39d353" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="#39d353" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="{card_id}-orb-2" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#a371f7" stop-opacity="0.72"/>
      <stop offset="58%" stop-color="#a371f7" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="#a371f7" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="{card_id}-orb-3" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#22d3ee" stop-opacity="0.5"/>
      <stop offset="58%" stop-color="#22d3ee" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="#22d3ee" stop-opacity="0"/>
    </radialGradient>
    {extra_defs}
  </defs>
  <style>
    #{card_id} .orb-a {{ animation: {card_id}-float-a 9s ease-in-out infinite; }}
    #{card_id} .orb-b {{ animation: {card_id}-float-b 11s ease-in-out infinite 1.1s; }}
    #{card_id} .orb-c {{ animation: {card_id}-float-c 13s ease-in-out infinite 0.6s; }}
    #{card_id} .ring-p {{ animation: {card_id}-ring 8s ease-in-out infinite; }}
    #{card_id} .bar-a {{ animation: {card_id}-bar 1.15s ease-out both; }}
    #{card_id} .cursor-p {{ animation: {card_id}-cursor 1.1s step-end infinite; }}
    @keyframes {card_id}-float-a {{ 0%,100% {{ transform: translate(0,0); opacity: .58; }} 50% {{ transform: translate(28px,-20px); opacity: .86; }} }}
    @keyframes {card_id}-float-b {{ 0%,100% {{ transform: translate(0,0); opacity: .42; }} 50% {{ transform: translate(-24px,18px); opacity: .72; }} }}
    @keyframes {card_id}-float-c {{ 0%,100% {{ transform: translate(0,0) scale(1); opacity: .34; }} 50% {{ transform: translate(18px,-12px) scale(1.18); opacity: .62; }} }}
    @keyframes {card_id}-ring {{ 0%,100% {{ opacity: .06; }} 50% {{ opacity: .22; }} }}
    @keyframes {card_id}-bar {{ from {{ opacity: 0.45; }} to {{ opacity: 0.95; }} }}
    @keyframes {card_id}-cursor {{ 0%,49% {{ opacity: 1; }} 50%,100% {{ opacity: 0; }} }}
    {extra_css}
  </style>
  <g id="{card_id}" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif">
    <rect width="860" height="{height}" rx="20" fill="url(#{card_id}-bg)"/>
    <ellipse class="orb-a" cx="138" cy="{cy0}" rx="206" ry="{ry0}" fill="url(#{card_id}-orb-0)"/>
    <ellipse class="orb-b" cx="654" cy="{cy1}" rx="241" ry="{ry1}" fill="url(#{card_id}-orb-1)"/>
    <ellipse class="orb-c" cx="499" cy="{cy2}" rx="310" ry="{ry2}" fill="url(#{card_id}-orb-2)"/>
    <ellipse class="orb-b" cx="826" cy="{cy3}" rx="172" ry="{ry1}" fill="url(#{card_id}-orb-3)"/>
    {ring_markup}
    <rect x="28" y="26" width="804" height="{height - 54}" rx="20" fill="rgba(8,8,12,0.5)" stroke="#58a6ff" stroke-opacity="0.48"/>
    {body}
    <rect x="0.5" y="0.5" width="859" height="{height - 1}" rx="19.5" fill="none" stroke="#58a6ff" stroke-opacity="0.62"/>
  </g>
</svg>"""


def streak_svg(total, current, longest):
    curr_range = f"{fmt_short(current[1])} — {fmt_short(current[2])}" if current[0] else "No active streak"
    long_range = f"{fmt_short(longest[1])} — {fmt_short(longest[2])}" if longest[0] else "No streak recorded"
    ring_grad = """<linearGradient id="streak-ring-grad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#58a6ff"/>
      <stop offset="55%" stop-color="#a371f7"/>
      <stop offset="100%" stop-color="#2ad5ef"/>
    </linearGradient>"""
    body = f"""
    <text x="46" y="61" font-size="28" font-weight="850" letter-spacing="-0.5" fill="#e6edf3">Contribution Streak</text>
    <text x="48" y="84" font-size="13" font-weight="650" letter-spacing="1.0" fill="#8b949e">Public rolling calendar · verified consistency</text>

    <rect x="42" y="96" width="248" height="120" rx="18" fill="rgba(8,8,12,0.5)" stroke="#58a6ff" stroke-opacity="0.72"/>
    <text x="64" y="126" font-size="12" font-weight="800" letter-spacing="1.2" fill="#8b949e">Total Contributions</text>
    <text x="64" y="166" font-size="34" font-weight="900" letter-spacing="-0.8" fill="#58a6ff">{total:,}</text>
    <text x="64" y="186" font-size="11" font-weight="600" fill="#8b949e">Rolling 12 months</text>
    <rect x="64" y="198" width="204" height="6" rx="3" fill="rgba(255,255,255,0.1)"/>
    <rect class="bar-a" x="64" y="198" width="168" height="6" rx="3" fill="#58a6ff" opacity="0.9"/>

    <rect x="306" y="96" width="248" height="120" rx="18" fill="rgba(8,8,12,0.5)" stroke="#a371f7" stroke-opacity="0.78"/>
    <circle cx="430" cy="138" r="26" fill="none" stroke="url(#streak-ring-grad)" stroke-width="4.5"/>
    <circle cx="430" cy="111" r="7" fill="#0d1117"/>
    <path d="M430 103 c2.4 3.4 4.8 5.8 4.8 8.5 a4.8 4.8 0 0 1 -9.6 0 c0-2.7 2.4-5.1 4.8-8.5z" fill="#a371f7"/>
    <text x="430" y="147" text-anchor="middle" font-size="25" font-weight="900" fill="#e6edf3">{current[0]}</text>
    <text x="430" y="183" text-anchor="middle" font-size="12" font-weight="800" letter-spacing="1.0" fill="#a371f7">Current Streak</text>
    <text x="430" y="201" text-anchor="middle" font-size="11" font-weight="600" fill="#8b949e">{html.escape(curr_range)}</text>

    <rect x="570" y="96" width="248" height="120" rx="18" fill="rgba(8,8,12,0.5)" stroke="#58a6ff" stroke-opacity="0.72"/>
    <text x="592" y="126" font-size="12" font-weight="800" letter-spacing="1.2" fill="#8b949e">Longest Streak</text>
    <text x="592" y="166" font-size="34" font-weight="900" letter-spacing="-0.8" fill="#2ad5ef">{longest[0]}</text>
    <text x="592" y="186" font-size="11" font-weight="600" fill="#8b949e">{html.escape(long_range)}</text>
    <rect x="592" y="198" width="204" height="6" rx="3" fill="rgba(255,255,255,0.1)"/>
    <rect class="bar-a" x="592" y="198" width="142" height="6" rx="3" fill="#2ad5ef" opacity="0.9"/>"""
    return aura_shell("gs-streak", 260, "Contribution Streak", body, rings=True, extra_defs=ring_grad)


def stats_svg(stars, contributions, owned_repos, followers):
    max_bar = 136
    items = [
        ("Stars", f"{stars:,}", "#58a6ff", max(14, min(max_bar, round(max_bar * min(1.0, stars / 1000))))),
        ("Contributions", f"{contributions:,}", "#2ad5ef", max_bar),
        ("Repos", f"{owned_repos:,}", "#a371f7", max(14, min(max_bar, round(max_bar * min(1.0, owned_repos / 120))))),
        ("Followers", f"{followers:,}", "#43d55c", max(14, min(max_bar, round(max_bar * min(1.0, followers / 100))))),
    ]
    tiles = []
    for idx, (label, val, color, bar_w) in enumerate(items):
        x = 34 + idx * 204
        tiles.append(f"""
    <rect x="{x}" y="92" width="180" height="122" rx="18" fill="rgba(8,8,12,0.5)" stroke="#58a6ff" stroke-opacity="0.72"/>
    <text x="{x + 22}" y="126" font-size="12" font-weight="800" letter-spacing="1.4" fill="#8b949e">{html.escape(label)}</text>
    <text x="{x + 22}" y="166" font-size="35" font-weight="900" letter-spacing="-0.8" fill="{color}">{html.escape(val)}</text>
    <rect x="{x + 22}" y="186" width="{max_bar}" height="7" rx="3.5" fill="rgba(255,255,255,0.1)"/>
    <rect class="bar-a" x="{x + 22}" y="186" width="{bar_w}" height="7" rx="3.5" fill="{color}" opacity="0.9"/>""")

    body = f"""
    <text x="46" y="61" font-size="28" font-weight="850" letter-spacing="-0.5" fill="#e6edf3">Profile Signal</text>
    <text x="48" y="84" font-size="13" font-weight="650" letter-spacing="1.2" fill="#8b949e">Live GitHub telemetry · verified profile stats</text>
    {''.join(tiles)}"""
    return aura_shell("gs-stats", 260, "Profile Signal", body, rings=True)


def languages_svg(languages, repo_count):
    total = sum(languages.values())
    if total <= 0:
        raise RuntimeError("No language bytes were returned")
    ranked = sorted(languages.items(), key=lambda item: item[1], reverse=True)
    visible = ranked[:5]

    rows = []
    for idx, (name, size) in enumerate(visible):
        color = LANG_COLORS.get(name, FALLBACK_LANG_PALETTE[idx % len(FALLBACK_LANG_PALETTE)])
        pct = max(1, round(size * 100 / total))
        bar_w = max(16, min(466, round(466 * size / total)))
        y_text = 112 + idx * 32
        rows.append(f"""
    <circle cx="54" cy="{y_text - 5}" r="5" fill="{color}"/>
    <text x="72" y="{y_text}" font-size="14" font-weight="800" fill="#e6edf3">{html.escape(name)}</text>
    <text x="306" y="{y_text}" font-size="13" font-weight="850" fill="{color}" text-anchor="end">{pct}%</text>
    <rect x="330" y="{y_text - 14}" width="466" height="9" rx="4.5" fill="rgba(255,255,255,0.12)"/>
    <rect class="bar-a" x="330" y="{y_text - 14}" width="{bar_w}" height="9" rx="4.5" fill="{color}" opacity="0.95"/>""")

    body = f"""
    <text x="46" y="61" font-size="27" font-weight="850" letter-spacing="-0.4" fill="#e6edf3">Language Stack</text>
    <text x="48" y="84" font-size="13" font-weight="650" letter-spacing="1.1" fill="#8b949e">Repository-weighted across {repo_count} repositories</text>
    <text x="685" y="62" font-size="14" font-weight="750" fill="#58a6ff">&gt; stack.scan</text>
    <text class="cursor-p" x="786" y="62" font-size="14" font-weight="850" fill="#58a6ff">_</text>
    {''.join(rows)}"""
    return aura_shell("gs-stack", 280, "Language Stack", body)


def activity_svg(total, days, levels):
    # GitHub calendar spans 53 columns ending on TODAY's week (Sunday=0..Saturday=6)
    end_sunday = TODAY - timedelta(days=(TODAY.weekday() + 1) % 7)
    start_sunday = end_sunday - timedelta(weeks=52)
    cells = []
    for week in range(53):
        for dow in range(7):
            day = start_sunday + timedelta(days=week * 7 + dow)
            if day > TODAY:
                continue
            lvl = levels.get(day, 0)
            fill, op = LEVEL_OPACITIES.get(lvl, LEVEL_OPACITIES[0])
            cx = 60 + week * 14
            cy = 100 + dow * 14
            cells.append(f'<rect x="{cx}" y="{cy}" width="11" height="11" rx="2.5" fill="{fill}" fill-opacity="{op}"/>')

    legend = "".join(
        f'<rect x="{656 + idx * 15}" y="63" width="11" height="11" rx="2.5" fill="{col}" fill-opacity="{op}"/>'
        for idx, (col, op) in enumerate(LEVEL_OPACITIES.values())
    )
    body = f"""
    <text x="46" y="60" font-size="24" font-weight="850" letter-spacing="-0.4" fill="#e6edf3">Contribution Activity</text>
    <text x="48" y="84" font-size="13" font-weight="650" letter-spacing="0.6" fill="#8b949e">{total:,} contributions in the last year</text>
    <text x="648" y="72" font-size="11" fill="#8b949e" text-anchor="end">Less</text>
    {legend}
    <text x="737" y="72" font-size="11" fill="#8b949e">More</text>
    {''.join(cells)}"""
    return aura_shell("gs-heatmap", 230, "Contribution Activity", body)


def main():
    profile = fetch_json(f"https://api.github.com/users/{USER}")
    repos = fetch_json(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner&sort=updated")
    owned = [repo for repo in repos if not repo["fork"]]
    stars = sum(repo["stargazers_count"] for repo in owned)

    languages = {}
    for repo in owned:
        for name, size in fetch_json(repo["languages_url"]).items():
            languages[name] = languages.get(name, 0) + size

    total, days, levels = contribution_data()
    current, longest = streaks(days)

    OUT.mkdir(exist_ok=True)
    (OUT / "streak.svg").write_text(streak_svg(total, current, longest), encoding="utf-8")
    (OUT / "languages.svg").write_text(languages_svg(languages, len(owned)), encoding="utf-8")
    (OUT / "stats.svg").write_text(
        stats_svg(stars, total, len(owned), profile["followers"]), encoding="utf-8"
    )
    (OUT / "activity.svg").write_text(activity_svg(total, days, levels), encoding="utf-8")
    print(
        f"OK owned_repos={len(owned)} public_repos={profile['public_repos']} stars={stars} "
        f"followers={profile['followers']} contributions={total} current={current[0]} "
        f"longest={longest[0]} languages={len(languages)}"
    )


if __name__ == "__main__":
    main()
