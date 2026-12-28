import html
import json
import os
import urllib.request

USER = os.environ["GH_USER"]
TOKEN = os.environ["GH_TOKEN"]
os.makedirs("assets", exist_ok=True)

BG = "#0d1117"
BORDER = "#1f2335"
TITLE = "#70a5fd"
TEXT = "#a9b1d6"
ACCENT = "#bf91f3"
ICON = "#38bdf8"


def gh_graphql(query, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "profile-stats-generator",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())["data"]["user"]


query = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
    }
    pullRequests { totalCount }
    issues { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name color }
          }
        }
      }
    }
  }
}
"""

u = gh_graphql(query, {"login": USER})
commits = (
    u["contributionsCollection"]["totalCommitContributions"]
    + u["contributionsCollection"]["restrictedContributionsCount"]
)
stars = sum(r["stargazerCount"] for r in u["repositories"]["nodes"])
prs = u["pullRequests"]["totalCount"]
issues = u["issues"]["totalCount"]
repos = u["repositories"]["totalCount"]

rows = [
    ("Total Stars Earned:", str(stars), ICON),
    ("Total Commits (1y):", str(commits), "#3fb950"),
    ("Total PRs:", str(prs), ACCENT),
    ("Total Issues:", str(issues), "#e0af68"),
    ("Owned Repos:", str(repos), "#7dcfff"),
]

row_svg = []
for idx, (label, val, color) in enumerate(rows):
    y = 74 + idx * 23
    row_svg.append(
        f'<circle cx="30" cy="{y - 4}" r="4" fill="{color}"/>'
        f'<text x="44" y="{y}" fill="{TEXT}" font-family="Segoe UI, Ubuntu, sans-serif" font-size="13">{html.escape(label)}</text>'
        f'<text x="416" y="{y}" text-anchor="end" fill="#c0caf5" font-family="JetBrains Mono, monospace" font-size="13" font-weight="700">{html.escape(val)}</text>'
    )

stats_svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="440" height="195" viewBox="0 0 440 195" role="img" aria-label="{html.escape(USER)} GitHub Stats">
  <rect x="0.5" y="0.5" width="439" height="194" rx="8" fill="{BG}" stroke="{BORDER}"/>
  <text x="24" y="36" fill="{TITLE}" font-family="Segoe UI, Ubuntu, sans-serif" font-size="17" font-weight="700">{html.escape(USER)}&apos;s GitHub Stats</text>
  {"".join(row_svg)}
</svg>
"""
with open("assets/github-stats.svg", "w", encoding="utf-8") as f:
    f.write(stats_svg)

lang_totals = {}
lang_colors = {}
for repo in u["repositories"]["nodes"]:
    for edge in repo["languages"]["edges"]:
        name = edge["node"]["name"]
        lang_totals[name] = lang_totals.get(name, 0) + edge["size"]
        if edge["node"]["color"]:
            lang_colors[name] = edge["node"]["color"]

top_langs = sorted(lang_totals.items(), key=lambda x: x[1], reverse=True)[:6]
total_bytes = sum(v for _, v in top_langs) or 1

bar_x = 24.0
bars = []
legend = []
for i, (name, size) in enumerate(top_langs):
    pct = size / total_bytes * 100
    w = max(4.0, (392.0 * size) / total_bytes)
    color = lang_colors.get(name, TITLE)
    bars.append(f'<rect x="{bar_x:.1f}" y="56" width="{w:.1f}" height="10" fill="{color}"/>')
    bar_x += w

    col = i % 2
    row = i // 2
    lx = 24 + col * 198
    ly = 96 + row * 30
    legend.append(
        f'<circle cx="{lx + 5}" cy="{ly - 4}" r="5" fill="{color}"/>'
        f'<text x="{lx + 17}" y="{ly}" fill="{TEXT}" font-family="Segoe UI, Ubuntu, sans-serif" font-size="12.5">{html.escape(name)}</text>'
        f'<text x="{lx + 184}" y="{ly}" text-anchor="end" fill="#8b949e" font-family="JetBrains Mono, monospace" font-size="12">{pct:.1f}%</text>'
    )

langs_svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="440" height="195" viewBox="0 0 440 195" role="img" aria-label="Most Used Languages">
  <rect x="0.5" y="0.5" width="439" height="194" rx="8" fill="{BG}" stroke="{BORDER}"/>
  <text x="24" y="36" fill="{TITLE}" font-family="Segoe UI, Ubuntu, sans-serif" font-size="17" font-weight="700">Most Used Languages</text>
  <clipPath id="langClip"><rect x="24" y="56" width="392" height="10" rx="5"/></clipPath>
  <g clip-path="url(#langClip)">{"".join(bars)}</g>
  {"".join(legend)}
</svg>
"""
with open("assets/top-langs.svg", "w", encoding="utf-8") as f:
    f.write(langs_svg)
