#!/usr/bin/env python3
"""
Dumped It! - Automatic Date-Organized File Dumper
https://github.com/zaryif/dumped-it

Monitors incoming downloads (or any custom folder) and automatically dumps files
into customizable date-formatted subfolders without sorting into file-type categories.
Works natively on macOS, Linux, and Windows with ZERO external dependencies.
"""

import os
import sys
import time
import shutil
import json
import logging
import argparse
from datetime import datetime
from pathlib import Path

# Preset date format maps for quick user selection
DATE_PRESETS = {
    "default": "%d-%b-%Y",        # 23-Aug-2026
    "iso": "%Y-%m-%d",            # 2026-08-23
    "eu": "%d-%m-%Y",             # 23-08-2026
    "us": "%m-%d-%Y",             # 08-23-2026
    "month": "%Y-%m",             # 2026-08
    "year-month": "%Y/%m",        # 2026/08 (nested month)
    "hourly": "%Y-%m-%d_%H-00",   # 2026-08-23_00-00
}

TEMP_EXTENSIONS = {".crdownload", ".download", ".part", ".tmp", ".opdownload", ".filepart"}
DEFAULT_IGNORED = {".DS_Store", ".localized", "desktop.ini", "thumbs.db"}

def get_default_config_path() -> Path:
    """Returns platform-appropriate config directory."""
    home = Path.home()
    if sys.platform == "win32":
        config_dir = home / "AppData" / "Roaming" / "dumped-it"
    else:
        config_dir = home / ".config" / "dumped-it"
    config_dir.mkdir(parents=True, exist_ok=True)
    return config_dir / "config.json"

def load_config(config_file: Path = None) -> dict:
    """Loads configuration from JSON file or returns sensible defaults."""
    defaults = {
        "watch_dir": str(Path.home() / "Downloads"),
        "dump_dir": str(Path.home() / "Downloads" / "Dumped-It"),
        "date_format": "default",
        "poll_interval": 2.0,
        "date_source": "mtime",  # 'mtime' (file date) or 'now' (current date)
        "ignored_files": list(DEFAULT_IGNORED)
    }
    
    target_path = config_file if config_file else get_default_config_path()
    if target_path.exists():
        try:
            with open(target_path, "r", encoding="utf-8") as f:
                user_cfg = json.load(f)
                defaults.update(user_cfg)
        except Exception as e:
            print(f"Warning: Could not read config from {target_path}: {e}")
            
    return defaults

def get_unique_path(dest_dir: Path, filename: str) -> Path:
    """Generates a non-conflicting filepath by appending (1), (2), etc."""
    dest_path = dest_dir / filename
    if not dest_path.exists():
        return dest_path
    
    stem = dest_path.stem
    suffix = dest_path.suffix
    counter = 1
    while True:
        candidate = dest_dir / f"{stem} ({counter}){suffix}"
        if not candidate.exists():
            return candidate
        counter += 1

def is_file_ready(item: Path, ignored_files: set) -> bool:
    """Verifies item is valid, not temporary, and writing is complete."""
    if item.name.startswith(".") or item.name.startswith("~"):
        return False
    if item.name in ignored_files:
        return False
    if item.is_file() and item.suffix.lower() in TEMP_EXTENSIONS:
        return False
    
    # Check if file size is stable (writing complete)
    try:
        size1 = item.stat().st_size
        time.sleep(0.2)
        size2 = item.stat().st_size
        return size1 == size2
    except Exception:
        return False

def resolve_date_format(fmt_input: str) -> str:
    """Translates preset name or strftime string into strftime format."""
    return DATE_PRESETS.get(fmt_input.lower(), fmt_input)

def dump_item(item: Path, dump_root: Path, date_format_str: str, date_source: str, ignored_files: set, dry_run: bool = False):
    """Copies/moves item into date-formatted subfolder inside dump_root."""
    fmt = resolve_date_format(date_format_str)
    
    try:
        if date_source == "mtime" and item.exists():
            item_date = datetime.fromtimestamp(item.stat().st_mtime)
        else:
            item_date = datetime.now()
        date_folder_name = item_date.strftime(fmt)
    except Exception:
        date_folder_name = datetime.now().strftime("%d-%b-%Y")
        
    target_dir = dump_root / date_folder_name
    
    if not dry_run:
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = get_unique_path(target_dir, item.name)
    else:
        target_path = target_dir / item.name

    if dry_run:
        print(f"[DRY-RUN] Would dump: {item.name} -> {target_path}")
        return

    try:
        shutil.move(str(item), str(target_path))
        logging.info(f"Dumped: {item.name} -> {date_folder_name}/{target_path.name}")
        print(f"📦 Dumped: {item.name} ➔ {date_folder_name}/{target_path.name}")
    except Exception as e:
        logging.error(f"Error dumping {item.name}: {e}")
        print(f"❌ Error moving {item.name}: {e}", file=sys.stderr)

