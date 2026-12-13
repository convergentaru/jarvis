# Sysvera GSM Engineer — read-only MCP server

This MCP server gives the dedicated Hermes engineer a narrow, read-only view of the GSM/Asterisk infrastructure.

## Exposed tools

- get_inventory — returns only approved inventory aliases, never inventory variables.
- audit_host — runs only the reviewed ansible/playbooks/audit-host.yml playbook against one alias from the private inventory.
- get_modem_registry — reads the public, versioned GSM modem registry.
- read_runbook — reads one runbook from a hard-coded allow-list.

There is deliberately no generic shell, arbitrary file access, sudo, arbitrary playbook path, Asterisk reload, modem reset, AT-write, firmware flash or config-write tool in this version.

## Requirements

- Python 3.11 or newer;
- the Python MCP SDK from requirements.txt;
- ansible-core installed on the control machine;
- a private Ansible inventory file;
- SSH host-key verification and a pre-approved management path to the target.

The target Asterisk host does not need Python MCP installed. The MCP process runs on the control machine and calls Ansible.

## Local setup

From the repository root:

    python3 -m venv .venv-gsm-engineer
    .venv-gsm-engineer/bin/pip install -r tools/gsm_server_engineer/requirements.txt
    .venv-gsm-engineer/bin/pip install ansible-core

Run the dependency-free safety tests:

    PYTHONPATH=tools python3 -m unittest discover -s tools/gsm_server_engineer/tests -v

Create a private inventory outside the public repository. Do not edit the public example with real customer addresses or credentials. Point SYSVERA_ANSIBLE_INVENTORY to that private inventory. Set SYSVERA_PROJECT_ROOT to the checked-out repository root.

Manual server smoke test:

    PYTHONPATH=tools .venv-gsm-engineer/bin/python -m gsm_server_engineer.server

The process uses MCP stdio; normally it is launched by Hermes, not by a terminal user.

## Hermes configuration example

Add this under the dedicated engineer profile's mcp_servers section. Replace the absolute paths with the actual deployment paths.

    mcp_servers:
      sysvera_gsm_engineer:
        command: /absolute/path/to/repo/.venv-gsm-engineer/bin/python
        args:
          - -m
          - gsm_server_engineer.server
        env:
          PYTHONPATH: /absolute/path/to/repo/tools
          SYSVERA_PROJECT_ROOT: /absolute/path/to/repo
          SYSVERA_ANSIBLE_INVENTORY: /absolute/path/to/private/inventory.yml
        tools:
          include:
            - get_inventory
            - audit_host
            - get_modem_registry
            - read_runbook

Do not enable a generic local terminal or unrestricted filesystem MCP server for this agent as a substitute for the restricted tools above.

## Inventory and credentials

The MCP server reads host aliases from the configured inventory but never returns host variables to the model. SSH authentication should be configured using the approved local SSH agent/configuration or a protected customer-local credential mechanism. Do not place passwords or private keys in the repository or Hermes SOUL.md.

If Ansible Vault is used, configure its password-file mechanism outside the repository and outside tool output. The public example inventory contains only a reserved TEST-NET address and is not a real customer target.

## Operational behaviour

- A host alias must match a conservative allow-list pattern and exist in the private Ansible inventory.
- Subprocesses use argument arrays; no shell is invoked.
- The playbook path is fixed in source code.
- The audit is time-bounded and limited to one host and one fork.
- Common secret and SIM identity fields are redacted before results are returned to Hermes.
- Tool errors do not fall back to arbitrary shell execution.

## Current limitation

This is a read-only v0.1 MCP surface. It gives the model the ability to inspect a target, consult compatibility evidence and prepare a deployment plan. It does not yet execute installation or configuration changes. Write-capable playbooks will be added only after the audit path and golden tests pass on a disposable host.
