
import json
import os
import re
import time
from collections import Counter

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import requests

CF_HANDLE = "saumya_CSE"
LC_USER = "Saumaditya_2029"
CC_USER = "saumaditya_24"
AC_USER = "SAUMADITYA_CSE"
GFG_USER = "saumyachakr2dml"

OUT_DIR = "assets"
CACHE_PATH = "data/cp_cache.json"

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs("data", exist_ok=True)

MANUAL_OVERRIDES = {
    "codechef": int(os.getenv("CC_FALLBACK_SOLVED", "0")),
    "gfg": int(os.getenv("GFG_FALLBACK_SOLVED", "0")),
}

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json,text/html,*/*",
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

session = requests.Session()
session.headers.update(HEADERS)

def log(message):
    print(f"[INFO] {message}")

def load_cache():
    try:
        with open(CACHE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {}

def save_cache(data):
    temp_path = CACHE_PATH + ".tmp"

    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    os.replace(temp_path, CACHE_PATH)

def get_resp(url, retries=3, timeout=20):
    for attempt in range(retries):
        try:
            response = session.get(url, timeout=timeout)

            if response.status_code == 200:
                return response

            log(f"HTTP {response.status_code}: {url}")

        except requests.RequestException as e:
            log(f"Request failed: {e}")

        if attempt < retries - 1:
            time.sleep(2 * (attempt + 1))

    return None

def safe_json(url):
    response = get_resp(url)

    if response is None:
        return None

    try:
        return response.json()
    except ValueError:
        log(f"Invalid JSON response: {url}")
        return None

cache = load_cache()

def cached_value(key, fallback=0):
    value = cache.get(key)

    if isinstance(value, (int, float)) and value >= 0:
        return int(value)

    return fallback

# ==========================================
# 1. CODEFORCES
# ==========================================

log("Fetching Codeforces...")

cf_data = safe_json(
    f"https://codeforces.com/api/user.status?handle={CF_HANDLE}"
)

cf_solved = set()
cf_total_subs = 0
verdicts = Counter()

if isinstance(cf_data, dict) and cf_data.get("status") == "OK":

    for sub in cf_data.get("result", []):
        cf_total_subs += 1

        verdicts[sub.get("verdict", "OTHER")] += 1

        if sub.get("verdict") == "OK":
            problem = sub.get("problem", {})

            contest_id = problem.get("contestId")
            index = problem.get("index")

            if contest_id is not None and index is not None:
                cf_solved.add(f"{contest_id}-{index}")

    cache["cf_problems"] = sorted(cf_solved)
    cache["cf_solved_count"] = len(cf_solved)

    log(f"Codeforces fetched: {len(cf_solved)}")

else:
    log("Codeforces API unavailable. Using cache.")

    cf_solved = set(cache.get("cf_problems", []))

cf_solved_count = len(cf_solved)

if not cf_solved_count:
    cf_solved_count = cached_value("cf_solved_count")


# ==========================================
# 2. LEETCODE
# ==========================================

def fetch_leetcode(user):

    log("Fetching LeetCode...")

    query = """
    query userProblemsSolved($username: String!) {
        matchedUser(username: $username) {
            username
            submitStatsGlobal {
                acSubmissionNum {
                    difficulty
                    count
                }
            }
        }
    }
    """

    payload = {
        "query": query,
        "variables": {
            "username": user
        }
    }

    headers = {
        "Content-Type": "application/json",
        "Referer": "https://leetcode.com/",
        "Origin": "https://leetcode.com",
        "User-Agent": "Mozilla/5.0"
    }

    # First attempt: Official LeetCode GraphQL API
    try:
        response = requests.post(
            "https://leetcode.com/graphql",
            json=payload,
            headers=headers,
            timeout=25
        )

        response.raise_for_status()
        result = response.json()

        matched_user = (
            result.get("data", {}).get("matchedUser")
        )

        if matched_user:
            stats = matched_user.get(
                "submitStatsGlobal", {}
            ).get("acSubmissionNum", [])

            counts = {
                item["difficulty"]: int(item["count"])
                for item in stats
            }

            total = counts.get("All")

            if total is None:
                total = sum(
                    counts.get(level, 0)
                    for level in ("Easy", "Medium", "Hard")
                )

            split = [
                counts.get("Easy", 0),
                counts.get("Medium", 0),
                counts.get("Hard", 0)
            ]

            if total > 0:
                log(f"LeetCode GraphQL success: {total}")
                return total, split

            log("GraphQL returned zero. Trying backup API.")

        else:
            log("LeetCode user not found in GraphQL response.")

    except (requests.RequestException, ValueError, TypeError) as e:
        log(f"LeetCode GraphQL failed: {e}")

    # Second attempt: Alfa LeetCode API
    try:
        data = safe_json(
            f"https://alfa-leetcode-api.onrender.com/{user}/solved"
        )

        if isinstance(data, dict):
            total = int(data.get("solvedProblem", 0))

            if total > 0:
                split = [
                    int(data.get("easySolved", 0)),
                    int(data.get("mediumSolved", 0)),
                    int(data.get("hardSolved", 0))
                ]

                log(f"LeetCode backup API success: {total}")
                return total, split

    except (ValueError, TypeError) as e:
        log(f"LeetCode backup API failed: {e}")

    log("All LeetCode APIs failed. Using cached value.")

    return None, None

lc_live, lc_split = fetch_leetcode(LC_USER)

if lc_live is not None and lc_live > 0:
    cache["lc_solved"] = lc_live
    cache["lc_split"] = lc_split

lc_solved = cached_value("lc_solved")

log(f"Final LeetCode count: {lc_solved}")



# ==========================================
# 3. CODECHEF
# ==========================================

def fetch_codechef(user):

    log("Trying CodeChef API...")

    data = safe_json(
        f"https://codechef-api.vercel.app/handle/{user}"
    )

    if isinstance(data, dict):

        for key in (
            "totalProblemsSolved",
            "problemsSolved",
            "fullySolved",
        ):

            value = data.get(key)

            if isinstance(value, int) and value >= 0:
                return value

    log("Trying CodeChef HTML...")

    response = get_resp(
        f"https://www.codechef.com/users/{user}"
    )

    if response:

        patterns = [
            r"Total Problems Solved:\s*(\d+)",
            r"Problems Solved\s*</h\d>\s*<[^>]*>\s*(\d+)",
            r'"totalSolved"\s*:\s*(\d+)',
        ]

        for pattern in patterns:

            match = re.search(
                pattern,
                response.text,
                re.IGNORECASE,
            )

            if match:
                return int(match.group(1))

    return None

log("Fetching CodeChef...")

cc_live = fetch_codechef(CC_USER)

if cc_live is not None:
    cache["cc_solved"] = cc_live
    log(f"CodeChef fetched: {cc_live}")

else:
    log("CodeChef live fetch failed.")

cc_solved = cached_value(
    "cc_solved",
    MANUAL_OVERRIDES["codechef"],
)

# ==========================================
# 4. ATCODER
# ==========================================

log("Fetching AtCoder...")

ac_data = safe_json(
    f"https://kenkoooo.com/atcoder/atcoder-api/v3/user/ac_rank?user={AC_USER}"
)

if isinstance(ac_data, dict) and "count" in ac_data:

    try:
        count = int(ac_data["count"])

        if count >= 0:
            cache["ac_solved"] = count
            log(f"AtCoder fetched: {count}")

    except (ValueError, TypeError):
        log("Invalid AtCoder response.")

else:
    log("AtCoder API unavailable. Using cache.")

ac_solved = cached_value("ac_solved")

# ==========================================
# 5. GEEKSFORGEEKS
# ==========================================

def fetch_gfg(user):

    log("Trying GFG API...")

    data = safe_json(
        f"https://geeks-for-geeks-api.vercel.app/{user}"
    )

    if isinstance(data, dict):

        info = data.get("info") or {}

        value = info.get("totalProblemsSolved")

        if isinstance(value, int) and value >= 0:
            return value

    log("Trying GFG HTML...")

    response = get_resp(
        f"https://www.geeksforgeeks.org/profile/{user}"
    )

    if response:

        patterns = [
            r'"total_problems_solved"\s*:\s*(\d+)',
            r'"problemsSolved"\s*:\s*(\d+)',
            r"Problems Solved\s*</[^>]+>\s*<[^>]+>\s*(\d+)",
        ]

        for pattern in patterns:

            match = re.search(
                pattern,
                response.text,
                re.IGNORECASE,
            )

            if match:
                return int(match.group(1))

    return None

log("Fetching GeeksforGeeks...")

gfg_live = fetch_gfg(GFG_USER)

if gfg_live is not None:
    cache["gfg_solved"] = gfg_live
    log(f"GFG fetched: {gfg_live}")

else:
    log("GFG live fetch failed.")

gfg_solved = cached_value(
    "gfg_solved",
    MANUAL_OVERRIDES["gfg"],
)

# ==========================================
# 6. SAVE CACHE
# ==========================================

save_cache(cache)

log("Cache saved successfully.")

# ==========================================
# 7. CROSS-PLATFORM COMPARISON
# ==========================================

platforms = [
    "Codeforces",
    "LeetCode",
    "CodeChef",
    "AtCoder",
    "GFG",
]

totals = [
    cf_solved_count,
    lc_solved,
    cc_solved,
    ac_solved,
    gfg_solved,
]

colors = [
    "#1f8acb",
    "#ffa116",
    "#8b5a2b",
    "#c9d1d9",
    "#2f8d46",
]

grand_total = sum(totals)

fig, ax = plt.subplots(figsize=(10, 4.5))

bars = ax.bar(
    platforms,
    totals,
    color=colors,
    edgecolor=BG,
    linewidth=1,
    width=0.65,
)

ymax = max(totals, default=0)

offset = max(2, ymax * 0.015)

for bar, value in zip(bars, totals):

    ax.text(
        bar.get_x() + bar.get_width() / 2,
        value + offset,
        str(value),
        ha="center",
        va="bottom",
        fontsize=10,
        fontweight="bold",
        color=TEXT,
    )

ax.set_ylim(
    0,
    ymax * 1.15 if ymax > 0 else 10,
)

ax.set_title(
    f"Cross-Platform Problems Solved — Grand Total: {grand_total}",
    fontsize=12,
    pad=12,
)

ax.set_ylabel("Problems Solved")

ax.grid(
    axis="y",
    linestyle="--",
    alpha=0.5,
)

ax.set_axisbelow(True)

plt.tight_layout()

output_path = os.path.join(
    OUT_DIR,
    "platform_comparison.svg",
)

plt.savefig(
    output_path,
    format="svg",
    facecolor=BG,
    bbox_inches="tight",
)

plt.close(fig)

# ==========================================
# 8. FINAL SUMMARY
# ==========================================

print("\n========== CP STATISTICS ==========")

for platform, total in zip(platforms, totals):
    print(f"{platform:<15}: {total}")

print("-----------------------------------")
print(f"{'GRAND TOTAL':<15}: {grand_total}")
print("===================================")

print(f"\nDone -> {output_path}")
