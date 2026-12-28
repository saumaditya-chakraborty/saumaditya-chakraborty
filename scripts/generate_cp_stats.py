import json
import os
import re
import time
from collections import Counter

import matplotlib.pyplot as plt
import numpy as np
import requests

CF_HANDLE = "saumya_CSE"
LC_USER = "Saumaditya_2029"
CC_USER = "saumaditya_24"
AC_USER = "SAUMADITYA_CSE"
GFG_USER = "saumyachakr2dml"

OUT_DIR = "assets"
CACHE_PATH = "data/cp_cache.json"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)

# Optional fallback counts (used only when live fetch returns None and cache has no value)
MANUAL_OVERRIDES = {
    "codechef": int(os.getenv("CC_FALLBACK_SOLVED", "0")),
    "gfg": int(os.getenv("GFG_FALLBACK_SOLVED", "0")),
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

BG = "#0d1117"
CARD = "#161b22"
TEXT = "#c9d1d9"
GRID = "#21262d"

plt.rcParams.update({
    "axes.facecolor": CARD,
    "figure.facecolor": BG,
    "text.color": TEXT,
    "axes.labelcolor": TEXT,
    "xtick.color": TEXT,
    "ytick.color": TEXT,
    "axes.edgecolor": "#30363d",
    "grid.color": GRID,
})


def load_cache():
    if os.path.exists(CACHE_PATH):
        try:
            with open(CACHE_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def save_cache(data):
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def get_resp(url, retries=2, timeout=18):
    for i in range(retries):
        try:
            r = requests.get(url, headers=HEADERS, timeout=timeout)
            if r.status_code == 200 and r.text:
                return r
            print(f"[WARN] {url} -> HTTP {r.status_code}")
        except Exception as e:
            print(f"[WARN] {url} -> {e}")
        time.sleep(1.2 * (i + 1))
    return None


def safe_json(url):
    r = get_resp(url)
    if not r:
        return None
    try:
        return r.json()
    except Exception:
        return None


cache = load_cache()

# ---------- 1. CODEFORCES ----------
cf_status = safe_json(f"https://codeforces.com/api/user.status?handle={CF_HANDLE}")
cf_solved = {}
verdicts = Counter()
cf_total_subs = 0

if cf_status and cf_status.get("status") == "OK":
    for sub in cf_status["result"]:
        cf_total_subs += 1
        v = sub.get("verdict", "OTHER")
        verdicts[v] += 1
        if v == "OK":
            p = sub.get("problem", {})
            cf_solved[f"{p.get('contestId')}-{p.get('index')}"] = p
    cache["cf_solved_count"] = len(cf_solved)
else:
    cf_solved = {f"{p.get('contestId')}-{p.get('index')}": p for p in cache.get("cf_problems", [])}

cf_solved_count = len(cf_solved) if cf_solved else cache.get("cf_solved_count", 0)

# ---------- 2. LEETCODE ----------
lc_data = safe_json(f"https://alfa-leetcode-api.onrender.com/{LC_USER}/solved")
if lc_data and "solvedProblem" in lc_data:
    cache["lc_solved"] = int(lc_data["solvedProblem"])
    cache["lc_split"] = [
        int(lc_data.get("easySolved", 0)),
        int(lc_data.get("mediumSolved", 0)),
        int(lc_data.get("hardSolved", 0)),
    ]
lc_solved = cache.get("lc_solved", 0)

# ---------- 3. CODECHEF ----------
def fetch_codechef(user):
    # Try community API first
    data = safe_json(f"https://codechef-api.vercel.app/handle/{user}")
    if isinstance(data, dict):
        for k in ("totalProblemsSolved", "problemsSolved", "fullySolved"):
            if isinstance(data.get(k), int):
                return data[k]

    # HTML fallbacks (current & legacy CodeChef profile markers)
    r = get_resp(f"https://www.codechef.com/users/{user}")
    if r:
        patterns = [
            r"Total Problems Solved:\s*(\d+)",
            r"Problems Solved\s*</h\d>\s*<[^>]*>\s*(\d+)",
            r'"totalSolved"\s*:\s*(\d+)',
        ]
        for pat in patterns:
            m = re.search(pat, r.text, re.I)
            if m:
                return int(m.group(1))
    return None


cc_live = fetch_codechef(CC_USER)
if cc_live is not None:
    cache["cc_solved"] = cc_live
cc_solved = cache.get("cc_solved")
if cc_solved is None:
    cc_solved = MANUAL_OVERRIDES["codechef"]

# ---------- 4. ATCODER ----------
ac_data = safe_json(f"https://kenkoooo.com/atcoder/atcoder-api/v3/user/ac_rank?user={AC_USER}")
if ac_data and "count" in ac_data:
    cache["ac_solved"] = int(ac_data["count"])
ac_solved = cache.get("ac_solved", 0)

# ---------- 5. GEEKSFORGEEKS ----------
def fetch_gfg(user):
    # Try community API first
    data = safe_json(f"https://geeks-for-geeks-api.vercel.app/{user}")
    if isinstance(data, dict):
        info = data.get("info") or {}
        if isinstance(info.get("totalProblemsSolved"), int):
            return info["totalProblemsSolved"]

    # Try GFG profile JSON/HTML patterns
    r = get_resp(f"https://www.geeksforgeeks.org/profile/{user}")
    if r:
        patterns = [
            r'"total_problems_solved"\s*:\s*(\d+)',
            r'"problemsSolved"\s*:\s*(\d+)',
            r"Problems Solved\s*</[^>]+>\s*<[^>]+>\s*(\d+)",
        ]
        for pat in patterns:
            m = re.search(pat, r.text, re.I)
            if m:
                return int(m.group(1))
    return None


gfg_live = fetch_gfg(GFG_USER)
if gfg_live is not None:
    cache["gfg_solved"] = gfg_live
gfg_solved = cache.get("gfg_solved")
if gfg_solved is None:
    gfg_solved = MANUAL_OVERRIDES["gfg"]

save_cache(cache)

# ---------- 6. CROSS-PLATFORM COMPARISON ----------
platforms = ["Codeforces", "LeetCode", "CodeChef", "AtCoder", "GFG"]
totals = [cf_solved_count, lc_solved, cc_solved, ac_solved, gfg_solved]
p_colors = ["#1f8acb", "#ffa116", "#8b5a2b", "#c9d1d9", "#2f8d46"]

fig, ax = plt.subplots(figsize=(9, 4))
bars = ax.bar(platforms, totals, color=p_colors, edgecolor=BG, linewidth=1)
ymax = max(totals) if totals else 1
for bar, val in zip(bars, totals):
    ax.text(
        bar.get_x() + bar.get_width() / 2,
        val + max(2, ymax * 0.015),
        str(val),
        ha="center",
        va="bottom",
        fontsize=10,
        fontweight="bold",
        color=TEXT,
    )
ax.set_ylim(0, ymax * 1.15 if ymax else 10)
ax.set_title(f"Cross-Platform Problems Solved — Grand Total: {sum(totals)}", fontsize=12, pad=12)
ax.set_ylabel("Problems Solved")
ax.grid(axis="y", linestyle="--", alpha=0.5)
plt.tight_layout()
plt.savefig(f"{OUT_DIR}/platform_comparison.svg", facecolor=BG)
plt.close()

print(f"Done -> CF:{cf_solved_count}, LC:{lc_solved}, CC:{cc_solved}, AC:{ac_solved}, GFG:{gfg_solved}")
