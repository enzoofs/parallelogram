#!/usr/bin/env python3
"""
Wallpaper fetcher — continuously discovers and downloads new wallpapers
from Wallhaven API and GitHub repos.

Downloads are resolution-aware (per-monitor) and avoid duplicates.
After downloading, triggers a re-index automatically.
"""

import json
import os
import random
import subprocess
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path

PROJECT_DIR = Path(__file__).parent.parent
CONFIG_FILE = PROJECT_DIR / "config.json"
INDEX_SCRIPT = PROJECT_DIR / "scripts" / "index_wallpapers.py"
STATE_FILE = PROJECT_DIR / "data" / "fetcher_state.json"

WALLHAVEN_API_KEY = os.environ.get("WALLHAVEN_API_KEY", "")

# Monitor → minimum resolution for Wallhaven searches
MONITOR_RESOLUTIONS = {
    "DP-1": "3440x1440",
    "HDMI-A-1": "1920x1080",
}

# Search queries — rotated each run for variety
WALLHAVEN_QUERIES = [
    # General aesthetic
    "landscape", "nature", "mountains", "ocean", "forest", "sunset",
    "night sky", "aurora", "clouds", "lake",
    # Urban / architecture
    "city night", "cyberpunk", "neon", "architecture", "skyline",
    # Abstract / art
    "abstract", "minimal", "geometric", "gradient", "fractal",
    # Anime / illustration
    "anime scenery", "anime landscape", "illustration",
    # Space
    "space", "galaxy", "nebula", "planets", "stars",
    # Seasonal / mood
    "rain", "snow", "autumn", "cherry blossom", "fog",
    # Dark themes (common for ricing)
    "dark aesthetic", "moody", "dark nature", "dark city",
]

# GitHub wallpaper repos
GITHUB_REPOS = [
    ("xZepyx/WallBank", "wallpapers"),
    ("D3Ext/aesthetic-wallpapers", "images"),
    ("dharmx/walls", ""),
    ("JaKooLit/Wallpaper-Bank", ""),
]

SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


def load_config() -> dict:
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE) as f:
            return json.load(f)
    return {"monitors": {"DP-1": ["~/wallpapers/main"]}}


def load_state() -> dict:
    if STATE_FILE.exists():
        with open(STATE_FILE) as f:
            return json.load(f)
    return {
        "last_queries": {},       # monitor -> list of last used queries
        "downloaded_ids": [],     # wallhaven IDs already downloaded
        "github_cloned": [],      # repos already cloned
        "last_run": 0,
    }


def save_state(state: dict):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)


def wallhaven_search(query: str, atleast: str, page: int = 1) -> list[dict]:
    """Search Wallhaven API. Returns SFW results only."""
    url = (
        f"https://wallhaven.cc/api/v1/search?"
        f"apikey={WALLHAVEN_API_KEY}"
        f"&q={urllib.request.quote(query)}"
        f"&atleast={atleast}"
        f"&sorting=toplist"
        f"&topRange=1M"
        f"&purity=100"
        f"&page={page}"
    )
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "wallpaper-fetcher/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read())
            return data.get("data", [])
    except (urllib.error.URLError, json.JSONDecodeError, TimeoutError) as e:
        print(f"  API error for '{query}': {e}", file=sys.stderr)
        return []


def download_file(url: str, dest: Path) -> bool:
    """Download a file, skip if exists."""
    if dest.exists():
        return False
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "wallpaper-fetcher/1.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            dest.parent.mkdir(parents=True, exist_ok=True)
            with open(dest, "wb") as f:
                f.write(resp.read())
        return True
    except Exception as e:
        print(f"  Download failed: {url}: {e}", file=sys.stderr)
        if dest.exists():
            dest.unlink()
        return False


