#!/usr/bin/env python3
"""
Wallpaper indexer - scans directories for wallpapers, generates thumbnails,
and creates a JSON index for the Quickshell wallpaper switcher.

Supports per-monitor wallpaper directories and optional Ollama AI classification.
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

PROJECT_DIR = Path(__file__).parent.parent
DATA_DIR = PROJECT_DIR / "data"
THUMB_DIR = DATA_DIR / "thumbnails"
INDEX_FILE = DATA_DIR / "wallpapers.json"
CONFIG_FILE = PROJECT_DIR / "config.json"

SUPPORTED_IMAGES = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff",
                    ".PNG", ".JPG", ".JPEG", ".WEBP", ".BMP", ".TIFF"}
SUPPORTED_VIDEOS = {".mp4", ".mkv", ".webm", ".avi", ".mov", ".gif",
                    ".MP4", ".MKV", ".WEBM", ".AVI", ".MOV", ".GIF"}
THUMB_WIDTH = 560
THUMB_HEIGHT = 315


def load_config() -> dict:
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE) as f:
            return json.load(f)
    return {
        "monitors": {"DP-1": ["~/Pictures/Wallpapers"]},
        "thumbnail_size": [THUMB_WIDTH, THUMB_HEIGHT],
        "use_ollama": False,
        "ollama_model": "gemma3:4b",
    }


def generate_thumbnail(source: Path, thumb_path: Path) -> bool:
    if thumb_path.exists():
        return True
    thumb_path.parent.mkdir(parents=True, exist_ok=True)
    ext = source.suffix.lower()
    try:
        if ext in {e.lower() for e in SUPPORTED_IMAGES}:
            subprocess.run(
                ["magick", str(source), "-resize", f"{THUMB_WIDTH}x{THUMB_HEIGHT}^",
                 "-gravity", "center", "-extent", f"{THUMB_WIDTH}x{THUMB_HEIGHT}",
                 "-quality", "85", str(thumb_path)],
                capture_output=True, timeout=30,
            )
            return thumb_path.exists()
        elif ext in {e.lower() for e in SUPPORTED_VIDEOS}:
            subprocess.run(
                ["ffmpeg", "-y", "-ss", "1", "-i", str(source), "-vframes", "1",
                 "-vf", f"scale={THUMB_WIDTH}:{THUMB_HEIGHT}:force_original_aspect_ratio=increase,crop={THUMB_WIDTH}:{THUMB_HEIGHT}",
                 str(thumb_path)],
                capture_output=True, timeout=30,
            )
            return thumb_path.exists()
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        print(f"  Warning: thumbnail failed for {source.name}: {e}", file=sys.stderr)
    return False


def detect_dominant_color(image_path: Path) -> str:
    try:
        result = subprocess.run(
            ["magick", str(image_path), "-resize", "1x1!",
             "-format", "%[fx:hue*360] %[fx:saturation] %[fx:lightness]", "info:"],
            capture_output=True, text=True, timeout=10,
        )
        if result.returncode != 0:
            return "neutral"
        parts = result.stdout.strip().split()
        if len(parts) < 3:
            return "neutral"
        hue, saturation, lightness = float(parts[0]), float(parts[1]), float(parts[2])
        if saturation < 0.15 or lightness < 0.08 or lightness > 0.92:
            return "neutral"
        buckets = [
            (15, "red"), (40, "orange"), (65, "yellow"), (85, "lime"),
            (150, "green"), (175, "teal"), (195, "cyan"), (220, "skyblue"),
            (255, "blue"), (280, "indigo"), (315, "violet"), (345, "pink"),
        ]
        for threshold, name in buckets:
            if hue < threshold:
                return name
        return "red"
    except Exception:
        return "neutral"


def classify_with_ollama(image_path: Path, model: str = "gemma3:4b") -> dict:
    prompt = (
        "Analyze this wallpaper image. Respond ONLY with valid JSON:\n"
        '{"color": "<bucket>", "tags": ["tag1", ...]}\n\n'
        "Color: red, orange, yellow, lime, green, teal, cyan, skyblue, blue, indigo, violet, pink, neutral.\n"
        "Tags: 10-20 descriptive tags."
    )
    try:
        result = subprocess.run(
            ["ollama", "run", model, prompt, "--images", str(image_path)],
            capture_output=True, text=True, timeout=60,
        )
        if result.returncode == 0:
            text = result.stdout.strip()
            start, end = text.find("{"), text.rfind("}") + 1
            if start >= 0 and end > start:
                data = json.loads(text[start:end])
                return {
                    "color": data.get("color", "neutral"),
                    "tags": data.get("tags", []),
                }
    except (subprocess.TimeoutExpired, json.JSONDecodeError, FileNotFoundError):
        pass
    return {"color": "neutral", "tags": []}


def get_wallpaper_type(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in {e.lower() for e in SUPPORTED_IMAGES}:
        return "static"
    elif ext in {e.lower() for e in SUPPORTED_VIDEOS}:
        return "video"
    return "unknown"


def process_wallpaper(wp_path: Path, monitor: str, config: dict,
                      existing: dict) -> dict | None:
    path_str = str(wp_path)

    if path_str in existing:
        entry = existing[path_str]
        if entry.get("orientation") == "portrait":
            return None
        if Path(entry.get("thumbPath", "")).exists():
            entry["monitor"] = monitor
            return entry

    wp_type = get_wallpaper_type(wp_path)
    if wp_type == "unknown":
        return None

    # Skip portrait/vertical images — wallpapers must be landscape
    if wp_type == "static":
        try:
            result = subprocess.run(
                ["magick", "identify", "-format", "%w %h", str(wp_path)],
                capture_output=True, text=True, timeout=10,
            )
            if result.returncode == 0:
                parts = result.stdout.strip().split()
                if len(parts) >= 2:
                    w, h = int(parts[0]), int(parts[1])
                    if h > w:
                        return None
        except (subprocess.TimeoutExpired, ValueError):
            pass

    path_hash = hashlib.md5(path_str.encode()).hexdigest()[:8]
    thumb_name = f"{path_hash}_{wp_path.stem}.jpg"
    thumb_path = THUMB_DIR / monitor / thumb_name

    if not generate_thumbnail(wp_path, thumb_path):
        return None

    use_ollama = config.get("use_ollama", False)
    if use_ollama:
        classification = classify_with_ollama(thumb_path, config.get("ollama_model", "gemma3:4b"))
        color_bucket = classification["color"]
        tags = ",".join(classification["tags"])
    else:
        color_bucket = detect_dominant_color(thumb_path)
        tags = ""

    return {
        "path": path_str,
        "thumbPath": str(thumb_path),
        "name": wp_path.stem.replace("_", " ").replace("-", " ").title(),
        "colorBucket": color_bucket,
        "type": wp_type,
        "tags": tags,
        "monitor": monitor,
    }


def scan_wallpapers(config: dict) -> list[dict]:
    existing = {}
    if INDEX_FILE.exists():
        with open(INDEX_FILE) as f:
            for entry in json.load(f):
                existing[entry["path"]] = entry

    monitors = config.get("monitors", {})
    all_tasks = []
    seen_paths = set()

    for monitor, dirs in monitors.items():
        for dir_path in dirs:
            wp_dir = Path(dir_path).expanduser()
            if not wp_dir.exists():
                print(f"  Skipping non-existent directory: {wp_dir}", file=sys.stderr)
                continue
            for ext_set in (SUPPORTED_IMAGES, SUPPORTED_VIDEOS):
                for ext in ext_set:
                    for f in wp_dir.rglob(f"*{ext}"):
                        resolved = str(f.resolve())
                        if resolved not in seen_paths:
                            seen_paths.add(resolved)
                            all_tasks.append((f, monitor))

    print(f"Found {len(all_tasks)} wallpaper files to process")

    results = []
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = {
            executor.submit(process_wallpaper, f, mon, config, existing): f
            for f, mon in all_tasks
        }
        done = 0
        for future in as_completed(futures):
            done += 1
            if done % 50 == 0:
                print(f"  Processed {done}/{len(all_tasks)}...")
            result = future.result()
            if result:
                results.append(result)

    results.sort(key=lambda x: x["name"])

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(INDEX_FILE, "w") as f:
        json.dump(results, f, indent=2)

    monitors_count = {}
    for r in results:
        mon = r.get("monitor", "unknown")
        monitors_count[mon] = monitors_count.get(mon, 0) + 1

    print(f"Indexed {len(results)} wallpapers -> {INDEX_FILE}")
    for mon, count in monitors_count.items():
        print(f"  {mon}: {count} wallpapers")

    return results


def main():
    parser = argparse.ArgumentParser(description="Wallpaper indexer")
    parser.add_argument("--scan", action="store_true", help="Scan and index wallpapers")
    parser.add_argument("--ollama", action="store_true", help="Use Ollama for classification")
    args = parser.parse_args()

    config = load_config()
    if args.ollama:
        config["use_ollama"] = True

    if args.scan:
        scan_wallpapers(config)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
