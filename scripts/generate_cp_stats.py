import json
import os
import re
import time
from collections import Counter

import matplotlib.pyplot as plt
import numpy as np
import requests

# ===== CONFIG =====
CF_HANDLE = "saumya_CSE"
LC_USER = "Saumaditya_2029"
CC_USER = "saumaditya_24"
AC_USER = "SAUMADITYA_CSE"
GFG_USER = "saumyachakr2dml"

OUT_DIR = "assets"
CACHE_PATH = "data/cp_cache.json"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json,text/html,*/*",
}

# Dark GitHub Theme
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


def request_with_retry(method, url, *, retries=3, timeout=20, **kwargs):
    last_err = None
    for attempt in range(retries):
        try:
            resp = requests.request(method, url, headers=HEADERS, timeout=timeout, **kwargs)
            if resp.status_code == 200:
                return resp
            last_err = f"HTTP {resp.status_code}"
        except Exception as exc:
            last_err = str(exc)
        time.sleep(1.5 * (attempt + 1))
    print(f"[WARN] Failed {url}: {last_err}")
    return None


def safe_get_json(url):
    resp = request_with_retry("GET", url)
    if not resp:
        return None
    try:
        return resp.json()
    except Exception as exc:
        print(f"[WARN] Invalid JSON from {url}: {exc}")
        return None


cache = load_cache()

# ---------- 1. CODEFORCES ----------
cf_rating_data = safe_get_json(f"https://codeforces.com/api/user.rating?handle={CF_HANDLE}")
cf_status_data = safe_get_json(f"https://codeforces.com/api/user.status?handle={CF_HANDLE}")

cf_solved = {}
verdicts = Counter
