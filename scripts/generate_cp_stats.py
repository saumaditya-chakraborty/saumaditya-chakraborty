import os
import requests
from collections import Counter
import matplotlib.pyplot as plt
import numpy as np

# ===== CONFIG: REPLACE WITH YOUR EXACT HANDLES =====
CF_HANDLE = "saumya_CSE"
LC_USER = "Saumaditya_2029"
CC_USER = "saumaditya_24"
AC_USER = "SAUMADITYA_CSE"
GFG_USER = "saumyachakr2dml"

OUT_DIR = "assets"
os.makedirs(OUT_DIR, exist_ok=True)

# Dark GitHub Theme
BG = "#0d1117"
CARD = "#161b22"
TEXT = "#c9d1d9"
MUTED = "#8b949e"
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

def safe_get(url):
    try:
        r = requests.get(url, timeout=15)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None

# ---------- 1. CODEFORCES ----------
cf_rating_data = safe_get(f"https://codeforces.com/api/user.rating?handle={CF_HANDLE}")
cf_status_data = safe_get(f"https://codeforces.com/api/user.status?handle={CF_HANDLE}")

cf_solved = {}
verdicts = Counter()
cf_total_subs = 0

if cf_status_data and cf_status_data.get("status") == "OK":
    for sub in cf_status_data["result"]:
        cf_total_subs += 1
        v = sub.get("verdict", "OTHER")
        verdicts[v] += 1
        if v == "OK":
            p = sub["problem"]
            key = f"{p.get('contestId')}-{p.get('index')}"
            cf_solved[key] = p

cf_solved_count = len(cf_solved)
cf_max_rating = 0
cf_curr_rating = 0
cf_contests = 0

