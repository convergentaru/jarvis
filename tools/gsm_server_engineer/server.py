"""Read-only MCP adapter for Sysvera GSM Server Engineer.

This server exposes only inventory aliases, the public modem registry,
approved runbooks and a fixed Ansible host-audit playbook. It has no generic
shell, file-write, sudo, modem-control or firmware-flashing tool.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from .core import (
    RUNBOOKS,
    redact_sensitive_text,
    resolve_repo_file,
    validate_host_alias,
)

PROJECT_ROOT = Path(
    os.environ.get("SYSVERA_PROJECT_ROOT", Path(__file__).resolve().parents[2])
).resolve()
INVENTORY_FILE = Path(
    os.environ.get(
        "SYSVERA_ANSIBLE_INVENTORY",
        PROJECT_ROOT / "ansible" / "inventory" / "lab.example.yml",
    )
).expanduser().resolve()

AUDIT_PLAYBOOK = resolve_repo_file(
    PROJECT_ROOT, "ansible/playbooks/audit-host.yml"
)
MODEM_REGISTRY = resolve_repo_file(
    PROJECT_ROOT, "knowledge/gsm-hardware/registry.yaml"
)

MAX_OUTPUT_CHARS = 18000
COMMAND_TIMEOUT_SECONDS = 180
SAFE_ENV_KEYS = (
    "SSH_AUTH_SOCK",
    "SSH_AGENT_PID",
    "ANSIBLE_VAULT_PASSWORD_FILE",
    "ANSIBLE_VAULT_IDENTITY_LIST",
)
_AUDIT_LOCK = threading.Lock()

mcp = FastMCP("sysvera-gsm-server-engineer")


def _run_readonly_command(argv: list[str], timeout: int = 30) -> subprocess.CompletedProcess[str]:
    """Run a fixed argv without a shell or inherited application credentials."""
    env = {
        "PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
        "HOME": os.environ.get("HOME", str(Path.home())),
        "LANG": os.environ.get("LANG", "C.UTF-8"),
        "LC_ALL": os.environ.get("LC_ALL", "C.UTF-8"),
        "ANSIBLE_NOCOLOR": "1",
        "ANSIBLE_FORCE_COLOR": "0",
        "PYTHONUNBUFFERED": "1",
    }
    # Preserve only the SSH agent socket and Ansible Vault references needed
    # for approved inventory access. Do not pass HERMES_* or cloud API keys.
    for key in SAFE_ENV_KEYS:
        value = os.environ.get(key)
        if value:
            env[key] = value

    return subprocess.run(
        argv,
        cwd=str(PROJECT_ROOT),
        env=env,
        text=True,
        capture_output=True,
        timeout=timeout,
        check=False,
    )


def _approved_hosts() -> tuple[list[str], str | None]:
    """Read host aliases from Ansible inventory without returning host variables."""
    if not INVENTORY_FILE.is_file():
        return [], (
            "Private inventory is not configured. Set "
            "SYSVERA_ANSIBLE_INVENTORY to the customer's local inventory file."
        )

    inventory_bin = shutil.which("ansible-inventory")
    if not inventory_bin:
        return [], "ansible-inventory is not installed on the control machine."

    try:
        result = _run_readonly_command(
            [inventory_bin, "-i", str(INVENTORY_FILE), "--list"],
            timeout=30,
        )
    except subprocess.TimeoutExpired:
        return [], "Inventory parsing timed out."

    if result.returncode != 0:
        details = redact_sensitive_text(result.stderr or result.stdout)
        return [], f"Ansible could not parse the private inventory: {details[:3000]}"

    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        return [], "ansible-inventory returned invalid JSON."

    hostvars = data.get("_meta", {}).get("hostvars", {})
    aliases = sorted(
        alias for alias in hostvars
        if isinstance(alias, str) and alias.isascii()
    )
    return aliases, None


@mcp.tool()
def get_inventory() -> str:
    """List configured Ansible host aliases only; never return inventory variables or secrets."""
    aliases, error = _approved_hosts()
    if error:
        return error
    return json.dumps(
        {"approved_host_aliases": aliases, "inventory_file": "configured private inventory"},
        ensure_ascii=False,
        indent=2,
    )


@mcp.tool()
def audit_host(host_alias: str) -> str:
    """Run the fixed read-only audit playbook against one allow-listed inventory alias."""
    try:
        alias = validate_host_alias(host_alias)
    except ValueError as exc:
        return str(exc)

    aliases, error = _approved_hosts()
    if error:
        return error
    if alias not in aliases:
        return (
            f"Host alias '{alias}' is not present in the approved inventory. "
            "Use get_inventory and select an existing alias."
        )

    executable = shutil.which("ansible-playbook")
    if not executable:
        return "ansible-playbook is not installed on the control machine."

    if not AUDIT_PLAYBOOK.is_file():
        return "The reviewed read-only audit playbook is missing from this project checkout."

    argv = [
        executable,
        "-i",
        str(INVENTORY_FILE),
        str(AUDIT_PLAYBOOK),
        "--limit",
        alias,
        "--forks",
        "1",
        "--timeout",
        "15",
    ]

    # Hermes may retry a tool call or two sessions may ask for an audit at
    # the same time. Do not start duplicate Ansible processes against a PBX.
    if not _AUDIT_LOCK.acquire(blocking=False):
        return (
            "Another read-only GSM host audit is already running. "
            "Do not start a parallel audit; use that result or retry after it finishes."
        )

    try:
        try:
            result = _run_readonly_command(
                argv,
                timeout=COMMAND_TIMEOUT_SECONDS,
            )
        except subprocess.TimeoutExpired:
            return (
                f"Read-only audit timed out after {COMMAND_TIMEOUT_SECONDS} seconds. "
                "No write-capable playbook was invoked."
            )
        except OSError as exc:
            return f"Could not start the Ansible audit: {type(exc).__name__}: {exc}"
    finally:
        _AUDIT_LOCK.release()

    stdout = redact_sensitive_text(result.stdout or "")
    stderr = redact_sensitive_text(result.stderr or "")
    output = (
        f"target: {alias}\n"
        f"playbook: ansible/playbooks/audit-host.yml\n"
        f"mode: read-only\n"
        f"exit_code: {result.returncode}\n\n"
        f"stdout:\n{stdout}\n"
        f"stderr:\n{stderr}"
    )
    if len(output) > MAX_OUTPUT_CHARS:
        output = output[:MAX_OUTPUT_CHARS] + "\n[output truncated]"
    return output


@mcp.tool()
def get_modem_registry() -> str:
    """Return the versioned public GSM modem/firmware registry."""
    if not MODEM_REGISTRY.is_file():
        return "The GSM modem registry is missing from this project checkout."
    content = MODEM_REGISTRY.read_text(encoding="utf-8")
    if len(content) > MAX_OUTPUT_CHARS:
        return content[:MAX_OUTPUT_CHARS] + "\n[registry truncated]"
    return redact_sensitive_text(content)


@mcp.tool()
def read_runbook(name: str) -> str:
    """Read one approved technical runbook by its fixed identifier."""
    relative_path = RUNBOOKS.get(name)
    if not relative_path:
        allowed = ", ".join(sorted(RUNBOOKS))
        return f"Unknown runbook. Allowed identifiers: {allowed}"
    try:
        path = resolve_repo_file(PROJECT_ROOT, relative_path)
    except ValueError as exc:
        return str(exc)
    if not path.is_file():
        return f"Runbook not found: {name}"
    content = path.read_text(encoding="utf-8")
    if len(content) > MAX_OUTPUT_CHARS:
        content = content[:MAX_OUTPUT_CHARS] + "\n[runbook truncated]"
    return redact_sensitive_text(content)


if __name__ == "__main__":
    # MCP stdio transport. Do not write diagnostics to stdout.
    mcp.run(transport="stdio")
