# Sysvera GSM AI Operator — product workspace

This directory defines the commercial product built on the Asterisk GSM voice bridge.

## Core documents

- [MVP product definition](GSM-AI-OPERATOR-MVP.md) — product promise, architecture, scope, packages, privacy rules and go-live gates.
- [Golden call test plan](GSM-AI-OPERATOR-GOLDEN-CALL-TESTS.md) — GSM → Asterisk → RTP → STT → agent → knowledge → TTS acceptance.
- [New Year roadmap](GSM-AI-OPERATOR-NEW-YEAR-ROADMAP.md) — parallel engineering, product profile, installer and pilot workstreams.
- [GSM hardware compatibility](GSM-HARDWARE-COMPATIBILITY.md) — Huawei E173 pilot status, modem qualification and multi-line design.

## Agent profile

- [Russian GSM operator profile](../../profiles/gsm-operator/AGENT-PROFILE-RU.md) — reusable system prompt and legal/receptionist extensions.

## Architecture principle

Keep three layers separate:
1. **Transport:** SIM/GSM device, Asterisk, ARI/Stasis, RTP and call lifecycle.
2. **Agent:** STT, conversation policy, backend adapter, TTS and voice profile.
3. **Customer pack:** isolated knowledge base, approved workflow, prompt extension and acceptance dataset.

A customer's corpus and voice reference never belong in the public product repository.