if cf_rating_data and cf_rating_data.get("status") == "OK" and cf_rating_data["result"]:
    contests = cf_rating_data["result"]
    cf_contests = len(contests)
    ys = [c["newRating"] for c in contests]
    cf_curr_rating = ys[-1]
    cf_max_rating = max(ys)

    # Chart 1: Codeforces Rating Progression
    fig, ax = plt.subplots(figsize=(9, 4))
    xs = list(range(1, cf_contests + 1))
    ax.plot(xs, ys, marker="o", color="#38bdf8", linewidth=2, markersize=4)
    ax.fill_between(xs, ys, min(ys) - 40, color="#38bdf8", alpha=0.12)
    ax.axhline(np.mean(ys), color="#f59e0b", linestyle="--", linewidth=1, label=f"Mean: {np.mean(ys):.0f}")
    ax.set_title(f"Codeforces Rating History ({CF_HANDLE}) — Max: {cf_max_rating} | Contests: {cf_contests}", fontsize=12, pad=12)
    ax.set_xlabel("Contest #")
    ax.set_ylabel("Rating")
    ax.legend(facecolor=CARD, edgecolor="#30363d")
    ax.grid(True, linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(f"{OUT_DIR}/cf_rating_history.svg", facecolor=BG)
    plt.close()

# Chart 2: Codeforces Problem Rating Histogram + Stats
cf_ratings = [p["rating"] for p in cf_solved.values() if "rating" in p]
if cf_ratings:
    counts = Counter(cf_ratings)
    xs = sorted(counts.keys())
    ys = [counts[r] for r in xs]
    mean_r = np.mean(cf_ratings)
    median_r = np.median(cf_ratings)
    std_r = np.std(cf_ratings)

    fig, ax = plt.subplots(figsize=(9, 4))
    bars = ax.bar([str(r) for r in xs], ys, color="#58a6ff", edgecolor=BG, linewidth=0.8)
    for bar, val in zip(bars, ys):
        ax.text(bar.get_x() + bar.get_width()/2, val + 0.4, str(val), ha="center", va="bottom", fontsize=8, color=TEXT)
    ax.set_title(
        f"CF Problems by Rating | N={len(cf_ratings)} | Mean={mean_r:.0f} | Median={median_r:.0f} | σ={std_r:.0f}",
        fontsize=11, pad=12
    )
    ax.set_xlabel("Problem Rating")
    ax.set_ylabel("Solved Count")
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(f"{OUT_DIR}/cf_rating_histogram.svg", facecolor=BG)
    plt.close()

# Chart 3: Top Topic Tags Donut Chart
tag_counts = Counter()
for p in cf_solved.values():
    for t in p.get("tags", []):
        tag_counts[t] += 1

if tag_counts:
    top_tags = tag_counts.most_common(10)
    labels = [t[0] for t in top_tags]
    sizes = [t[1] for t in top_tags]
    colors = plt.cm.tab20(np.linspace(0, 1, len(labels)))

    fig, ax = plt.subplots(figsize=(7, 5))
    wedges, texts, autotexts = ax.pie(
        sizes, labels=labels, autopct="%1.1f%%", startangle=140,
        colors=colors, pctdistance=0.8, wedgeprops=dict(width=0.45, edgecolor=BG)
    )
    for t in autotexts:
        t.set_color("#0d1117")
        t.set_fontsize(8)
        t.set_fontweight("bold")
    ax.set_title("Top 10 Codeforces Problem Tags", fontsize=12, pad=12)
    plt.tight_layout()
    plt.savefig(f"{OUT_DIR}/cf_tags_pie.svg", facecolor=BG)
    plt.close()

# Chart 4: Submission Verdicts Pie Chart
if verdicts:
    top_v = verdicts.most_common(5)
    v_labels = [k.replace("_", " ") for k, _ in top_v]
    v_sizes = [v for _, v in top_v]
    v_colors = ["#3fb950", "#f85149", "#d29922", "#a371f7", "#8b949e"][:len(top_v)]
    ac_rate = (verdicts.get("OK", 0) / max(cf_total_subs, 1)) * 100

    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    wedges, texts, autotexts = ax.pie(
        v_sizes, labels=v_labels, autopct="%1.1f%%", startangle=130,
        colors=v_colors, pctdistance=0.78, wedgeprops=dict(width=0.45, edgecolor=BG)
    )
    for t in autotexts:
        t.set_color("#0d1117")
        t.set_fontsize(8)
        t.set_fontweight("bold")
    ax.set_title(f"CF Verdicts (Total: {cf_total_subs} | AC Rate: {ac_rate:.1f}%)", fontsize=11, pad=12)
    plt.tight_layout()
    plt.savefig(f"{OUT_DIR}/cf_verdicts_pie.svg", facecolor=BG)
    plt.close()

# ---------- 2. LEETCODE ----------
lc_data = safe_get(f"https://alfa-leetcode-api.onrender.com/{LC_USER}/solved") if LC_USER != "YOUR_LEETCODE_USERNAME" else None
lc_solved = lc_data.get("solvedProblem", 0) if lc_data else 0
lc_easy = lc_data.get("easySolved", 0) if lc_data else 0
lc_med = lc_data.get("mediumSolved", 0) if lc_data else 0
lc_hard = lc_data.get("hardSolved", 0) if lc_data else 0

if lc_solved > 0:
    fig, ax = plt.subplots(figsize=(6, 4))
    wedges, texts, autotexts = ax.pie(
        [lc_easy, lc_med, lc_hard],
        labels=[f"Easy ({lc_easy})", f"Medium ({lc_med})", f"Hard ({lc_hard})"],
        autopct="%1.1f%%", startangle=90,
        colors=["#00b8a3", "#ffc01e", "#ff375f"],
        wedgeprops=dict(width=0.45, edgecolor=BG)
    )
    for t in autotexts:
        t.set_color("#0d1117")
        t.set_fontweight("bold")
    ax.set_title(f"LeetCode Difficulty Split (Total: {lc_solved})", fontsize=11, pad=12)
    plt.tight_layout()
    plt.savefig(f"{OUT_DIR}/lc_difficulty_pie.svg", facecolor=BG)
    plt.close()

# ---------- 3. CODECHEF ----------
cc_data = safe_get(f"https://codechef-api.vercel.app/handle/{CC_USER}") if CC_USER != "YOUR_CODECHEF_USERNAME" else None
cc_rating = cc_data.get("currentRating", 0) if cc_data else 0
cc_solved = cc_data.get("totalProblemsSolved", 0) if cc_data else 0

# ---------- 4. ATCODER (Kenkoooo API) ----------
ac_data = safe_get(f"https://kenkoooo.com/atcoder/atcoder-api/v3/user/ac_rank?user={AC_USER}") if AC_USER != "YOUR_ATCODER_USERNAME" else None
ac_solved = ac_data.get("count", 0) if ac_data else 0

# ---------- 5. GEEKSFORGEEKS ----------
gfg_data = safe_get(f"https://geeks-for-geeks-api.vercel.app/{GFG_USER}") if GFG_USER != "YOUR_GFG_USERNAME" else None
gfg_solved = gfg_data.get("info", {}).get("totalProblemsSolved", 0) if gfg_data else 0

# ---------- 6. CROSS-PLATFORM COMPARISON ----------
platforms = ["Codeforces", "LeetCode", "CodeChef", "AtCoder", "GFG"]
totals = [cf_solved_count, lc_solved, cc_solved, ac_solved, gfg_solved]
p_colors = ["#1f8acb", "#ffa116", "#8b5a2b", "#c9d1d9", "#2f8d46"]

fig, ax = plt.subplots(figsize=(9, 4))
bars = ax.bar(platforms, totals, color=p_colors, edgecolor=BG, linewidth=1)
for bar, val in zip(bars, totals):
    ax.text(bar.get_x() + bar.get_width()/2, val + 1, str(val), ha="center", va="bottom", fontsize=10, fontweight="bold", color=TEXT)
ax.set_title(f"Cross-Platform Problems Solved — Grand Total: {sum(totals)}", fontsize=12, pad=12)
ax.set_ylabel("Problems Solved")
ax.grid(axis="y", linestyle="--", alpha=0.5)
plt.tight_layout()
plt.savefig(f"{OUT_DIR}/platform_comparison.svg", facecolor=BG)
plt.close()

print("All CP analytics SVGs generated successfully.")