def process_directory(watch_dir: Path, dump_dir: Path, date_format: str, date_source: str, ignored_files: set, dry_run: bool = False):
    """Processes all eligible items in watch_dir."""
    if not watch_dir.exists():
        return
    
    for item in list(watch_dir.iterdir()):
        # Avoid self-processing the dump directory if inside watch_dir
        if item.resolve() == dump_dir.resolve():
            continue
        if is_file_ready(item, ignored_files):
            dump_item(item, dump_dir, date_format, date_source, ignored_files, dry_run=dry_run)

def main():
    parser = argparse.ArgumentParser(
        description="Dumped It! - Automatic Date-Organized File Dumper",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  dumped-it --once
  dumped-it --date-format iso --watch-dir ~/Downloads --dump-dir ~/Desktop/Dumped
  dumped-it --date-format "%Y/%m/%d" --daemon
"""
    )
    
    parser.add_argument("--watch-dir", type=str, help="Directory to monitor (default: ~/Downloads)")
    parser.add_argument("--dump-dir", type=str, help="Directory where date subfolders are created (default: ~/Downloads/Dumped-It)")
    parser.add_argument("--date-format", type=str, help="Date format preset ('default', 'iso', 'eu', 'us', 'month', 'hourly') or strftime string")
    parser.add_argument("--date-source", choices=["mtime", "now"], help="Use file mtime or current time for date folder")
    parser.add_argument("--interval", type=float, help="Polling interval in seconds for daemon mode (default: 2.0)")
    parser.add_argument("--once", action="store_true", help="Run a single organizing pass and exit")
    parser.add_argument("--daemon", action="store_true", help="Run continuously in background monitoring loop")
    parser.add_argument("--dry-run", action="store_true", help="Simulate actions without moving files")
    parser.add_argument("--config", type=str, help="Path to custom config JSON file")
    
    args = parser.parse_args()
    
    config_path = Path(args.config) if args.config else None
    cfg = load_config(config_path)
    
    # CLI Overrides
    watch_dir = Path(args.watch_dir) if args.watch_dir else Path(cfg["watch_dir"])
    dump_dir = Path(args.dump_dir) if args.dump_dir else Path(cfg["dump_dir"])
    date_format = args.date_format if args.date_format else cfg["date_format"]
    date_source = args.date_source if args.date_source else cfg.get("date_source", "mtime")
    interval = args.interval if args.interval else float(cfg.get("poll_interval", 2.0))
    ignored = set(cfg.get("ignored_files", DEFAULT_IGNORED))
    
    # Expand ~ user home in paths
    watch_dir = watch_dir.expanduser().resolve()
    dump_dir = dump_dir.expanduser().resolve()
    
    log_dir = get_default_config_path().parent
    logging.basicConfig(
        filename=log_dir / "dumped_it.log",
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )

    print("🚀 Dumped It! Date-Organized File Dumper")
    print(f"  • Watching : {watch_dir}")
    print(f"  • Dumping  : {dump_dir}")
    print(f"  • Format   : {date_format} ({resolve_date_format(date_format)})")
    print(f"  • Mode     : {'Single Pass (--once)' if args.once else 'Continuous Daemon'}")
    print("-" * 50)

    if not watch_dir.exists():
        print(f"Creating watch directory: {watch_dir}")
        watch_dir.mkdir(parents=True, exist_ok=True)
        
    if not dump_dir.exists() and not args.dry_run:
        dump_dir.mkdir(parents=True, exist_ok=True)

    if args.once or args.dry_run:
        process_directory(watch_dir, dump_dir, date_format, date_source, ignored, dry_run=args.dry_run)
        print("✅ Finished organizing pass.")
        return

    logging.info(f"Started monitoring {watch_dir} -> {dump_dir}")
    try:
        while True:
            process_directory(watch_dir, dump_dir, date_format, date_source, ignored)
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\n👋 Stopping Dumped It! monitoring.")

if __name__ == "__main__":
    main()
