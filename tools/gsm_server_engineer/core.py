"""Safety primitives shared by the read-only GSM Engineer MCP server."""

from __future__ import annotations

import re
from pathlib import Path

HOST_ALIAS_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,62}$")

SECRET_FIELD_RE = re.compile(
    r"(?im)(\b(?:password|passwd|secret|token|api[_-]?key|authorization|"
    r"sim[_-]?pin|pin|imei|imsi|iccid|msisdn|subscriber[_-]?id|"
    r"phone(?:[_-]?number)?|caller[_-]?id|private[_-]?key|"
    r"device[_-]?serial|serial[_-]?number)\b\s*[:=]\s*)([^\s,;]+)"
)

RUNBOOKS = {
    "server_architecture": "docs/engineering/SYSVERA-GSM-SERVER-ENGINEER.md",
    "agent_profile": "profiles/gsm-server-engineer/AGENT-PROFILE-RU.md",
    "hardware_registry": "knowledge/gsm-hardware/registry.yaml",
    "hardware_qualification": "knowledge/gsm-hardware/MODEM-VOICE-QUALIFICATION.md",
    "chan_dongle_compatibility": "knowledge/asterisk/CHAN-DONGLE-ASTERISK-COMPATIBILITY.md",
    "ari_externalmedia": "knowledge/asterisk/ARI-EXTERNALMEDIA-RTP.md",
    "udev_modemmanager": "knowledge/linux-usb/MODEM-UDEV-MODEMMANAGER.md",
    "golden_tests": "docs/engineering/GSM-SERVER-ENGINEER-GOLDEN-TESTS.md",
}


def validate_host_alias(value: str) -> str:
    """Return a safe inventory alias or raise ValueError."""
    if not isinstance(value, str) or not HOST_ALIAS_RE.fullmatch(value):
        raise ValueError("Invalid host alias. Use a configured inventory alias only.")
    return value


def redact_sensitive_text(value: str) -> str:
    """Redact common secret, SIM, subscriber and hardware identity fields."""
    return SECRET_FIELD_RE.sub(r"\1[REDACTED]", value)


def resolve_repo_file(project_root: Path, relative_path: str) -> Path:
    """Resolve a fixed repository path and prevent path traversal."""
    root = project_root.resolve()
    target = (root / relative_path).resolve()
    if target != root and root not in target.parents:
        raise ValueError("Requested file is outside the Sysvera project directory.")
    return target
