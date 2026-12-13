# Sysvera GSM AI Operator — product workspace

This directory defines the commercial product built on the Asterisk GSM voice bridge.

## Core telephone product documents

- [MVP product definition](GSM-AI-OPERATOR-MVP.md) — product promise, architecture, scope, packages, privacy rules and go-live gates.
- [Golden call test plan](GSM-AI-OPERATOR-GOLDEN-CALL-TESTS.md) — GSM → Asterisk → RTP → STT → agent → knowledge → TTS acceptance.
- [New Year roadmap](GSM-AI-OPERATOR-NEW-YEAR-ROADMAP.md) — parallel engineering, product profile, installer and pilot workstreams.
- [GSM hardware compatibility](GSM-HARDWARE-COMPATIBILITY.md) — pilot status and multi-line design.
- [Russian GSM operator profile](../../profiles/gsm-operator/AGENT-PROFILE-RU.md) — reusable telephone system prompt and legal/receptionist extensions.

## GSM Server Engineer

The technical installer and administrator is a separate agent from the telephone operator.

- [Server engineer architecture](../engineering/SYSVERA-GSM-SERVER-ENGINEER.md) — model selection, control-plane design, execution boundaries, knowledge architecture and release gates.
- [Engineer golden tests](../engineering/GSM-SERVER-ENGINEER-GOLDEN-TESTS.md) — safe configuration, tool selection and multi-step troubleshooting suite.
- [Hermes deployment guide](../engineering/HERMES-AGENT-DEPLOYMENT.md) — isolated Hermes profile, local model endpoint and restricted MCP tool surface.
- [Russian server engineer profile](../../profiles/gsm-server-engineer/AGENT-PROFILE-RU.md) — specialist system prompt for Linux/Asterisk/GSM administration.
- [Modem knowledge registry](../../knowledge/gsm-hardware/registry.yaml) — evidence-based hardware facts and qualification status.
- [Huawei voice qualification notes](../../knowledge/gsm-hardware/MODEM-VOICE-QUALIFICATION.md) — modem families, firmware caveats, AT command risk and voice acceptance.
- [chan_dongle compatibility matrix](../../knowledge/asterisk/CHAN-DONGLE-ASTERISK-COMPATIBILITY.md) — fork provenance, version evidence and the current E173 lab record.
- [ARI ExternalMedia transport guide](../../knowledge/asterisk/ARI-EXTERNALMEDIA-RTP.md) — RTP/UDP baseline and WebSocket feature floor by Asterisk release.
- [Linux USB/udev runbook](../../knowledge/linux-usb/MODEM-UDEV-MODEMMANAGER.md) — stable device naming, ModemManager port ownership and safe diagnosis.
- [Ansible automation](../../ansible/README.md) — initial read-only host audit and staged deployment plan.
- [Read-only MCP adapter](../../tools/gsm_server_engineer/README.md) — exposes approved inventory aliases, audit, modem registry and runbooks to Hermes.

## Architecture principle

Keep three layers separate:

1. **Transport:** SIM/GSM device or gateway, Asterisk, ARI/Stasis, RTP and call lifecycle.
2. **Telephone agent:** STT, conversation policy, backend adapter, TTS and voice profile.
3. **Server engineer:** host audit, hardware identification, deployment automation, diagnostics and rollback.

A customer's corpus, caller data, secrets and voice reference never belong in the public product repository.
