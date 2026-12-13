# Sysvera GSM AI Operator — roadmap to the New Year

**Planning date:** 13 December 2026  
**Target:** a credible, paid pilot / first sellable single-line package around the New Year, subject to acceptance gates.  
**Principle:** sell a measured, supportable installation — not an unverified demo.

## Workstreams

### A. Live reference deployment — protect the working SIM

| Stage | Work | Evidence / exit gate |
|---|---|---|
| A0 — baseline | Snapshot host, service versions, GSM registration, Asterisk route, ARI, RTP, GPU/RAM | timestamped baseline; no secrets or unmasked caller data |
| A1 — GSM edge | Real inbound SIM call; observe dongle incoming state, Asterisk channel and StasisStart; answer/hangup | one real call reaches Asterisk and is answered once |
| A2 — media edge | Test both audio directions with echo/known phrase; measure RTP and RMS | caller hears return audio and bridge receives caller speech |
| A3 — speech/API | Fixed Russian utterance; inspect STT transcript; send one real agent turn | transcript + successful API response + timings |
| A4 — knowledge | Query the local legal test set; verify exact source, page and unknown-answer behaviour | correct retrieval or safe abstention; no unsupported facts |
| A5 — voice | Generate with the authorised voice reference; play on real GSM call | intelligible intended voice on the caller's handset |
| A6 — dialogue | Greeting once, 5+ turns, interruption, hangup | stable session, no greeting loop or orphan channels |
| A7 — recovery | Safe bridge-only restart and subsequent call | service reattaches to ARI and next call works |

A stage is not passed because its process exists. Record the observed call ID, event, metric or caller confirmation.

### B. Product agent profile — parallel, no live-call disruption

| Stage | Work | Exit gate |
|---|---|---|
| B1 — role | Version «Ишка» system prompt, persona, one-greeting policy and escalation boundaries | prompt stored in Git and profile version recorded |
| B2 — vertical packs | Separate receptionist, legal-intake and service-desk extensions | no mixing prompts or knowledge bases |
| B3 — golden dataset | Create synthetic/consented call scenarios and known-answer/unknown-answer legal tests | expected outcomes are written down before testing |
| B4 — evaluation | Measure STT, grounding, task completion, latency and call stability | before/after scorecard per prompt revision |

No base-model fine-tuning is required for v0.1. Begin with system prompt + customer knowledge retrieval + golden calls. Fine-tune only if measured failures remain after prompt/retrieval work and a lawful, consented dataset exists.

### C. Repeatable installation

| Stage | Work | Exit gate |
|---|---|---|
| C1 — configuration | Clean example YAML, profile selection, no secrets in repository | fresh config validates |
| C2 — installer | Idempotent setup for dependencies, Asterisk interface, bridge and health checks | a second Linux host installs from instructions |
| C3 — operations | status, logs, redaction, backup, rollback and service recovery | technician can diagnose and restore without the developer |
| C4 — compatibility | modem/gateway matrix: model, channel driver, network technology, voice registration, audio path | supported-hardware list based on real tests |

The Huawei E173 is the current development reference, not the whole product. Keep GSM device access behind an adapter boundary. Validate alternative voice-capable GSM/LTE/VoLTE gateways before promising broad hardware compatibility; do not assume that a data-capable USB modem supports voice or that a historical network mode remains available in every region.

### D. Commercial pilot

- Choose one initial customer and one concrete call workflow.
- Agree the greeting, agent identity, hours, allowed answers, handoff destination and data-retention policy.
- Load only that customer's approved knowledge files into an isolated local index.
- Agree acceptance calls and latency targets with the customer before the pilot.
- Record installation time, hardware cost, support time and failure rate to establish pricing.
- Obtain written permission for any cloned voice and any call recording; recording remains off until the customer's notice/consent and retention requirements are reviewed.

## Calendar checkpoints

These are planning checkpoints, not a promise that tests will pass on a particular date.

- **13–14 December:** prove the actual inbound GSM answer and bidirectional media. Fix only the failing edge.
- **15–17 December:** complete the agent/API, one stable conversation and one source-grounded knowledge scenario.
- **18–21 December:** freeze a single-line build, install instructions, service checks and rollback.
- **22–26 December:** run the golden-call suite, resource soak test and a controlled recovery test.
- **27–29 December:** install a controlled pilot for one customer only if all release gates are green.
- **30–31 December:** accept the pilot, publish a measured case study with customer permission, or keep it as a paid proof-of-concept if a production gate remains open.

## First sellable package

The first package is deliberately narrow:
- one Linux host;
- one supported voice-capable GSM gateway / one SIM;
- one active call at a time;
- one Russian agent profile;
- one customer knowledge pack;
- inbound call answering, multi-turn dialogue, callback intake and human handoff;
- local deployment, health diagnostics and remote support.

Multiple modems, multiple active calls, CRM write operations and outbound campaigns are follow-on releases, each with its own acceptance tests.

## Do not ship until

- a real incoming call has been answered;
- caller audio reaches STT and intelligible TTS returns over the same call;
- there are at least 10 consecutive two-turn calls with one greeting only;
- source-grounded answers pass the agreed golden set;
- memory/latency remain stable in a sustained test;
- the deployment can recover after a controlled restart;
- sample config contains placeholders, not credentials;
- customer files, transcripts, voice samples and personal data remain outside public Git;
- a technician can install and rollback using the documentation.

## Product positioning

**"Your own AI telephone operator, connected to a SIM and running in your own infrastructure."**

Avoid claims like "works with any modem", "unlimited calls", "fully offline" or "lawyer replaces staff" until each capability is demonstrated and documented. The value proposition is controlled local deployment, a configurable voice agent and a customer's own approved knowledge — with measurable call reliability.
