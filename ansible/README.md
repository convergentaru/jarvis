# Sysvera GSM server automation

This directory contains the first controller-side automation assets.

## Safety model

- The initial playbook is read-only and does not use become/root.
- It does not install packages, edit files, reload services, reset modems or send AT commands.
- Target hosts must be explicitly selected through inventory and --limit.
- SSH host-key checking remains enabled.
- Live credentials do not belong in this directory.

## Initial run

Install Ansible on the control machine, copy inventory/example.yml to a private inventory file, replace the example address with the approved host and run:

    ansible-playbook -i inventory/lab.example.yml playbooks/audit-host.yml --limit pbx-lab

The playbook prints a structured audit summary. Review and redact it before attaching it to a support ticket or adding it to the knowledge base.

## Planned stages (not yet implemented as production installers)

1. audit-host.yml — read-only discovery (implemented).
2. qualify-modem.yml — read-only USB/AT discovery and evidence capture.
3. prepare-host.yml — OS packages, time sync and baseline directories.
4. install-asterisk.yml — pinned Asterisk build/package and service.
5. install-modem-driver.yml — pinned chan_dongle or gateway adapter.
6. configure-asterisk.yml — dialplan, ARI and channel mappings.
7. install-agent-bridge.yml — local bridge and systemd service.
8. configure-local-model.yml — model endpoint and Hermes profile.
9. acceptance.yml — call, RTP, recovery and redacted diagnostics.

Every write-capable stage must be developed against a disposable VM or spare hardware first, use idempotent Ansible tasks, include a backup/rollback strategy and require operator approval before execution.
