#!/usr/bin/env python3
"""Fetch Wakatime stats from wakatime-proxy.namdd.workers.dev and render dark/light SVGs matching namdd.dev."""

from __future__ import annotations

import argparse
import html
import json
import re
import urllib.request
from pathlib import Path

API_URL = "https://wakatime-proxy.namdd.workers.dev/api/stats"
TOP_LANGUAGES_LIMIT = 10
RANGE_PATTERN = re.compile(r"^since\s+(\w+)\s+\d{1,2}\s+(\d{4})$")

# Mirrors vite-portfolio/src/lib/language-palette.ts
LANGUAGE_PALETTE: dict[str, str] = {
    "typescript": "#3178c6",
    "javascript": "#f1e05a",
    "python": "#3572A5",
    "solidity": "#AA6746",
    "go": "#00ADD8",
    "rust": "#dea584",
    "sql": "#dad8d8",
    "html": "#e34c26",
    "css": "#563d7c",
    "shell": "#89e051",
    "sh": "#89e051",
    "bash": "#89e051",
    "markdown": "#083fa1",
    "json": "#a3a3a3",
    "yaml": "#cb171e",
    "toml": "#9c4221",
    "dockerfile": "#384d54",
    "makefile": "#427819",
    "cmake": "#DA3434",
    "graphql": "#e10098",
    "protobuf": "#4285f4",
    "scss": "#c6538c",
    "sass": "#a53b70",
    "less": "#1d365d",
    "vue": "#41b883",
    "svelte": "#ff3e00",
    "astro": "#ff5d01",
    "mdx": "#fcb32c",
    "c": "#555555",
    "c++": "#f34b7d",
    "c#": "#178600",
    "java": "#b07219",
    "php": "#4F5D95",
    "ruby": "#701516",
    "swift": "#F05138",
    "kotlin": "#A97BFF",
    "dart": "#00B4AB",
    "elixir": "#6e4a7e",
    "haskell": "#5e5086",
    "scala": "#c22d40",
    "clojure": "#db5855",
    "f#": "#b845fc",
    "ocaml": "#3be133",
    "erlang": "#B83998",
    "groovy": "#4298b8",
    "lua": "#000080",
    "r": "#198CE7",
    "matlab": "#e16737",
    "julia": "#a270ba",
    "perl": "#0298c3",
    "vim script": "#199f4b",
    "prisma": "#2c3985",
}

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "surface": "#1a1a1a",
        "elevated": "#262626",
        "border": "#27272a",
        "text": "#ffffff",
        "text_soft": "#a1a1aa",
        "text_muted": "#71717a",
        "cyan": "#06b6d4",
        "sheen": "#ffffff",
        "sheen_opacity": "0.22",
    },
    "light": {
        "surface": "#f4f4f5",
        "elevated": "#e4e4e7",
        "border": "#e4e4e7",
        "text": "#18181b",
        "text_soft": "#52525b",
        "text_muted": "#71717a",
        "cyan": "#0891b2",
        "sheen": "#ffffff",
        "sheen_opacity": "0.35",
    },
}

FONT_SANS = "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
FONT_MONO = "'IBM Plex Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace"


def get_color_for(name: str, fallback: str | None = None) -> str:
    """Resolve GitHub/namdd.dev language hex color."""
    return LANGUAGE_PALETTE.get(name.lower()) or fallback or "#71717a"


def format_range_month_year(human_readable_range: str) -> str:
    """Mirror namdd.dev: 'since Dec 18 2019' -> 'Dec 2019'."""
    match = RANGE_PATTERN.match(human_readable_range.strip())
    if not match:
        return human_readable_range
    return f"{match.group(1)} {match.group(2)}"


