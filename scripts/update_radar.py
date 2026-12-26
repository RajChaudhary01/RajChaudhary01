#!/usr/bin/env python3
"""Generate Blueprint CAD Activity Radar SVGs (dark & light) from live GitHub data."""

from __future__ import annotations

import json
import math
import os
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GH_USERNAME", "rajchaudhary01")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_DIR = Path(__file__).resolve().parent.parent / "assets"

# 3-way activity breakdown (share of total contributions, sums to 100%).
AXES_SPEC = [
    ("COMMITS", "commits", -90),
    ("PRs", "prs", 30),
    ("REVIEWS", "reviews", 150),
]


def _request_json(url: str, data: bytes | None = None, headers: dict[str, str] | None = None) -> dict:
    hdrs = {"User-Agent": "blueprint-cad-radar", "Accept": "application/json"}
    if TOKEN:
        hdrs["Authorization"] = f"Bearer {TOKEN}"
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=data, headers=hdrs)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_stats() -> dict[str, int]:
    """Fetch live metrics via GitHub GraphQL (with REST fallback when no token is set)."""
    if TOKEN:
        query = """
        query($login: String!) {
          user(login: $login) {
            repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
              totalCount
              nodes { stargazerCount }
            }
            repositoriesContributedTo(contributionTypes: [COMMIT, PULL_REQUEST, PULL_REQUEST_REVIEW]) {
              totalCount
            }
            contributionsCollection {
              totalCommitContributions
              totalPullRequestContributions
              totalPullRequestReviewContributions
              contributionCalendar {
                totalContributions
                weeks {
                  contributionDays {
                    contributionCount
                  }
                }
              }
            }
          }
        }
        """
        payload = json.dumps({"query": query, "variables": {"login": USERNAME}}).encode("utf-8")
        res = _request_json(
            "https://api.github.com/graphql",
            data=payload,
            headers={"Content-Type": "application/json"},
        )
        user = res["data"]["user"]
        cc = user["contributionsCollection"]
        stars = sum(n["stargazerCount"] for n in user["repositories"]["nodes"])
        year_total = cc["contributionCalendar"]["totalContributions"]
        active_days = sum(
            1
            for week in cc["contributionCalendar"]["weeks"]
            for day in week["contributionDays"]
            if day.get("contributionCount", 0) > 0
        )
        # Use public search for total PRs & reviews so the default repo-scoped
        # GITHUB_TOKEN still reports activity across all public repositories.
        prs_search = _request_json(f"https://api.github.com/search/issues?q=author:{USERNAME}+type:pr&per_page=1")
        rev_search = _request_json(f"https://api.github.com/search/issues?q=reviewed-by:{USERNAME}+type:pr&per_page=1")
        prs = max(cc["totalPullRequestContributions"], prs_search.get("total_count", 0))
        reviews = max(cc["totalPullRequestReviewContributions"], rev_search.get("total_count", 0))
        return {
            "commits": max(0, year_total - prs - reviews),
            "prs": prs,
            "reviews": reviews,
            "active_days": active_days,
            "year_total": year_total,
        }

    # Unauthenticated REST fallback for local runs (uses public endpoints only).
    user = _request_json(f"https://api.github.com/users/{USERNAME}")
    repos = _request_json(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner")
    prs_search = _request_json(f"https://api.github.com/search/issues?q=author:{USERNAME}+type:pr&per_page=1")
    contrib_data = _request_json(f"https://github-contributions-api.jogruber.de/v4/{USERNAME}?y=last")

    stars = sum(r.get("stargazers_count", 0) for r in repos if not r.get("fork"))
    own_repos = sum(1 for r in repos if not r.get("fork"))
    year_total = sum(contrib_data.get("total", {}).values())
    active_days = sum(1 for d in contrib_data.get("contributions", []) if d.get("count", 0) > 0)
    total_prs = prs_search.get("total_count", 0)

    return {
        "commits": max(0, year_total - total_prs),
        "prs": total_prs,
        "reviews": 0,
        "active_days": active_days,
        "year_total": year_total,
    }


def build_svg(stats: dict[str, int], mode: str) -> str:
    dark = mode == "dark"
    palette = {
        "bg": "#0A1E38" if dark else "#F4F9FF",
        "grid": "#1B4272" if dark else "#C2D9F2",
        "frame": "#5EA8F0" if dark else "#3C7FC4",
        "muted": "#72A2D4" if dark else "#567499",
        "label": "#B3D4F7" if dark else "#2C4A70",
        "text": "#ECF5FF" if dark else "#0C2340",
        "track": "#07162B" if dark else "#DDEAF8",
        "dot_stroke": "#0D2442" if dark else "#F4F9FF",
        "c_alt": "#60A5FA" if dark else "#0284C7",
        "c_teal": "#2DD4BF" if dark else "#0F766E",
        "c_amber": "#FBBF24" if dark else "#B45309",
        "grid_op_min": "0.45" if dark else "0.55",
        "grid_op_maj": "0.75" if dark else "0.85",
    }
    accent = "#244683"
    uid = f"wradar-blueprint-cad-{mode}-activity"

    cx, cy, R = 98.0, 99.0, 42.0
    items = []
    poly_pts = []
    dots = []

    dot_colors = [accent, palette["c_alt"], palette["c_teal"]]
    bar_colors = [accent, palette["c_alt"], palette["c_teal"]]

    total_mix = sum(max(0, int(stats.get(key, 0))) for _, key, _ in AXES_SPEC)
    for idx, (label, key, deg) in enumerate(AXES_SPEC):
        val = max(0, int(stats.get(key, 0)))
        pct = round((val / total_mix) * 100) if total_mix > 0 else 0
        # Keep a tiny minimum vertex radius so the triangle stays legible.
        frac = max(0.08, pct / 100.0)
        rad = math.radians(deg)
        x = round(cx + R * frac * math.cos(rad), 1)
        y = round(cy + R * frac * math.sin(rad), 1)
        poly_pts.append(f"{x},{y}")
        dots.append(
            f'  <circle cx="{x}" cy="{y}" r="2.6" fill="{dot_colors[idx]}" '
            f'stroke="{palette["dot_stroke"]}" stroke-width="0.9"/>'
        )
        items.append((label, val, pct, bar_colors[idx]))

    # Horizontal bar list (3 full-width bars matching the 3-way breakdown)
    bar_coords = [
        (186, 80, 394, 84),
        (186, 106, 394, 110),
        (186, 132, 394, 136),
    ]
    bar_track_w = 208
    bars_svg = []
    for (label, val, pct, color), (lx, ly, vx, by) in zip(items, bar_coords):
        fill_w = max(0, round(bar_track_w * pct / 100))
        bars_svg.append(
            f'  <text x="{lx}" y="{ly}" font-family=\'"JetBrains Mono", "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace\' font-size="8.6" font-weight="700" fill="{palette["text"]}">{label}</text>\n'
            f'  <text x="{vx}" y="{ly}" text-anchor="end" font-family=\'"JetBrains Mono", "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace\' font-size="8.4" fill="{palette["muted"]}">{pct}%</text>\n'
            f'  <rect x="{lx}" y="{by}" width="{bar_track_w}" height="5" fill="{palette["track"]}" shape-rendering="crispEdges"/>\n'
            f'  <rect x="{lx}" y="{by}" width="{fill_w}" height="5" fill="{color}" shape-rendering="crispEdges"/>'
        )

    year_total = stats.get("year_total", 0)
    poly_str = " ".join(poly_pts)

    def _tri(scale: float) -> str:
        pts_t = []
        for _, _, deg in AXES_SPEC:
            rad = math.radians(deg)
            pts_t.append(f"{cx + R * scale * math.cos(rad):.1f},{cy + R * scale * math.sin(rad):.1f}")
        return " ".join(pts_t)

    tri_inner = _tri(0.35)
    tri_mid = _tri(0.68)
    tri_outer = _tri(1.0)
    v_top = (round(cx, 1), round(cy - R, 1))
    v_br = (round(cx + R * math.cos(math.radians(30)), 1), round(cy + R * math.sin(math.radians(30)), 1))
    v_bl = (round(cx + R * math.cos(math.radians(150)), 1), round(cy + R * math.sin(math.radians(150)), 1))

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="418" height="160" viewBox="0 0 418 160" role="img" aria-label="GitHub Activity Radar">
  <title>GitHub Activity Radar — {USERNAME}</title>
  <defs>
    <pattern id="gmin-{uid}" width="12" height="12" patternUnits="userSpaceOnUse">
      <path d="M 12 0 L 0 0 0 12" fill="none" stroke="{palette["grid"]}" stroke-opacity="{palette["grid_op_min"]}" stroke-width="0.6"/>
    </pattern>
    <pattern id="gmaj-{uid}" width="48" height="48" patternUnits="userSpaceOnUse">
      <rect width="48" height="48" fill="url(#gmin-{uid})"/>
      <path d="M 48 0 L 0 0 0 48" fill="none" stroke="{palette["grid"]}" stroke-opacity="{palette["grid_op_maj"]}" stroke-width="0.9"/>
    </pattern>
  </defs>
  <style>
    @keyframes rpls_{uid} {{ 0%, 100% {{ fill-opacity: 0.24; }} 50% {{ fill-opacity: 0.38; }} }}
    .rpoly-{uid} {{ animation: rpls_{uid} 4.2s ease-in-out infinite; }}
    @media (prefers-reduced-motion: reduce) {{ .rpoly-{uid} {{ animation: none !important; }} }}
  </style>

  <rect x="0.5" y="0.5" width="417" height="159" fill="{palette["bg"]}"/>
  <rect x="0.5" y="0.5" width="417" height="159" fill="url(#gmaj-{uid})"/>
  <rect x="0.5" y="0.5" width="417" height="159" fill="none" stroke="{palette["frame"]}" stroke-width="1.2"/>
  <rect x="6.5" y="6.5" width="405" height="147" fill="none" stroke="{palette["frame"]}" stroke-opacity="0.45" stroke-width="0.8"/>
  <g stroke="{palette["frame"]}" stroke-opacity="0.65" stroke-width="0.8" fill="none"><circle cx="12" cy="12" r="3"/><line x1="6.5" y1="12" x2="17.5" y2="12"/><line x1="12" y1="6.5" x2="12" y2="17.5"/></g>
  <g stroke="{palette["frame"]}" stroke-opacity="0.65" stroke-width="0.8" fill="none"><circle cx="406" cy="12" r="3"/><line x1="400.5" y1="12" x2="411.5" y2="12"/><line x1="406" y1="6.5" x2="406" y2="17.5"/></g>
  <g stroke="{palette["frame"]}" stroke-opacity="0.65" stroke-width="0.8" fill="none"><circle cx="12" cy="148" r="3"/><line x1="6.5" y1="148" x2="17.5" y2="148"/><line x1="12" y1="142.5" x2="12" y2="153.5"/></g>
  <g stroke="{palette["frame"]}" stroke-opacity="0.65" stroke-width="0.8" fill="none"><circle cx="406" cy="148" r="3"/><line x1="400.5" y1="148" x2="411.5" y2="148"/><line x1="406" y1="142.5" x2="406" y2="153.5"/></g>

  <polygon points="27,12 126,12 126,25 121,30 22,30 22,17" fill="{accent}"/>
  <text x="74" y="24" text-anchor="middle" font-family='"JetBrains Mono", "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace' font-size="9.5" font-weight="700" letter-spacing="0.6" fill="#FFFFFF">ACTIVITY RADAR</text>
  <text x="394" y="24" text-anchor="end" font-family='"JetBrains Mono", "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace' font-size="9.5" letter-spacing="0.5" fill="{palette["muted"]}">LIVE METRICS</text>
  <line x1="16" y1="35.5" x2="402" y2="35.5" stroke="{palette["grid"]}" stroke-dasharray="3 3" stroke-width="0.9"/>

  <polygon points="{tri_inner}" fill="none" stroke="{palette["grid"]}" stroke-width="0.7" stroke-dasharray="2 2"/>
  <polygon points="{tri_mid}" fill="none" stroke="{palette["grid"]}" stroke-width="0.7" stroke-dasharray="2 2"/>
  <polygon points="{tri_outer}" fill="none" stroke="{palette["grid"]}" stroke-width="1.1"/>
  <line x1="{cx}" y1="{cy}" x2="{v_top[0]}" y2="{v_top[1]}" stroke="{palette["grid"]}" stroke-width="0.7"/>
  <line x1="{cx}" y1="{cy}" x2="{v_br[0]}" y2="{v_br[1]}" stroke="{palette["grid"]}" stroke-width="0.7"/>
  <line x1="{cx}" y1="{cy}" x2="{v_bl[0]}" y2="{v_bl[1]}" stroke="{palette["grid"]}" stroke-width="0.7"/>

  <polygon class="rpoly-{uid}" points="{poly_str}" fill="{accent}" fill-opacity="0.26" stroke="{accent}" stroke-width="1.6"/>
{chr(10).join(dots)}

  <text x="{cx}" y="{v_top[1] - 8:.1f}" text-anchor="middle" font-family='"JetBrains Mono", "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace' font-size="8.0" font-weight="700" fill="{palette["label"]}">COMMITS</text>
  <text x="{v_br[0] + 6:.1f}" y="{v_br[1] + 10:.1f}" text-anchor="middle" font-family='"JetBrains Mono", "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace' font-size="8.0" font-weight="700" fill="{palette["label"]}">PRs</text>
  <text x="{v_bl[0] - 6:.1f}" y="{v_bl[1] + 10:.1f}" text-anchor="middle" font-family='"JetBrains Mono", "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace' font-size="8.0" font-weight="700" fill="{palette["label"]}">REVIEWS</text>

  <text x="186" y="58" font-family='"Inter Tight", -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans CJK SC", Arial, sans-serif' font-size="14" font-weight="800" fill="{palette["text"]}">{year_total} / YR</text>
  <text x="398" y="57" text-anchor="end" font-family='"JetBrains Mono", "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace' font-size="8.6" font-weight="700" fill="{accent}">ACTIVITY MIX</text>
  <line x1="186" y1="63" x2="398" y2="63" stroke="{palette["grid"]}" stroke-width="0.8"/>

{chr(10).join(bars_svg)}
</svg>
'''


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stats = fetch_stats()
    for mode in ("dark", "light"):
        out = OUT_DIR / f"radar-{mode}.svg"
        out.write_text(build_svg(stats, mode), encoding="utf-8")
    print(f"Generated radar-dark.svg & radar-light.svg from live stats: {stats}")


if __name__ == "__main__":
    main()
