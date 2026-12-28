import html
import os
import urllib.request
import json

USER = os.environ["GH_USER"]
TOKEN = os.environ["GH_TOKEN"]
os.makedirs("assets", exist_ok=True)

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
    repositoriesContributedTo(contributionTypes: [COMMIT, ISSUE, PULL_REQUEST, REPOSITORY]) {
      totalCount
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

stats_svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="460" height="170" viewBox="0 0 460 170">
  <rect width="460" height="170" rx="10" fill="#0d1117" stroke="#30363d"/>
  <text x="24" y="36" fill="#7aa2f7" font-family="sans-serif" font-size="18" font-weight="700">{html.escape(USER)} GitHub Stats</text>
  <text x="24" y="72" fill="#c9d1d9" font-family="monospace" font-size="14">Commits (1y):   {commits}</text>
  <text x="24" y="98" fill="#c9d1d9" font-family="monospace" font-size="14">Total Stars:    {stars}</text>
  <text x="24" y="124" fill="#c9d1d9" font-family="monospace" font-size="14">Pull Requests:  {prs}</text>
  <text x="24" y="150" fill="#c9d1d9" font-family="monospace" font-size="14">Issues / Repos: {issues} / {repos}</text>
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

bar_x = 24
bars = []
legend = []
for i, (name, size) in enumerate(top_langs):
    pct = size / total_bytes * 100
    w = max(4, (412 * size) / total_bytes)
    color = lang_colors.get(name, "#7aa2f7")
    bars.append(f'<rect x="{bar_x:.1f}" y="58" width="{w:.1f}" height="12" fill="{color}"/>')
    bar_x += w
    col = 0 if i % 2 == 0 else 1
    row = i // 2
    lx = 24 + col * 210
    ly = 98 + row * 24
    legend.append(
        f'<circle cx="{lx + 6}" cy="{ly - 4}" r="5" fill="{color}"/>'
        f'<text x="{lx + 18}" y="{ly}" fill="#c9d1d9" font-family="sans-serif" font-size="13">{html.escape(name)} ({pct:.1f}%)</text>'
    )

langs_svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="460" height="170" viewBox="0 0 460 170">
  <rect width="460" height="170" rx="10" fill="#0d1117" stroke="#30363d"/>
  <text x="24" y="36" fill="#7aa2f7" font-family="sans-serif" font-size="18" font-weight="700">Top Languages</text>
  <clipPath id="barClip"><rect x="24" y="58" width="412" height="12" rx="6"/></clipPath>
  <g clip-path="url(#barClip)">{"".join(bars)}</g>
  {"".join(legend)}
</svg>
"""
with open("assets/top-langs.svg", "w", encoding="utf-8") as f:
    f.write(langs_svg)
