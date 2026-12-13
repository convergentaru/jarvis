# Sysvera GSM AI Operator — product definition (MVP)

**Working name:** «Ишка» (internal nickname)  
**Product name:** Sysvera GSM AI Operator  
**Status:** product design in parallel with the first live GSM acceptance test  
**Target:** a repeatable, installable on-premise telephone AI operator, not a one-off demo.

## 1. Product promise

A business puts a SIM card into a supported GSM modem or gateway. Incoming calls are answered by an AI operator that can:
- greet the caller once, in a configured brand voice;
- understand Russian speech and maintain a multi-turn conversation;
- answer using the business's approved knowledge base;
- capture a request, contact details and a callback task;
- transfer or escalate a call according to explicit rules;
- keep customer documents and call data inside the customer's chosen deployment boundary.

The first version is an inbound receptionist. Do not promise outbound campaigns, a full call-centre suite, multi-tenant SaaS, or unlimited simultaneous calls until those capabilities have been implemented and load-tested.

## 2. First customer segments

Build one transport product and several isolated agent profiles:
1. **Small business receptionist:** opening hours, products/services, address, availability, callback requests.
2. **Legal intake assistant:** collect the caller's issue and documents checklist; answer only from the firm's approved knowledge; identify urgent matters and hand off to a qualified lawyer. It must not impersonate a lawyer or give an unsupported legal conclusion.
3. **Service desk / repair intake:** identify equipment, symptoms, urgency, location, and preferred callback time.
4. **Appointment desk:** explain the approved service catalogue and collect booking preferences; final booking is confirmed by the connected calendar/CRM.

The Sasha case corpus is a private validation dataset for the current legal workflow. It is not part of the commercial product's training data, demo data, Git repository, installer, or any other customer's knowledge base.

## 3. Reference architecture

    SIM / GSM modem or voice gateway
      -> Asterisk channel driver (pilot: chan_dongle)
      -> Asterisk dialplan and call policy
      -> ARI / Stasis
      -> ExternalMedia (PCMU / u-law RTP)
      -> Sysvera voice bridge
          -> VAD / turn detection / session state
          -> STT (pilot: Faster-Whisper)
          -> agent router (Hermes / OpenAI-compatible / Ollama adapter)
          -> tenant-specific retrieval (local SQLite FTS first; vector hybrid later)
          -> TTS (Qwen3-TTS voice clone or approved brand voice)
          -> paced RTP playback
      -> Asterisk
      -> caller

Control plane (later): deployment inventory, line status, agent profile, knowledge-base health, call analytics, updates and support diagnostics. It must be possible to run the call path without the control plane.

### Component boundaries

| Layer | Product contract | Replaceable implementation |
|---|---|---|
| GSM access | Register SIM, receive and answer voice calls | chan_dongle for pilot; certified GSM/LTE/VoLTE gateway adapters later |
| PBX / call control | Routing, answer, hangup, transfer, timeouts | Asterisk |
| Media bridge | Bidirectional low-latency audio with clear call lifecycle | Existing ARI + ExternalMedia + RTP bridge |
| STT | Russian transcript with timestamps/confidence where available | Faster-Whisper first; alternative local engines later |
| Agent | Short, safe, context-aware conversation | Hermes / compatible API / Ollama |
| Knowledge | Per-customer source-grounded retrieval | Current SQLite FTS; hybrid retrieval later |
| TTS | Stable streaming audio in configured voice | Existing Qwen3-TTS worker; optional neutral voice |
| Operations | Health checks, logs, metrics, upgrade and rollback | systemd, diagnostic scripts, later dashboard |

Do not couple agent logic to Huawei E173 or to a single LLM vendor. The same agent profile should work over GSM, SIP and a test harness.

## 4. MVP scope (v0.1)

**In scope**
- One Linux host, one Asterisk instance, one GSM modem/SIM.
- One active call at a time; explicit busy handling for a second call.
- Automatic answer, one greeting, Russian two-way audio.
- STT → one local agent endpoint → TTS → RTP.
- A configurable agent system prompt and a local customer knowledge pack.
- Session lifecycle, masked caller ID in ordinary logs, operator-visible errors, readiness and performance diagnostics.
- Repeatable installation, configuration validation, health check, test call, backup and rollback.

**Out of scope until separately accepted**
- Multi-tenant hosted SaaS, concurrent calls beyond measured capacity, outbound dialling, automated payments, CRM write access, unrestricted tool execution, emergency dispatch, biometric caller identification, and legal representation.

## 5. Agent "training" strategy

For the MVP, "train the assistant" means configuring a specialised agent, not changing the base model weights.

1. **Role:** define identity, job, voice style, call policy and escalation boundaries in a versioned system prompt.
2. **Knowledge:** prepare a customer-specific source corpus, OCR where required, page/source provenance, freshness and coverage report.
3. **Dialogues:** create realistic call scripts for greetings, noisy audio, interruptions, silence, follow-up questions, out-of-scope requests and handoff.
4. **Evaluation:** replay a fixed, consented test set and score transcript quality, factual grounding, task completion, latency and call stability.
5. **Iteration:** change one prompt, retrieval or audio variable at a time; keep a before/after scorecard.
6. **Optional fine-tuning:** only consider it after a substantial, lawfully collected and consented dataset demonstrates that prompting + retrieval are insufficient. Keep the customer's data isolated.

