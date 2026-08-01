"""
system_adapter.py
------------------
Detects the host operating system and exposes an adaptive profile that the
rest of the tool (diagnostics, config manager) uses to change its behavior.

This is the "adaptive" core of the project: instead of hard-coding one set
of commands/paths, the tool builds a Profile object at startup and every
other module reads from it.
"""

import platform
import os
import shutil
from dataclasses import dataclass, field


@dataclass
class SystemProfile:
    os_name: str                 # 'Windows', 'Linux', 'Darwin'
    os_version: str
    architecture: str
    hostname: str
    python_version: str
    shell: str
    is_admin: bool
    config_path: str
    supports_color: bool
    disk_root: str
    available_tools: dict = field(default_factory=dict)

    def summary_lines(self):
        return [
            f"Operating System : {self.os_name} {self.os_version}",
            f"Architecture     : {self.architecture}",
            f"Hostname         : {self.hostname}",
            f"Python Version   : {self.python_version}",
            f"Shell            : {self.shell}",
            f"Admin/Root       : {'Yes' if self.is_admin else 'No'}",
            f"Config Path      : {self.config_path}",
        ]


def _detect_admin(os_name: str) -> bool:
    try:
        if os_name == "Windows":
            import ctypes
            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        else:
            return os.geteuid() == 0
    except Exception:
        return False


def _detect_shell(os_name: str) -> str:
    if os_name == "Windows":
        return os.environ.get("COMSPEC", "cmd.exe")
    return os.environ.get("SHELL", "/bin/sh")


def _detect_config_path(os_name: str) -> str:
    """Pick a platform-appropriate config location, adapting to convention."""
    home = os.path.expanduser("~")
    if os_name == "Windows":
        base = os.environ.get("APPDATA", home)
        return os.path.join(base, "AdaptiveCLI", "config.json")
    elif os_name == "Darwin":
        return os.path.join(home, "Library", "Application Support", "AdaptiveCLI", "config.json")
    else:  # Linux / other unix
        xdg = os.environ.get("XDG_CONFIG_HOME", os.path.join(home, ".config"))
        return os.path.join(xdg, "adaptive-cli", "config.json")


def _detect_tools(os_name: str) -> dict:
    """Check which optional diagnostic CLI tools exist on PATH, per platform."""
    candidates = {
        "Windows": ["ping", "tracert", "systeminfo", "netstat"],
        "Darwin": ["ping", "traceroute", "netstat", "vm_stat"],
        "Linux": ["ping", "traceroute", "netstat", "free", "df", "uptime"],
    }.get(os_name, ["ping"])
    return {tool: (shutil.which(tool) is not None) for tool in candidates}


def build_profile() -> SystemProfile:
    os_name = platform.system()  # 'Windows', 'Linux', 'Darwin'
    profile = SystemProfile(
        os_name=os_name,
        os_version=platform.release(),
        architecture=platform.machine(),
        hostname=platform.node(),
        python_version=platform.python_version(),
        shell=_detect_shell(os_name),
        is_admin=_detect_admin(os_name),
        config_path=_detect_config_path(os_name),
        supports_color=(os_name != "Windows") or ("WT_SESSION" in os.environ),
        disk_root="C:\\" if os_name == "Windows" else "/",
        available_tools=_detect_tools(os_name),
    )
    return profile
