"""PySentinel CLI runner, history tracker, and summary reporter."""

import argparse
from datetime import datetime
import json
import os
import sys
from typing import Any

from checks import Check, DiskSpaceCheck, FolderSizeCheck, LargeFileCheck
from config import ConfigError, load_config

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
DEFAULT_HISTORY_PATH = os.path.join(BASE_DIR, "history.json")
MAX_HISTORY_RUNS = 50

GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
RESET = "\033[0m"

STATUS_COLORS = {
    "OK": GREEN,
    "WARN": YELLOW,
    "FAIL": RED,
}


def enable_windows_ansi() -> None:
    """Enable ANSI escape sequences on Windows terminals."""
    if os.name != "nt":
        return
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
        mode = ctypes.c_ulong()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)  # ENABLE_VIRTUAL_TERMINAL_PROCESSING
    except Exception:
        pass


def colorize(text: str, status: str) -> str:
    """Wrap text in the ANSI color matching status."""
    color = STATUS_COLORS.get(status, "")
    return f"{color}{text}{RESET}" if color else text


def build_checks(cfg: dict[str, Any]) -> list[Check]:
    """Instantiate configured check objects."""
    return [
        DiskSpaceCheck(
            disk_path=cfg["disk_path"],
            min_free_percent=cfg["min_free_percent"],
            fail_free_percent=cfg["fail_free_percent"],
        ),
        FolderSizeCheck(
            folders_to_watch=cfg["folders_to_watch"],
            max_folder_mb=cfg["max_folder_mb"],
        ),
        LargeFileCheck(
            folders_to_watch=cfg["folders_to_watch"],
            max_file_mb=cfg["max_file_mb"],
            fail_file_mb=cfg["fail_file_mb"],
        ),
    ]


def load_history(history_path: str) -> tuple[list[dict[str, Any]], str | None]:
    """Load run history from JSON, returning (entries, error_message)."""
    if not os.path.exists(history_path):
        return [], None

    try:
        with open(history_path, "r", encoding="utf-8") as file:
            raw = file.read().strip()
            if not raw:
                return [], None
            data = json.loads(raw)
    except json.JSONDecodeError as exc:
        return [], f"Corrupted JSON in '{history_path}': {exc}"
    except OSError as exc:
        return [], f"Unable to read '{history_path}': {exc}"

    if not isinstance(data, list):
        return [], f"Invalid format in '{history_path}': expected a JSON list."

    return data, None


def save_run_to_history(results: list[dict[str, str]], history_path: str) -> None:
    """Append the current run with timestamp and keep only the latest 50 runs."""
    history, error = load_history(history_path)
    if error:
        print(colorize(f"[WARN] {error} Resetting history.", "WARN"))
        history = []

    entry = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "results": results,
    }
    history.append(entry)
    history = history[-MAX_HISTORY_RUNS:]

    try:
        with open(history_path, "w", encoding="utf-8") as file:
            json.dump(history, file, indent=2)
    except OSError as exc:
        print(colorize(f"[WARN] Could not save history to '{history_path}': {exc}", "WARN"))


def print_result(result: dict[str, str]) -> None:
    """Print a single check result with ANSI status coloring."""
    status = result["status"]
    badge = colorize(f"[{status:<4}]", status)
    print(f"{badge} {result['name']}: {result['detail']}")


def print_summary(history_path: str) -> int:
    """Display how many times each check returned FAIL across recorded runs."""
    history, error = load_history(history_path)
    if error:
        print(colorize(f"[FAIL] {error}", "FAIL"))
        return 1

    if not history:
        print("No runs recorded in history.json yet.")
        return 0

    fail_counts: dict[str, int] = {}
    for run in history:
        if not isinstance(run, dict):
            continue
        results = run.get("results", [])
        if not isinstance(results, list):
            continue
        for item in results:
            if not isinstance(item, dict):
                continue
            name = item.get("name")
            status = item.get("status")
            if not isinstance(name, str):
                continue
            if name not in fail_counts:
                fail_counts[name] = 0
            if status == "FAIL":
                fail_counts[name] += 1

    print(f"PySentinel FAIL Summary (across {len(history)} recorded run(s)):")
    if not fail_counts:
        print("  No check results found in history.")
        return 0

    for check_name, count in fail_counts.items():
        status_for_color = "FAIL" if count > 0 else "OK"
        count_text = colorize(f"{count} FAIL(s)", status_for_color)
        print(f"  - {check_name}: {count_text}")

    return 0


def run_checks(config_path: str, history_path: str) -> int:
    """Load configuration, execute all checks in a loop, print results, and save history."""
    try:
        cfg = load_config(config_path)
    except ConfigError as exc:
        print(colorize(f"[FAIL] Configuration error: {exc}", "FAIL"))
        return 1

    checks = build_checks(cfg)
    results: list[dict[str, str]] = []

    for check in checks:
        result = check.run()
        results.append(result)
        print_result(result)

    save_run_to_history(results, history_path)
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description="PySentinel - Configurable System Health Checks")
    parser.add_argument(
        "--summary",
        action="store_true",
        help="Display how many times each check returned FAIL from history.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point for PySentinel CLI."""
    enable_windows_ansi()
    args = parse_args(argv)

    if args.summary:
        return print_summary(DEFAULT_HISTORY_PATH)
    return run_checks(DEFAULT_CONFIG_PATH, DEFAULT_HISTORY_PATH)


if __name__ == "__main__":
    sys.exit(main())