def load_stats(input_path: str | None, url: str) -> dict:
    if input_path:
        return json.loads(Path(input_path).read_text(encoding="utf-8"))
    req = urllib.request.Request(url, headers={"User-Agent": "ddnam99-profile-updater"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def render_svg(payload: dict, theme_name: str) -> str:
    t = THEMES[theme_name]
    data = payload["data"]

    total_hours = round(float(data["total_seconds_including_other_language"]) / 3600)
    total_hours_str = f"~{total_hours:,} hrs"
    range_subtitle = f"since {format_range_month_year(data['human_readable_range'])}"
    daily_avg = str(data["human_readable_daily_average_including_other_language"])

    top_languages = sorted(
        data["languages"],
        key=lambda item: float(item["total_seconds"]),
        reverse=True,
    )[:TOP_LANGUAGES_LIMIT]
    top_lang = top_languages[0] if top_languages else None
    top_lang_name = str(top_lang["name"]) if top_lang else "—"
    top_lang_sub = (
        f"{float(top_lang['percent']):.1f}% of tracked time" if top_lang else "no data"
    )

    # 3 KPI Cards across 840px width: 268 * 3 + 18 * 2 = 840px
    kpis = [
        ("TOTAL CODING TIME", total_hours_str, range_subtitle, "34"),
        ("DAILY AVERAGE", daily_avg, "per day", "28"),
        ("TOP LANGUAGE", top_lang_name, top_lang_sub, "34"),
    ]
    kpi_svg_parts: list[str] = []
    for idx, (label, val, sub, val_size) in enumerate(kpis):
        x = idx * (268 + 18)
        kpi_svg_parts.append(
            f"""  <g transform="translate({x}, 0)">
    <rect x="0.5" y="0.5" width="267" height="125" rx="16" fill="{t['surface']}" stroke="{t['border']}" stroke-width="1" />
    <text x="26" y="34" fill="{t['text_muted']}" font-family="{FONT_MONO}" font-size="11" font-weight="500" letter-spacing="0.8">{html.escape(label)}</text>
    <text x="26" y="76" fill="{t['text']}" font-family="{FONT_SANS}" font-size="{val_size}" font-weight="700" letter-spacing="-0.6">{html.escape(val)}</text>
    <text x="26" y="102" fill="{t['text_muted']}" font-family="{FONT_MONO}" font-size="12">{html.escape(sub)}</text>
  </g>"""
        )

    # Language rows inside main card (y=144..596)
    row_svg_parts: list[str] = []
    track_x = 248
    track_w = 490
    row_start_y = 230
    row_step = 35
    for idx, lang in enumerate(top_languages):
        rank = idx + 1
        name = str(lang["name"])
        hours = int(float(lang["total_seconds"]) // 3600)
        percent = float(lang["percent"])
        color = get_color_for(name, lang.get("color"))
        fill_w = max(4.0, round(track_w * min(max(percent, 0.0), 100.0) / 100.0, 1))
        y = row_start_y + idx * row_step

        row_svg_parts.append(
            f"""    <g transform="translate(0, {y})">
      <text x="52" y="18" text-anchor="end" fill="{t['text_muted']}" font-family="{FONT_MONO}" font-size="12.5">{rank}.</text>
      <text x="68" y="13" fill="{t['text']}" font-family="{FONT_SANS}" font-size="13.5" font-weight="600">{html.escape(name)}</text>
      <text x="68" y="27" fill="{t['text_muted']}" font-family="{FONT_MONO}" font-size="11">{hours:,} hrs</text>
      <rect x="{track_x}" y="4" width="{track_w}" height="20" rx="6" fill="{t['elevated']}" />
      <rect x="{track_x}" y="4" width="{fill_w}" height="20" rx="6" fill="{color}" />
      <rect x="{track_x}" y="4" width="{fill_w}" height="10" rx="6" fill="{t['sheen']}" opacity="{t['sheen_opacity']}" />
      <text x="808" y="18" text-anchor="end" fill="{t['text']}" font-family="{FONT_MONO}" font-size="12.5" font-weight="600">{percent:.1f}%</text>
    </g>"""
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 604" width="840" height="604" role="img" aria-label="Wakatime Coding Activity — {html.escape(total_hours_str)} {html.escape(range_subtitle)}, Top language {html.escape(top_lang_name)}">
  <!-- 3 KPI Stat Cards -->
{chr(10).join(kpi_svg_parts)}

  <!-- Top 10 Languages Card -->
  <rect x="0.5" y="144.5" width="839" height="458" rx="16" fill="{t['surface']}" stroke="{t['border']}" stroke-width="1" />
  <text x="32" y="182" fill="{t['text']}" font-family="{FONT_SANS}" font-size="18" font-weight="700" letter-spacing="-0.2">Top 10 Languages — All Time</text>
  <text x="32" y="202" fill="{t['text_muted']}" font-family="{FONT_MONO}" font-size="12">Ranked by total time spent · Wakatime (@namdd72)</text>

{chr(10).join(row_svg_parts)}
</svg>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate namdd.dev-style Wakatime SVGs")
    parser.add_argument("--input", help="Optional local JSON file instead of live API")
    parser.add_argument("--url", default=API_URL, help="Wakatime stats API URL")
    parser.add_argument("--out-dir", default="assets", help="Output directory for SVGs")
    args = parser.parse_args()

    payload = load_stats(args.input, args.url)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    for theme_name in THEMES:
        out_path = out_dir / f"wakatime-{theme_name}.svg"
        out_path.write_text(render_svg(payload, theme_name), encoding="utf-8")
        print(f"Generated {out_path}")


if __name__ == "__main__":
    main()
