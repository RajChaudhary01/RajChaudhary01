#!/usr/bin/env python3
"""Generate compact Blueprint CAD 'PRs IN' header and 1-row clickable logo tiles (light mode)."""

from __future__ import annotations

import base64
import html
import subprocess
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent.parent / "assets"

BG = "#F4F9FF"
GRID = "#C2D9F2"
FRAME = "#3C7FC4"
TILE_BG = "#FFFFFF"
TILE_BORDER = "#9EC0E6"
MUTED = "#567499"
TEXT = "#0C2340"
ACCENT = "#244683"
BLUE = "#0284C7"

PR_TILES = [
    {
        "file": "pr-sahi-light.svg",
        "org": "obss",
        "repo": "obss/sahi",
        "prs": "#1550 · #1636",
        "bar": ACCENT,
    },
    {
        "file": "pr-ultralytics-light.svg",
        "org": "ultralytics",
        "repo": "ultralytics",
        "prs": "#27742",
        "bar": ACCENT,
    },
    {
        "file": "pr-supervision-light.svg",
        "org": "roboflow",
        "repo": "supervision",
        "prs": "#3473",
        "bar": BLUE,
    },
    {
        "file": "pr-rfdetr-light.svg",
        "org": "roboflow",
        "repo": "rf-detr",
        "prs": "#1964",
        "bar": BLUE,
    },
]

_avatar_cache: dict[str, str] = {}


def fetch_avatar_b64(org: str) -> str:
    if org in _avatar_cache:
        return _avatar_cache[org]
    url = f"https://github.com/{org}.png?size=96"
    raw = subprocess.check_output(["curl", "-sL", url], timeout=20)
    b64 = base64.b64encode(raw).decode("ascii")
    _avatar_cache[org] = f"data:image/png;base64,{b64}"
    return _avatar_cache[org]


def build_header() -> str:
    W, H = 846, 36
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="PRs In">
  <title>SEC. B-B — PRs In</title>
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="6" fill="{BG}" stroke="{GRID}" stroke-width="1"/>
  <polygon points="15,8 84,8 84,22 78,28 9,28 9,14" fill="{ACCENT}"/>
  <text x="46.5" y="21" text-anchor="middle" font-family='"JetBrains Mono", "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace' font-size="9.5" font-weight="700" letter-spacing="0.6" fill="#FFFFFF">SEC. B-B</text>
  <text x="98" y="22" font-family='"Inter Tight", -apple-system, BlinkMacSystemFont, "Segoe UI", Arial, sans-serif' font-size="13" font-weight="800" letter-spacing="0.4" fill="{TEXT}">PRs IN</text>
  <text x="{W - 16}" y="21" text-anchor="end" font-family='"JetBrains Mono", "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace' font-size="9" font-weight="700" letter-spacing="0.5" fill="{MUTED}">04 REPOS · 05 PRs</text>
</svg>
'''


def build_tile(t: dict) -> str:
    W, H = 204, 102
    uid = t["file"].replace(".svg", "")
    avatar = fetch_avatar_b64(t["org"])
    c = 8  # chamfer corner matching SKILL DOCK tiles
    pts = f"{c},1 {W - 1},1 {W - 1},{H - c} {W - c},{H - 1} 1,{H - 1} 1,{c}"
    icon_size = 42
    ix = (W - icon_size) / 2
    iy = 13

    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{html.escape(t['repo'])} {html.escape(t['prs'])}">
  <title>{html.escape(t['repo'])} — {html.escape(t['prs'])}</title>
  <defs>
    <pattern id="g-{uid}" width="12" height="12" patternUnits="userSpaceOnUse">
      <path d="M 12 0 L 0 0 0 12" fill="none" stroke="{GRID}" stroke-opacity="0.45" stroke-width="0.6"/>
    </pattern>
    <clipPath id="cp-{uid}">
      <rect x="{ix:.1f}" y="{iy}" width="{icon_size}" height="{icon_size}" rx="9"/>
    </clipPath>
  </defs>

  <polygon points="{pts}" fill="{TILE_BG}"/>
  <polygon points="{pts}" fill="url(#g-{uid})"/>
  <polygon points="{pts}" fill="none" stroke="{TILE_BORDER}" stroke-width="1.2"/>
  <rect x="16" y="1" width="22" height="2.6" fill="{t['bar']}"/>

  <image href="{avatar}" xlink:href="{avatar}" x="{ix:.1f}" y="{iy}" width="{icon_size}" height="{icon_size}" clip-path="url(#cp-{uid})"/>
  <rect x="{ix:.1f}" y="{iy}" width="{icon_size}" height="{icon_size}" rx="9" fill="none" stroke="{GRID}" stroke-width="0.9"/>

  <text x="{W / 2}" y="72" text-anchor="middle" font-family='"Inter Tight", -apple-system, BlinkMacSystemFont, "Segoe UI", Arial, sans-serif' font-size="11.5" font-weight="800" fill="{TEXT}">{html.escape(t['repo'])}</text>
  <text x="{W / 2}" y="89" text-anchor="middle" font-family='"JetBrains Mono", "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace' font-size="9.5" font-weight="700" fill="{t['bar']}">{html.escape(t['prs'])}</text>
</svg>
'''


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "pr-head-light.svg").write_text(build_header(), encoding="utf-8")
    for t in PR_TILES:
        (OUT_DIR / t["file"]).write_text(build_tile(t), encoding="utf-8")
    print(f"Generated compact pr-head-light.svg + {len(PR_TILES)} logo tiles")


if __name__ == "__main__":
    main()