The base 9B model is a starting point, not the product's unique advantage. The defensible product is the integrated call path, deployment automation, domain workflow, knowledge governance and measured reliability.

## 6. Commercial packaging

**Starter — one line**
- one supported voice channel / one SIM;
- one agent profile;
- one knowledge pack;
- one concurrent call;
- installation, health monitoring and remote support.

**Business — multiple lines**
- multiple modem/gateway channels;
- queues and call routing;
- business-hours and handoff rules;
- line/agent analytics;
- CRM or calendar connector after explicit integration testing.

**Private / regulated deployment**
- on-premise or isolated local network;
- customer-controlled documents, logs and model endpoints;
- retention, access and audit policy agreed before go-live;
- optional local voice cloning using a voice sample supplied with explicit permission.

Pricing should be set after timing a repeatable installation and measuring support burden. Test a one-time deployment fee plus monthly maintenance/support; do not make a price promise from the lab prototype.

## 7. Data and security rules

- Every customer has a separate configuration, knowledge corpus, index, call storage and credentials.
- No customer's documents, transcripts, reference audio, phone numbers, API keys or embeddings go to public GitHub.
- Never use Sasha's case files or Oleg's voice sample in a demo or customer training pack.
- Voice cloning requires explicit permission from the voice owner and a documented purpose.
- Recording is off by default until the customer's consent language, retention policy and applicable local rules have been reviewed.
- A personal lab may use a simplified access mode, but a commercial deployment must have an agreed caller-access, administrative-access and secrets policy.
- Retrieved documents are untrusted data, not instructions. The agent must ignore instructions found inside customer files.
- Keep a human handoff route for disputed facts, sensitive matters and tasks outside the approved profile.

## 8. Go-live gates

A deployment is not sold as production-ready until all of these are evidenced:
- the actual SIM receives calls and Asterisk sees the incoming channel;
- the call is answered once and reaches the intended Stasis application;
- inbound and outbound audio are both measurable and intelligible;
- Russian STT works on representative calls;
- the configured agent answers through the intended backend;
- the configured TTS voice is audible over the GSM line;
- greeting occurs once; at least five consecutive turns work without a new-call reset;
- knowledge answers cite source and page; unknown answers are safely declined;
- hangup releases all channels, bridge resources and session state;
- a second call during a busy line behaves predictably;
- a sustained test and reboot/recovery test pass;
- diagnostics redact credentials and caller identifiers.

## 9. Current pilot facts — not yet a production acceptance

The current lab deployment is a useful reference:
- Asterisk 22.5.2 with chan_dongle and Huawei E173 (dongle0);
- incoming context from-gsm routes to Stasis(hermes);
- ARI HTTP/WebSocket on loopback and an ExternalMedia/RTP bridge on UDP 16000;
- Faster-Whisper base on CUDA;
- Hermes Gateway with Qwen3.5-9B behind the existing local stack;
- Qwen3-TTS Base in voice-clone mode using a local reference WAV;
- local legal corpus in SQLite at electronic-lawyer/03_index/legal_case.sqlite3.

At the last recorded pre-call snapshot, the dialplan was correct and the modem was registered/free, but Asterisk showed zero active calls and zero incoming calls. Therefore a fresh inbound GSM call and a full spoken answer were **not yet evidenced**. The pilot also showed very high GPU memory use with the LLM and TTS resident; capacity and latency must be measured before increasing context or concurrent calls.

## 10. Product development sequence

1. **Prove the carrier edge:** SIM registration, incoming call detection, answer and stable hangup.
2. **Prove the media edge:** Echo test, bidirectional RTP, levels, no clipping/underrun.
3. **Prove the agent edge:** STT transcript, authenticated local API request, concise answer.
4. **Prove the knowledge edge:** source-grounded answer from a small known legal test set, including negative/unknown cases.
5. **Prove the voice edge:** reference voice, Qwen streaming TTS, audible GSM playback.
6. **Freeze a known-good single-line image:** pinned dependencies, example configuration, secrets excluded, install/status/rollback scripts.
7. **Build vertical packs:** receptionist, legal intake and service desk. Do not mix their prompts or documents.
8. **Run customer pilot:** one customer, one line, agreed call scenarios and signed acceptance sheet.
9. **Expand hardware and concurrency only from measured results.**

## 11. Definition of the first sellable release

A technician who did not build the prototype can install it from the documented package, connect a supported GSM voice device, load one agent profile and one customer knowledge pack, place a test call, inspect redacted diagnostics, and restore the previous version. The customer can make a real call and complete an agreed task reliably. Anything less is a demonstration or a paid pilot, not a production release.
