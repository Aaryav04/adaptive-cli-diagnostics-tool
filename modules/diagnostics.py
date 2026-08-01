"""
diagnostics.py
---------------
Runs system diagnostics (CPU, memory, disk, network, top processes) using
psutil, adapting thresholds and units based on the SystemProfile.
"""

import psutil
import socket
import time


def _bytes_to_gb(n):
    return round(n / (1024 ** 3), 2)


def cpu_check():
    percent = psutil.cpu_percent(interval=0.6)
    cores_logical = psutil.cpu_count(logical=True)
    cores_physical = psutil.cpu_count(logical=False)
    freq = psutil.cpu_freq()
    status = "OK"
    if percent > 90:
        status = "CRITICAL"
    elif percent > 70:
        status = "WARNING"
    return {
        "metric": "CPU",
        "usage_percent": percent,
        "logical_cores": cores_logical,
        "physical_cores": cores_physical,
        "freq_mhz": round(freq.current, 1) if freq else None,
        "status": status,
    }


def memory_check():
    vm = psutil.virtual_memory()
    status = "OK"
    if vm.percent > 90:
        status = "CRITICAL"
    elif vm.percent > 75:
        status = "WARNING"
    return {
        "metric": "Memory",
        "total_gb": _bytes_to_gb(vm.total),
        "used_gb": _bytes_to_gb(vm.used),
        "available_gb": _bytes_to_gb(vm.available),
        "usage_percent": vm.percent,
        "status": status,
    }


def disk_check(root="/"):
    try:
        du = psutil.disk_usage(root)
    except Exception:
        # adapt: fall back to a sane default if the given root doesn't exist
        du = psutil.disk_usage("/")
    status = "OK"
    if du.percent > 90:
        status = "CRITICAL"
    elif du.percent > 80:
        status = "WARNING"
    return {
        "metric": "Disk",
        "root": root,
        "total_gb": _bytes_to_gb(du.total),
        "used_gb": _bytes_to_gb(du.used),
        "free_gb": _bytes_to_gb(du.free),
        "usage_percent": du.percent,
        "status": status,
    }


def network_check(test_host="8.8.8.8", test_port=53, timeout=2.0):
    start = time.time()
    try:
        socket.setdefaulttimeout(timeout)
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect((test_host, test_port))
        s.close()
        latency_ms = round((time.time() - start) * 1000, 1)
        status = "OK" if latency_ms < 300 else "WARNING"
        connected = True
    except Exception:
        latency_ms = None
        status = "CRITICAL"
        connected = False

    io = psutil.net_io_counters()
    return {
        "metric": "Network",
        "connected": connected,
        "latency_ms": latency_ms,
        "bytes_sent_mb": round(io.bytes_sent / (1024 ** 2), 2),
        "bytes_recv_mb": round(io.bytes_recv / (1024 ** 2), 2),
        "status": status,
    }


def top_processes(n=5):
    procs = []
    for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent"]):
        try:
            procs.append(p.info)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    procs.sort(key=lambda x: (x.get("cpu_percent") or 0), reverse=True)
    return procs[:n]


def run_all(profile):
    """Run the full diagnostic suite, adapted to the given SystemProfile."""
    results = [
        cpu_check(),
        memory_check(),
        disk_check(profile.disk_root),
        network_check(),
    ]
    return results


def overall_status(results):
    order = {"OK": 0, "WARNING": 1, "CRITICAL": 2}
    worst = max(results, key=lambda r: order.get(r["status"], 0))
    return worst["status"]