def fetch_wallhaven(monitor: str, wallpaper_dir: Path, state: dict,
                    max_per_query: int = 5, num_queries: int = 3):
    """Fetch new wallpapers from Wallhaven for a specific monitor."""
    atleast = MONITOR_RESOLUTIONS.get(monitor, "1920x1080")
    downloaded_ids = set(state.get("downloaded_ids", []))

    # Pick random queries, avoiding recently used ones
    last_used = set(state.get("last_queries", {}).get(monitor, []))
    available = [q for q in WALLHAVEN_QUERIES if q not in last_used]
    if len(available) < num_queries:
        available = WALLHAVEN_QUERIES.copy()

    queries = random.sample(available, min(num_queries, len(available)))
    new_count = 0

    for query in queries:
        page = random.randint(1, 5)
        print(f"  [{monitor}] Searching: '{query}' (page {page}, atleast {atleast})")

        results = wallhaven_search(query, atleast, page)
        time.sleep(0.5)

        for wp in results[:max_per_query]:
            wp_id = wp.get("id", "")
            wp_url = wp.get("path", "")
            if not wp_url or wp_id in downloaded_ids:
                continue

            filename = f"wallhaven-{wp_id}{Path(wp_url).suffix}"
            dest = wallpaper_dir / filename

            if download_file(wp_url, dest):
                new_count += 1
                downloaded_ids.add(wp_id)
                print(f"    Downloaded: {filename}")
                time.sleep(0.3)

    # Update state
    state.setdefault("last_queries", {})[monitor] = queries
    state["downloaded_ids"] = sorted(downloaded_ids)

    print(f"  [{monitor}] {new_count} new wallpapers downloaded")
    return new_count


def fetch_github_repos(wallpaper_dir: Path, state: dict):
    """Clone/pull GitHub wallpaper repos and copy images."""
    repos_dir = PROJECT_DIR / "data" / "repos"
    repos_dir.mkdir(parents=True, exist_ok=True)
    new_count = 0

    for repo, subdir in GITHUB_REPOS:
        repo_name = repo.replace("/", "_")
        local_path = repos_dir / repo_name

        try:
            if local_path.exists():
                # Pull updates
                subprocess.run(
                    ["git", "-C", str(local_path), "pull", "--ff-only"],
                    capture_output=True, timeout=60,
                )
            else:
                print(f"  Cloning {repo}...")
                subprocess.run(
                    ["git", "clone", "--depth", "1",
                     f"https://github.com/{repo}.git", str(local_path)],
                    capture_output=True, timeout=120,
                )
        except subprocess.TimeoutExpired:
            print(f"  Timeout cloning/pulling {repo}", file=sys.stderr)
            continue

        # Find images in repo
        search_dir = local_path / subdir if subdir else local_path
        if not search_dir.exists():
            continue

        for img in search_dir.rglob("*"):
            if img.suffix.lower() not in SUPPORTED_EXTENSIONS:
                continue
            if img.stat().st_size < 100_000:  # Skip tiny images (icons, etc.)
                continue

            dest = wallpaper_dir / img.name
            if not dest.exists():
                try:
                    # Symlink to save disk space
                    dest.symlink_to(img.resolve())
                    new_count += 1
                except OSError:
                    pass

    print(f"  GitHub repos: {new_count} new wallpapers linked")
    return new_count


def reindex():
    """Trigger wallpaper re-index."""
    print("Re-indexing wallpapers...")
    subprocess.run(
        [sys.executable, str(INDEX_SCRIPT), "--scan"],
        timeout=300,
    )


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Wallpaper fetcher")
    parser.add_argument("--once", action="store_true",
                        help="Run once and exit (default: loop every 2h)")
    parser.add_argument("--queries", type=int, default=3,
                        help="Number of search queries per monitor per run")
    parser.add_argument("--per-query", type=int, default=5,
                        help="Max downloads per query")
    parser.add_argument("--github", action="store_true",
                        help="Also fetch from GitHub repos")
    parser.add_argument("--interval", type=int, default=7200,
                        help="Seconds between runs (default: 7200 = 2h)")
    args = parser.parse_args()

    if not WALLHAVEN_API_KEY:
        print("Warning: WALLHAVEN_API_KEY not set. Set it in .env or export it.", file=sys.stderr)

    config = load_config()
    monitors = config.get("monitors", {})

    while True:
        state = load_state()
        total_new = 0

        print(f"=== Wallpaper fetch run: {time.strftime('%Y-%m-%d %H:%M')} ===")

        for monitor, dirs in monitors.items():
            if not dirs:
                continue
            wp_dir = Path(dirs[0]).expanduser()
            wp_dir.mkdir(parents=True, exist_ok=True)
            total_new += fetch_wallhaven(
                monitor, wp_dir, state,
                max_per_query=args.per_query,
                num_queries=args.queries,
            )

        if args.github:
            # GitHub repos go to main monitor dir by default
            main_dirs = monitors.get("DP-1", monitors.get(list(monitors.keys())[0], []))
            if main_dirs:
                total_new += fetch_github_repos(
                    Path(main_dirs[0]).expanduser(), state
                )

        state["last_run"] = int(time.time())
        save_state(state)

        if total_new > 0:
            reindex()

        print(f"Done. {total_new} new wallpapers total.\n")

        if args.once:
            break

        print(f"Next run in {args.interval // 60} minutes...")
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
