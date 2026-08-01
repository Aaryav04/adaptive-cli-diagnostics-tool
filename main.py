#!/usr/bin/env python3
"""
Adaptive CLI System Diagnostics & Configuration Tool
------------------------------------------------------
Unit 1 Mini Project

A single CLI tool that:
  1. Detects the host OS/environment and builds an adaptive SystemProfile.
  2. Runs system diagnostics (CPU, memory, disk, network) using thresholds
     that come from a persistent, user-editable JSON config file.
  3. Lets the user view/change that configuration from the CLI, either
     interactively (menu) or via one-shot command-line flags.

Usage:
    python3 main.py                 # interactive menu
    python3 main.py --diagnose      # run diagnostics once and exit
    python3 main.py --profile       # show detected system profile
    python3 main.py --config-show
    python3 main.py --config-set warning_cpu_percent=80
    python3 main.py --config-reset
"""

import argparse
import sys
import json
from datetime import datetime

from modules import system_adapter, diagnostics, config_manager

# ---- simple color helpers (adaptive: only used if profile.supports_color) ----
COLORS = {
    "OK": "\033[92m",
    "WARNING": "\033[93m",
    "CRITICAL": "\033[91m",
    "RESET": "\033[0m",
    "BOLD": "\033[1m",
    "CYAN": "\033[96m",
}


def c(text, color, profile):
    if profile.supports_color:
        return f"{COLORS.get(color, '')}{text}{COLORS['RESET']}"
    return text


def print_header(title, profile):
    print()
    print(c("=" * 60, "CYAN", profile))
    print(c(f" {title}", "BOLD", profile))
    print(c("=" * 60, "CYAN", profile))


def show_profile(profile):
    print_header("Detected System Profile", profile)
    for line in profile.summary_lines():
        print(" ", line)
    print("  Available tools on PATH:")
    for tool, present in profile.available_tools.items():
        mark = "✔" if present else "✘"
        print(f"    {mark} {tool}")


def run_diagnostics(profile, cfg):
    print_header("Running System Diagnostics", profile)
    results = diagnostics.run_all(profile)

    for r in results:
        status_colored = c(r["status"], r["status"], profile)
        if r["metric"] == "CPU":
            print(f"  CPU     : {r['usage_percent']:5.1f}%  "
                  f"({r['logical_cores']} logical / {r['physical_cores']} physical cores)  [{status_colored}]")
        elif r["metric"] == "Memory":
            print(f"  Memory  : {r['usage_percent']:5.1f}%  "
                  f"({r['used_gb']} GB / {r['total_gb']} GB used)  [{status_colored}]")
        elif r["metric"] == "Disk":
            print(f"  Disk    : {r['usage_percent']:5.1f}%  "
                  f"({r['used_gb']} GB / {r['total_gb']} GB used, root={r['root']})  [{status_colored}]")
        elif r["metric"] == "Network":
            lat = f"{r['latency_ms']} ms" if r["latency_ms"] is not None else "unreachable"
            print(f"  Network : connected={r['connected']}  latency={lat}  [{status_colored}]")

    overall = diagnostics.overall_status(results)
    print()
    print("  Overall status:", c(overall, overall, profile))

    if cfg.get("log_history", True):
        _log_run(profile, results, overall)

    return results, overall


def _log_run(profile, results, overall):
    log_dir = profile.config_path.rsplit("/", 1)[0] if "/" in profile.config_path else profile.config_path.rsplit("\\", 1)[0]
    import os
    os.makedirs(log_dir, exist_ok=True)
    log_path = os.path.join(log_dir, "history.log")
    with open(log_path, "a") as f:
        f.write(json.dumps({
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "overall": overall,
            "results": results,
        }) + "\n")


def show_config(cfg, path, profile):
    print_header("Current Configuration", profile)
    print(f"  (stored at: {path})\n")
    for k, v in cfg.items():
        print(f"  {k:24s} = {v}")


def interactive_menu(profile):
    cfg = config_manager.load_config(profile.config_path)
    while True:
        print_header("Adaptive CLI System Diagnostics & Configuration Tool", profile)
        print("  1) Run diagnostics")
        print("  2) Show system profile")
        print("  3) Show configuration")
        print("  4) Change a configuration value")
        print("  5) Reset configuration to defaults")
        print("  6) Exit")
        choice = input("\nSelect an option [1-6]: ").strip()

        if choice == "1":
            cfg = config_manager.load_config(profile.config_path)
            run_diagnostics(profile, cfg)
        elif choice == "2":
            show_profile(profile)
        elif choice == "3":
            cfg = config_manager.load_config(profile.config_path)
            show_config(cfg, profile.config_path, profile)
        elif choice == "4":
            cfg = config_manager.load_config(profile.config_path)
            print("\nAvailable keys:")
            for k in cfg:
                print(f"  - {k}")
            key = input("Key to change: ").strip()
            value = input("New value: ").strip()
            try:
                cfg = config_manager.set_value(profile.config_path, key, value)
                print(c(f"Updated '{key}' successfully.", "OK", profile))
            except (KeyError, ValueError) as e:
                print(c(f"Error: {e}", "CRITICAL", profile))
        elif choice == "5":
            confirm = input("Reset ALL settings to defaults? [y/N]: ").strip().lower()
            if confirm == "y":
                config_manager.reset_config(profile.config_path)
                print(c("Configuration reset to defaults.", "OK", profile))
        elif choice == "6":
            print("Goodbye.")
            break
        else:
            print(c("Invalid option, try again.", "WARNING", profile))

        input("\nPress Enter to continue...")


def main():
    parser = argparse.ArgumentParser(
        description="Adaptive CLI System Diagnostics & Configuration Tool"
    )
    parser.add_argument("--diagnose", action="store_true", help="Run diagnostics once and exit")
    parser.add_argument("--profile", action="store_true", help="Show detected system profile and exit")
    parser.add_argument("--config-show", action="store_true", help="Show current configuration and exit")
    parser.add_argument("--config-set", metavar="KEY=VALUE", help="Set a config value and exit")
    parser.add_argument("--config-reset", action="store_true", help="Reset configuration to defaults and exit")
    args = parser.parse_args()

    profile = system_adapter.build_profile()

    if args.diagnose:
        cfg = config_manager.load_config(profile.config_path)
        _, overall = run_diagnostics(profile, cfg)
        sys.exit(0 if overall == "OK" else 1)

    if args.profile:
        show_profile(profile)
        return

    if args.config_show:
        cfg = config_manager.load_config(profile.config_path)
        show_config(cfg, profile.config_path, profile)
        return

    if args.config_set:
        if "=" not in args.config_set:
            print("Error: --config-set expects KEY=VALUE")
            sys.exit(2)
        key, value = args.config_set.split("=", 1)
        try:
            config_manager.set_value(profile.config_path, key.strip(), value.strip())
            print(f"Updated '{key.strip()}' successfully.")
        except (KeyError, ValueError) as e:
            print(f"Error: {e}")
            sys.exit(2)
        return

    if args.config_reset:
        config_manager.reset_config(profile.config_path)
        print("Configuration reset to defaults.")
        return

    # No flags -> interactive mode
    interactive_menu(profile)


if __name__ == "__main__":
    main()
