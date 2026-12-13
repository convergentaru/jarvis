# Deploying the GSM Server Engineer as a separate Hermes agent

**Target profile name:** gsm-server-engineer  
**Reference host:** ubuntu26, Hermes Agent v0.23.0 (2026-09-24)  
**Status:** profile subcommands are present in the installed CLI; creation and MCP wiring are not yet completed.

## 1. Why a separate profile

The telephone operator and server engineer must not share conversation memory, system prompts, skills or tool permissions. Hermes supports multiple separate agent homes/profiles. Use a named profile for the engineer and keep the existing telephone agent unchanged.

A Hermes profile is not, by itself, a filesystem sandbox. A local terminal tool still runs with the Linux user's permissions. Do not treat a separate profile or a different terminal working directory as a security boundary.

## 2. Creation policy

Before creating the profile, inspect the installed version's options:

    hermes profile create --help

Create a separate profile named gsm-server-engineer. Prefer the installed version's no-credentials option, if available, so unrelated API keys and logins are not copied. Do not use the clone-all option. Do not run hermes profile use: that changes the sticky default profile for ordinary commands.

Start the new profile explicitly:

    hermes -p gsm-server-engineer doctor
    hermes -p gsm-server-engineer chat

Do not change or restart the existing telephone bridge or its Hermes gateway while creating this profile.

## 3. Profile contents

The agent distribution should contain:

- SOUL.md — a copy of the versioned profile at profiles/gsm-server-engineer/AGENT-PROFILE-RU.md;
- config.yaml — its own local model endpoint and tool surface;
- skills — procedures for Asterisk, Linux USB, udev, modem qualification, Ansible and acceptance tests;
- MCP connection — the read-only Sysvera GSM Engineer MCP server;
- terminal.cwd — the checked-out Sysvera project directory, for convenience only, not as a security control.

Do not copy the default profile's memory, private case files, Oleg voice sample or customer inventory into this agent.

## 4. Local model endpoint

Use the existing local Qwen3.5-9B serving endpoint where its capacity permits. Hermes custom providers accept an OpenAI-compatible endpoint. The exact model ID and endpoint must be read from the current local inference service; do not guess the model name or copy a private API token.

Illustrative provider shape only:

    model:
      provider: custom
      default: <exact-local-model-id>
      base_url: http://127.0.0.1:<verified-port>/v1
      api_key: ""
      context_length: 32768

The model and Qwen TTS share constrained VRAM on the RTX 3060 reference machine. Do not run a long administrative inference session concurrently with the live TTS worker until memory headroom and call latency are measured. Keep the telephone agent's current profile and the engineer profile independently configurable.

## 5. MCP tool surface — implemented v0.1

The repository now contains tools/gsm_server_engineer/server.py. Its read-only MCP methods are:

- get_inventory — returns only approved inventory aliases, never inventory variables;
- audit_host — runs only ansible/playbooks/audit-host.yml against one allow-listed host;
- get_modem_registry — returns the versioned public hardware registry;
- read_runbook — retrieves one of a fixed set of approved technical documents.

The server uses fixed argument arrays (no shell), validates host aliases, limits the audit to one inventory host, caps execution time and redacts common secret/identity fields. The MCP server does not expose generic terminal, generic file-write, arbitrary Ansible path, arbitrary shell, sudo, modem AT-write or firmware-flash tools.

To install and configure this MCP server, follow tools/gsm_server_engineer/README.md. Ansible must be installed on the control machine and a private inventory must be configured before audit_host can run.

## 6. Future write-capable tools

After the read-only agent passes golden tests, add individually scoped deployment tools. Each write-capable tool must call a fixed reviewed playbook, validate variables against a schema, check active Asterisk channels, make a backup, and return a machine-verifiable postcondition. A person must approve the change outside model-generated arguments.

## 7. Isolation checklist

- [ ] Profile name is gsm-server-engineer and its own home directory exists.
- [ ] The default/telephone profile remains the sticky default.
- [ ] The new profile does not inherit customer data or unrelated credentials.
- [ ] Its model points only to the verified local Qwen endpoint.
- [ ] The voice operator's system prompt and sessions are unchanged.
- [ ] Only the four approved read-only Sysvera MCP tools are enabled.
- [ ] Generic root shell and unrestricted filesystem MCP tools are absent.
- [ ] Its knowledge collection contains public technical material and redacted lab records only.
- [ ] hermes -p gsm-server-engineer doctor passes.
- [ ] A test conversation correctly identifies unknown modem facts and refuses unsafe firmware changes.

## 8. Upstream documentation

- Hermes multiple independent profiles: https://github.com/NousResearch/hermes-agent/blob/main/website/docs/user-guide/profiles.md
- Hermes MCP server configuration and tool filtering: https://github.com/NousResearch/hermes-agent/blob/main/website/docs/user-guide/features/mcp.md
- Hermes custom/self-hosted model endpoints: https://github.com/NousResearch/hermes-agent/blob/main/website/docs/integrations/providers.md

This document describes the intended integration. It is not evidence that the new profile or MCP tools are already running.
