#!/usr/bin/env python3
"""Generate compact Blueprint CAD 'PRs IN' header and 1-row live logo tiles (light mode)."""

from __future__ import annotations

import base64
import html
import json
import os
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GH_USERNAME", "rajchaudhary01")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_DIR = Path(__file__).resolve().parent.parent / "assets"

BG = "#F4F9FF"
GRID = "#C2D9F2"
TILE_BG = "#FFFFFF"
TILE_BORDER = "#9EC0E6"
MUTED = "#567499"
TEXT = "#0C2340"
ACCENT = "#244683"  # merged / navy matching GitHub profile picture
BLUE = "#0284C7"    # open

# Curated high-value CV repos; PR numbers & statuses auto-update from GitHub API.
FEATURED_REPOS = [
    {"file": "pr-sahi-light.svg", "full": "obss/sahi", "org": "obss", "label": "obss/sahi"},
    {"file": "pr-ultralytics-light.svg", "full": "ultralytics/ultralytics", "org": "ultralytics", "label": "ultralytics"},
    {"file": "pr-supervision-light.svg", "full": "roboflow/supervision", "org": "roboflow", "label": "supervision"},
    {"file": "pr-rfdetr-light.svg", "full": "roboflow/rf-detr", "org": "roboflow", "label": "rf-detr"},
]

_avatar_cache: dict[str, str] = {}


def _request_bytes(url: str, accept: str | None = None) -> bytes:
    headers = {"User-Agent": "blueprint-cad-pr-cards"}
    if accept:
        headers["Accept"] = accept
    if TOKEN and "api.github.com" in url:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read()


def fetch_prs_by_repo() -> dict[str, list[dict]]:
    url = f"https://api.github.com/search/issues?q=author:{USERNAME}+type:pr&per_page=100&sort=updated"
    data = json.loads(_request_bytes(url, accept="application/vnd.github+json").decode("utf-8"))
    by_repo: dict[str, list[dict]] = {}
    for item in data.get("items", []):
        repo = "/".join(item["repository_url"].split("/")[-2:]).lower()
        merged = bool(item.get("pull_request", {}).get("merged_at"))
        by_repo.setdefault(repo, []).append({
            "number": int(item["number"]),
            "merged": merged,
            "state": item.get("state", "open"),
        })
    # Order PRs inside each repo: merged first, then highest/latest PR number.
    for prs in by_repo.values():
        prs.sort(key=lambda p: (not p["merged"], -p["number"]))
    return by_repo


def fetch_avatar_b64(org: str) -> str:
    if org in _avatar_cache:
        return _avatar_cache[org]
    raw = _request_bytes(f"https://github.com/{org}.png?size=96")
    b64 = base64.b64encode(raw).decode("ascii")
    _avatar_cache[org] = f"data:image/png;base64,{b64}"
    return _avatar_cache[org]


def format_pr_line(prs: list[dict]) -> str:
    if not prs:
        return "0 PRs"
    if len(prs) == 1:
        return f"#{prs[0]['number']}"
    if len(prs) == 2:
        nums = sorted(p["number"] for p in prs)
        return f"#{nums[0]} · #{nums[1]}"
    top = prs[:2]
    extra = len(prs) - 2
    return f"#{top[0]['number']} · #{top[1]['number']} +{extra}"


def build_header(repo_count: int, total_prs: int) -> str:
    W, H = 846, 36
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="PRs In">
  <title>SEC. B-B — PRs In</title>
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="6" fill="{BG}" stroke="{GRID}" stroke-width="1"/>
  <polygon points="15,8 84,8 84,22 78,28 9,28 9,14" fill="{ACCENT}"/>
  <text x="46.5" y="21" text-anchor="middle" font-family='"JetBrains Mono", "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace' font-size="9.5" font-weight="700" letter-spacing="0.6" fill="#FFFFFF">SEC. B-B</text>
  <text x="98" y="22" font-family='"Inter Tight", -apple-system, BlinkMacSystemFont, "Segoe UI", Arial, sans-serif' font-size="13" font-weight="800" letter-spacing="0.4" fill="{TEXT}">PRs IN</text>
  <text x="{W - 16}" y="21" text-anchor="end" font-family='"JetBrains Mono", "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace' font-size="9" font-weight="700" letter-spacing="0.5" fill="{MUTED}">{repo_count:02d} REPOS · {total_prs:02d} PRs</text>
</svg>
'''


def build_tile(cfg: dict, prs: list[dict]) -> str:
    W, H = 204, 102
    uid = cfg["file"].replace(".svg", "")
    avatar = fetch_avatar_b64(cfg["org"])
    pr_text = format_pr_line(prs)
    has_merged = any(p["merged"] for p in prs)
    bar_color = ACCENT if has_merged else BLUE

    c = 8
    pts = f"{c},1 {W - 1},1 {W - 1},{H - c} {W - c},{H - 1} 1,{H - 1} 1,{c}"
    icon_size = 42
    ix = (W - icon_size) / 2
    iy = 13

    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{html.escape(cfg['label'])} {html.escape(pr_text)}">
  <title>{html.escape(cfg['label'])} — {html.escape(pr_text)}</title>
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
  <rect x="16" y="1" width="22" height="2.6" fill="{bar_color}"/>

  <image href="{avatar}" xlink:href="{avatar}" x="{ix:.1f}" y="{iy}" width="{icon_size}" height="{icon_size}" clip-path="url(#cp-{uid})"/>
  <rect x="{ix:.1f}" y="{iy}" width="{icon_size}" height="{icon_size}" rx="9" fill="none" stroke="{GRID}" stroke-width="0.9"/>

  <text x="{W / 2}" y="72" text-anchor="middle" font-family='"Inter Tight", -apple-system, BlinkMacSystemFont, "Segoe UI", Arial, sans-serif' font-size="11.5" font-weight="800" fill="{TEXT}">{html.escape(cfg['label'])}</text>
  <text x="{W / 2}" y="89" text-anchor="middle" font-family='"JetBrains Mono", "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace' font-size="9.5" font-weight="700" fill="{bar_color}">{html.escape(pr_text)}</text>
</svg>
'''


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    by_repo = fetch_prs_by_repo()
    total_prs = 0
    summary = []
    for cfg in FEATURED_REPOS:
        prs = by_repo.get(cfg["full"].lower(), [])
        total_prs += len(prs)
        (OUT_DIR / cfg["file"]).write_text(build_tile(cfg, prs), encoding="utf-8")
        summary.append(f"{cfg['full']}: {format_pr_line(prs)}")
    (OUT_DIR / "pr-head-light.svg").write_text(build_header(len(FEATURED_REPOS), total_prs), encoding="utf-8")
    print(f"Updated pr-head-light.svg ({len(FEATURED_REPOS)} repos, {total_prs} PRs) | " + ", ".join(summary))


if __name__ == "__main__":
    main()
