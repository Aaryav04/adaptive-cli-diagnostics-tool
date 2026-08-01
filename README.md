# Adaptive CLI System Diagnostics & Configuration Tool

**Unit 1 Mini Project**

A command-line tool that inspects the machine it's running on, adapts its
behavior to the detected operating system, runs system health diagnostics
(CPU, memory, disk, network), and lets the user view/change its own
configuration — all persisted to disk.

## Why "adaptive"?

The tool doesn't hard-code one OS's conventions. At startup it builds a
`SystemProfile` (see `modules/system_adapter.py`) that detects:

- OS name/version/architecture (Windows / Linux / macOS)
- The correct config-file location per OS convention
  (`%APPDATA%` on Windows, `~/Library/Application Support` on macOS,
  `$XDG_CONFIG_HOME`/`~/.config` on Linux)
- Whether the process has admin/root privileges
- The active shell
- Whether the terminal supports ANSI color
- Which diagnostic CLI tools (`ping`, `netstat`, `free`, etc.) actually
  exist on `PATH` for that platform

Every other module reads from this profile instead of assuming a platform,
so the same codebase behaves correctly across operating systems.

## Project structure

```
adaptive_cli_tool/
├── main.py                    # CLI entry point (argparse + interactive menu)
├── modules/
│   ├── system_adapter.py      # OS detection -> SystemProfile
│   ├── diagnostics.py         # CPU / memory / disk / network checks
│   └── config_manager.py      # JSON config load/save/get/set/reset
├── requirements.txt
└── README.md
```

## Setup

```bash
pip install -r requirements.txt
```

## Usage

Interactive mode (menu-driven):

```bash
python3 main.py
```

One-shot flags (scriptable / cron-friendly):

```bash
python3 main.py --diagnose          # run diagnostics once; exit code 0=OK, 1=WARNING/CRITICAL
python3 main.py --profile           # show detected system profile
python3 main.py --config-show       # print current configuration
python3 main.py --config-set warning_cpu_percent=80
python3 main.py --config-reset      # restore default thresholds
```

## Configuration

Settings are stored as JSON at an OS-appropriate path (shown by
`--profile`). Available keys:

| Key                     | Default   | Meaning                              |
|--------------------------|-----------|---------------------------------------|
| warning_cpu_percent       | 70        | CPU % that triggers a WARNING        |
| critical_cpu_percent      | 90        | CPU % that triggers CRITICAL         |
| warning_mem_percent       | 75        | Memory % that triggers WARNING       |
| critical_mem_percent      | 90        | Memory % that triggers CRITICAL      |
| warning_disk_percent      | 80        | Disk % that triggers WARNING         |
| critical_disk_percent     | 90        | Disk % that triggers CRITICAL        |
| network_test_host         | 8.8.8.8   | Host used for connectivity check     |
| network_test_port         | 53        | Port used for connectivity check     |
| log_history                | true      | Append each diagnostic run to a log  |
| color_output                | true      | Enable ANSI colored output           |

Every diagnostic run (in either mode) is appended as a JSON line to
`history.log` next to the config file, so results can be reviewed or
graphed later.

## Possible extensions (Unit 2+)

- Replace the polling connectivity check with real packet-loss/latency
  stats via `ping`/`traceroute` subprocess calls (adapted per OS).
- Add a `--watch` mode that re-runs diagnostics on an interval.
- Export history to CSV for charting.
- Add email/webhook alerts when overall status is CRITICAL.
