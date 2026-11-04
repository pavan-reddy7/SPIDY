# src/tools/network_diagnostics.py
"""
Tool: Network & Wi-Fi Diagnostics (Phase V3.8)

Checks Wi-Fi network SSID, signal quality, local/public IP, and connectivity status.
"""

import os
import socket
import subprocess
import sys
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tool_base import Tool, ToolResult, PERMISSION_SAFE


def get_wifi_details() -> dict:
    """Extract connected Wi-Fi SSID and signal strength via netsh."""
    info = {"ssid": "Not connected to Wi-Fi", "signal": "N/A", "radio": "N/A"}
    try:
        out = subprocess.check_output(
            ["netsh", "wlan", "show", "interfaces"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=3.0
        )
        for line in out.splitlines():
            line_str = line.strip()
            if line_str.startswith("SSID") and not line_str.startswith("BSSID"):
                info["ssid"] = line_str.split(":", 1)[1].strip()
            elif line_str.startswith("Signal"):
                info["signal"] = line_str.split(":", 1)[1].strip()
            elif line_str.startswith("Radio type"):
                info["radio"] = line_str.split(":", 1)[1].strip()
    except Exception:
        pass
    return info


def test_internet_ping() -> bool:
    """Quick socket check to verify internet routing."""
    try:
        socket.setdefaulttimeout(2.0)
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect(("8.8.8.8", 53))
        s.close()
        return True
    except Exception:
        return False


class NetworkDiagnosticsTool(Tool):
    """Retrieve Wi-Fi status, IP address, and internet connectivity."""

    @property
    def name(self) -> str:
        return "network_diagnostics"

    @property
    def description(self) -> str:
        return (
            "Check Wi-Fi network status, signal strength, IP address, and internet connection. "
            "Examples: 'what wifi am I on?', 'network status', 'check internet', 'what is my ip?'"
        )

    @property
    def permission_level(self) -> str:
        return PERMISSION_SAFE

    @property
    def keywords(self) -> list[str]:
        return [
            "wifi",
            "network",
            "internet",
            "what wifi",
            "wifi status",
            "check internet",
            "my ip",
            "ip address",
            "network status",
            "connection status",
            "internet connection",
        ]

    def execute(self, **params) -> ToolResult:
        wifi = get_wifi_details()
        is_online = test_internet_ping()

        hostname = socket.gethostname()
        local_ip = "127.0.0.1"
        try:
            local_ip = socket.gethostbyname(hostname)
        except Exception:
            pass

        net_status = "Online (Active Link)" if is_online else "Offline (No Internet Route)"
        msg = (
            f"Network Telemetry [{net_status}]:\n"
            f"- Wi-Fi SSID: {wifi['ssid']} (Signal: {wifi['signal']})\n"
            f"- Local IP: {local_ip} (Host: {hostname})\n"
            f"- Link Integrity: {'Stable' if is_online else 'Disconnected'}"
        )

        return ToolResult(
            success=True,
            message=msg,
            data={
                "online": is_online,
                "wifi": wifi,
                "local_ip": local_ip,
                "hostname": hostname,
            }
        )

